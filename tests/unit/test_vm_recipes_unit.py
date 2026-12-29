from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pytest

REPOSITORY = Path(__file__).resolve().parents[2]
RECIPES_ROOT = REPOSITORY / "tests/vm/recipes"
if str(RECIPES_ROOT) not in sys.path:
    sys.path.insert(0, str(RECIPES_ROOT))
ENTRY_PATH = RECIPES_ROOT / "guest_entry.sh"
MAIN_PATH = RECIPES_ROOT / "guest_main.py"
TREE_DIGEST_PATH = RECIPES_ROOT / "tree_digest.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


FAKE_INSTALLER_STAGE = """#!/usr/bin/env python3
import os
import sys
import time

home = os.environ["FAKE_HOME"]
versions = os.path.join(home, ".aquarium/status-runtime/versions")
os.makedirs(versions, exist_ok=True)
if os.environ.get("FAKE_INSTALLER_MODE") == "miss":
    raise SystemExit(0)
os.makedirs(os.path.join(versions, ".generation.staging"), exist_ok=True)
time.sleep(120)
"""

FAKE_INSTALLER_REFUSE = """#!/usr/bin/env python3
import json
import sys

print(json.dumps({
    "schema": "aquarium-status-runtime-error/v1",
    "error": {"code": "runtime_install_failed"},
}), file=sys.stderr)
raise SystemExit(1)
"""


class TreeDigestVectorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-tree-"))
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        (cls.work / "source").mkdir()
        (cls.work / "source/input.txt").write_bytes(b"t086 fixture input\n")

    def test_native_admission_vector(self):
        module = load_module("vm_tree_digest_vector", TREE_DIGEST_PATH)
        self.assertEqual(
            module.tree_sha256(self.work, ["source/input.txt"]),
            "9bd639f14f7dd2e712eba85b40dc9ccb0924b98b65d17c8a55312ee626a7ba3c",
        )

    def test_executable_bit_changes_the_digest(self):
        module = load_module("vm_tree_digest_bit", TREE_DIGEST_PATH)
        base = module.tree_sha256(self.work, ["source/input.txt"])
        target = self.work / "source/input.txt"
        target.chmod(0o755)
        try:
            self.assertNotEqual(
                module.tree_sha256(self.work, ["source/input.txt"]), base
            )
        finally:
            target.chmod(0o644)


class InventoryWalkTest(unittest.TestCase):
    """The symlink-aware walk used for guest-state inventories."""

    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-walk-"))
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        cls.digest = load_module("vm_tree_digest_walk", TREE_DIGEST_PATH)
        cls.lib = load_module("vm_recipe_lib_walk", RECIPES_ROOT / "recipe_lib.py")

    def _scoped(self, tree: Path):
        return self.digest.inventory_entries(tree, "user-global", "scope")

    def test_c14_symlink_entry_encoding_and_sealed_walker_stays_strict(self):
        tree = self.work / "encoding"
        (tree / "bin").mkdir(parents=True)
        (tree / "bin/tool").write_text("#!/bin/sh\n")
        (tree / "bin/tool").chmod(0o755)
        (tree / "codex").symlink_to("bin/tool")
        entries = {entry["relative_path"]: entry for entry in self._scoped(tree)}
        self.assertEqual(set(entries), {"scope/bin/tool", "scope/codex"})
        self.assertTrue(entries["scope/bin/tool"]["executable"])
        self.assertEqual(
            entries["scope/codex"],
            {
                "installation_scope": "user-global",
                "relative_path": "scope/codex",
                "executable": False,
                "sha256": hashlib.sha256(
                    b"aquarium-symlink/v1\x00" + b"bin/tool"
                ).hexdigest(),
            },
        )
        with self.assertRaises(self.digest.TreeDigestError):
            self.digest.directory_files(tree)
        with self.assertRaises(self.digest.TreeDigestError):
            self.digest.tree_sha256_from_directory(tree)

    def test_c14_walk_never_descends_into_symlinked_directory(self):
        tree = self.work / "nodescend"
        (tree / "real").mkdir(parents=True)
        (tree / "real/inner.txt").write_text("inner\n")
        (tree / "alias").symlink_to("real")
        paths = {entry["relative_path"] for entry in self._scoped(tree)}
        self.assertEqual(paths, {"scope/real/inner.txt", "scope/alias"})

    def test_c14_symlink_retarget_detected_as_change(self):
        tree = self.work / "retarget"
        tree.mkdir()
        (tree / "one.txt").write_text("one\n")
        (tree / "two.txt").write_text("two\n")
        (tree / "link").symlink_to("one.txt")
        before = self._scoped(tree)
        (tree / "link").unlink()
        (tree / "link").symlink_to("two.txt")
        after = self._scoped(tree)
        violations = self.lib.postcondition_violations(
            before, after, lambda _scope, _path: False
        )
        self.assertEqual(
            violations,
            ["changed outside declared end state: user-global:scope/link"],
        )

    def test_c14_file_replaced_by_symlink_detected(self):
        tree = self.work / "swap"
        tree.mkdir()
        (tree / "target.txt").write_text("target\n")
        (tree / "entry").write_text("was a file\n")
        before = self._scoped(tree)
        (tree / "entry").unlink()
        (tree / "entry").symlink_to("target.txt")
        after = self._scoped(tree)
        violations = self.lib.postcondition_violations(
            before, after, lambda _scope, _path: False
        )
        self.assertTrue(
            any("changed outside declared end state" in item for item in violations),
            violations,
        )

    def test_c14_special_file_in_scope_raises(self):
        tree = self.work / "special"
        tree.mkdir()
        fifo = tree / "pipe"
        os.mkfifo(fifo)
        try:
            with self.assertRaises(self.digest.TreeDigestError) as raised:
                self._scoped(tree)
            self.assertIn("special file inside inventory scope", str(raised.exception))
        finally:
            fifo.unlink()

    def test_c14_component_digest_uses_the_walk(self):
        tree = self.work / "component"
        (tree / "bin").mkdir(parents=True)
        (tree / "bin/codex").write_text("#!/bin/sh\n")
        (tree / "codex").symlink_to("bin/codex")
        base = self.digest.inventory_tree_sha256_from_directory(tree)
        self.assertEqual(len(base), 64)
        (tree / "codex").unlink()
        (tree / "codex").symlink_to("bin/other")
        self.assertNotEqual(
            self.digest.inventory_tree_sha256_from_directory(tree), base
        )

    def test_c15_walk_digest_order_matches_the_strict_digest(self):
        # `a-c` sorts before `a/b` by UTF-8 bytes but after it in a plain
        # depth-first walk, so a symlink-free tree with such a name pair
        # proves the walk's entry order matches the strict digest's order.
        tree = self.work / "order"
        (tree / "a").mkdir(parents=True)
        (tree / "a/b").write_text("nested\n")
        (tree / "a-c").write_text("flat\n")
        self.assertEqual(
            self.digest.inventory_tree_sha256_from_directory(tree),
            self.digest.tree_sha256_from_directory(tree),
        )

    def test_c16_streamed_walk_matches_whole_content_hashing(self):
        # Independent in-test framing: the streamed, bounded-chunk walk must
        # produce exactly the digest and entry values that hashing whole
        # contents here produces, including a file larger than one chunk.
        tree = self.work / "streaming"
        (tree / "bin").mkdir(parents=True)
        (tree / "bin/tool").write_text("#!/bin/sh\n")
        (tree / "bin/tool").chmod(0o755)
        (tree / "nested").mkdir()
        big = bytes(range(256)) * 6144  # 1.5 MiB, spans two 1 MiB chunks
        (tree / "nested/big.bin").write_bytes(big)
        (tree / "codex").symlink_to("bin/tool")
        expected = hashlib.sha256(b"haepari-tree-sha256/v1\x00")
        for relative, executable, content in (
            ("bin/tool", True, b"#!/bin/sh\n"),
            ("codex", False, b"aquarium-symlink/v1\x00bin/tool"),
            ("nested/big.bin", False, big),
        ):
            name = relative.encode("utf-8")
            expected.update(
                len(name).to_bytes(8, "big")
                + name
                + (b"\x01" if executable else b"\x00")
                + len(content).to_bytes(8, "big")
            )
            expected.update(hashlib.sha256(content).digest())
        self.assertEqual(
            self.digest.inventory_tree_sha256_from_directory(tree),
            expected.hexdigest(),
        )
        entries = {entry["relative_path"]: entry for entry in self._scoped(tree)}
        self.assertEqual(
            entries["scope/codex"]["sha256"],
            hashlib.sha256(b"aquarium-symlink/v1\x00bin/tool").hexdigest(),
        )
        self.assertEqual(
            entries["scope/nested/big.bin"]["sha256"],
            hashlib.sha256(big).hexdigest(),
        )
        self.assertTrue(entries["scope/bin/tool"]["executable"])


class RecipeLibTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-recipes-")).resolve()
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        cls.lib = load_module("vm_recipe_lib_unit", RECIPES_ROOT / "recipe_lib.py")
        cls.home = cls.work / "home"
        (cls.home / ".aquarium/status-runtime/versions").mkdir(parents=True)
        harness = cls.work / "harness"
        harness.mkdir(exist_ok=True)

    def setUp(self):
        harness = self.work / "harness"
        self._previous_cwd = os.getcwd()
        os.chdir(harness)

    def tearDown(self):
        os.chdir(self._previous_cwd)

    def fake_installer(self, body: str) -> Path:
        source = Path(tempfile.mkdtemp(prefix="source-", dir=str(self.work)))
        source.joinpath("install.py").write_text(body)
        return source

    def ledger(self, name: str = "suite"):
        ledger = self.lib.run_ledger(name)
        return ledger

    def test_identity_check_rejects_wrong_uuid_before_writes(self):
        identity = {
            "platform": "Darwin",
            "hypervisor_present": "1",
            "hardware_uuid": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
        }
        with self.assertRaises(self.lib.RecipeError):
            self.lib.verify_guest_identity(
                "11111111-2222-3333-4444-555555555555", identity
            )
        marker = self.work / "identity-probe-marker"
        try:
            self.lib.verify_guest_identity(
                "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", identity
            )
        finally:
            self.assertFalse(marker.exists())

    def test_identity_check_rejects_physical_host(self):
        with self.assertRaises(self.lib.RecipeError):
            self.lib.verify_guest_identity(
                "11111111-2222-3333-4444-555555555555",
                {"platform": "Darwin", "hypervisor_present": "0", "hardware_uuid": "x"},
            )

    def test_postcondition_compares_bits_and_rejects_duplicates(self):
        target = [
            {
                "installation_scope": "user-global",
                "relative_path": "a",
                "executable": False,
                "sha256": "0" * 64,
            }
        ]
        actual = json.loads(json.dumps(target))
        actual[0]["executable"] = True
        violations = self.lib.postcondition_violations(
            target, actual, lambda scope, path: False
        )
        self.assertTrue(
            any("executable bit changed" in v for v in violations), violations
        )
        duplicate = target + json.loads(json.dumps(target))
        with self.assertRaises(self.lib.RecipeError):
            self.lib.postcondition_violations(
                duplicate, actual, lambda scope, path: False
            )

    def test_interrupted_update_records_owned_staging_and_preserves_foreign(self):
        source = self.fake_installer(FAKE_INSTALLER_STAGE)
        versions = self.home / ".aquarium/status-runtime/versions"
        (versions / ".generation.foreign").mkdir(exist_ok=True)
        ledger = self.lib.run_ledger("interrupt-suite")
        os.environ["FAKE_HOME"] = str(self.home)
        os.environ.pop("FAKE_INSTALLER_MODE", None)
        try:
            observation = self.lib.interrupted_update(
                sys.executable, source, self.home, ledger, deadline_seconds=30
            )
        finally:
            os.environ.pop("FAKE_HOME", None)
        self.assertTrue(observation["interrupted"])
        self.assertNotEqual(observation["staging_directory"], ".generation.foreign")
        self.assertIn(".generation.foreign", observation["foreign_staging_preserved"])
        self.assertTrue((versions / ".generation.foreign").is_dir())
        self.assertTrue(ledger.owns("staging", observation["staging_directory"]))

    def test_interrupted_update_reports_missed_checkpoint(self):
        source = self.fake_installer(FAKE_INSTALLER_STAGE)
        ledger = self.lib.run_ledger("miss-suite")
        os.environ["FAKE_HOME"] = str(self.home)
        os.environ["FAKE_INSTALLER_MODE"] = "miss"
        try:
            observation = self.lib.interrupted_update(
                sys.executable, source, self.home, ledger, deadline_seconds=30
            )
        finally:
            os.environ.pop("FAKE_HOME", None)
            os.environ.pop("FAKE_INSTALLER_MODE", None)
        self.assertFalse(observation["interrupted"])
        self.assertIn("interruption checkpoint missed", observation["reason"])

    def test_owned_generation_removal_preserves_foreign_state(self):
        ledger = self.lib.run_ledger("generation-suite")
        versions = self.home / ".aquarium/status-runtime/versions"
        foreign = versions / "aaa-py3.14"
        foreign.mkdir(parents=True, exist_ok=True)
        (foreign / "runtime.json").write_text("{}")
        self.assertFalse(
            self.lib.remove_owned_generation(self.home, "aaa-py3.14", ledger)
        )
        self.assertTrue(foreign.is_dir())
        ledger.record_generation("bbb-py3.14")
        owned = versions / "bbb-py3.14"
        owned.mkdir(parents=True, exist_ok=True)
        (owned / "runtime.json").write_text("{}")
        self.assertTrue(
            self.lib.remove_owned_generation(self.home, "bbb-py3.14", ledger)
        )
        self.assertFalse(owned.exists())

    def test_marketplace_registrations_accepts_curated_root(self):
        curated_root = "/fixture/plugin-marketplaces/openai-curated"
        local_source = "/fixture/released-aquarium"
        rows = [
            {"name": "openai-curated", "root": curated_root},
            {
                "name": "root-kernel",
                "root": local_source,
                "marketplaceSource": {"sourceType": "local", "source": local_source},
            },
        ]
        output = subprocess.CompletedProcess(
            [], 0, json.dumps({"marketplaces": rows}), ""
        )
        with mock.patch.object(self.lib, "run", return_value=output):
            for strict in (False, True):
                with self.subTest(strict=strict):
                    self.assertEqual(
                        self.lib.marketplace_registrations("codex", strict=strict),
                        {
                            "openai-curated": {"root": curated_root},
                            "root-kernel": local_source,
                        },
                    )
            self.lib.assert_registration("codex", "root-kernel", local_source)
            for expected in (curated_root, None):
                with self.assertRaises(self.lib.RecipeError):
                    self.lib.assert_registration("codex", "openai-curated", expected)

    def test_marketplace_registrations_refuses_invalid_rows(self):
        root = "/fixture/plugin-marketplaces/openai-curated"
        curated = {"name": "openai-curated", "root": root}
        invalid = (
            [None],
            [{"root": root}],
            [{**curated, "name": ""}],
            [{"name": "openai-curated"}],
            [{**curated, "root": ""}],
            [{**curated, "root": "  "}],
            [{**curated, "root": 42}],
            [{**curated, "marketplaceSource": None}],
            [{**curated, "marketplaceSource": root}],
            [{**curated, "marketplaceSource": {}}],
            [{**curated, "marketplaceSource": {"source": ""}}],
            [{**curated, "marketplaceSource": {"source": 42}}],
            [curated, {**curated, "marketplaceSource": {"source": root}}],
        )
        for rows in invalid:
            output = subprocess.CompletedProcess(
                [], 0, json.dumps({"marketplaces": rows}), ""
            )
            with mock.patch.object(self.lib, "run", return_value=output):
                for strict in (False, True):
                    with (
                        self.subTest(rows=rows, strict=strict),
                        self.assertRaisesRegex(
                            self.lib.RecipeError, "registration identity is unverified"
                        ),
                    ):
                        self.lib.marketplace_registrations("codex", strict=strict)

    def test_marketplace_absence_and_removal_require_verified_inventory(self):
        error = "native marketplace registration list is unverified"
        for case, returncode, payload in (
            ("missing", 0, {}),
            ("null", 0, {"marketplaces": None}),
            ("failed", 1, {"marketplaces": []}),
        ):
            output = subprocess.CompletedProcess(
                [], returncode, json.dumps(payload), ""
            )
            with mock.patch.object(self.lib, "run", return_value=output):
                with (
                    self.subTest(case=case, check="absence"),
                    self.assertRaisesRegex(self.lib.RecipeError, error),
                ):
                    self.lib.assert_registration("codex", "root-kernel", None)

                with (
                    self.subTest(case=case, check="removal"),
                    tempfile.TemporaryDirectory(dir=self.work) as directory,
                ):
                    home = Path(directory)
                    target = self.lib.marketplace_dir(home, "artifact")
                    target.mkdir(parents=True)
                    marker = target / "original.txt"
                    marker.write_bytes(b"owned marketplace\n")
                    sidecar = self.lib.owner_sidecar_path(home, "artifact")
                    artifact_digest = self.lib.tree_sha256_from_directory(target)
                    owner = {
                        "schema": self.lib.OWNERSHIP_SCHEMA,
                        "kind": "artifact",
                        "job_id": "fixture-job",
                        "artifact_tree_sha256": artifact_digest,
                    }
                    sidecar.write_text(json.dumps(owner))
                    ledger = self.lib.RunLedger(home / "ledger.json")
                    ledger.record_marketplace("artifact")
                    self.assertTrue(self.lib._harness_directory_owned(home, "artifact"))
                    with self.assertRaisesRegex(self.lib.RecipeError, error):
                        self.lib.remove_owned_marketplace(
                            "codex", home, "artifact", ledger, "root-kernel"
                        )
                    self.assertEqual(marker.read_bytes(), b"owned marketplace\n")
                    self.assertEqual(json.loads(sidecar.read_text()), owner)

    def test_mulgae_registration_snapshot_protects_curated_root(self):
        recipe = load_module(
            "vm_mulgae_snapshot_unit", RECIPES_ROOT / "mulgae_adoption.py"
        )
        curated = {"name": "openai-curated", "root": "/fixture/curated"}
        selected = {
            "name": "root-kernel",
            "root": "/fixture/aquarium",
            "marketplaceSource": {"sourceType": "local", "source": "/fixture/aquarium"},
        }
        context = mock.Mock(codex="codex", home=self.home, marketplace="root-kernel")

        def list_registrations(*args, **kwargs):
            return subprocess.CompletedProcess(
                [], 0, json.dumps({"marketplaces": [selected, curated]}), ""
            )

        with mock.patch.object(recipe.lib, "run", side_effect=list_registrations):
            original = recipe.registration_snapshot(context)
            self.assertEqual(original["source"], "/fixture/aquarium")
            curated["marketplaceSource"] = {"source": curated["root"]}
            self.assertNotEqual(
                recipe.registration_snapshot(context)["protected_sha256"],
                original["protected_sha256"],
            )
            del curated["marketplaceSource"]
            curated["root"] = "/fixture/curated-new"
            self.assertNotEqual(
                recipe.registration_snapshot(context)["protected_sha256"],
                original["protected_sha256"],
            )
            del selected["marketplaceSource"]
            with self.assertRaises(recipe.lib.RecipeError):
                recipe.registration_snapshot(context)

    def write_fake_codex(self) -> Path:
        fake_codex = self.work / "fake-codex"
        fake_codex.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "state = json.load(open(os.environ['FAKE_CODEX_STATE']))\n"
            "arguments = sys.argv[1:]\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'list']:\n"
            "    print(json.dumps({'marketplaces': state['marketplaces']}))\n"
            "    raise SystemExit(0)\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'add']:\n"
            "    directory = arguments[3]\n"
            "    name = json.load(open(os.path.join(directory,\n"
            "        '.agents/plugins/marketplace.json')))['name']\n"
            "    for row in state['marketplaces']:\n"
            "        if row['name'] == name and row['root'] != directory:\n"
            "            print('already added from a different source',\n"
            "                  file=sys.stderr)\n"
            "            raise SystemExit(1)\n"
            "    if not any(row['name'] == name for row in state['marketplaces']):\n"
            "        state['marketplaces'].append({'name': name, 'root': directory,\n"
            "            'marketplaceSource': {'sourceType': 'local',\n"
            "                                  'source': directory}})\n"
            "    json.dump(state, open(os.environ['FAKE_CODEX_STATE'], 'w'))\n"
            "    print(json.dumps({'marketplaceName': name,\n"
            "                      'alreadyAdded': True}))\n"
            "    raise SystemExit(0)\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'remove']:\n"
            "    state['marketplaces'] = [row for row in state['marketplaces']\n"
            "                             if row['name'] != arguments[3]]\n"
            "    json.dump(state, open(os.environ['FAKE_CODEX_STATE'], 'w'))\n"
            "    raise SystemExit(0)\n"
            "print('unsupported', file=sys.stderr)\n"
            "raise SystemExit(2)\n"
        )
        fake_codex.chmod(0o755)
        return fake_codex

    def test_marketplace_ownership_boundary(self):
        fake_codex = self.write_fake_codex()
        codex_state = self.work / "codex-state.json"
        codex_state.write_text(json.dumps({"marketplaces": [], "installed": []}))
        sealed = self.work / "sealed-artifact"
        marketplace_json = sealed / ".agents/plugins"
        marketplace_json.mkdir(parents=True, exist_ok=True)
        (marketplace_json / "marketplace.json").write_text(
            json.dumps({"name": "synthetic-market"})
        )
        plugin = sealed / "plugins/aquarium/.codex-plugin"
        plugin.mkdir(parents=True, exist_ok=True)
        (plugin / "plugin.json").write_text(json.dumps({"version": "0.1.21"}))
        marketplace = self.work / "harness" / ".agents" / "plugins"
        marketplace.mkdir(parents=True, exist_ok=True)
        (marketplace / "marketplace.json").write_text(
            json.dumps({"name": "synthetic-market"})
        )
        ledger = self.lib.run_ledger("marketplace-suite")
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-marketplace"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(codex_state)
        self.addCleanup(os.environ.pop, "FAKE_CODEX_STATE", None)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_JOB_ID", None)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_LEASE_GENERATION", None)
        target = self.lib.marketplace_dir(self.home, "artifact")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.mkdir()
        (target / "FOREIGN.txt").write_text("foreign\n")
        with self.assertRaises(self.lib.RecipeError):
            self.lib.establish_marketplace(
                str(fake_codex),
                self.home,
                sealed,
                "artifact",
                ledger,
                "synthetic-market",
            )
        self.assertTrue((target / "FOREIGN.txt").is_file())
        shutil.rmtree(target)
        established = self.lib.establish_marketplace(
            str(fake_codex),
            self.home,
            sealed,
            "artifact",
            ledger,
            "synthetic-market",
        )
        self.assertEqual(established, target)
        sidecar = self.lib.read_owner_sidecar(self.home, "artifact")
        self.assertIsNotNone(sidecar)
        self.assertIn("job_id", sidecar)
        with self.assertRaises(self.lib.RecipeError):
            self.lib.marketplace_dir(self.home, "unknown-kind")
        # Removal unregisters only while the registration points at the kind.
        removal = self.lib.remove_owned_marketplace(
            str(fake_codex), self.home, "artifact", ledger, "synthetic-market"
        )
        self.assertTrue(removal["removed"])
        self.assertTrue(removal.get("unregistered"))
        self.assertFalse(target.exists())

    def test_c5_f1_target_replacement_frees_predecessor_first(self):
        """Reproduce the real swap: candidate predecessor registered first,
        then the prior target must free the name through the fully-owned
        predecessor before the target directory is replaced."""
        fake_codex = self.write_fake_codex()
        codex_state = self.work / "codex-state-f1.json"
        codex_state.write_text(json.dumps({"marketplaces": [], "installed": []}))
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-f1"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(codex_state)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_JOB_ID", None)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_LEASE_GENERATION", None)
        self.addCleanup(os.environ.pop, "FAKE_CODEX_STATE", None)

        def sealed(name: str, version: str) -> Path:
            tree = self.work / f"sealed-f1-{name}"
            if tree.exists():
                shutil.rmtree(tree)
            market = tree / ".agents/plugins"
            market.mkdir(parents=True)
            (market / "marketplace.json").write_text(
                json.dumps({"name": "synthetic-market"})
            )
            plugin = tree / "plugins/aquarium/.codex-plugin"
            plugin.mkdir(parents=True)
            (plugin / "plugin.json").write_text(json.dumps({"version": version}))
            return tree

        marketplaces = self.home / ".aquarium-vm-marketplaces"
        self.addCleanup(shutil.rmtree, marketplaces, True)
        candidate_sealed = sealed("candidate", "0.1.22")
        prior_sealed = sealed("prior", "0.1.21")
        # 1. Establish and register the candidate predecessor.
        self.lib.establish_marketplace(
            str(fake_codex),
            self.home,
            candidate_sealed,
            "artifact",
            self.lib.run_ledger("f1-candidate"),
            "synthetic-market",
        )
        registrations = self.lib.marketplace_registrations(str(fake_codex))
        self.assertTrue(registrations["synthetic-market"].endswith("/artifact"))
        # 2. Establish the prior target: the name must be freed through the
        # fully-owned candidate predecessor before prior replaces it.
        restored = self.lib.establish_marketplace(
            str(fake_codex),
            self.home,
            prior_sealed,
            "prior-artifact",
            self.lib.run_ledger("f1-restore"),
            "synthetic-market",
            declared_predecessors=("artifact",),
        )
        self.assertTrue(restored.is_dir())
        self.assertEqual(
            self.lib.marketplace_registrations(str(fake_codex)).get("synthetic-market"),
            str(restored),
        )

    def test_c8_f4_ineffective_unregister_preserves_target(self):
        """Failure path: `marketplace remove` reports success but the
        registration persists. The real preservation behavior is asserted:
        the prior-artifact target directory and its sidecar stay absent,
        the candidate predecessor directory and its sidecar are unchanged,
        and the final registration still points at the predecessor."""
        fake_codex = self.write_fake_codex()
        sticky = self.work / "fake-codex-sticky"
        sticky.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "state = json.load(open(os.environ['FAKE_CODEX_STATE']))\n"
            "arguments = sys.argv[1:]\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'list']:\n"
            "    print(json.dumps({'marketplaces': state['marketplaces']}))\n"
            "    raise SystemExit(0)\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'add']:\n"
            "    directory = arguments[3]\n"
            "    name = json.load(open(os.path.join(directory,\n"
            "        '.agents/plugins/marketplace.json')))['name']\n"
            "    existing = next((row for row in state['marketplaces']\n"
            "                     if row['name'] == name), None)\n"
            "    if existing is not None and existing['root'] != directory:\n"
            "        # Native duplicate-name rejection (facts §B).\n"
            "        message = ('Error: marketplace ' + name +\n"
            "                   ' is already added from a different source')\n"
            "        print(message, file=sys.stderr)\n"
            "        raise SystemExit(1)\n"
            "    if existing is None:\n"
            "        state['marketplaces'].append({\n"
            "            'name': name, 'root': directory,\n"
            "            'marketplaceSource': {'sourceType': 'local',\n"
            "                                  'source': directory}})\n"
            "    json.dump(state, open(os.environ['FAKE_CODEX_STATE'], 'w'))\n"
            "    print(json.dumps({'marketplaceName': name,\n"
            "                      'alreadyAdded': existing is not None}))\n"
            "    raise SystemExit(0)\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'remove']:\n"
            "    # Reports success but silently keeps the registration.\n"
            "    print(json.dumps({'removed': arguments[3]}))\n"
            "    raise SystemExit(0)\n"
            "print('unsupported', file=sys.stderr)\n"
            "raise SystemExit(2)\n"
        )
        sticky.chmod(0o755)
        codex_state = self.work / "codex-state-f4.json"
        codex_state.write_text(json.dumps({"marketplaces": [], "installed": []}))
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-f4"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(codex_state)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_JOB_ID", None)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_LEASE_GENERATION", None)
        self.addCleanup(os.environ.pop, "FAKE_CODEX_STATE", None)

        def sealed(name: str, version: str) -> Path:
            tree = self.work / f"sealed-f4-{name}"
            if tree.exists():
                shutil.rmtree(tree)
            market = tree / ".agents/plugins"
            market.mkdir(parents=True)
            (market / "marketplace.json").write_text(
                json.dumps({"name": "synthetic-market"})
            )
            plugin = tree / "plugins/aquarium/.codex-plugin"
            plugin.mkdir(parents=True)
            (plugin / "plugin.json").write_text(json.dumps({"version": version}))
            return tree

        marketplaces = self.home / ".aquarium-vm-marketplaces"
        self.addCleanup(shutil.rmtree, marketplaces, True)
        candidate = sealed("candidate", "0.1.22")
        prior = sealed("prior", "0.1.21")
        self.lib.establish_marketplace(
            str(fake_codex),
            self.home,
            candidate,
            "artifact",
            self.lib.run_ledger("f4-candidate"),
            "synthetic-market",
        )
        predecessor_dir = self.lib.marketplace_dir(self.home, "artifact")
        predecessor_digest = self.lib.tree_sha256_from_directory(predecessor_dir)
        predecessor_sidecar = self.lib.read_owner_sidecar(self.home, "artifact")
        target = self.lib.marketplace_dir(self.home, "prior-artifact")
        with self.assertRaises(self.lib.RecipeError):
            self.lib.establish_marketplace(
                str(sticky),
                self.home,
                prior,
                "prior-artifact",
                self.lib.run_ledger("f4-restore"),
                "synthetic-market",
                declared_predecessors=("artifact",),
            )
        # The prior target directory and its sidecar stay absent.
        self.assertFalse(target.exists())
        self.assertIsNone(self.lib.read_owner_sidecar(self.home, "prior-artifact"))
        # The predecessor directory and its sidecar are unchanged.
        self.assertTrue(predecessor_dir.is_dir())
        self.assertEqual(
            self.lib.tree_sha256_from_directory(predecessor_dir),
            predecessor_digest,
        )
        self.assertEqual(
            self.lib.read_owner_sidecar(self.home, "artifact"),
            predecessor_sidecar,
        )
        # The final registration still points at the predecessor.
        self.assertEqual(
            self.lib.marketplace_registrations(str(sticky)).get("synthetic-market"),
            str(predecessor_dir),
        )

    def test_mutated_predecessor_registration_is_refused(self):
        fake_codex = self.work / "fake-codex"
        codex_state = self.work / "codex-state-mutated.json"
        # Register the prior-artifact directory as an owned predecessor.
        target = self.lib.marketplace_dir(self.home, "prior-artifact")
        if target.exists():
            shutil.rmtree(target)
        sealed_prior = self.work / "sealed-prior"
        marketplace_json = sealed_prior / ".agents/plugins"
        marketplace_json.mkdir(parents=True, exist_ok=True)
        (marketplace_json / "marketplace.json").write_text(
            json.dumps({"name": "synthetic-market"})
        )
        plugin = sealed_prior / "plugins/aquarium/.codex-plugin"
        plugin.mkdir(parents=True, exist_ok=True)
        (plugin / "plugin.json").write_text(json.dumps({"version": "0.1.21"}))
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-mutated"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(codex_state)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_JOB_ID", None)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_LEASE_GENERATION", None)
        self.addCleanup(os.environ.pop, "FAKE_CODEX_STATE", None)
        ledger = self.lib.run_ledger("mutated-suite")
        codex_state.write_text(json.dumps({"marketplaces": [], "installed": []}))
        self.lib.establish_marketplace(
            str(fake_codex),
            self.home,
            sealed_prior,
            "prior-artifact",
            ledger,
            "synthetic-market",
        )
        # Mutate the predecessor payload after the sidecar was written.
        (target / "MUTATED.txt").write_text("drift\n")
        sealed_candidate = self.work / "sealed-candidate"
        shutil.copytree(sealed_prior, sealed_candidate, dirs_exist_ok=True)
        (sealed_candidate / "plugins/aquarium/.codex-plugin/plugin.json").write_text(
            json.dumps({"version": "0.1.22"})
        )
        candidate_ledger = self.lib.run_ledger("mutated-candidate")
        with self.assertRaises(self.lib.RecipeError):
            self.lib.establish_marketplace(
                str(fake_codex),
                self.home,
                sealed_candidate,
                "artifact",
                candidate_ledger,
                "synthetic-market",
                declared_predecessors=("prior-artifact",),
            )
        self.assertTrue((target / "MUTATED.txt").is_file())

    def test_runtime_receipt_identity_uses_bare_hex(self):
        receipt = {
            "source_sha256": "a" * 64,
            "plugin_version": "0.1.21",
            "python_executable_sha256": "b" * 64,
        }
        self.assertEqual(
            self.lib.assert_runtime_identity(
                receipt,
                source_sha256="sha256:" + "a" * 64,
                plugin_version="0.1.21",
                python_sha256="sha256:" + "b" * 64,
            ),
            [],
        )
        self.assertTrue(
            self.lib.assert_runtime_identity(
                receipt, source_sha256="sha256:" + "c" * 64
            )
        )

    def test_unsafe_launcher_refusal_is_explicit_safe_failure(self):
        source = self.fake_installer(FAKE_INSTALLER_REFUSE)
        launcher = self.home / ".local/bin/aquarium-status"
        launcher.parent.mkdir(parents=True, exist_ok=True)
        launcher.write_text("#!/bin/sh\n")
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-refusal"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        observation = self.lib.unsafe_launcher_refusal(
            sys.executable, source, self.home
        )
        os.environ.pop("AQUARIUM_VM_JOB_ID", None)
        os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)
        self.assertTrue(observation["refused"])
        self.assertTrue(launcher.is_file())
        self.assertFalse(launcher.is_symlink())

    def test_pip_install_uses_require_hashes_and_no_deps(self):
        venv_python = self.work / "fake-venv-python"
        captured = self.work / "pip-argv.json"
        venv_python.write_text(
            "#!/usr/bin/env python3\n"
            "import json, sys\n"
            f"open({str(captured)!r}, 'w').write(json.dumps(sys.argv[1:]))\n"
        )
        venv_python.chmod(0o755)
        lock = self.work / "requirements.lock"
        lock.write_text("pytest==8.3.5 --hash=sha256:" + "a" * 64 + "\n")
        result = self.lib.pip_install_locked(venv_python, lock)
        self.assertEqual(result["exit"], 0)
        argv = json.loads(captured.read_text())
        self.assertIn("--require-hashes", argv)
        self.assertIn("--no-deps", argv)
        self.assertIn("-r", argv)

    def test_verify_sealed_inputs_detects_mutation(self):
        root = self.work / "sealed-root"
        recipes = root / "harness/tests/vm/recipes"
        (root / "artifact/plugins").mkdir(parents=True)
        (root / "prior-artifact/plugins").mkdir(parents=True)
        recipes.mkdir(parents=True)
        (recipes / "guest_main.py").write_text("body\n")
        (root / "artifact/plugins/plugin.json").write_text("candidate\n")
        (root / "prior-artifact/plugins/plugin.json").write_text("prior\n")
        module = load_module("vm_tree_digest_sealed", TREE_DIGEST_PATH)

        def subtree(directory: Path) -> str:
            return module.tree_sha256_from_directory(directory)

        inputs = {
            "schema": "aquarium.vm-host-inputs/v1",
            "candidate": {
                "git_sha": "0" * 40,
                "development_version": "v0.1.21-dev.000000000000",
                "artifact_tree_sha256": subtree(root / "artifact"),
            },
            "prior": {
                "version": "0.1.21",
                "tag": "v0.1.21",
                "tag_commit": "1" * 40,
                "artifact_tree_sha256": subtree(root / "prior-artifact"),
            },
            "harness_tree_sha256": subtree(recipes),
        }
        (recipes.parent / "inputs.json").write_text(json.dumps(inputs, indent=2) + "\n")
        original = self.lib.load_inputs
        self.lib.load_inputs = lambda: inputs
        try:
            verified = self.lib.verify_sealed_inputs(root)
            self.assertEqual(len(verified), 3)
            (root / "artifact/plugins/plugin.json").write_text("mutated\n")
            with self.assertRaises(self.lib.RecipeError):
                self.lib.verify_sealed_inputs(root)
        finally:
            self.lib.load_inputs = original

    def test_c19_finish_requires_consumer_cleanup_claim(self):
        # finish has no default consumer_cleanup; every suite must
        # state its claim, so a missing one fails loudly at call time.
        with self.assertRaises(TypeError):
            self.lib.finish("suite", "pass", {})

    def test_c36_read_current_generation_requires_object_receipt(self):
        # Malformed JSON and non-object receipts raise the same
        # incomplete RecipeError as the existing guards; a valid object
        # receipt still returns (name, receipt).
        home = self.work / "c36-receipt-home"
        runtime_root, _launcher = self.lib.runtime_locations(home)
        versions = runtime_root / "versions"
        generation = versions / "c36-generation"
        generation.mkdir(parents=True)
        (runtime_root / "current").write_text("versions/c36-generation\n")
        valid = {"schema": "aquarium-status-runtime/v1", "plugin_version": "v0.1.21"}
        receipt_path = generation / "runtime.json"
        for raw, needle in (
            ("null", "not a JSON object"),
            ("[1, 2]", "not a JSON object"),
            ("{not json", "malformed receipt"),
        ):
            receipt_path.write_text(raw)
            with self.assertRaises(self.lib.RecipeError) as raised:
                self.lib.read_current_generation(home)
            self.assertEqual(raised.exception.outcome, "incomplete")
            self.assertIn(needle, str(raised.exception))
        receipt_path.write_text(json.dumps(valid))
        name, receipt = self.lib.read_current_generation(home)
        self.assertEqual(name, "c36-generation")
        self.assertEqual(receipt, valid)

    def test_c38_read_current_generation_undecodable_bytes(self):
        # The current marker and the receipt are read inside the error
        # boundary, so undecodable bytes become the structured incomplete
        # RecipeError instead of a UnicodeDecodeError traceback.
        home = self.work / "c38-current-home"
        runtime_root, _launcher = self.lib.runtime_locations(home)
        versions = runtime_root / "versions"
        generation = versions / "c38-generation"
        generation.mkdir(parents=True)
        (runtime_root / "current").write_text("versions/c38-generation\n")
        receipt_path = generation / "runtime.json"
        receipt_path.write_text('{"plugin_version": "v0.1.21"}')
        current = runtime_root / "current"
        original = current.read_bytes()
        try:
            current.write_bytes(b"versions/\xffgeneration\n")
            with self.assertRaises(self.lib.RecipeError) as raised:
                self.lib.read_current_generation(home)
            self.assertEqual(raised.exception.outcome, "incomplete")
            self.assertIn("unreadable", str(raised.exception))
        finally:
            current.write_bytes(original)
        receipt_path.write_bytes(b'{"plugin_version": "\xff"}')
        with self.assertRaises(self.lib.RecipeError) as raised:
            self.lib.read_current_generation(home)
        self.assertEqual(raised.exception.outcome, "incomplete")
        self.assertIn("malformed receipt", str(raised.exception))

    def test_c38_generation_receipts_unreadable_receipts_refused(self):
        # A malformed, undecodable or non-object receipt names its
        # generation in an incomplete RecipeError; a bad receipt is never
        # skipped, and a valid set still returns every receipt.
        home = self.work / "c38-receipts-home"
        runtime_root, _launcher = self.lib.runtime_locations(home)
        versions = runtime_root / "versions"
        good = versions / "aaaa-good"
        good.mkdir(parents=True)
        (good / "runtime.json").write_text('{"plugin_version": "v0.1.20"}')
        valid = {"aaaa-good": {"plugin_version": "v0.1.20"}}
        self.assertEqual(self.lib.generation_receipts(home), valid)
        for name, raw, needle in (
            ("bbbb-malformed", "{not json", "unreadable"),
            ("cccc-nonobject", "null", "not a"),
        ):
            bad = versions / name
            bad.mkdir()
            (bad / "runtime.json").write_text(raw)
            with self.assertRaises(self.lib.RecipeError) as raised:
                self.lib.generation_receipts(home)
            self.assertEqual(raised.exception.outcome, "incomplete")
            self.assertIn(name, str(raised.exception))
            self.assertIn(needle, str(raised.exception))
            shutil.rmtree(bad)
        undecodable = versions / "dddd-raw"
        undecodable.mkdir()
        (undecodable / "runtime.json").write_bytes(b'{"x": "\xff"}')
        with self.assertRaises(self.lib.RecipeError) as raised:
            self.lib.generation_receipts(home)
        self.assertEqual(raised.exception.outcome, "incomplete")
        self.assertIn("dddd-raw", str(raised.exception))
        shutil.rmtree(undecodable)
        self.assertEqual(self.lib.generation_receipts(home), valid)

    def test_c38_read_owner_sidecar_unparsable_returns_none(self):
        # An unreadable, undecodable, malformed or non-object sidecar
        # returns None under the existing "missing or unparsable"
        # contract, so ownership fails closed as not owned.
        home = self.work / "c38-sidecar-home"
        home.mkdir()
        path = self.lib.owner_sidecar_path(home, "prior-artifact")
        path.parent.mkdir(parents=True, exist_ok=True)
        valid = {
            "schema": self.lib.OWNERSHIP_SCHEMA,
            "kind": "prior-artifact",
            "artifact_tree_sha256": "a" * 64,
            "job_id": "job-c38",
        }
        for raw in ("{not json", "[1]", "null", '"x"'):
            path.write_text(raw)
            self.assertIsNone(self.lib.read_owner_sidecar(home, "prior-artifact"))
        path.write_bytes(b'{"kind": "\xff"}')
        self.assertIsNone(self.lib.read_owner_sidecar(home, "prior-artifact"))
        path.write_text(json.dumps(valid))
        self.assertEqual(self.lib.read_owner_sidecar(home, "prior-artifact"), valid)

    def test_c17_owned_directory_with_unsafe_object_is_not_owned(self):
        # A strict-digest failure means "cannot be byte-identical to a
        # sealed artifact", so ownership fails closed as not owned instead
        # of crashing the caller.
        home = self.work / "c17-owned-home"
        marketplace = self.lib.marketplace_dir(home, "artifact")
        (marketplace / "plugins").mkdir(parents=True)
        (marketplace / "plugins/payload.txt").write_text("payload\n")
        sidecar = {
            "schema": self.lib.OWNERSHIP_SCHEMA,
            "kind": "artifact",
            "artifact_tree_sha256": self.lib.tree_sha256_from_directory(marketplace),
            "job_id": "job-c17-owned",
        }
        self.lib.owner_sidecar_path(home, "artifact").write_text(json.dumps(sidecar))
        self.assertTrue(self.lib._harness_directory_owned(home, "artifact"))
        fifo = marketplace / "stuck-pipe"
        os.mkfifo(fifo)
        try:
            self.assertFalse(self.lib._harness_directory_owned(home, "artifact"))
        finally:
            fifo.unlink()
        link = marketplace / "plugins/link"
        link.symlink_to("payload.txt")
        try:
            self.assertFalse(self.lib._harness_directory_owned(home, "artifact"))
        finally:
            link.unlink()
        self.assertTrue(self.lib._harness_directory_owned(home, "artifact"))


class GuestEntryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-entry-"))
        cls.addClassCleanup(shutil.rmtree, cls.work, True)

    def invoke(self, environment: dict) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["/bin/sh", str(ENTRY_PATH), "--suite", "probe"],
            capture_output=True,
            text=True,
            env={"PATH": "/usr/bin:/bin", **environment},
            timeout=60,
            check=False,
        )

    def context(self, job="job-1", lease="1", nonce=None):
        nonce = nonce or "ab" * 32
        return json.dumps([{"job_id": job, "lease_generation": lease, "nonce": nonce}])

    def test_entry_requires_managed_context(self):
        result = self.invoke({})
        self.assertEqual(result.returncode, 2)
        self.assertIn("Job/lease context", result.stderr)

    def test_entry_rejects_malformed_context(self):
        for bad in (
            {"HAEPARI_PARENT_CONTEXT": self.context(nonce="xyz")},
            {"HAEPARI_PARENT_CONTEXT": self.context(lease="0")},
            {"HAEPARI_PARENT_CONTEXT": "not-a-plist"},
        ):
            result = self.invoke(bad)
            self.assertEqual(result.returncode, 2, bad)

    def test_entry_requires_guest_interpreter_selection(self):
        result = self.invoke(
            {"HAEPARI_PARENT_CONTEXT": self.context(), "AQUARIUM_GUEST_PYTHON": ""}
        )
        self.assertEqual(result.returncode, 2)


class GuestMainTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-guest-main-"))
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        if str(RECIPES_ROOT) not in sys.path:
            sys.path.insert(0, str(RECIPES_ROOT))
        import guest_main

        cls.guest_main = guest_main

    def test_main_requires_managed_context(self):
        result = subprocess.run(
            [sys.executable, "-B", str(MAIN_PATH), "--suite", "immutability-probe"],
            capture_output=True,
            text=True,
            env={"PATH": "/usr/bin:/bin"},
            timeout=60,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("managed runner context", result.stderr)

    def _safety_run(self, error: Exception) -> tuple[int, dict]:
        # job_root() accepts a cwd named exactly "harness".
        harness = self.work / f"case-{type(error).__name__}" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        (harness / "inputs.json").write_text(
            json.dumps(
                {
                    "schema": "aquarium.vm-host-inputs/v1",
                    "candidate": {"development_version": "v0.1.21-dev.test"},
                }
            )
        )

        class StubContext:
            def __init__(self):
                self.root = harness
                self.inputs = {}

        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            with (
                mock.patch.object(self.guest_main, "Context", StubContext),
                mock.patch.object(self.guest_main.lib, "guard", lambda _root: {}),
                mock.patch.object(self.guest_main, "run_baseline", side_effect=error),
                mock.patch.dict(os.environ, {"HAEPARI_PARENT_CONTEXT": "[{}]"}),
                mock.patch.object(
                    sys, "argv", ["guest_main.py", "--suite", "baseline"]
                ),
            ):
                exit_code = self.guest_main.main()
            # job_root() is the harness directory's parent, so results are
            # written beside the harness, not inside it.
            result = json.loads(
                (harness.parent / "results/baseline/result.json").read_text()
            )
        finally:
            os.chdir(previous_cwd)
        return exit_code, result

    def test_c17_safety_net_converts_tree_digest_error(self):
        # A strict-validation error escaping a runner still writes a
        # structured incomplete result instead of a traceback.
        exit_code, result = self._safety_run(
            self.guest_main.lib.TreeDigestError(
                "special file inside inventory scope: /synthetic/pipe"
            )
        )
        self.assertEqual(exit_code, 2)
        self.assertEqual(result["outcome"], "incomplete")
        self.assertEqual(
            result["problem"],
            "TreeDigestError: special file inside inventory scope: /synthetic/pipe",
        )
        self.assertEqual(result["consumer_cleanup"], "unverified")

    def test_c17_safety_net_converts_os_error(self):
        exit_code, result = self._safety_run(OSError("disk gone"))
        self.assertEqual(exit_code, 2)
        self.assertEqual(result["outcome"], "incomplete")
        self.assertEqual(result["problem"], "OSError: disk gone")
        self.assertEqual(result["consumer_cleanup"], "unverified")

    def test_c38_safety_net_converts_value_error(self):
        # Decoding failures outside the structured readers produce the
        # same structured incomplete result as OSError and TreeDigestError.
        exit_code, result = self._safety_run(ValueError("'utf-8' codec can't decode"))
        self.assertEqual(exit_code, 2)
        self.assertEqual(result["outcome"], "incomplete")
        self.assertEqual(result["problem"], "ValueError: 'utf-8' codec can't decode")
        self.assertEqual(result["consumer_cleanup"], "unverified")

    def test_c20_generation_replaced_by_regular_file_is_residue(self):
        # A ledger generation replaced by a regular file is residue only a
        # type-independent absence check can see. The codex observations
        # are stubbed so the unit exercises the absence checks directly;
        # run_install turns any problem into consumer_cleanup failed, which
        # the c18 and c20 simulation tests cover end-to-end.
        module = self.guest_main
        home = self.work / "c20-file-generation-home"
        versions = home / ".aquarium/status-runtime/versions"
        versions.mkdir(parents=True)
        name = f"{'b' * 64}-py3.14"
        (versions / name).write_text("not a generation directory\n")

        class StubContext:
            def __init__(self, home):
                self.home = home
                self.codex = "/synthetic/codex"
                self.marketplace = "root-kernel"

            def marketplace_path(self, kind):
                return self.home / ".aquarium-vm-marketplaces" / kind

        ledger = module.lib.RunLedger(self.work / "c20-ledger.json")
        ledger.record_generation(name)
        with (
            mock.patch.object(
                module.lib, "installed_aquarium", lambda codex, marketplace: None
            ),
            mock.patch.object(
                module.lib, "assert_registration", lambda codex, marketplace, x: None
            ),
        ):
            problems = module.install_cleanup_problems(
                StubContext(home),
                ledger,
                {"marketplace": {"kind": "artifact", "removed": False}},
            )
        self.assertEqual(problems, [f"run-owned generation remains: {name}"])


def test_podway_upgrade_install_failure_leaves_no_candidate_and_retries(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    import guest_main
    import podway_upgrade

    monkeypatch.syspath_prepend(str(REPOSITORY / "tests/vm"))
    import run_acceptance as driver

    root = tmp_path.resolve()
    results = root / "results"
    results.mkdir()
    (results / "capture.json").write_text('{"exit":0}')
    request = root / "request.json"
    request.write_text('{"separate_candidate_fixtures":false}')
    before = request.read_bytes()
    run_root = root / "acceptance-run"
    run_root.mkdir()
    for name in driver.FIXTURES:
        fixture = run_root / name
        (fixture / ".git").mkdir(parents=True)
        (fixture / "README.md").write_text(name)
    lock = root / "fixture-requirements.txt"
    lock.write_text("pinned\n")
    context = SimpleNamespace(
        root=root,
        python="/fixture/python",
        inputs={
            "fixture_requirements": lock.name,
            "podway_upgrade": {"version": "v0.2.20"},
        },
    )
    observed = {"identity": {"result": {"version": "v0.2.20"}}}
    monkeypatch.setattr(guest_main.lib, "guard", lambda *_: None)
    monkeypatch.setattr(guest_main.lib, "results_directory", lambda *_: results)
    monkeypatch.setattr(guest_main, "acceptance_request", lambda *_: request)
    monkeypatch.setattr(podway_upgrade, "observe_tools", lambda *_: observed)
    monkeypatch.setattr(
        driver, "git", lambda *args: "README.md\0" if "--others" not in args else ""
    )

    def create_venv(python, destination):
        assert python == context.python
        destination.mkdir()
        return destination / "bin/python"

    def install(interpreter, requirements):
        assert requirements == lock
        assert not (run_root / "candidate-fixtures").exists()
        fixture = interpreter.parents[2]
        if fixture.name == failure:
            return {"exit": 17, "tail": "simulated install failure"}
        (fixture / ".venv/installed").write_text("locked dependencies")
        return {"exit": 0, "tail": ""}

    monkeypatch.setattr(guest_main.lib, "create_venv", create_venv)
    monkeypatch.setattr(guest_main.lib, "pip_install_locked", install)
    failure = driver.FIXTURES[1]
    with pytest.raises(
        guest_main.lib.RecipeError, match=r"fixture dependencies failed.*exit 17"
    ):
        guest_main.run_release_acceptance(context, "podway-upgrade", "")
    assert request.read_bytes() == before
    assert not (results / "podway-upgrade.json").exists()
    assert {path.name for path in run_root.iterdir()} == set(driver.FIXTURES)

    failure = None
    assert guest_main.run_release_acceptance(context, "podway-upgrade", "") == 0
    assert json.loads(request.read_bytes())["separate_candidate_fixtures"] is True
    assert json.loads((results / "podway-upgrade.json").read_bytes()) == observed
    for name in driver.FIXTURES:
        assert (run_root / "candidate-fixtures" / name / ".venv/installed").is_file()
        assert not (run_root / name / ".venv").exists()
    assert not list(run_root.glob(".candidate-fixtures-*"))


class ReleaseAcceptanceUnitTest(unittest.TestCase):
    """Offline unit coverage for the J-RA recipe helpers and phases."""

    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-jra-unit-")).resolve()
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        if str(RECIPES_ROOT) not in sys.path:
            sys.path.insert(0, str(RECIPES_ROOT))
        import guest_main

        cls.guest_main = guest_main
        cls.home = cls.work / "home"
        (cls.home / ".codex/skills").mkdir(parents=True)
        (cls.home / ".codex/skills/system-skill").mkdir()
        (cls.home / ".codex/skills/system-skill/SKILL.md").write_text("system\n")
        cls.codex_state = cls.work / "residue-codex-state.json"
        cls.codex_state.write_text(json.dumps({"marketplaces": [], "installed": []}))
        cls._fake_codex = cls.work / "residue-fake-codex"
        cls._fake_codex.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "arguments = sys.argv[1:]\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'list']:\n"
            "    print(json.dumps({'marketplaces': json.load(\n"
            "        open(os.environ['FAKE_CODEX_STATE']))['marketplaces']}))\n"
            "    raise SystemExit(0)\n"
            "print('unsupported', file=sys.stderr)\n"
            "raise SystemExit(2)\n"
        )
        cls._fake_codex.chmod(0o755)

    def context_stub(self):
        class Stub:
            root = self.work / "job"
            home = self.home

        return Stub()

    def test_retained_upgrade_cleanup_checks_unrelated_inventory(self):
        import copy

        import podway_upgrade

        module = self.guest_main
        context = mock.MagicMock()
        context.dev_version = "0.1.21-dev.fixture"
        context.inputs = {
            "candidate": {"git_sha": "a" * 40},
            "podway_upgrade": {"version": "v0.2.20"},
        }
        records = {
            "machine-prepare.json": {},
            "record-setup-task.json": {},
            "record-setup-epic.json": {},
            "record-setup-preservation.json": {},
            "capture.json": {"exit": 0},
            "podway-upgrade.json": {"identity": {"result": {"version": "v0.2.20"}}},
            "candidate-install.json": {},
            "skill-identity.json": {
                "comparisons": {"all_passed": True},
                "prior_stage": {"comparisons": {"all_passed": True}},
            },
            "runtime-update.json": {
                "approval_completed": True,
                "workflow_exit": 0,
                "receipt_plugin_version": "v0.1.21-dev.fixture",
            },
            "python-runtime-update.json": {
                "approval_completed": True,
                "workflow_exit": 0,
                "recipe_ran_installer": False,
                "selected_environment": "env-" + "e" * 32,
                "environments_before_initial": ["env-" + "d" * 32],
                "replies": [
                    {"environments_created_in_reply_window": ["env-" + "e" * 32]}
                ],
            },
            "managed-update-task.json": {"exit": 0},
            "managed-update-epic.json": {"exit": 0},
            "managed-update-preservation.json": {"exit": 0},
            "startup-smokes.json": {"outcome": "pass", "exit": 0},
            "release-startup.json": {
                "outcome": "pass",
                "exit": 0,
                "candidate_sha": "a" * 40,
            },
            "stale-skill.json": {
                "observation": {"outcome": "shadowing"},
                "restoration": {"verified": True},
            },
            "stage-evidence.json": {"ok": True},
        }
        before = [
            {
                "installation_scope": scope,
                "relative_path": path,
                "sha256": "a" * 64,
                "executable": False,
            }
            for scope, path in (
                ("user-global", ".aquarium/user-settings.json"),
                ("user-global", ".aquarium/status-runtime/current"),
                ("shared-agents-skills", ".agents/skills/use-podway/SKILL.md"),
                ("user-global", ".aquarium/status.yaml"),
                (
                    "user-global",
                    ".aquarium/python-runtime/"
                    + "f" * 64
                    + "/env-"
                    + "d" * 32
                    + "/runtime.json",
                ),
            )
        ]
        prior_python = len(before) - 1
        retained = copy.deepcopy(before)
        for entry in retained[1:prior_python]:
            entry["sha256"] = "b" * 64
        retained.append(
            {
                "installation_scope": "user-global",
                "relative_path": ".aquarium/status.lock",
                "sha256": hashlib.sha256(b"").hexdigest(),
                "executable": False,
            }
        )
        python_digest = "f" * 64
        for relative in ("env-" + "e" * 32 + "/runtime.json", "current"):
            retained.append(
                {
                    "installation_scope": "user-global",
                    "relative_path": f".aquarium/python-runtime/{python_digest}/"
                    + relative,
                    "sha256": "e" * 64,
                    "executable": False,
                }
            )
        variants = {"retained-upgrade": retained}
        for name in (
            "content",
            "missing",
            "extra",
            "executable",
            "python-family",
            "python-prior-content",
            "python-unrecorded",
        ):
            entries = copy.deepcopy(retained)
            if name == "content":
                entries[0]["sha256"] = "c" * 64
            elif name == "missing":
                entries.pop(0)
            elif name == "extra":
                entries.append(
                    {**before[0], "relative_path": ".aquarium/unowned-leftover.txt"}
                )
            elif name == "python-prior-content":
                # A pre-existing same-lock environment keeps its identity.
                entries[prior_python]["sha256"] = "c" * 64
            elif name == "python-unrecorded":
                entries.append(
                    {
                        **before[0],
                        "relative_path": f".aquarium/python-runtime/{python_digest}/"
                        + "env-"
                        + "0" * 32
                        + "/runtime.json",
                    }
                )
            elif name == "python-family":
                # Only the candidate lock's environment family may change.
                entries.append(
                    {
                        **before[0],
                        "relative_path": ".aquarium/python-runtime/"
                        + "0" * 64
                        + "/current",
                    }
                )
            else:
                entries[0]["executable"] = True
            variants[name] = entries

        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(module, "acceptance_request"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(podway_upgrade, "observe_tools", return_value={}),
            mock.patch.object(
                module,
                "skill_identity_document",
                return_value={"comparisons": {"all_passed": True}},
            ),
            mock.patch.object(
                module.lib,
                "read_current_generation",
                return_value=(
                    "candidate-generation",
                    {"plugin_version": "v0.1.21-dev.fixture"},
                ),
            ),
            mock.patch.object(module.lib, "assert_registration"),
            mock.patch.object(
                module, "python_runtime_digest", return_value=python_digest
            ),
            mock.patch.object(
                module,
                "python_environments",
                return_value=["env-" + "d" * 32, "env-" + "e" * 32],
            ) as environments,
            mock.patch.object(
                module,
                "python_runtime_inspection",
                return_value={
                    "status": "current",
                    "requirements_sha256": python_digest,
                    "selected_environment": "env-" + "e" * 32,
                },
            ) as inspection,
            mock.patch.object(
                module.lib,
                "finish",
                side_effect=lambda _suite, outcome, _detail, **_kwargs: (
                    0 if outcome == "pass" else 1
                ),
            ) as finish,
        ):
            root = Path(directory)
            for name, record in records.items():
                (root / name).write_text(json.dumps(record))
            baseline = root / "inventory-prior-baseline.json"
            baseline.write_text(
                json.dumps({"schema": module.lib.INVENTORY_SCHEMA, "entries": before})
            )
            for name, entries in variants.items():
                with self.subTest(variant=name):
                    context.snapshot.return_value = entries
                    expected = "verified" if name == "retained-upgrade" else "failed"
                    code = module.run_release_acceptance(
                        context, "consumer-cleanup", "task"
                    )
                    self.assertEqual(code, 0 if expected == "verified" else 1)
                    self.assertEqual(
                        finish.call_args.kwargs["consumer_cleanup"], expected
                    )
                    observed = json.loads((root / "consumer-cleanup.json").read_text())
                    self.assertEqual(bool(observed["violations"]), expected == "failed")
            context.snapshot.return_value = retained
            healthy = (inspection.return_value, environments.return_value)
            for name, inspected, listed in (
                (
                    "python-missing",
                    {"status": "missing-prerequisite", "selected_environment": None},
                    healthy[1],
                ),
                (
                    "python-unapproved-selection",
                    {**healthy[0], "selected_environment": "env-" + "d" * 32},
                    healthy[1],
                ),
                ("python-prior-removed", healthy[0], ["env-" + "e" * 32]),
            ):
                with self.subTest(variant=name):
                    inspection.return_value = inspected
                    environments.return_value = listed
                    try:
                        code = module.run_release_acceptance(
                            context, "consumer-cleanup", "task"
                        )
                    finally:
                        inspection.return_value, environments.return_value = healthy
                    self.assertEqual(code, 1)
                    self.assertEqual(
                        finish.call_args.kwargs["consumer_cleanup"], "failed"
                    )
            baseline.unlink()
            with self.assertRaises(module.lib.RecipeError) as error:
                module.run_release_acceptance(context, "consumer-cleanup", "task")
            self.assertEqual(error.exception.outcome, "incomplete")

    def test_python_runtime_inspection_requires_a_consistent_exit(self):
        module = self.guest_main
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            root = Path(directory)
            context = mock.MagicMock()
            context.root = root / "job"
            context.home = root / "home"
            context.python = "/fixture/python"
            installed = root / "home/marketplace/artifact"
            context.marketplace_path.return_value = installed
            for base in (context.root / "artifact", installed):
                tool = base / module.PYTHON_RUNTIME_TOOL
                tool.mkdir(parents=True)
                (tool / "requirements.txt").write_text("pinned==1 --hash=sha256:00\n")
            current = json.dumps(
                {
                    "status": "current",
                    "environment": "/fixture/env-" + "a" * 32,
                    "requirements_sha256": module.python_runtime_digest(context),
                }
            )
            for code, expected_problem in ((0, False), (1, True), (-15, True)):
                with (
                    self.subTest(exit=code),
                    mock.patch(
                        "subprocess.run",
                        return_value=subprocess.CompletedProcess([], code, current, ""),
                    ),
                ):
                    document = module.python_runtime_inspection(context, root)
                    self.assertEqual("problem" in document, expected_problem, document)
                    self.assertEqual(document["exit"], code)

    def test_codex_identity_records_only_login_mode_from_either_stream(self):
        context = self.context_stub()
        context.codex = "/fixture/codex"
        for stream in ("stdout", "stderr"):
            with self.subTest(stream=stream):
                output = {"stdout": "", "stderr": ""}
                output[stream] = "private account detail\nLogged in using ChatGPT\n"
                with mock.patch.object(
                    self.guest_main.lib,
                    "run",
                    side_effect=[
                        subprocess.CompletedProcess([], 0, "codex-cli 0.164.0\n", ""),
                        subprocess.CompletedProcess([], 0, **output),
                    ],
                ):
                    identity = self.guest_main.codex_identity_record(context)
                self.assertEqual(
                    identity["login_status"],
                    {"exit": 0, "mode": "chatgpt", "line": "Logged in using ChatGPT"},
                )
                self.assertNotIn("private account detail", json.dumps(identity))

    def test_codex_identity_refuses_unverified_or_failed_login(self):
        context = self.context_stub()
        context.codex = "/fixture/codex"
        for exit_code, stdout, stderr in (
            (0, "", ""),
            (0, "opaque account detail", ""),
            (0, "", "Logged in using an API key - private fixture value"),
            (1, "", "Logged in using ChatGPT"),
        ):
            with self.subTest(exit_code=exit_code, stdout=stdout, stderr=stderr):
                with (
                    mock.patch.object(
                        self.guest_main.lib,
                        "run",
                        side_effect=[
                            subprocess.CompletedProcess(
                                [], 0, "codex-cli 0.164.0\n", ""
                            ),
                            subprocess.CompletedProcess([], exit_code, stdout, stderr),
                        ],
                    ),
                    self.assertRaises(self.guest_main.lib.RecipeError) as error,
                ):
                    self.guest_main.codex_identity_record(context)
                self.assertEqual(error.exception.outcome, "incomplete")

    def test_numeric_startup_reports_are_preserved_without_becoming_windows(self):
        root = Path(tempfile.mkdtemp(prefix="startup-reports-", dir=self.work))
        self.addCleanup(shutil.rmtree, root, True)
        for case in ("task-startup", "epic-startup"):
            with self.subTest(case=case):
                directory = root / case
                directory.mkdir()
                fields = (
                    "executor_assignment",
                    "evaluator_assignment",
                    "executor_result",
                    "evaluator_assessment",
                )
                reports = {}
                for field, suffix in zip(fields, ("input", "jsonl", "stderr", "last")):
                    path = directory / f"001.{suffix}"
                    path.write_text(f"original {field}\n")
                    reports[field] = path.relative_to(root).as_posix()
                (directory / "startup-evidence.json").write_text(json.dumps(reports))
                name = case.removesuffix("-startup")
                for suffix in ("native-observation", "checks"):
                    (root / f"{name}-{suffix}.json").write_text("{}")
                operations = root / "operations" / case
                operations.mkdir(parents=True)
                for suffix in ("invocation.json", "input", "jsonl", "stderr", "last"):
                    (operations / f"000.{suffix}").write_text("original window\n")
                members, required, gaps = self.guest_main.evidence_members(root, case)
                manifest = self.guest_main.lib.stage_evidence_archive(
                    root / f"{case}.tar",
                    root,
                    members,
                    required,
                )
                self.assertEqual(gaps, [])
                self.assertEqual(manifest["missing_required"], [])
                with tarfile.open(root / f"{case}.tar") as archive:
                    for relative in reports.values():
                        self.assertEqual(
                            archive.extractfile(relative).read(),
                            (root / relative).read_bytes(),
                        )
                (operations / "001.input").write_text("interrupted invocation\n")
                members, required, _ = self.guest_main.evidence_members(root, case)
                self.assertIn(f"operations/{case}/001.invocation.json", required)
                self.assertIn(f"operations/{case}/001.input", members)

    def test_restage_bounds_every_publication_and_invalidates_interrupted_attempt(self):
        root = Path(tempfile.mkdtemp(prefix="publication-", dir=self.work)).resolve()
        self.addCleanup(shutil.rmtree, root, True)
        run_root = root / "acceptance-run"
        run_root.mkdir()
        results = root / "results/release-acceptance"
        evidence = results / "evidence"
        evidence.mkdir(parents=True)
        cases = ["baseline", "upgrade", "task-setup"]
        for case, size in zip(cases, (100, 12000, 12000), strict=True):
            (run_root / f"{case}.bin").write_bytes(b"x" * size)
        foreign = evidence / "unrelated.tar"
        foreign.write_bytes(b"preserve this unrelated output")
        context = self.context_stub()
        context.root = root

        def stage():
            with (
                mock.patch.object(self.guest_main.lib, "guard"),
                mock.patch.object(
                    self.guest_main.lib, "results_directory", return_value=results
                ),
                mock.patch.object(
                    self.guest_main,
                    "acceptance_request",
                    return_value=root / "unused.json",
                ),
                mock.patch.object(self.guest_main, "EVIDENCE_CASES", cases),
                mock.patch.object(
                    self.guest_main,
                    "evidence_members",
                    side_effect=lambda _root, case: ([f"{case}.bin"], [], []),
                ),
                mock.patch.object(self.guest_main, "ARCHIVE_BYTES_BOUND", 30720),
                mock.patch.object(self.guest_main, "ARCHIVE_TOTAL_BYTES_BOUND", 51200),
            ):
                return self.guest_main.run_release_acceptance(
                    context, "stage-evidence", ""
                )

        def exposed():
            return sum(
                (evidence / f"{case}.tar").stat().st_size
                for case in cases
                if (evidence / f"{case}.tar").is_file()
            )

        self.assertEqual(stage(), 0)
        self.assertEqual(exposed(), 51200)
        (run_root / "baseline.bin").write_bytes(b"y" * 12000)
        replace = Path.replace
        publications = []

        def observe(path, target):
            result = replace(path, target)
            if path.name.endswith(".tar.partial"):
                publications.append(exposed())
            return result

        with mock.patch.object(Path, "replace", observe):
            self.assertEqual(stage(), 2)
        self.assertTrue(publications)
        self.assertTrue(all(size <= 51200 for size in publications), publications)
        for case in cases:
            manifest = json.loads((evidence / f"{case}.manifest.json").read_text())
            self.assertEqual(
                manifest["archive_present"], (evidence / f"{case}.tar").is_file()
            )
        (run_root / "baseline.bin").write_bytes(b"x" * 100)
        self.assertEqual(stage(), 0)
        (run_root / "baseline.bin").write_bytes(b"y" * 12000)

        def interrupt(path, target):
            observe(path, target)
            if path.name.endswith(".tar.partial"):
                raise KeyboardInterrupt

        with (
            mock.patch.object(Path, "replace", interrupt),
            self.assertRaises(KeyboardInterrupt),
        ):
            stage()
        self.assertLessEqual(exposed(), 51200)
        self.assertIs(
            json.loads((results / "stage-evidence.json").read_text())["ok"], False
        )
        self.assertEqual(foreign.read_bytes(), b"preserve this unrelated output")

    def test_setup_capture_transport_binds_baseline_update_and_recovery_originals(self):
        root = Path(tempfile.mkdtemp(prefix="capture-", dir=self.work)).resolve()
        self.addCleanup(shutil.rmtree, root, True)
        driver = load_module(
            "setup_capture_producer", REPOSITORY / "tests/vm/run_acceptance.py"
        )
        baseline = {"setup": {}}
        for fixture in ("task", "epic", "preservation"):
            baseline["setup"][fixture] = driver.save_setup_observation(
                root, fixture, "baseline", {"fixture": fixture, "phase": "baseline"}
            )
            for suffix in ("last", "jsonl"):
                (root / f"released-{fixture}.{suffix}").write_text("original\n")
        (root / "baseline.json").write_text(json.dumps(baseline))
        update = driver.save_setup_observation(
            root, "task", "update", {"phase": "update"}
        )
        recovery = driver.save_setup_observation(
            root, "task", "recovery", {"phase": "recovery"}
        )
        upgrades = {"task": {"setup": update}}
        for fixture in ("epic", "preservation"):
            upgrades[fixture] = {
                "setup": driver.save_setup_observation(
                    root, fixture, "update", {"fixture": fixture, "phase": "update"}
                )
            }
        upgrade = root / "upgrade-observation.json"
        upgrade.write_text(json.dumps({"setup": upgrades}))
        (root / "result.json").write_text("{}\n")
        self.assertEqual(self.guest_main.evidence_members(root, "upgrade")[2], [])
        upgrades["task"]["setup"] = {
            **update,
            "observation_sha256": "sha256:" + "0" * 64,
        }
        upgrade.write_text(json.dumps({"setup": upgrades}))
        self.assertTrue(self.guest_main.evidence_members(root, "upgrade")[2])
        upgrades["task"]["setup"] = update
        upgrade.write_text(json.dumps({"setup": upgrades}))
        window = root / "operations/task-setup"
        window.mkdir(parents=True)
        for suffix in ("input", "jsonl", "stderr", "last"):
            (window / f"000.{suffix}").write_text("original\n")
        (window / "000.invocation.json").write_text('{"exit": 0}')
        (window / "000.setup-before.json").write_text(
            json.dumps({"basis": baseline["setup"]["task"]})
        )
        after = window / "000.setup-after.json"
        after.write_text(json.dumps({"setup": update}))
        (window / "000.reconciled-000.json").write_text(
            json.dumps({"setup": update, "settlement": recovery})
        )
        for case in ("baseline", "task-setup"):
            members, required, gaps = self.guest_main.evidence_members(root, case)
            self.assertEqual(gaps, [])
            archive = root / f"{case}.tar"
            manifest = self.guest_main.lib.stage_evidence_archive(
                archive, root, members, required
            )
            self.assertEqual(manifest["missing_required"], [])
            expected = (
                list(baseline["setup"].values())
                if case == "baseline"
                else [update, recovery]
            )
            with tarfile.open(archive) as handle:
                for record in expected:
                    relative = (
                        Path(record["public_observation"]).relative_to(root).as_posix()
                    )
                    stream = handle.extractfile(relative)
                    self.assertIsNotNone(stream)
                    self.assertEqual(
                        "sha256:" + hashlib.sha256(stream.read()).hexdigest(),
                        record["observation_sha256"],
                    )
        capture = Path(update["public_observation"])
        original = capture.read_bytes()
        capture.unlink()
        members, required, gaps = self.guest_main.evidence_members(root, "task-setup")
        self.assertIn(capture.relative_to(root).as_posix(), required)
        self.assertTrue(gaps)
        self.assertIn("operations/task-setup/000.jsonl", members)
        capture.write_bytes(b"changed capture")
        self.assertTrue(self.guest_main.evidence_members(root, "task-setup")[2])
        capture.write_bytes(original)
        (window / "000.stderr").unlink()
        members, required, gaps = self.guest_main.evidence_members(root, "task-setup")
        self.assertNotIn("operations/task-setup/000.stderr", members)
        self.assertIn("operations/task-setup/000.stderr", required)
        outside = root.parent / "outside-observation.json"
        outside.write_text("never read this outside the run root")
        self.addCleanup(outside.unlink)
        after.write_text(
            json.dumps({"setup": {**update, "public_observation": str(outside)}})
        )
        digest = self.guest_main.lib.sha256_file

        def bounded_digest(path):
            self.assertNotEqual(Path(path), outside)
            return digest(path)

        with mock.patch.object(
            self.guest_main.lib, "sha256_file", side_effect=bounded_digest
        ):
            self.assertTrue(self.guest_main.evidence_members(root, "task-setup")[2])

    def test_scope_roots_cover_the_active_codex_home_skills(self):
        scopes = self.guest_main.Context.scope_roots(self.context_stub())
        names = [scope[0] for scope in scopes]
        self.assertIn("codex-home-skills", names)
        self.assertIn("shared-agents-skills", names)
        codex_home = next(scope for scope in scopes if scope[0] == "codex-home-skills")
        self.assertEqual(codex_home[1], self.home / ".codex/skills")

    def test_baseline_combination_uses_the_driver_reported_shapes(self):
        stable = {
            "components": [
                {"name": "aquarium-plugin", "version": "0.1.21"},
                {"name": "codex", "version": "0.164.0"},
                {"name": "podway", "version": "0.2.14"},
            ]
        }
        self.assertEqual(
            self.guest_main.baseline_combination_from_profile(stable),
            {"aquarium": "0.1.21", "codex": "0.164.0", "podway": "v0.2.14"},
        )
        agy_stable = {
            "components": [
                {"name": "aquarium-plugin", "version": "0.1.21"},
                {"name": "agy", "version": "2.0.0"},
                {"name": "podway", "version": "0.2.14"},
            ]
        }
        self.assertEqual(
            self.guest_main.baseline_combination_from_profile(agy_stable, host="agy"),
            {"aquarium": "0.1.21", "agy": "2.0.0", "podway": "v0.2.14"},
        )
        with self.assertRaises(self.guest_main.lib.RecipeError):
            self.guest_main.baseline_combination_from_profile(stable, host="agy")
        broken = {"components": [{"name": "podway", "version": "0.2.14"}]}
        with self.assertRaises(self.guest_main.lib.RecipeError):
            self.guest_main.baseline_combination_from_profile(broken)

    def test_candidate_install_requires_completed_upgrade_before_touching_baseline(
        self,
    ):
        from types import SimpleNamespace

        for case, marker, version in (
            ("baseline-generation-two", False, None),
            ("marker-without-evidence", True, None),
            ("wrong-release", True, "v0.2.16"),
            ("complete-upgrade", True, "v0.2.17"),
        ):
            with self.subTest(case=case):
                root = self.work / f"install-prerequisite-{case}"
                results = root / "results/release-acceptance"
                results.mkdir(parents=True)
                request = root / "acceptance/request.json"
                request.parent.mkdir()
                request.write_text(
                    json.dumps(
                        {
                            "podway_contract_generation": 2,
                            "separate_candidate_fixtures": marker,
                        }
                    )
                )
                baseline = root / "acceptance-run/task/unrelated-work.txt"
                baseline.parent.mkdir(parents=True)
                baseline.write_bytes(b"original baseline fixture")
                if version is not None:
                    (results / "podway-upgrade.json").write_text(
                        json.dumps({"identity": {"result": {"version": version}}})
                    )
                reached_installer = RuntimeError()
                installer = mock.Mock(side_effect=reached_installer)
                context = SimpleNamespace(
                    root=root,
                    inputs={"podway_upgrade": {"version": "v0.2.17"}},
                    ensure_candidate_installed=installer,
                )
                with (
                    mock.patch.object(self.guest_main.lib, "guard"),
                    mock.patch.object(
                        self.guest_main.lib, "results_directory", return_value=results
                    ),
                    mock.patch.object(self.guest_main.lib, "run_ledger"),
                ):
                    if case == "complete-upgrade":
                        with self.assertRaises(RuntimeError) as raised:
                            self.guest_main.run_release_acceptance(
                                context, "candidate-install", ""
                            )
                        self.assertIs(raised.exception, reached_installer)
                        installer.assert_called_once()
                    else:
                        with self.assertRaises(self.guest_main.lib.RecipeError):
                            self.guest_main.run_release_acceptance(
                                context, "candidate-install", ""
                            )
                        installer.assert_not_called()
                self.assertEqual(baseline.read_bytes(), b"original baseline fixture")

    def test_acceptance_request_retains_sealed_original_generation(self):
        from types import SimpleNamespace

        driver = load_module(
            "request_generation_driver", REPOSITORY / "tests/vm/run_acceptance.py"
        )
        for name, version, digest, generation in (
            ("legacy", "v0.2.14", "b" * 64, 1),
            ("previous", "v0.2.16", "c" * 64, 2),
            ("current", "v0.2.17", "a" * 64, 2),
        ):
            stable = {
                "components": [
                    {"name": "aquarium-plugin", "version": "0.1.22"},
                    {"name": "codex", "version": "0.164.0"},
                    {
                        "name": "podway",
                        "version": version,
                        "executable_sha256": "sha256:" + digest,
                    },
                ]
            }
            context = SimpleNamespace(
                root=self.work / name,
                home=self.home,
                marketplace="fixture",
                python=sys.executable,
                codex="synthetic-codex",
                inputs={
                    "prior": {"version": "0.1.22"},
                    "podway_upgrade": {
                        "version": "v0.2.17",
                        "binary_sha256": "a" * 64,
                        "contract_generation": 2,
                        "previous_release": {
                            "version": "v0.2.16",
                            "binary_sha256": "c" * 64,
                            "contract_generation": 2,
                        },
                    },
                },
                profile=lambda _, stable=stable: stable,
                marketplace_path=lambda _: self.work / "prior-marketplace",
            )
            with (
                mock.patch.object(
                    self.guest_main.lib, "context_value", return_value="synthetic"
                ),
                mock.patch.dict(sys.modules, {"run_acceptance": driver}),
            ):
                path = self.guest_main.acceptance_request(context)
            original = path.read_bytes()
            request = json.loads(original)
            self.assertEqual(request["podway_contract_generation"], generation)
            self.assertEqual(request["baseline_combination"]["podway"], version)
            self.assertEqual(
                request["released_plugin_root"],
                str(self.home / ".codex/plugins/cache/fixture/aquarium/0.1.22"),
            )
            context.profile = lambda _: self.fail(
                "must retain existing request on reconnect"
            )
            context.inputs["podway_upgrade"]["contract_generation"] = 1
            self.assertEqual(self.guest_main.acceptance_request(context), path)
            self.assertEqual(path.read_bytes(), original)

    def test_baseline_without_matching_sealed_generation_refuses(self):
        from types import SimpleNamespace

        driver = load_module(
            "current_baseline_generation_driver",
            REPOSITORY / "tests/vm/run_acceptance.py",
        )

        for previous in (False, True):
            stable = {
                "components": [
                    {"name": "aquarium-plugin", "version": "0.1.22"},
                    {"name": "codex", "version": "0.164.0"},
                    {
                        "name": "podway",
                        "version": "v0.2.16" if previous else "v0.2.17",
                        "executable_sha256": "sha256:" + "a" * 64,
                    },
                ]
            }
            for fault in ("wrong-bytes", "invalid-generation", "missing-release"):
                release = {
                    "version": "v0.2.17",
                    "binary_sha256": "a" * 64,
                    "contract_generation": 2,
                    "previous_release": {
                        "version": "v0.2.16",
                        "binary_sha256": "a" * 64,
                        "contract_generation": 2,
                    },
                }
                selected = release["previous_release"] if previous else release
                if fault == "wrong-bytes":
                    selected["binary_sha256"] = "b" * 64
                elif fault == "invalid-generation":
                    selected["contract_generation"] = True
                else:
                    selected["version"] = "v0.2.18"
                context = SimpleNamespace(
                    root=self.work / f"generation-{previous}-{fault}",
                    profile=lambda _, stable=stable: stable,
                    inputs={"podway_upgrade": release},
                )
                with (
                    mock.patch.dict(sys.modules, {"run_acceptance": driver}),
                    self.assertRaises(
                        (self.guest_main.lib.RecipeError, driver.GateError)
                    ),
                ):
                    self.guest_main.acceptance_request(context)
                self.assertFalse(context.root.exists())

    def test_skill_tree_digest_uses_the_profile_algorithm(self):
        # The digest comes from the candidate checkout's validator, so a
        # changed file, an added file or a flipped bit changes the value —
        # aquarium-skill-tree-sha256/v1, not haepari-tree-sha256/v1.
        tree = self.work / "skills" / "task-handler"
        tree.mkdir(parents=True)
        (tree / "SKILL.md").write_text("# task-handler\n")
        base = self.guest_main.lib.skill_tree_digest(REPOSITORY, tree)
        (tree / "SKILL.md").write_text("# task-handler changed\n")
        self.assertNotEqual(
            self.guest_main.lib.skill_tree_digest(REPOSITORY, tree), base
        )
        (tree / "SKILL.md").write_text("# task-handler\n")
        self.assertEqual(self.guest_main.lib.skill_tree_digest(REPOSITORY, tree), base)
        (tree / "SKILL.md").chmod(0o755)
        try:
            self.assertNotEqual(
                self.guest_main.lib.skill_tree_digest(REPOSITORY, tree), base
            )
        finally:
            (tree / "SKILL.md").chmod(0o644)

    def test_archive_is_deterministic_and_manifest_binds_members(self):
        source = self.work / "originals"
        source.mkdir()
        (source / "a.json").write_text('{"a": 1}\n')
        (source / "b.jsonl").write_text('{"b": 2}\n')
        archive = self.work / "evidence" / "case.tar"
        first = self.guest_main.lib.stage_evidence_archive(
            archive, source, ["a.json", "b.jsonl"], ["a.json"]
        )
        self.assertEqual(first["required"], ["a.json"])
        self.assertEqual(
            [record["path"] for record in first["members"]], ["a.json", "b.jsonl"]
        )
        self.assertEqual(
            first["sha256"],
            hashlib.sha256(archive.read_bytes()).hexdigest(),
        )
        second = self.guest_main.lib.stage_evidence_archive(
            archive, source, ["a.json", "b.jsonl"], ["a.json"]
        )
        self.assertEqual(first, second)

    def test_missing_required_record_archives_with_named_gap(self):
        # Partial staging: the existing original still travels in the
        # archive, the manifest names the missing required record, and the
        # caller keeps `ok` false while the gap remains.
        source = self.work / "originals-missing"
        source.mkdir()
        (source / "a.json").write_text("{}\n")
        archive = self.work / "evidence" / "missing.tar"
        document = self.guest_main.lib.stage_evidence_archive(
            archive, source, ["a.json"], ["b.json"]
        )
        self.assertTrue(archive.is_file())
        self.assertEqual(document["missing_required"], ["b.json"])
        self.assertEqual([record["path"] for record in document["members"]], ["a.json"])

    def test_evidence_members_pin_the_required_originals(self):
        run_root = self.work / "run-root"
        run_root.mkdir()
        for fixture in ("task", "epic", "preservation"):
            (run_root / f"released-{fixture}.last").write_text("last\n")
        (run_root / "operations/runtime-update").mkdir(parents=True)
        (run_root / "operations/runtime-update/000.invocation.json").write_text("{}")
        (run_root / "operations/runtime-update/000.input").write_text("prompt\n")
        (run_root / "operations/runtime-update/000.last").write_text("proposal\n")
        _members, required, _excluded = self.guest_main.evidence_members(
            run_root, "baseline"
        )
        self.assertEqual(
            required,
            [
                "released-task.last",
                "released-epic.last",
                "released-preservation.last",
                "released-task.jsonl",
                "released-epic.jsonl",
                "released-preservation.jsonl",
            ],
        )
        _members, required, _excluded = self.guest_main.evidence_members(
            run_root, "runtime-update"
        )
        self.assertIn("operations/runtime-update/000.invocation.json", required)
        self.assertIn("operations/runtime-update/000.input", required)
        self.assertIn("operations/runtime-update/000.last", required)
        # A setup case without a complete operation window names its
        # missing window class as a gap; the required class is defined by
        # the producer, not by discovery.
        (run_root / "operations/task-setup").mkdir(parents=True)
        _members, required, gaps = self.guest_main.evidence_members(
            run_root, "task-setup"
        )
        self.assertIn("operations/task-setup/ operation window", required)
        self.assertEqual(gaps, [])

    def _residue_home(self, selected: str, dev_names: tuple[str, ...]) -> Path:
        home = self.work / f"residue-{selected[:8]}-{len(dev_names)}"
        versions = home / ".aquarium/status-runtime/versions"
        versions.mkdir(parents=True, exist_ok=True)
        (home / ".aquarium/status-runtime/current").write_text(
            f"versions/{selected}\n", encoding="utf-8"
        )
        stable = versions / "stable-gen"
        stable.mkdir(exist_ok=True)
        (stable / "runtime.json").write_text(json.dumps({"plugin_version": "v0.1.21"}))
        for name in dev_names:
            dev = versions / name
            dev.mkdir(exist_ok=True)
            (dev / "runtime.json").write_text(
                json.dumps({"plugin_version": "v0.1.21-dev.db132845624c"})
            )
        (home / ".codex/skills").mkdir(parents=True, exist_ok=True)
        return home

    def _residue_stub(self, home: Path):
        stub_home = home
        fake_codex = self._fake_codex

        class Stub:
            root = self.work / "residue-job"
            home = stub_home
            codex = fake_codex
            marketplace = "root-kernel"
            dev_version = "v0.1.21-dev.db132845624c"

            def marketplace_path(self, kind):
                return self.home / ".aquarium-vm-marketplaces" / kind

        return Stub()

    def test_selected_dev_generation_is_preimaged_and_normalized(self):
        # The approved-update generation left SELECTED by the abort
        # checkpoint is recorded in the preimage and, after prior selection
        # is restored, removed with the disposition verified.
        home = self._residue_home(f"{'c' * 64}-py3.14", (f"{'c' * 64}-py3.14",))
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-residue"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "residue-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            self.assertEqual(len(record["runtime_generations"]), 1)
            self.assertTrue(record["runtime_generations"][0]["selected_at_preimage"])
            preimage_path = (
                harness.parent / "results/release-acceptance/abort-normalization.json"
            )
            persisted = json.loads(preimage_path.read_text())
            self.assertEqual(
                persisted["runtime_generations"][0]["generation"],
                f"{'c' * 64}-py3.14",
            )
            # ensure_prior_stable has restored the prior selection.
            (home / ".aquarium/status-runtime/current").write_text(
                "versions/stable-gen\n", encoding="utf-8"
            )
            finished = self.guest_main.finish_abort_normalization(
                self._residue_stub(home), record
            )
            self.assertEqual(
                finished["runtime_generations_removed"], [f"{'c' * 64}-py3.14"]
            )
            self.assertTrue(finished["residue_disposition_verified"])
            self.assertFalse(
                (
                    home / ".aquarium/status-runtime/versions" / f"{'c' * 64}-py3.14"
                ).exists()
            )
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_unreadable_selection_refuses_without_mutation(self):
        home = self._residue_home("stable-gen", (f"{'c' * 64}-py3.14",))
        current = home / ".aquarium/status-runtime/current"
        current.write_bytes(b"versions/\xffgeneration\n")
        with self.assertRaises(self.guest_main.lib.RecipeError) as raised:
            self.guest_main.abort_preimage(self._residue_stub(home))
        self.assertIn("unreadable", str(raised.exception))
        # No mutation: the dev-stamped generation survives.
        self.assertTrue(
            (home / ".aquarium/status-runtime/versions" / f"{'c' * 64}-py3.14").is_dir()
        )

    def test_preimage_persists_before_each_deletion(self):
        home = self._residue_home(
            "stable-gen", (f"{'c' * 64}-py3.14", f"{'d' * 64}-py3.14")
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-residue-loop"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "residue-job-loop" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            calls = {"count": 0}

            def flaky_rmtree(path, *args, **kwargs):
                calls["count"] += 1
                if calls["count"] == 2:
                    raise OSError("injected mid-loop failure")
                return shutil.rmtree(path, *args, **kwargs)

            with (
                mock.patch.object(
                    self.guest_main.shutil, "rmtree", side_effect=flaky_rmtree
                ),
                self.assertRaises(OSError),
            ):
                self.guest_main.finish_abort_normalization(
                    self._residue_stub(home), record
                )
            persisted = json.loads(
                (
                    harness.parent
                    / "results/release-acceptance/abort-normalization.json"
                ).read_text()
            )
            # The preimage naming both generations was durable before the
            # first deletion ran.
            self.assertEqual(len(persisted["runtime_generations"]), 2)
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def _identity_context(self, home: Path, checkout: Path):
        """A stub context for skill-identity document tests."""
        stub_home = home
        stub_checkout = checkout
        stub_root = self.work / "identity-job"
        stub_fake = self._fake_codex

        class Stub:
            root = stub_root
            home = stub_home
            checkout = stub_checkout
            codex = stub_fake
            python = "/synthetic/python"
            marketplace = "root-kernel"
            dev_version = "v0.1.21-dev.db132845624c"

            def __init__(self):
                (self.root / "profile").mkdir(parents=True, exist_ok=True)
                self.inputs = {
                    "candidate": {"development_version": "v0.1.21-dev.db132845624c"}
                }

            def profile(self, name):
                return json.loads((self.root / "profile" / f"{name}.json").read_text())

            def profile_digest(self, name):
                return "0" * 64

            def established_plugin_version(self):
                cache = self.home / ".codex/plugins/cache/root-kernel/aquarium"
                if not cache.is_dir():
                    return None
                for entry in sorted(cache.iterdir(), reverse=True):
                    if entry.is_dir():
                        return entry.name
                return None

        return Stub()

    def _identity_fixture(self, with_plugin: bool, use_podway: str | None):
        """home with an installed plugin skills tree and a use-podway tree;
        use_podway is None (absent), 'match' or 'mismatch'."""
        base = Path(tempfile.mkdtemp(prefix="vm-identity-", dir=str(self.work)))
        self.addCleanup(shutil.rmtree, base, True)
        home = base / "home"
        checkout = base / "checkout"
        (checkout / "tests/vm/profiles").mkdir(parents=True)
        shutil.copyfile(
            REPOSITORY / "tests/vm/profiles/validate_profiles.py",
            checkout / "tests/vm/profiles/validate_profiles.py",
        )
        if with_plugin:
            skills = home / ".codex/plugins/cache/root-kernel/aquarium/0.1.21/skills"
            skills.mkdir(parents=True)
            (skills / "task-handler").mkdir()
            (skills / "task-handler/SKILL.md").write_text("# task-handler\n")
        if use_podway is not None:
            tree = home / ".agents/skills/use-podway"
            tree.mkdir(parents=True)
            if use_podway == "match":
                (tree / "SKILL.md").write_text("# synthetic use-podway\n")
            else:
                (tree / "SKILL.md").write_text("# drifted\n")
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        self.addCleanup(os.environ.pop, "FAKE_CODEX_STATE", None)
        context = self._identity_context(home, checkout)
        context.codex = str(self._fake_codex)
        return context, home

    def _stable_profile_for(
        self, context, skill_scope: str = "shared-agents-skills"
    ) -> None:
        stable = json.loads(
            (
                REPOSITORY
                / "tests/vm/profiles"
                / "proposed-stable-haepari-0.1.0-aquarium-0.1.21-codex-0.164.0"
                "-podway-0.2.14.json"
            ).read_text()
        )
        # Point the plugin pin at the fixture's own tree so the plugin
        # comparison is meaningful in isolation.
        plugin_skills = (
            context.home / ".codex/plugins/cache/root-kernel/aquarium/0.1.21/skills"
        )
        if plugin_skills.is_dir():
            stable_plugin_pin = self.guest_main.lib.skill_tree_digest(
                context.checkout, plugin_skills
            )
            for component in stable["components"]:
                if component["name"] == "aquarium-plugin":
                    component["skill_tree"]["sha256"] = stable_plugin_pin
        reference = self.work / "synthetic-podway-reference"
        reference.mkdir(exist_ok=True)
        (reference / "SKILL.md").write_text("# synthetic use-podway\n")
        for component in stable["components"]:
            if component["name"] == "use-podway":
                component["installation_scope"] = skill_scope
                component["skill_tree"]["installation_scope"] = skill_scope
                component["skill_tree"]["sha256"] = (
                    self.guest_main.lib.skill_tree_digest(context.checkout, reference)
                )
        (context.root / "profile/stable.json").write_text(
            json.dumps(stable, indent=2) + "\n"
        )
        candidate = json.loads(json.dumps(stable))
        candidate["profile_id"] = "sim-candidate"
        (context.root / "profile/candidate.json").write_text(
            json.dumps(candidate, indent=2) + "\n"
        )

    def test_missing_plugin_skills_at_prior_stage_fails(self):
        context, _home = self._identity_fixture(with_plugin=False, use_podway="match")
        self._stable_profile_for(context)
        document = self.guest_main.skill_identity_document(context, "prior")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertTrue(
            any(
                "tree not found" in problem
                for problem in document["comparisons"]["problems"]
            )
        )

    def test_missing_plugin_skills_at_candidate_stage_fails(self):
        context, _home = self._identity_fixture(with_plugin=False, use_podway="match")
        self._stable_profile_for(context)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)

    def test_missing_use_podway_fails(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway=None)
        self._stable_profile_for(context)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertTrue(
            any(
                "use-podway" in problem
                for problem in document["comparisons"]["problems"]
            )
        )

    def test_mismatched_use_podway_fails(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway="mismatch")
        self._stable_profile_for(context)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertTrue(
            any(
                "differs from the pin" in problem
                for problem in document["comparisons"]["problems"]
            )
        )

    def test_matching_trees_pass_and_host_pin_stays_out(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway="match")
        # The host use-haepari tree is absent from the guest home; the
        # predicate must still pass because host pins are excluded.
        self._stable_profile_for(context)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], True)
        self.assertNotIn("use-haepari", document["comparisons"]["required"])
        podway = document["skill_trees"]["use-podway"]
        self.assertTrue(podway["found"])
        self.assertIs(podway["match"], True)

    def test_pinned_codex_home_skill_passes_at_prior_and_candidate(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        tree = home / ".codex/skills/use-podway"
        tree.parent.mkdir(parents=True)
        shutil.move(home / ".agents/skills/use-podway", tree)
        self._stable_profile_for(context, skill_scope="codex-home-skills")
        for stage in ("prior", "candidate"):
            with self.subTest(stage=stage):
                document = self.guest_main.skill_identity_document(context, stage)
                self.assertIs(document["comparisons"]["all_passed"], True)
                self.assertEqual(
                    document["skill_trees"]["use-podway"]["root"], str(tree)
                )
                self.assertIs(document["skill_trees"]["use-podway"]["match"], True)

    def test_pinned_codex_home_skill_does_not_use_shared_tree(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        self._stable_profile_for(context, skill_scope="codex-home-skills")
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertEqual(
            document["skill_trees"]["use-podway"]["root"],
            str(home / ".codex/skills/use-podway"),
        )
        self.assertIs(document["skill_trees"]["use-podway"]["found"], False)

    def test_qualified_plugin_name_coexists_with_unrelated_global_name(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway="match")
        plugin_skills = (
            context.home / ".codex/plugins/cache/root-kernel/aquarium/0.1.21/skills"
        )
        shutil.rmtree(plugin_skills / "task-handler")
        renamed_plugin_dir = plugin_skills / "plugin-dir-renamed"
        renamed_plugin_dir.mkdir(parents=True)
        (renamed_plugin_dir / "SKILL.md").write_text(
            "---\nname: task-handler\n---\n# plugin skill with distinct dir name\n"
        )
        self._stable_profile_for(context)
        clean_document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(clean_document["comparisons"]["all_passed"], True)
        self.assertEqual(clean_document["duplicates"], [])
        planted = context.home / ".codex/skills/renamed-handler"
        planted.mkdir(parents=True)
        (planted / "SKILL.md").write_text(
            "---\nname: task-handler\n---\n# unrelated global skill\n"
        )
        self.addCleanup(shutil.rmtree, planted)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], True)
        self.assertEqual(document["duplicates"], [])

    def test_global_qualified_name_collides_with_plugin_identity(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        self._stable_profile_for(context)
        collision = home / ".codex/skills/plugin-name-copy"
        collision.mkdir(parents=True)
        (collision / "SKILL.md").write_text(
            "---\nname: aquarium:task-handler\n---\n# conflicting global skill\n"
        )
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertEqual(document["comparisons"]["problems"], [])
        self.assertEqual(len(document["duplicates"]), 1)
        self.assertTrue(all(tree["match"] for tree in document["skill_trees"].values()))
        shutil.rmtree(collision)
        restored = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(restored["comparisons"]["all_passed"], True)
        self.assertEqual(restored["comparisons"]["problems"], [])
        self.assertEqual(restored["duplicates"], [])
        self.assertTrue(all(tree["match"] for tree in restored["skill_trees"].values()))

    def test_same_unqualified_name_in_global_scopes_fails_the_predicate(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        self._stable_profile_for(context)
        for scope in (".codex/skills/home-copy", ".agents/skills/shared-copy"):
            tree = home / scope
            tree.mkdir(parents=True)
            (tree / "SKILL.md").write_text(
                "---\nname: task-handler\n---\n# global skill\n"
            )
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertEqual(document["comparisons"]["problems"], [])
        self.assertEqual(len(document["duplicates"]), 1)
        self.assertTrue(all(tree["match"] for tree in document["skill_trees"].values()))
        shutil.rmtree(home / ".agents/skills/shared-copy")
        restored = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(restored["comparisons"]["all_passed"], True)
        self.assertEqual(restored["comparisons"]["problems"], [])
        self.assertEqual(restored["duplicates"], [])
        self.assertTrue(all(tree["match"] for tree in restored["skill_trees"].values()))

    def test_effective_configuration_records_the_measured_shape(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        config = home / ".codex/config.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(
            "\n"
            'notify = ["terminal-command"]\n'
            "\n"
            "[desktop]\n"
            'frame = "none"\n'
            "\n"
            "[hooks.session-start]\n"
            'trusted_hash = "<redacted-example>"\n'
            "\n"
            '[marketplaces."root-kernel"]\n'
            'source_type = "local"\n'
            'source = "/Users/synthetic/marketplace"\n'
            "\n"
            '[plugins."aquarium@root-kernel"]\n'
            "enabled = true\n"
            "\n"
            '[plugins."formatter@openai-bundled"]\n'
            "enabled = false\n"
            "\n"
            "[features]\n"
            "shell = true\n"
            "\n"
            "[mcp_servers.example]\n"
            'command = "/usr/bin/example"\n'
            "\n"
            '[projects."/Users/synthetic/project"]\n'
            'trust_level = "trusted"\n'
            "\n"
            'api_key = "should-not-be-recorded"\n',
            encoding="utf-8",
        )
        document = self.guest_main.effective_configuration_record(context)
        self.assertIn("config_sha256", document)
        self.assertEqual(document["settings"], {"notify": ["terminal-command"]})
        self.assertEqual(
            document["enabled_plugins"],
            {
                "aquarium@root-kernel": True,
                "formatter@openai-bundled": False,
            },
        )
        self.assertEqual(document["features"], {"shell": True})
        self.assertIn("api_key", " ".join(document["redacted_key_names"]))
        self.assertNotIn("should-not-be-recorded", json.dumps(document))
        # The config names no skills: recorded explicitly.
        self.assertEqual(
            document.get("skill_settings_note"),
            "no key or table names skills",
        )

    def test_explicit_absence_of_features_and_skill_settings(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        config = home / ".codex/config.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text('notify = ["noop"]\n', encoding="utf-8")
        document = self.guest_main.effective_configuration_record(context)
        self.assertEqual(document["features_note"], "no [features] table in the config")
        self.assertEqual(
            document["skill_settings_note"], "no key or table names skills"
        )

    def test_merge_keeps_attempts_detached(self):
        results = self.work / "merge-results"
        results.mkdir(exist_ok=True)
        self.guest_main._merge_phase_record(
            results, "managed-update-task.json", {"exit": 2, "problem": "first"}
        )
        self.guest_main._merge_phase_record(
            results, "managed-update-task.json", {"exit": 0, "driver_outcome": "ok"}
        )
        document = json.loads((results / "managed-update-task.json").read_text())
        self.assertEqual(document["exit"], 0)
        self.assertEqual(len(document["attempts"]), 1)
        self.assertEqual(document["attempts"][0]["exit"], 2)
        self.assertNotIn("attempts", document["attempts"][0])

    def test_absent_generation_recorded_separately(self):
        home = self._residue_home("stable-gen", (f"{'c' * 64}-py3.14",))
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-absent-generation"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "absent-generation-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            # The generation directory disappears before normalization.
            shutil.rmtree(
                home / ".aquarium/status-runtime/versions" / f"{'c' * 64}-py3.14"
            )
            finished = self.guest_main.finish_abort_normalization(
                self._residue_stub(home), record
            )
            self.assertEqual(finished["runtime_generations_removed"], [])
            self.assertEqual(
                finished["runtime_generations_already_absent"],
                [f"{'c' * 64}-py3.14"],
            )
            self.assertTrue(finished["residue_disposition_verified"])
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_malformed_startup_evidence_records_its_gap(self):
        work = Path(
            tempfile.mkdtemp(prefix="vm-malformed-evidence-", dir=str(self.work))
        )
        self.addCleanup(shutil.rmtree, work, True)
        run_root = work / "run-root"
        case = run_root / "task-startup"
        case.mkdir(parents=True)
        window = run_root / "operations/task-startup"
        window.mkdir(parents=True)
        (window / "000.invocation.json").write_text("{}")
        (window / "000.input").write_text("prompt\n")
        (window / "000.last").write_text("done\n")
        for label, raw in (
            ("malformed", "{not json"),
            ("array", "[]"),
            ("null", "null"),
        ):
            with self.subTest(evidence=label):
                (case / "startup-evidence.json").write_text(raw)
                _members, _required, gaps = self.guest_main.evidence_members(
                    run_root, "task-startup"
                )
                self.assertTrue(any("cannot be validated" in gap for gap in gaps), gaps)

    def test_podway_digest_mismatch_refuses(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway="match")
        self._stable_profile_for(context)
        fake = self.work / "podway-executable"
        fake.write_text("#!/bin/sh\n")
        fake.chmod(0o755)
        os.environ["AQUARIUM_GUEST_PODWAY"] = str(fake)
        self.addCleanup(os.environ.pop, "AQUARIUM_GUEST_PODWAY", None)
        # A marker proves the mismatched binary is never executed.
        marker = self.work / "podway-executed-marker"
        marker.unlink(missing_ok=True)
        fake.write_text(f"#!/bin/sh\ntouch {json.dumps(str(marker))}\n")
        fake.chmod(0o755)
        with self.assertRaises(self.guest_main.lib.RecipeError) as raised:
            self.guest_main.podway_identity_record(context)
        self.assertIn(
            "the unverified executable is never executed", str(raised.exception)
        )
        self.assertFalse(marker.exists())
        # A same-path executable whose digest matches the pin passes.
        import hashlib as _hashlib

        matching_digest = "sha256:" + _hashlib.sha256(fake.read_bytes()).hexdigest()
        profile_path = context.root / "profile/stable.json"
        profile = json.loads(profile_path.read_text())
        for component in profile["components"]:
            if component.get("name") == "podway":
                component["executable_sha256"] = matching_digest
        profile_path.write_text(json.dumps(profile, indent=2) + "\n")
        record = self.guest_main.podway_identity_record(context)
        self.assertIs(record["match"], True)

    def test_project_local_duplicate_fails_the_predicate(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway="match")
        self._stable_profile_for(context)
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        global_skill = context.home / ".codex/skills/global-handler"
        global_skill.mkdir(parents=True)
        (global_skill / "SKILL.md").write_text(
            "---\nname: task-handler\n---\n# global skill\n"
        )
        fixture_skills = (
            context.root / "acceptance-run/task/.agents/skills/task-handler"
        )
        fixture_skills.mkdir(parents=True)
        (fixture_skills / "SKILL.md").write_text(
            "---\nname: task-handler\n---\n# local copy\n"
        )
        self.addCleanup(shutil.rmtree, fixture_skills, True)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertEqual(document["comparisons"]["problems"], [])
        self.assertEqual(len(document["duplicates"]), 1)
        self.assertTrue(all(tree["match"] for tree in document["skill_trees"].values()))
        shutil.rmtree(fixture_skills)
        restored = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(restored["comparisons"]["all_passed"], True)
        self.assertEqual(restored["comparisons"]["problems"], [])
        self.assertEqual(restored["duplicates"], [])
        self.assertTrue(all(tree["match"] for tree in restored["skill_trees"].values()))

    def test_foreign_dev_selection_after_restoration_refuses(self):
        home = self._residue_home("stable-gen", ())
        versions = home / ".aquarium/status-runtime/versions"
        foreign = versions / f"{'e' * 64}-py3.14"
        foreign.mkdir()
        (foreign / "runtime.json").write_text(
            json.dumps({"plugin_version": "v0.1.20-dev.aaaaaaaaaaaa"})
        )
        # The foreign dev generation is SELECTED after restoration.
        (home / ".aquarium/status-runtime/current").write_text(
            f"versions/{'e' * 64}-py3.14\n", encoding="utf-8"
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-dev-selection"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "dev-selection-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            with self.assertRaises(self.guest_main.lib.RecipeError) as raised:
                self.guest_main.finish_abort_normalization(
                    self._residue_stub(home), record
                )
            self.assertIn("selection is dev-stamped", str(raised.exception))
            persisted = json.loads(
                (
                    harness.parent
                    / "results/release-acceptance/abort-normalization.json"
                ).read_text()
            )
            self.assertIs(persisted["residue_disposition_verified"], False)
            self.assertEqual(
                persisted["runtime_selection_plugin_version"],
                "v0.1.20-dev.aaaaaaaaaaaa",
            )
            # The foreign generation survives untouched.
            self.assertTrue(foreign.is_dir())
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_absent_selection_refuses(self):
        home = self._residue_home("stable-gen", ())
        (home / ".aquarium/status-runtime/current").unlink()
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-absent-selection"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        with self.assertRaises(self.guest_main.lib.RecipeError) as raised:
            self.guest_main.abort_preimage(self._residue_stub(home))
        self.assertIn("no current selection", str(raised.exception))

    def test_foreign_dev_generation_preserved_and_listed(self):
        home = self._residue_home("stable-gen", (f"{'c' * 64}-py3.14",))
        versions = home / ".aquarium/status-runtime/versions"
        foreign = versions / f"{'e' * 64}-py3.14"
        foreign.mkdir()
        (foreign / "runtime.json").write_text(
            json.dumps({"plugin_version": "v0.1.19-dev.aaaaaaaaaaaa"})
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-generation-ownership"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "generation-ownership-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            foreign_listed = record["foreign_dev_generations_preserved"]
            self.assertEqual(
                [entry["generation"] for entry in foreign_listed],
                [f"{'e' * 64}-py3.14"],
            )
            self.assertTrue(foreign.is_dir())
            finished = self.guest_main.finish_abort_normalization(
                self._residue_stub(home), record
            )
            self.assertTrue(foreign.is_dir())
            self.assertEqual(
                finished["runtime_generations_removed"], [f"{'c' * 64}-py3.14"]
            )
            self.assertTrue(finished["residue_disposition_verified"])
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_remaining_own_generation_refuses(self):
        home = self._residue_home(
            "stable-gen",
            (f"{'c' * 64}-py3.14", f"{'d' * 64}-py3.14"),
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-owned-generation"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "owned-generation-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))

            real_rmtree = shutil.rmtree

            def selective_rmtree(path, *args, **kwargs):
                # The first own generation silently fails to delete, so it
                # remains after normalization.
                if str(path).endswith(f"{'c' * 64}-py3.14"):
                    return None
                return real_rmtree(path, *args, **kwargs)

            with (
                mock.patch.object(
                    self.guest_main.shutil, "rmtree", side_effect=selective_rmtree
                ),
                self.assertRaises(self.guest_main.lib.RecipeError) as raised,
            ):
                self.guest_main.finish_abort_normalization(
                    self._residue_stub(home), record
                )
            self.assertIn("refuses to continue", str(raised.exception))
            persisted = json.loads(
                (
                    harness.parent
                    / "results/release-acceptance/abort-normalization.json"
                ).read_text()
            )
            self.assertIs(persisted["residue_disposition_verified"], False)
            self.assertEqual(
                persisted["dev_stamped_generations_remaining"],
                [f"{'c' * 64}-py3.14"],
            )
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_preimage_file_present_after_midloop_failure(self):
        home = self._residue_home(
            "stable-gen", (f"{'c' * 64}-py3.14", f"{'d' * 64}-py3.14")
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-abort-preimage"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "abort-preimage-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            declared = (
                harness.parent / "results/release-acceptance/abort-normalization.json"
            )
            self.assertTrue(declared.is_file())
            with (
                mock.patch.object(
                    self.guest_main.shutil,
                    "rmtree",
                    side_effect=OSError("injected mid-loop failure"),
                ),
                self.assertRaises(OSError),
            ):
                self.guest_main.finish_abort_normalization(
                    self._residue_stub(home), record
                )
            # The declared file survives the mid-loop failure.
            self.assertTrue(declared.is_file())
            persisted = json.loads(declared.read_text())
            self.assertEqual(len(persisted["runtime_generations"]), 2)
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_foreign_residue_refuses_without_mutation(self):
        home = self._residue_home("stable-gen", ())
        planted = home / ".codex/skills/task-handler"
        planted.mkdir(parents=True)
        (planted / "SKILL.md").write_text("# stale planted skill\n")
        try:
            with self.assertRaises(self.guest_main.lib.RecipeError) as raised:
                self.guest_main.abort_preimage(self._residue_stub(home))
            self.assertIn("refuses to start", str(raised.exception))
            self.assertTrue(planted.is_dir())
        finally:
            shutil.rmtree(planted)

    def test_effective_configuration_normalizes_reordered_tables_and_ignores_non_plugin_sections(
        self,
    ):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        config = home / ".codex/config.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(
            'notify = ["noop"]\n'
            '[plugins."aquarium@root-kernel"]\n'
            "enabled = true\n"
            '[plugins."formatter@openai-bundled"]\n'
            "enabled = false\n"
            "[features]\n"
            "shell = true\n",
            encoding="utf-8",
        )
        first = self.guest_main.effective_configuration_record(context)
        config.write_text(
            "# comment line\n"
            'notify = [ "noop" ] # formatting and inline comment\n\n'
            '[plugins."formatter@openai-bundled"]\n'
            "enabled = false\n\n"
            '[plugins."aquarium@root-kernel"]\n'
            "enabled = true\n\n"
            "[features]\n"
            "shell = true\n\n"
            '[projects."/Users/synthetic/plugins/repo"]\n'
            'trust_level = "trusted"\n\n'
            "[mcp_servers.plugin_helper]\n"
            "enabled = true\n",
            encoding="utf-8",
        )
        second = self.guest_main.effective_configuration_record(context)
        for field in ("enabled_plugins", "features", "skill_settings", "settings"):
            self.assertEqual(first[field], second[field], field)
        # Explicit skill table is recorded when present.
        config.write_text(
            '[skills]\ndefault_scope = "home"\n',
            encoding="utf-8",
        )
        with_skills = self.guest_main.effective_configuration_record(context)
        self.assertEqual(
            with_skills["skill_settings"], {"skills": {"default_scope": "home"}}
        )
        # Invalid TOML records parse_error and does not crash.
        config.write_text("[broken\nenabled = true\n", encoding="utf-8")
        broken = self.guest_main.effective_configuration_record(context)
        self.assertIn("parse_error", broken)
        self.assertTrue(broken["parse_error"])

    def test_evidence_members_includes_stale_result_only_when_present(self):
        work = Path(tempfile.mkdtemp(prefix="vm-stale-result-", dir=str(self.work)))
        self.addCleanup(shutil.rmtree, work, True)
        run_root = work / "run-root"
        run_root.mkdir(parents=True)
        (run_root / "result.json").write_text("{}\n")
        driver = load_module(
            "stale_result_capture_producer", REPOSITORY / "tests/vm/run_acceptance.py"
        )
        setup = {
            fixture: {
                "setup": driver.save_setup_observation(
                    run_root, fixture, "update", {"fixture": fixture}
                )
            }
            for fixture in ("task", "epic", "preservation")
        }
        (run_root / "upgrade-observation.json").write_text(json.dumps({"setup": setup}))
        members_absent, required_absent, gaps_absent = self.guest_main.evidence_members(
            run_root, "upgrade"
        )
        self.assertEqual(
            members_absent,
            ["baseline.json", "upgrade-observation.json", "result.json"],
        )
        self.assertEqual(
            required_absent,
            ["baseline.json", "upgrade-observation.json", "result.json"],
        )
        self.assertEqual(gaps_absent, [])
        (run_root / "result.stale.json").write_text('{"stale": true}\n')
        members_present, required_present, gaps_present = (
            self.guest_main.evidence_members(run_root, "upgrade")
        )
        self.assertEqual(
            members_present,
            [
                "baseline.json",
                "upgrade-observation.json",
                "result.json",
                "result.stale.json",
            ],
        )
        self.assertEqual(
            required_present,
            ["baseline.json", "upgrade-observation.json", "result.json"],
        )
        self.assertEqual(gaps_present, [])

    def test_null_and_non_string_plugin_version_guarded_in_abort_normalization(
        self,
    ):
        home = self._residue_home("stable-gen", (f"{'c' * 64}-py3.14",))
        versions = home / ".aquarium/status-runtime/versions"
        null_gen = versions / f"{'1' * 64}-py3.14"
        null_gen.mkdir()
        (null_gen / "runtime.json").write_text(json.dumps({"plugin_version": None}))
        int_gen = versions / f"{'2' * 64}-py3.14"
        int_gen.mkdir()
        (int_gen / "runtime.json").write_text(json.dumps({"plugin_version": 123}))
        # Also set the stable selected generation's plugin_version to null to
        # verify the post-restoration selection check does not raise TypeError.
        (versions / "stable-gen/runtime.json").write_text(
            json.dumps({"plugin_version": None})
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-version-types"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "version-types-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            self.assertEqual(
                [row["generation"] for row in record["runtime_generations"]],
                [f"{'c' * 64}-py3.14"],
            )
            finished = self.guest_main.finish_abort_normalization(
                self._residue_stub(home), record
            )
            self.assertEqual(
                finished["runtime_generations_removed"], [f"{'c' * 64}-py3.14"]
            )
            self.assertIsNone(finished["runtime_selection_plugin_version"])
            self.assertTrue(finished["residue_disposition_verified"])
            # Neither non-string generation was deleted as own residue.
            self.assertTrue(null_gen.is_dir())
            self.assertTrue(int_gen.is_dir())
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)


class SorageAdoptionRecipeTest(unittest.TestCase):
    @staticmethod
    def candidate_capture(module):
        return {
            "candidate_sha": "a" * 40,
            "capture": "candidate",
            "tools": {
                "version": "v0.2.0",
                "binary_sha256": module.RELEASE_SHA256,
                "skill_tree_sha256": module.RELEASE_SKILL_TREE_SHA256,
                "skill_tree_sha256s": dict(module.RELEASE_SKILL_TREE_SHA256S),
            },
            "inventory": [
                {
                    "installation_scope": "shared-agents-skills",
                    "relative_path": ".agents/skills/use-sorage/SKILL.md",
                    "executable": False,
                    "sha256": "b" * 64,
                }
            ],
        }

    def test_cleanup_refuses_malformed_or_stale_candidate_capture(self):
        import copy

        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(module, "observe") as observe,
            mock.patch.object(module.lib, "finish") as finish,
        ):
            root = Path(directory)
            (root / "prepare.json").write_text(json.dumps({"candidate_sha": "a" * 40}))
            cases = ["{bad", "{}"]
            for key, value in (
                ("candidate_sha", "c" * 40),
                ("capture", "prepare"),
                ("inventory", []),
                ("inventory", None),
                ("tools", {}),
            ):
                document = self.candidate_capture(module)
                document[key] = value
                cases.append(json.dumps(document))
            for key in (
                "version",
                "binary_sha256",
                "skill_tree_sha256",
                "skill_tree_sha256s",
            ):
                document = copy.deepcopy(self.candidate_capture(module))
                document["tools"][key] = "wrong"
                cases.append(json.dumps(document))
            for stale_skill in (
                "start-exchange",
                "join-exchange",
                "supervise-channel",
                "report-channel",
            ):
                document = copy.deepcopy(self.candidate_capture(module))
                document["tools"]["skill_tree_sha256s"][stale_skill] = "wrong"
                cases.append(json.dumps(document))
            for old_version in ("v0.1.4", "v0.1.5", "v0.1.6", "v0.3.0"):
                old_capture = copy.deepcopy(self.candidate_capture(module))
                old_capture["tools"]["version"] = old_version
                cases.append(json.dumps(old_capture))
            for body in cases:
                with self.subTest(body=body):
                    (root / "candidate.json").write_text(body)
                    with self.assertRaises(module.lib.RecipeError):
                        module.run(context, "consumer-cleanup")
                    self.assertEqual((root / "candidate.json").read_text(), body)
                    self.assertFalse((root / "consumer-cleanup.json").exists())
            observe.assert_not_called()
            context.snapshot.assert_not_called()
            finish.assert_not_called()

    def test_valid_candidate_capture_allows_verified_restoration(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        context.snapshot.return_value = []
        tools = {
            "version": "v0.1.4",
            "binary_sha256": module.PRIOR_RELEASE_SHA256S["v0.1.4"],
            "skill_tree_sha256": module.PRIOR_RELEASE_SKILL_TREE_SHA256S["v0.1.4"][
                "use-sorage"
            ],
            "skill_tree_sha256s": dict(
                module.PRIOR_RELEASE_SKILL_TREE_SHA256S["v0.1.4"]
            ),
        }
        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(module, "observe", return_value=tools),
            mock.patch.object(module.lib, "postcondition_violations", return_value=[]),
            mock.patch.object(module.lib, "finish", return_value=0) as finish,
        ):
            root = Path(directory)
            (root / "prepare.json").write_text(
                json.dumps({"candidate_sha": "a" * 40, "tools": tools, "inventory": []})
            )
            (root / "candidate.json").write_text(
                json.dumps(self.candidate_capture(module))
            )
            self.assertEqual(module.run(context, "consumer-cleanup"), 0)
            cleaned = json.loads((root / "consumer-cleanup.json").read_text())
            self.assertEqual(cleaned["consumer_cleanup"], "verified")
            self.assertEqual(
                cleaned["published_prior_release_pins"],
                module.PRIOR_RELEASE_SHA256S,
            )
            self.assertEqual(finish.call_args.kwargs["consumer_cleanup"], "verified")

    def test_prepare_preserves_actual_baseline_identity(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        context.snapshot.return_value = [
            {"relative_path": "baseline", "sha256": "b" * 64}
        ]
        tools = {
            "version": "v0.1.4",
            "binary_sha256": module.PRIOR_RELEASE_SHA256S["v0.1.4"],
            "skill_tree_sha256": "mixed-skill",
            "skill_tree_sha256s": {
                "use-sorage": "mixed-skill",
                "start-exchange": None,
                "join-exchange": None,
                "supervise-channel": None,
                "report-channel": None,
            },
            "published_release": {
                "release_role": "prior",
                "published_release_known": True,
                "binary_matches_published": True,
                "skills_match_published": False,
                "matched_release": None,
                "prior_release_match": "v0.1.4",
            },
            "storage_inventory": {"entries": []},
        }
        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(module, "observe", return_value=tools),
        ):
            self.assertEqual(module.run(context, "prepare"), 0)
            saved = (Path(directory) / "prepare.json").read_bytes()
            parsed = json.loads(saved)
            self.assertEqual(parsed["tools"], tools)
            self.assertEqual(
                parsed["published_prior_release_pins"],
                module.PRIOR_RELEASE_SHA256S,
            )
            with self.assertRaises(module.lib.RecipeError):
                module.run(context, "prepare")
            self.assertEqual((Path(directory) / "prepare.json").read_bytes(), saved)

    def test_baseline_observation_rejects_invalid_native_version(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            root = Path(directory)
            binary = root / "sorage"
            binary.write_text("synthetic installed executable")
            (root / ".agents/skills/use-sorage").mkdir(parents=True)
            context = mock.MagicMock(home=root, checkout=root)
            with (
                mock.patch.object(module.shutil, "which", return_value=str(binary)),
                mock.patch.object(module.lib, "run") as run,
                mock.patch.object(
                    module.lib, "skill_tree_digest", return_value="baseline-skill"
                ) as skill,
                mock.patch.object(
                    module, "storage_inventory", return_value={}
                ) as storage,
            ):
                for payload in (
                    {"name": "sorage"},
                    {"name": "sorage", "version": None},
                    {"name": "sorage", "version": ""},
                    {"name": "sorage", "version": 16},
                ):
                    with self.subTest(payload=payload):
                        run.return_value = mock.Mock(
                            returncode=0, stdout=json.dumps(payload)
                        )
                        with self.assertRaises(module.lib.RecipeError):
                            module.observe(context)
                skill.assert_not_called()
                storage.assert_not_called()
                for version in ("v0.1.4", "v0.1.5", "v0.1.6", "v0.2.0"):
                    with self.subTest(version=version):
                        run.return_value = mock.Mock(
                            returncode=0,
                            stdout=json.dumps({"name": "sorage", "version": version}),
                        )
                        observed = module.observe(context)
                        self.assertEqual(observed["version"], version)
                        self.assertEqual(
                            observed["skill_tree_sha256s"],
                            {
                                "use-sorage": "baseline-skill",
                                "start-exchange": None,
                                "join-exchange": None,
                                "supervise-channel": None,
                                "report-channel": None,
                            },
                        )

    def test_candidate_installation_requires_all_five_v020_skills(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            root = Path(directory)
            binary = root / "sorage"
            binary.write_text("candidate binary")
            skills_root = root / ".agents/skills"
            for name in module.RELEASE_SKILL_TREE_SHA256S:
                (skills_root / name).mkdir(parents=True)
            context = mock.MagicMock(home=root, checkout=root)

            def fake_digest(_checkout, path):
                return module.RELEASE_SKILL_TREE_SHA256S[path.name]

            with (
                mock.patch.object(module.shutil, "which", return_value=str(binary)),
                mock.patch.object(
                    module.lib, "sha256_file", return_value=module.RELEASE_SHA256
                ),
                mock.patch.object(
                    module.lib,
                    "run",
                    return_value=mock.Mock(
                        returncode=0,
                        stdout=json.dumps({"name": "sorage", "version": "v0.2.0"}),
                    ),
                ),
                mock.patch.object(
                    module.lib, "skill_tree_digest", side_effect=fake_digest
                ) as digest_mock,
            ):
                observed = module.observe_installation(context, candidate=True)
                self.assertEqual(observed["version"], "v0.2.0")
                self.assertEqual(
                    observed["skill_tree_sha256"], module.RELEASE_SKILL_TREE_SHA256
                )
                self.assertEqual(
                    observed["skill_tree_sha256s"], module.RELEASE_SKILL_TREE_SHA256S
                )
                self.assertEqual(
                    observed["published_release"]["matched_release"], "v0.2.0"
                )

                # Missing Exchange or Channel skill must fail closed in candidate mode.
                for missing_skill in (
                    "join-exchange",
                    "supervise-channel",
                    "report-channel",
                ):
                    (skills_root / missing_skill).rmdir()
                    with self.assertRaises(module.lib.RecipeError):
                        module.observe_installation(context, candidate=True)
                    (skills_root / missing_skill).mkdir()

                # Symlinked skill must fail closed.
                (skills_root / "start-exchange").rmdir()
                (skills_root / "start-exchange").symlink_to(skills_root / "use-sorage")
                with self.assertRaises(module.lib.RecipeError):
                    module.observe_installation(context, candidate=True)
                (skills_root / "start-exchange").unlink()
                (skills_root / "start-exchange").mkdir()

                # Wrong digest on any skill must fail closed.
                for bad_skill in (
                    "start-exchange",
                    "supervise-channel",
                    "report-channel",
                ):
                    digest_mock.side_effect = lambda _checkout, path, target=bad_skill: (
                        "0" * 64
                        if path.name == target
                        else module.RELEASE_SKILL_TREE_SHA256S[path.name]
                    )
                    with self.assertRaises(module.lib.RecipeError):
                        module.observe_installation(context, candidate=True)

    def test_prior_release_classification_and_rollback_drill(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        for prior_version in ("v0.1.4", "v0.1.5", "v0.1.6"):
            classified = module.classify_published_release(
                prior_version,
                module.PRIOR_RELEASE_SHA256S[prior_version],
                module.PRIOR_RELEASE_SKILL_TREE_SHA256S[prior_version],
            )
            self.assertEqual(classified["release_role"], "prior")
            self.assertTrue(classified["binary_matches_published"])
            self.assertTrue(classified["skills_match_published"])
            self.assertEqual(classified["matched_release"], prior_version)
            self.assertEqual(classified["prior_release_match"], prior_version)

        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(
                module,
                "storage_inventory",
                return_value={"roots_sha256": "r", "entries": []},
            ),
        ):
            root = Path(directory)
            (root / "prepare.json").write_text(json.dumps({"candidate_sha": "a" * 40}))
            # Wrong prior digest must never be executed.
            bad_bin = root / "sorage-bad"
            bad_bin.write_text("unverified prior")
            with (
                mock.patch.object(module.lib, "run") as run_mock,
                self.assertRaises(module.lib.RecipeError),
            ):
                module.observe_prior_release(bad_bin, "v0.1.4")
            run_mock.assert_not_called()

            # Valid v0.1.4, v0.1.5, and v0.1.6 rollback drills record pinned prior digests.
            for prior_version in ("v0.1.4", "v0.1.5", "v0.1.6"):
                prior_bin = root / f"sorage-{prior_version}"
                prior_bin.write_text(f"synthetic {prior_version}")
                with (
                    mock.patch.object(
                        module.lib,
                        "sha256_file",
                        return_value=module.PRIOR_RELEASE_SHA256S[prior_version],
                    ),
                    mock.patch.object(
                        module.lib,
                        "run",
                        return_value=mock.Mock(
                            returncode=0,
                            stdout=json.dumps(
                                {"name": "sorage", "version": prior_version}
                            ),
                        ),
                    ),
                    mock.patch.dict(
                        os.environ,
                        {
                            "AQUARIUM_VM_SORAGE_PRIOR_BINARY": str(prior_bin),
                            "AQUARIUM_VM_SORAGE_PRIOR_VERSION": prior_version,
                        },
                    ),
                ):
                    self.assertEqual(module.run(context, "rollback-drill"), 0)
                    recorded = json.loads(
                        (root / f"rollback-drill-{prior_version}.json").read_text()
                    )
                    self.assertEqual(
                        recorded["prior_release"]["version"], prior_version
                    )
                    self.assertEqual(
                        recorded["prior_release"]["binary_sha256"],
                        module.PRIOR_RELEASE_SHA256S[prior_version],
                    )
                    self.assertEqual(
                        recorded["published_prior_release_pins"],
                        module.PRIOR_RELEASE_SHA256S,
                    )
                    # Duplicate drill capture refuses overwrite.
                    with self.assertRaises(module.lib.RecipeError):
                        module.run(context, "rollback-drill")

    def test_wrong_candidate_digest_is_not_executed(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            binary = Path(directory) / "sorage"
            binary.write_text("unqualified candidate")
            with (
                mock.patch.object(module.shutil, "which", return_value=str(binary)),
                mock.patch.object(module.lib, "run") as run,
            ):
                with self.assertRaises(module.lib.RecipeError):
                    module.observe(mock.MagicMock(), candidate=True)
                run.assert_not_called()

    def test_ready_does_not_inspect_storage_or_execute_sorage(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        context.snapshot.return_value = []
        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(module, "observe") as observe,
        ):
            self.assertEqual(module.run(context, "ready"), 0)
            observe.assert_not_called()
            self.assertFalse((Path(directory) / "prepare.json").exists())
            self.assertEqual(
                json.loads((Path(directory) / "ready.json").read_text())[
                    "candidate_sha"
                ],
                "a" * 40,
            )

    def test_storage_inventory_detects_changed_body_without_copying_content(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            root = Path(directory)
            home, vault = root / "home", root / "vault"
            home.mkdir()
            vault.mkdir()
            (home / "config.yaml").write_text("synthetic configuration")
            (vault / "body").write_text("PRIVATE BODY")
            with mock.patch.dict(
                os.environ,
                {"SORAGE_HOME": str(home), "AQUARIUM_VM_SORAGE_VAULT": str(vault)},
            ):
                before = module.storage_inventory()
                self.assertNotIn("PRIVATE BODY", json.dumps(before))
                (vault / "body").write_text("changed body")
                self.assertNotEqual(before, module.storage_inventory())
            with (
                mock.patch.dict(os.environ, {"SORAGE_HOME": "relative"}),
                self.assertRaises(module.lib.RecipeError),
            ):
                module.storage_inventory()

    def test_missing_baseline_cannot_capture_candidate_or_finish(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        context.snapshot.return_value = []
        with (
            tempfile.TemporaryDirectory() as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
        ):
            for phase in ("candidate", "consumer-cleanup"):
                with (
                    self.subTest(phase=phase),
                    self.assertRaises(module.lib.RecipeError),
                ):
                    module.run(context, phase)
            context.snapshot.assert_not_called()

    def test_changed_binary_cannot_pass_restoration(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        context.snapshot.return_value = []
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "prepare.json").write_text(
                json.dumps(
                    {
                        "candidate_sha": "a" * 40,
                        "inventory": {},
                        "tools": {"binary_sha256": "before"},
                    }
                )
            )
            (root / "candidate.json").write_text(
                json.dumps(self.candidate_capture(module))
            )
            with (
                mock.patch.object(module.lib, "verify_guest_identity"),
                mock.patch.object(module.lib, "verify_sealed_inputs"),
                mock.patch.object(module.lib, "guard"),
                mock.patch.object(module.lib, "results_directory", return_value=root),
                mock.patch.object(
                    module, "observe", return_value={"binary_sha256": "changed"}
                ),
                mock.patch.object(
                    module.lib, "postcondition_violations", return_value=[]
                ),
                mock.patch.object(module.lib, "finish") as finish,
            ):
                with self.assertRaises(module.lib.RecipeError):
                    module.run(context, "consumer-cleanup")
                finish.assert_not_called()
                self.assertFalse((root / "consumer-cleanup.json").exists())
                failures = list(root.glob("consumer-cleanup-*.json"))
                self.assertEqual(len(failures), 1)
                self.assertTrue(json.loads(failures[0].read_text())["violations"])


class PodwayArchiveMaterializationTest(unittest.TestCase):
    def setUp(self):
        import podway_upgrade

        self.module = podway_upgrade
        self.root = Path(tempfile.mkdtemp(prefix="vm-podway-archive-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.payload = self.root / "dependencies/podway-0.2.20"
        self.payload.mkdir(parents=True)
        self.binary = b"official candidate fixture"
        self.release = {
            "payload_root": "dependencies/podway-0.2.20",
            "binary_sha256": hashlib.sha256(self.binary).hexdigest(),
        }

    def archive(self, *, kind=tarfile.REGTYPE, duplicate=False):
        path = self.payload / "archive.tar.gz"
        with tarfile.open(path, "w:gz") as package:
            for _ in range(2 if duplicate else 1):
                member = tarfile.TarInfo(
                    "podway-0.2.20-aarch64-apple-darwin/bin/podway"
                )
                member.type = kind
                member.mode = 0o755
                if kind == tarfile.REGTYPE:
                    member.size = len(self.binary)
                    package.addfile(member, io.BytesIO(self.binary))
                else:
                    member.linkname = "../../../outside"
                    package.addfile(member)
        self.release["archive_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        return path

    def test_extracts_pinned_binary_and_reuses_it_without_writes(self):
        self.archive()
        path = self.module.materialize_candidate_binary(self.root, self.release)
        self.assertEqual(path.read_bytes(), self.binary)
        self.assertEqual(path.stat().st_mode & 0o777, 0o755)
        stamp = path.stat().st_mtime_ns
        self.assertEqual(
            self.module.materialize_candidate_binary(self.root, self.release), path
        )
        self.assertEqual(path.stat().st_mtime_ns, stamp)

    def test_refuses_changed_archive_before_creating_binary(self):
        self.archive().write_bytes(b"changed")
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.materialize_candidate_binary(self.root, self.release)
        self.assertFalse((self.payload / "bin").exists())

    def test_refuses_wrong_extracted_hash_before_creating_binary(self):
        self.archive()
        self.release["binary_sha256"] = "0" * 64
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.materialize_candidate_binary(self.root, self.release)
        self.assertFalse((self.payload / "bin").exists())

    def test_preserves_an_existing_mismatched_binary(self):
        self.archive()
        path = self.payload / "bin/podway"
        path.parent.mkdir()
        path.write_bytes(b"existing")
        path.chmod(0o755)
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.materialize_candidate_binary(self.root, self.release)
        self.assertEqual(path.read_bytes(), b"existing")

    def test_refuses_link_and_duplicate_archive_members(self):
        for kind, duplicate in (
            (tarfile.SYMTYPE, False),
            (tarfile.LNKTYPE, False),
            (tarfile.REGTYPE, True),
        ):
            with self.subTest(kind=kind, duplicate=duplicate):
                self.archive(kind=kind, duplicate=duplicate)
                with self.assertRaises(self.module.lib.RecipeError):
                    self.module.materialize_candidate_binary(self.root, self.release)
                self.assertFalse((self.payload / "bin").exists())

    def test_refuses_escaped_destination_and_symlinked_parent(self):
        self.archive()
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.materialize_candidate_binary(
                self.root, {**self.release, "payload_root": "../outside"}
            )
        outside = self.root / "outside"
        outside.mkdir()
        (self.payload / "bin").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.materialize_candidate_binary(self.root, self.release)
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()


@pytest.fixture
def manual_cases_fixture(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import manual_cases as recipe

    root = tmp_path.resolve()
    manifest_rel = "tests/vm/fixtures/squad-channel/cases.json"
    content = (REPOSITORY / manifest_rel).read_text()
    candidate = {"git_sha": "a" * 40, "dirty_harness_snapshot": False}
    context = SimpleNamespace(
        root=root,
        checkout=root / "checkout",
        inputs={
            "candidate": candidate,
            "prior": {"version": "v0.1.23"},
            "podway_upgrade": {
                "version": "v0.2.20",
                "source_commit": "fixture-source",
                "contract_manifest_digest": "fixture-contract",
            },
        },
        dev_version="v0.1.23-dev.fixture",
        home=root / "home",
        job={"job_id": "fixture-job", "lease_generation": "fixture-lease"},
        profile_digest=lambda name: "fixture-profile",
        inventory_entries=list,
    )
    manifest = context.checkout / manifest_rel
    manifest.parent.mkdir(parents=True)
    manifest.write_text(content)
    monkeypatch.setattr(recipe.lib, "guard", lambda _: None)
    monkeypatch.setattr(recipe.lib, "verify_sealed_inputs", lambda _: None)
    binary = context.home / ".local/bin/podway"
    binary.parent.mkdir(parents=True)
    prior, upgraded = b"fixture CLI v0.2.17", b"fixture CLI v0.2.20"
    binary.write_bytes(prior)
    binary.chmod(0o755)
    monkeypatch.setenv("AQUARIUM_GUEST_PODWAY", str(binary))
    skill = context.home / ".agents/skills/use-podway/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_bytes(b"fixture paired skill v0.2.17")
    profile_validator = Path("tests/vm/profiles/validate_profiles.py")
    (context.checkout / profile_validator).parent.mkdir(parents=True)
    shutil.copyfile(
        REPOSITORY / profile_validator, context.checkout / profile_validator
    )

    def profile(version, data):
        return {
            "components": [
                {
                    "name": "podway",
                    "version": version,
                    "executable_sha256": "sha256:" + hashlib.sha256(data).hexdigest(),
                },
                {
                    "name": "use-podway",
                    "skill_tree": {
                        "sha256": recipe.lib.skill_tree_digest(
                            context.checkout, skill.parent
                        )
                    },
                },
            ]
        }

    authoring = context.home / ".agents/skills/create-podway-procedure/SKILL.md"
    authoring.parent.mkdir()
    authoring.write_bytes(b"synthetic stable and candidate authoring skill")
    stable = profile("v0.2.17", prior)
    skill.write_bytes(b"fixture paired skill v0.2.20")
    candidate_profile = profile("v0.2.20", upgraded)
    candidate_profile["components"].append(
        {
            "name": "create-podway-procedure",
            "skill_tree": {
                "sha256": recipe.lib.skill_tree_digest(
                    context.checkout, authoring.parent
                )
            },
        }
    )
    context.inputs["podway_upgrade"]["paired_skill_tree_sha256"] = {
        row["name"]: row["skill_tree"]["sha256"]
        for row in candidate_profile["components"]
        if "skill_tree" in row
    }
    skill.write_bytes(b"fixture paired skill v0.2.17")
    context.profile = {
        "stable": stable,
        "podway-candidate": candidate_profile,
    }.__getitem__
    context.installed_version = "0.1.23"
    context.established_plugin_version = lambda: context.installed_version
    tool_argv = []

    def native_fixture(argv, **kwargs):
        if argv == ["git", "show", f"{candidate['git_sha']}:{manifest_rel}"]:
            assert kwargs["cwd"] == context.checkout
            return SimpleNamespace(returncode=0, stdout=content)
        tool_argv.append(argv)
        if argv == [
            str(binary),
            "--contract-generation",
            "2",
            "--json",
            "version",
            "--identity",
        ]:
            assert binary.read_bytes() in {prior, upgraded}
            result = (
                {"version": "v0.2.17"}
                if binary.read_bytes() == prior
                else {"version": "v0.2.20", **context.inputs["podway_upgrade"]}
            )
        else:
            pytest.fail(f"Unexpected command: {argv}")
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {
                    "schema": "podway.output/v4",
                    "request_id": f"fixture-request-{len(tool_argv)}",
                    "result": {"schema": "podway.version-result/v2", **result},
                }
            ),
        )

    monkeypatch.setattr(recipe.lib, "run", native_fixture)
    return recipe, context, manifest, binary, skill, tool_argv


@pytest.mark.parametrize(
    "version, allowed",
    [("herdr 0.9.3", False), ("hc 0.1.23", True), ("herdr-core v0.1.20", True)],
)
def test_task211_squad_channel_herdr_floor(monkeypatch, version, allowed):
    from types import SimpleNamespace

    import squad_channel

    monkeypatch.setattr(
        squad_channel.shutil,
        "which",
        lambda name: "/fixture/bin/hc" if name == "hc" else None,
    )
    monkeypatch.setattr(
        squad_channel.lib,
        "run",
        lambda *args, **kwargs: SimpleNamespace(stdout=version, returncode=0),
    )
    if allowed:
        expected = version.split()[-1].removeprefix("v")
        assert squad_channel.observe_herdr()["version"] == expected
    else:
        with pytest.raises(squad_channel.lib.RecipeError, match="herdr-core"):
            squad_channel.observe_herdr()


def test_task244_squad_channel_candidate_requires_sorage_v020_and_five_skills(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    import guest_main
    import podway_upgrade
    import sorage_adoption
    import squad_channel

    home = tmp_path / "home"
    root = tmp_path / "job"
    bundle = root / "artifact/plugins/aquarium"
    installed = home / ".codex/plugins/cache/root-kernel/aquarium/0.1.24"
    for directory in (bundle, installed):
        directory.mkdir(parents=True)
        (directory / "plugin.json").write_text("{}")

    binary = tmp_path / "sorage"
    binary.write_text("sorage v0.2.0")
    skills_root = home / ".agents/skills"
    for name in sorage_adoption.RELEASE_SKILL_TREE_SHA256S:
        (skills_root / name).mkdir(parents=True)

    context = SimpleNamespace(
        home=home,
        root=root,
        checkout=tmp_path,
        marketplace="root-kernel",
        dev_version="v0.1.24",
        inputs={"prior": {"version": "v0.1.23"}},
        established_plugin_version=lambda: "0.1.24",
    )

    monkeypatch.setattr(
        guest_main,
        "skill_identity_document",
        lambda *args, **kwargs: {
            "skill_trees": {
                "installed-plugin-skills": {"match": True, "sha256": "a" * 64}
            }
        },
    )
    monkeypatch.setattr(podway_upgrade, "restoration_state", lambda _: "candidate")
    monkeypatch.setattr(
        squad_channel,
        "observe_herdr",
        lambda: {"executable": "/fixture/bin/hc", "version": "0.1.23"},
    )
    monkeypatch.setattr(sorage_adoption.shutil, "which", lambda _: str(binary))
    monkeypatch.setattr(
        sorage_adoption.lib, "sha256_file", lambda _: sorage_adoption.RELEASE_SHA256
    )
    monkeypatch.setattr(
        sorage_adoption.lib,
        "skill_tree_digest",
        lambda _checkout, path: sorage_adoption.RELEASE_SKILL_TREE_SHA256S[path.name],
    )
    sorage_version = {"value": "v0.2.0"}
    monkeypatch.setattr(
        sorage_adoption.lib,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"name": "sorage", "version": sorage_version["value"]}),
        ),
    )

    env = squad_channel.observe_environment(context, "candidate")
    assert env["sorage"]["version"] == "v0.2.0"
    assert (
        env["sorage"]["skill_tree_sha256s"]
        == sorage_adoption.RELEASE_SKILL_TREE_SHA256S
    )

    # Missing Exchange or Channel skill must fail closed in squad-channel via shared observe_installation().
    for missing_skill in ("start-exchange", "supervise-channel", "report-channel"):
        (skills_root / missing_skill).rmdir()
        with pytest.raises(squad_channel.lib.RecipeError, match=missing_skill):
            squad_channel.observe_environment(context, "candidate")
        (skills_root / missing_skill).mkdir()

    # Prior Sorage version must fail closed with the v0.2.0 floor message.
    for old_version in ("v0.1.4", "v0.1.5", "v0.1.6"):
        sorage_version["value"] = old_version
        with pytest.raises(squad_channel.lib.RecipeError, match="Sorage v0.2.0"):
            squad_channel.observe_environment(context, "candidate")


def test_task211_squad_channel_shares_original_case_validation(tmp_path):
    import manual_cases as recipe

    suite = "squad-channel"
    scope = tmp_path / "results" / suite
    originals = scope / "originals"
    originals.mkdir(parents=True)
    path = originals / "native.txt"
    path.write_bytes(b"original")
    receipt = {
        "outcome": "pass",
        "observations": {
            "native": {
                "status": "pass",
                "evidence": [
                    {
                        "path": path.relative_to(tmp_path).as_posix(),
                        "bytes": 8,
                        "sha256": hashlib.sha256(b"original").hexdigest(),
                    }
                ],
            }
        },
    }
    assert recipe.verify_case(tmp_path, receipt, ["native"], suite=suite)
    with pytest.raises(recipe.lib.RecipeError, match="this Job"):
        recipe.verify_case(tmp_path, receipt, ["native"], suite="other-suite")
    path.write_bytes(b"tampered")
    with pytest.raises(recipe.lib.RecipeError, match="differs from its pin"):
        recipe.verify_case(tmp_path, receipt, ["native"], suite=suite)
    receipt["observations"]["native"] = {"status": "unobserved", "evidence": []}
    with pytest.raises(recipe.lib.RecipeError):
        recipe.verify_case(tmp_path, receipt, ["native"], suite=suite)
    receipt["outcome"] = "incomplete"
    assert recipe.verify_case(tmp_path, receipt, ["native"], suite=suite) == {}


def test_task211_squad_channel_guest_keeps_case_and_final_receipt(
    manual_cases_fixture, monkeypatch, capsys
):
    import guest_main
    import squad_channel

    recipe, context, _, _, _, _ = manual_cases_fixture
    harness = context.root / "harness"
    harness.mkdir()
    (harness / "inputs.json").write_text(
        json.dumps({"schema": recipe.lib.INPUTS_SCHEMA, **context.inputs})
    )
    final = context.root / "results" / squad_channel.SUITE / "result.json"
    final.parent.mkdir(parents=True)
    final.write_bytes(b"frozen-result")
    calls = []

    def refuse(current, phase, case):
        calls.append((current, phase, case))
        raise recipe.lib.RecipeError("case evidence missing", "incomplete")

    monkeypatch.chdir(harness)
    monkeypatch.setenv("HAEPARI_PARENT_CONTEXT", "[{}]")
    monkeypatch.setattr(guest_main, "Context", lambda: context)
    monkeypatch.setattr(squad_channel, "run", refuse)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "guest_main.py",
            "--suite",
            "squad-channel",
            "--phase",
            "capture",
            "--fixture",
            "resume-review-evidence",
        ],
    )
    assert guest_main.main() == recipe.lib.OUTCOME_EXITS["incomplete"]
    assert calls == [(context, "capture", "resume-review-evidence")]
    assert final.read_bytes() == b"frozen-result"
    assert json.loads(capsys.readouterr().out)["problem"] == "case evidence missing"


def test_task211_squad_channel_collects_same_job_and_requires_restoration(
    manual_cases_fixture,
    monkeypatch,
):
    import squad_channel

    recipe, context, _, binary, skill, _ = manual_cases_fixture
    manifest = json.loads(
        (REPOSITORY / "tests/vm/fixtures/squad-channel/cases.json").read_bytes()
    )
    monkeypatch.setattr(
        recipe,
        "load_cases",
        lambda *args, **kwargs: (manifest, "verified-fixture-digest"),
    )
    monkeypatch.setattr(recipe, "seed_squad_fixture", recipe.seed)

    def environment(current, phase):
        return {
            "aquarium": {
                "version": current.established_plugin_version(),
                "registration": "released" if phase != "candidate" else "candidate",
            }
        }

    monkeypatch.setattr(squad_channel, "observe_environment", environment)
    assert squad_channel.run(context, "prepare") == 0
    results = context.root / "results" / "squad-channel"
    prepared = json.loads((results / "prepared.json").read_bytes())
    binding = {
        key: prepared[key]
        for key in (
            "job",
            "candidate",
            "fixture",
            "fixture_paths",
            "fixture_sha256",
            "profile_sha256",
        )
    }
    paths = binding["fixture_paths"]
    assert Path(paths["released"]).is_dir()
    assert not Path(paths["generation_2"]).exists()
    originals = results / "originals"
    originals.mkdir()
    evidence = originals / "native.txt"
    evidence.write_bytes(b"original")
    pin = {
        "path": evidence.relative_to(context.root).as_posix(),
        "bytes": 8,
        "sha256": hashlib.sha256(b"original").hexdigest(),
    }

    def publish(name, checks, *, case=None):
        recipe.publish(
            originals / f"{name}.json",
            {
                **binding,
                **({"case": case} if case else {}),
                "outcome": "pass",
                "observations": {
                    key: {"status": "pass", "evidence": [pin]} for key in checks
                },
            },
        )

    publish("released-baseline", ["released-retained-and-opt-out"])
    assert squad_channel.run(context, "released-baseline") == 0
    context.installed_version = context.dev_version.removeprefix("v")
    binary.write_bytes(b"fixture CLI v0.2.20")
    skill.write_bytes(b"fixture paired skill v0.2.20")
    assert squad_channel.run(context, "candidate") == 0
    assert Path(paths["generation_2"]).is_dir()
    case = "resume-review-evidence"
    publish(case, manifest["cases"][case], case=case)
    assert squad_channel.run(context, "capture", case) == 0
    assert squad_channel.run(context, "stage-evidence") == 0
    assert (results / "originals.tar").is_file()
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    context.installed_version = "0.1.23"
    assert (
        squad_channel.run(context, "consumer-cleanup")
        == recipe.lib.OUTCOME_EXITS["incomplete"]
    )
    result = json.loads((results / "result.json").read_bytes())
    assert (result["outcome"], result["consumer_cleanup"]) == ("incomplete", "verified")


def test_squad_channel_same_job_resumes_git_seed_after_init_and_before_receipt(
    manual_cases_fixture, monkeypatch
):
    import squad_channel

    recipe, context, _, binary, skill, _ = manual_cases_fixture
    manifest = json.loads(
        (REPOSITORY / "tests/vm/fixtures/squad-channel/cases.json").read_bytes()
    )
    monkeypatch.setattr(
        recipe, "load_cases", lambda *args, **kwargs: (manifest, "fixture")
    )
    monkeypatch.setattr(
        squad_channel,
        "observe_environment",
        lambda *_: {"aquarium": {"identity": "sealed"}},
    )
    original_run = recipe.lib.run

    def run(argv, **kwargs):
        if argv[0] == "git":
            return subprocess.run(
                argv, text=True, capture_output=True, check=False, **kwargs
            )
        return original_run(argv, **kwargs)

    monkeypatch.setattr(recipe.lib, "run", run)
    suite_root = context.root / "fixtures" / "squad-channel"
    released, gen2 = suite_root / "released", suite_root / "gen2"
    released.mkdir(parents=True)
    subprocess.run(
        ["git", "init", "--initial-branch=main"],
        cwd=released,
        check=True,
        capture_output=True,
    )
    assert squad_channel.run(context, "prepare") == 0
    assert squad_channel.run(context, "prepare") == 0

    results = context.root / "results" / "squad-channel"
    prepared = json.loads((results / "prepared.json").read_bytes())
    binding = {
        key: prepared[key]
        for key in (
            "job",
            "candidate",
            "fixture",
            "fixture_paths",
            "fixture_sha256",
            "profile_sha256",
        )
    }
    recipe.publish(results / "released-baseline.json", binding)
    context.installed_version = context.dev_version.removeprefix("v")
    binary.write_bytes(b"fixture CLI v0.2.20")
    skill.write_bytes(b"fixture paired skill v0.2.20")
    gen2.mkdir()
    subprocess.run(
        ["git", "init", "--initial-branch=main"],
        cwd=gen2,
        check=True,
        capture_output=True,
    )
    publish = recipe.publish

    def interrupted(path, body):
        if path.name == "candidate.json":
            raise OSError("interrupted before candidate receipt")
        publish(path, body)

    with monkeypatch.context() as patch:
        patch.setattr(recipe, "publish", interrupted)
        with pytest.raises(OSError, match="interrupted"):
            squad_channel.run(context, "candidate")
    assert squad_channel.run(context, "candidate") == 0
    assert squad_channel.run(context, "candidate") == 0
    for fixture in (released, gen2):
        assert run(["git", "status", "--porcelain"], cwd=fixture).stdout == ""
        assert (
            run(["git", "rev-list", "--count", "HEAD"], cwd=fixture).stdout.strip()
            == "1"
        )
        assert (fixture / "docs/roadmap/README.md").read_text() == manifest["fixture"][
            "docs/roadmap/README.md"
        ]


@pytest.fixture
def t232_runtime_guest(manual_cases_fixture, monkeypatch):
    import guest_main
    import herdr_runtimes as recipe
    import squad_channel

    existing, context, _, binary, skill, calls = manual_cases_fixture
    lib = existing.lib
    context.inputs["podway_upgrade"]["contract_generation"] = 2
    context.marketplace = "fixture"
    context.job["lease_generation"] = "1"
    results = context.root / "results" / recipe.SUITE
    work = results.with_name(recipe.WORK)
    fixture = context.root / "fixtures" / recipe.SUITE
    observed = [
        {
            "installation_scope": "user-global",
            "relative_path": "sentinel",
            "sha256": "f" * 64,
        }
    ]

    def snapshot(suite, phase, profile):
        inventory = lib.write_inventory(
            work / f"inventory-{phase}.json",
            phase,
            observed,
            context.profile_digest(profile),
            "f" * 64,
        )
        lib.record_inventory(suite, phase, inventory)
        return inventory["entries"]

    context.snapshot = snapshot
    monkeypatch.setattr(lib, "RECORDED_INVENTORIES", {})
    monkeypatch.setattr(lib, "verify_guest_identity", dict)
    monkeypatch.setattr(lib, "load_inputs", lambda: context.inputs)
    monkeypatch.setattr(
        lib, "results_directory", lambda suite: results.with_name(suite)
    )
    monkeypatch.setattr(
        squad_channel,
        "verify_installed_payload",
        lambda bundle, installed: "same-payload",
    )
    monkeypatch.setattr(
        recipe,
        "seed_fixtures",
        lambda current, path: existing.seed(
            path, {"review/list.html": "review", "squad/checks.json": "{}"}
        ),
    )
    monkeypatch.setattr(
        guest_main,
        "skill_identity_document",
        lambda *args, **kwargs: {
            "comparisons": {"all_passed": True},
            "effective_configuration": {"marketplaces": {}, "installed_plugin": {}},
            "scopes": [{"scope": "codex-rules", "entries": []}],
        },
    )
    monkeypatch.setattr(guest_main, "Context", lambda: context)
    monkeypatch.setenv("HAEPARI_PARENT_CONTEXT", "[{}]")
    monkeypatch.setattr(
        sys, "argv", ["guest_main.py", "--suite", recipe.SUITE, "--phase", "prepare"]
    )
    assert guest_main.main() == 0
    assert (fixture / "review/list.html").is_file()
    assert len(calls) == 1 and calls[0][0] == str(binary)
    assert recipe.run(context, "prepare") == 0 and len(calls) == 1

    context.installed_version = context.dev_version.removeprefix("v")
    binary.write_bytes(b"fixture CLI v0.2.20")
    skill.write_bytes(b"fixture paired skill v0.2.20")
    assert recipe.run(context, "candidate") == 0
    return recipe, context, results, work, binary, skill, calls, lib


def test_t232_herdr_runtimes_same_job_capture_restore_and_stage(
    t232_runtime_guest, monkeypatch, capsys
):
    recipe, context, results, work, binary, skill, calls, lib = t232_runtime_guest
    registry = json.loads((REPOSITORY / "tests/vm/host_suites.json").read_text())[
        "suites"
    ]
    assert (
        tuple(registry[recipe.SUITE]["manual"]["required_scenarios"]) == recipe.CASE_IDS
    )
    assert set(registry[recipe.SUITE]["required_outputs"]) == {
        f"results/{recipe.SUITE}/{name}" for name in recipe.OUTPUTS
    }

    binding = recipe.document(work / "binding.json")
    case = "caller-refusal"
    with pytest.raises(lib.RecipeError, match="declared Herdr runtime case"):
        recipe.run(context, "capture", "unknown")
    with pytest.raises(lib.RecipeError, match="caller-refusal"):
        recipe.run(context, "capture", case)

    def observation(case, *, outcome="pass", foreign=False):
        relative = f"originals/{case}/original.txt"
        path = work / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("original runtime report")
        recipe.publish(
            work / "observations" / f"{case}.json",
            {
                **binding,
                "case": case,
                "outcome": outcome,
                "files": [relative],
                **(
                    {"reason": "Interactive caller unavailable"}
                    if outcome == "unverified"
                    else {}
                ),
                **({"profile_sha256": "foreign"} if foreign else {}),
            },
        )

    observation(case, foreign=True)
    with pytest.raises(lib.RecipeError, match="another Job, candidate or profile"):
        recipe.run(context, "capture", case)
    observation(case, outcome="unverified")
    assert recipe.run(context, "capture", case) == 0
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    partial = recipe.document(results / recipe.STAGE)
    original = recipe.digest(results / recipe.ARCHIVE)
    assert partial["evidence_sha256"][recipe.ARCHIVE] == original
    assert case in partial["gaps"]
    assert "guest restoration unverified" in partial["gaps"]
    assert (results / recipe.ARCHIVE).is_file()

    checkpoint = {path.name: path.read_bytes() for path in results.iterdir()}

    def assert_previous_checkpoint():
        assert {
            path.name: path.read_bytes() for path in results.iterdir()
        } == checkpoint
        prior_result = recipe.document(results / "result.json")
        assert prior_result["evidence_sha256"] == {
            name: recipe.digest(results / name)
            for name in checkpoint
            if name != "result.json"
        }
        assert recipe.case_outcomes(
            recipe.document(results / recipe.INDEX),
            binding,
            recipe.archive_members(
                results / recipe.ARCHIVE, recipe.document(results / recipe.MANIFEST)
            ),
        ) == {case: "unverified"}

    original_file = work / "originals" / case / "original.txt"
    original_file.write_text("drift")
    with pytest.raises(lib.RecipeError, match="differs from its capture pin"):
        recipe.run(context, "stage-evidence")
    assert_previous_checkpoint()

    original_file.write_text("original runtime report")
    observation(case)
    assert recipe.run(context, "capture", case) == 0
    assert_previous_checkpoint()

    def interrupted_exchange(draft, published):
        assert published == results
        new = recipe.document(draft / "result.json")
        assert new["evidence_sha256"] == {
            path.name: recipe.digest(path)
            for path in draft.iterdir()
            if path.name != "result.json"
        }
        assert (
            recipe.document(draft / recipe.INDEX)["cases"][case][-1]["outcome"]
            == "pass"
        )
        assert_previous_checkpoint()
        raise OSError("interrupted checkpoint exchange")

    with monkeypatch.context() as patch:
        patch.setattr(recipe, "commit_checkpoint", interrupted_exchange)
        with pytest.raises(lib.RecipeError, match="interrupted checkpoint exchange"):
            recipe.run(context, "stage-evidence")
    assert_previous_checkpoint()

    for name in recipe.CASE_IDS:
        if name != "restoration":
            observation(name)
            assert recipe.run(context, "capture", name) == 0

    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    assert recipe.run(context, "consumer-cleanup") == 0
    receipt = (work / "consumer-result.json").read_bytes()
    assert_previous_checkpoint()
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    observation("restoration")
    assert recipe.run(context, "capture", "restoration") == 0
    assert recipe.run(context, "stage-evidence") == 0
    assert recipe.run(context, "consumer-cleanup") == 0
    final = recipe.document(results / "result.json")
    assert final["outcome"] == "pass"
    assert final["consumer_cleanup"] == "verified"
    assert final["evidence_sha256"][recipe.STAGE] == recipe.digest(
        results / recipe.STAGE
    )
    assert set(recipe.document(results / recipe.STAGE)["evidence_sha256"]) == set(
        recipe.OUTPUTS
    ) - {recipe.STAGE, "result.json"}
    assert (results / "consumer-result.json").read_bytes() == receipt
    assert (
        recipe.document(results / recipe.STAGE)["attempts"][0]["outcome"]
        == "incomplete"
    )
    assert len(calls) == 3
    assert json.loads(capsys.readouterr().out.splitlines()[-1]) == final


@pytest.mark.parametrize("capture_first", [True, False])
def test_t232_herdr_runtimes_stages_recorded_restoration_failure(
    t232_runtime_guest, capture_first, monkeypatch
):
    import tarfile

    import guest_main

    recipe, context, results, work, binary, skill, _, lib = t232_runtime_guest
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    skill_identity = guest_main.skill_identity_document

    def drifted_configuration(*args, **kwargs):
        evidence = skill_identity(*args, **kwargs)
        evidence["effective_configuration"]["installed_plugin"]["fixture"] = False
        return evidence

    monkeypatch.setattr(guest_main, "skill_identity_document", drifted_configuration)
    violation = "effective configuration, native registration or Codex rules differ from the baseline"
    reason = f"consumer restoration failed: {violation}"
    with pytest.raises(lib.RecipeError, match=reason):
        recipe.run(context, "consumer-cleanup")
    assert not (work / "consumer-cleanup.json").exists()
    inventory = work / "inventories.json"
    [failure] = recipe.document(inventory)["failed_cleanup_observations"]
    assert failure["violations"] == [violation]
    original = inventory.read_bytes()

    if capture_first:
        assert recipe.run(context, "capture", "restoration") == 0
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["fail"]
    assert recipe.run(context, "capture", "restoration") == 0
    result = recipe.document(results / "result.json")
    assert (result["outcome"], result["consumer_cleanup"]) == ("fail", "unverified")
    stage = recipe.document(results / recipe.STAGE)
    assert stage["case_gaps"] == {"restoration": reason}
    assert "guest restoration unverified" not in stage["gaps"]
    index = recipe.document(results / recipe.INDEX)
    [capture] = index["cases"]["restoration"]
    assert recipe.document(work / recipe.INDEX) == index
    assert (capture["outcome"], capture["reason"]) == ("fail", reason)
    [member] = capture["originals"]
    with (
        tarfile.open(results / recipe.ARCHIVE) as archive,
        archive.extractfile(member) as staged,
    ):
        assert staged.read() == original
    assert inventory.read_bytes() == original


@pytest.mark.parametrize("retry", [False, True], ids=["capture", "retry-after-repair"])
def test_t232_herdr_runtimes_captures_codex_cache_observations(
    t232_runtime_guest, monkeypatch, retry
):
    import tarfile

    recipe, context, results, work, binary, skill, _, lib = t232_runtime_guest
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    snapshot = context.snapshot
    path = ".codex/plugins/cache/other-market/plugin/1/SKILL.md"

    def cache_drift(suite, phase, profile):
        snapshot(suite, phase, profile)
        target = work / f"inventory-{phase}.json"
        inventory = recipe.document(target)
        inventory["entries"].append(
            {
                "installation_scope": "codex-plugin-cache",
                "relative_path": path,
                "sha256": "a" * 64,
                "executable": False,
            }
        )
        recipe.publish(target, inventory)
        return inventory["entries"]

    with monkeypatch.context() as patch:
        patch.setattr(context, "snapshot", cache_drift)
        with pytest.raises(
            lib.RecipeError, match="inventory differs from its released baseline"
        ):
            recipe.run(context, "consumer-cleanup")
    receipt = work / "consumer-cleanup.json"
    [violation] = recipe.document(receipt)["codex_owned_cache_observations"]
    assert (
        violation == f"leftover outside declared end state: codex-plugin-cache:{path}"
    )
    assert not recipe.document(work / "inventories.json").get(
        "failed_cleanup_observations"
    )
    assert not (work / "consumer-result.json").exists()

    if retry:
        rejected = receipt.read_bytes()
        assert recipe.run(context, "consumer-cleanup") == 0
        refreshed = recipe.document(receipt)
        assert refreshed["codex_owned_cache_observations"] == []
        baseline = recipe.document(work / "prepared.json")["inventory"]
        assert (
            recipe.document(work / "inventory-post_cleanup.json")["entries"] == baseline
        )
        [failure] = recipe.document(work / recipe.INDEX)["cases"]["restoration"]
        assert failure["outcome"] == "fail" and violation in failure["reason"]
        [backup] = failure["originals"]
        assert (work / backup).read_bytes() == rejected

        member = "originals/restoration/cache-retry.txt"
        (work / member).write_text(
            "Operator verified cleanup after clearing cache drift.\n"
        )
        recipe.publish(
            work / "observations/restoration.json",
            {
                **recipe.document(work / "binding.json"),
                "case": "restoration",
                "outcome": "pass",
                "files": [member],
            },
        )
        assert recipe.run(context, "capture", "restoration") == 0
        assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
        previous, latest = recipe.document(results / recipe.INDEX)["cases"][
            "restoration"
        ]
        assert previous == failure and latest["outcome"] == "pass"
        with (
            tarfile.open(results / recipe.ARCHIVE) as archive,
            archive.extractfile(backup) as staged,
        ):
            assert staged.read() == rejected
        return

    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["fail"]
    assert recipe.run(context, "capture", "restoration") == 0
    [capture] = recipe.document(results / recipe.INDEX)["cases"]["restoration"]
    assert recipe.document(work / recipe.INDEX)["cases"]["restoration"] == [capture]
    assert capture["outcome"] == "fail"
    assert capture["reason"] == f"consumer restoration failed: {violation}"
    [member] = capture["originals"]
    with (
        tarfile.open(results / recipe.ARCHIVE) as archive,
        archive.extractfile(member) as staged,
    ):
        assert staged.read() == receipt.read_bytes()


def test_t232_herdr_runtimes_records_operator_observation_after_cleanup_retry(
    t232_runtime_guest, monkeypatch
):
    import guest_main

    recipe, context, results, work, binary, skill, _, lib = t232_runtime_guest
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    skill_identity = guest_main.skill_identity_document

    def drifted_configuration(*args, **kwargs):
        evidence = skill_identity(*args, **kwargs)
        evidence["effective_configuration"]["installed_plugin"]["fixture"] = False
        return evidence

    with monkeypatch.context() as patch:
        patch.setattr(guest_main, "skill_identity_document", drifted_configuration)
        with pytest.raises(lib.RecipeError, match="consumer restoration failed"):
            recipe.run(context, "consumer-cleanup")
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["fail"]
    [failure] = recipe.document(results / recipe.INDEX)["cases"]["restoration"]
    assert failure["outcome"] == "fail"

    assert recipe.run(context, "consumer-cleanup") == 0
    assert recipe.document(work / recipe.RECOVERED_INVENTORY)[
        "failed_cleanup_observations"
    ]
    member = "originals/restoration/operator-retry.txt"
    original = work / member
    original.write_text("Operator verified the restored guest after retry.\n")
    recipe.publish(
        work / "observations/restoration.json",
        {
            **recipe.document(work / "binding.json"),
            "case": "restoration",
            "outcome": "pass",
            "files": [member],
        },
    )
    assert recipe.run(context, "capture", "restoration") == 0
    assert recipe.run(context, "capture", "restoration") == 0
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    previous, latest = recipe.document(results / recipe.INDEX)["cases"]["restoration"]
    assert previous == failure
    assert latest["outcome"] == "pass"
    assert latest["originals"][member]["sha256"] == recipe.digest(original)
    assert recipe.document(results / "result.json")["consumer_cleanup"] == "verified"


def test_herdr_restoration_needs_only_original_baseline_after_partial_install(
    t232_runtime_guest,
):
    recipe, context, results, work, binary, skill, _, lib = t232_runtime_guest
    (work / "candidate.json").unlink()
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    assert recipe.run(context, "consumer-cleanup") == 0
    assert (
        recipe.document(work / "consumer-cleanup.json")["candidate_verification"]
        == "unobserved"
    )
    assert recipe.restoration_verified(
        work,
        recipe.document(work / "binding.json"),
        inventory_name=recipe.RECOVERED_INVENTORY,
    )
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    assert recipe.document(results / "result.json")["consumer_cleanup"] == "verified"
    assert not (work / "candidate.json").exists()
    stage = recipe.document(results / recipe.STAGE)
    assert [attempt["outcome"] for attempt in stage["attempts"]] == ["incomplete"]
    assert "guest restoration unverified" not in stage["gaps"]
    assert "candidate.json" not in stage["evidence_sha256"]


def test_t232_herdr_runtimes_cleanup_retries_without_aggregate_result(
    t232_runtime_guest, monkeypatch
):
    recipe, context, results, work, binary, skill, calls, lib = t232_runtime_guest
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    checkpoint = (results / "result.json").read_bytes()
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")

    malformed_aggregate = b'{ "inventories": '

    def interrupted_finish(*args, **kwargs):
        (work / "inventories.json").write_bytes(malformed_aggregate)
        raise OSError("interrupted before aggregate result")

    with monkeypatch.context() as patch:
        patch.setattr(lib, "finish", interrupted_finish)
        with pytest.raises(
            lib.RecipeError, match="interrupted before aggregate result"
        ):
            recipe.run(context, "consumer-cleanup")
    cleanup = work / "consumer-cleanup.json"
    original = cleanup.read_bytes()
    assert (work / "inventory-post_cleanup.json").is_file()
    assert not (work / "result.json").exists()
    assert not (work / "consumer-result.json").exists()

    foreign = recipe.document(cleanup)
    foreign["skills"]["herdr_runtime_binding"]["job"]["job_id"] = (
        "other-job-on-same-candidate"
    )
    recipe.publish(cleanup, foreign)
    with pytest.raises(lib.RecipeError, match="another Job, candidate or profile"):
        recipe.run(context, "consumer-cleanup")
    assert not (work / "consumer-result.json").exists()
    cleanup.write_bytes(original)
    inventory = work / "inventory-post_cleanup.json"
    original_inventory = inventory.read_bytes()
    foreign_inventory = recipe.document(inventory)
    foreign_inventory["herdr_runtime_binding"]["job"]["lease_generation"] = "2"
    recipe.publish(inventory, foreign_inventory)
    with pytest.raises(lib.RecipeError, match="another Job, candidate or profile"):
        recipe.run(context, "consumer-cleanup")
    assert not (work / "consumer-result.json").exists()
    inventory.write_bytes(original_inventory)
    assert recipe.run(context, "consumer-cleanup") == 0
    assert cleanup.read_bytes() == original
    assert recipe.restoration_verified(
        work,
        recipe.document(work / "binding.json"),
        inventory_name=recipe.RECOVERED_INVENTORY,
    )
    assert (work / "inventories.json").read_bytes() == malformed_aggregate
    assert len(calls) == 3
    assert (results / "result.json").read_bytes() == checkpoint
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    assert recipe.document(results / "result.json")["consumer_cleanup"] == "verified"


@pytest.mark.parametrize(
    "partial",
    [
        b'{"phase": "consumer-cleanup", "inventory": [',
        b'{"phase": "consumer-cleanup"}',
    ],
)
def test_t232_herdr_runtimes_retries_partial_cleanup_receipt(
    t232_runtime_guest, monkeypatch, partial
):
    import podway_upgrade

    recipe, context, results, work, binary, skill, calls, lib = t232_runtime_guest
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    cleanup = work / "consumer-cleanup.json"
    cleanup.write_bytes(partial)
    write_document = lib.write_document

    def interrupted_write(path, value):
        if path == cleanup.with_suffix(".json.pending"):
            assert not cleanup.exists()
            path.write_bytes(b'{"phase":')
            raise OSError("interrupted receipt write")
        return write_document(path, value)

    with monkeypatch.context() as patch:
        patch.setattr(lib, "write_document", interrupted_write)
        with pytest.raises(lib.RecipeError, match="interrupted receipt write"):
            recipe.run(context, "consumer-cleanup")
    assert podway_upgrade.lib is lib
    assert not cleanup.exists()
    assert not (work / "consumer-result.json").exists()
    [preserved] = work.glob("consumer-cleanup.json.*.partial")
    assert preserved.read_bytes() == partial
    assert recipe.run(context, "consumer-cleanup") == 0
    binding = recipe.document(work / "binding.json")
    assert recipe.document(cleanup)["skills"]["herdr_runtime_binding"] == binding
    assert recipe.restoration_verified(
        work, binding, inventory_name=recipe.RECOVERED_INVENTORY
    )
    assert preserved.read_bytes() == partial
    assert len(calls) == 4
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    assert recipe.document(results / "result.json")["consumer_cleanup"] == "verified"


def test_squad_channel_payload_ignores_extra_cache_metadata_and_refuses_changed_files(
    tmp_path,
):
    import squad_channel

    bundle, installed = tmp_path / "sealed", tmp_path / "cache"
    bundle.mkdir()
    installed.mkdir()
    (bundle / "plugin.json").write_text("sealed")
    selected = installed / "plugin.json"
    selected.write_text("sealed")
    (installed / "cache-metadata.json").write_text("unrelated")
    fingerprint = squad_channel.verify_installed_payload(bundle, installed)
    assert fingerprint == squad_channel.lib.inventory_tree_sha256_from_directory(bundle)
    selected.write_text("changed")
    with pytest.raises(squad_channel.lib.RecipeError, match="differs from its seal"):
        squad_channel.verify_installed_payload(bundle, installed)
    selected.unlink()
    with pytest.raises(squad_channel.lib.RecipeError, match="unsafe or missing"):
        squad_channel.verify_installed_payload(bundle, installed)


def test_codex_hooks_config_inspector_distinguishes_all_states(tmp_path):
    import recipe_lib as lib

    assert lib.inspect_codex_hooks_config(tmp_path)["status"] == "config_missing"
    cfg = tmp_path / ".codex/config.toml"
    cfg.parent.mkdir(parents=True)
    cfg.write_text('model = "gpt-5"\n', encoding="utf-8")
    assert lib.inspect_codex_hooks_config(tmp_path)["status"] == "omitted"
    cfg.write_text("[features]\nhooks = false\n", encoding="utf-8")
    disabled = lib.inspect_codex_hooks_config(tmp_path)
    assert (disabled["status"], disabled["key"], disabled["value"]) == (
        "disabled",
        "hooks",
        False,
    )
    cfg.write_text("[features]\nhooks = true\n", encoding="utf-8")
    enabled = lib.inspect_codex_hooks_config(tmp_path)
    assert (enabled["status"], enabled["key"], enabled["value"]) == (
        "enabled",
        "hooks",
        True,
    )
    cfg.write_text("[features]\ncodex_hooks = true\n", encoding="utf-8")
    deprecated = lib.inspect_codex_hooks_config(tmp_path)
    assert deprecated["status"] == "deprecated_codex_hooks"
    assert deprecated["deprecated_codex_hooks_present"] is True


def test_expanded_four_host_zero_drift_inventory_and_exclusions(tmp_path):
    from types import SimpleNamespace

    import guest_main

    home = tmp_path / "home"
    included_files = {
        ".gemini/config/plugins/aquarium/.antigravity-plugin/plugin.json": "agy-plugin",
        ".gemini/config/config.json": '{"theme":"dark"}\n',
        ".gemini/config/mcp_config.json": '{"mcpServers":{}}\n',
        ".gemini/config/skills/custom/SKILL.md": "custom-agy-skill",
        ".gemini/antigravity-cli/settings.json": '{"mode":"plan"}\n',
        ".gemini/antigravity-cli/plugin_data/aquarium/state.json": "{}\n",
        ".agents/skills/use-podway/SKILL.md": "podway-skill",
        ".claude/plugins/installed_plugins.json": "{}\n",
        ".claude/plugins/known_marketplaces.json": "{}\n",
        ".claude/plugins/cache/root-kernel/aquarium/0.1.24/plugin.json": "{}\n",
        ".codex/config.toml": "[features]\nhooks = true\n",
        ".codex/rules/default.rules": "# rules\n",
        ".zcode/cli/config.json": "{}\n",
        ".zcode/security/workspace-hook-trust-v1.json": "{}\n",
    }
    for rel, body in included_files.items():
        path = home / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")

    # Symlink-aware Claude skill target.
    claude_skills = home / ".claude/skills"
    claude_skills.mkdir(parents=True)
    os.symlink("/abs/shared/skills/aquarium", claude_skills / "aquarium")

    # Excluded surfaces: unrelated AGY companions, unrelated Claude caches, & auth/history/DBs.
    excluded_files = (
        ".gemini/config/plugins/agy-fast/plugin.json",
        ".gemini/config/plugins/demolab/plugin.json",
        ".gemini/antigravity-cli/brain/conv-1/transcript.jsonl",
        ".gemini/antigravity-cli/conversations/history.sqlite3",
        ".gemini/antigravity-cli/implicit/tokens.db",
        ".claude/plugins/cache/other-marketplace/unrelated/plugin.json",
    )
    for rel in excluded_files:
        path = home / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("excluded", encoding="utf-8")

    context = SimpleNamespace(home=home, marketplace="root-kernel")
    context.scope_roots = lambda: guest_main.Context.scope_roots(context)
    entries = guest_main.Context.inventory_entries(context)
    paths = {row["relative_path"] for row in entries}
    for rel in included_files:
        assert rel in paths
    assert ".claude/skills/aquarium" in paths
    for rel in excluded_files:
        assert rel not in paths
    # L5: Volatile timestamps do not trigger drift, whereas real trust mutations DO trigger drift.
    before_settings = next(
        r["sha256"]
        for r in entries
        if r["relative_path"] == ".gemini/antigravity-cli/settings.json"
    )
    (home / ".gemini/antigravity-cli/settings.json").write_text(
        '{"mode":"plan","last_updated":"2026-12-03T12:00:00Z"}\n', encoding="utf-8"
    )
    after_ts = next(
        r["sha256"]
        for r in guest_main.Context.inventory_entries(context)
        if r["relative_path"] == ".gemini/antigravity-cli/settings.json"
    )
    assert after_ts == before_settings
    (home / ".gemini/antigravity-cli/settings.json").write_text(
        '{"mode":"plan","trusted_folders":["/tmp/untrusted"]}\n', encoding="utf-8"
    )
    after_trust = next(
        r["sha256"]
        for r in guest_main.Context.inventory_entries(context)
        if r["relative_path"] == ".gemini/antigravity-cli/settings.json"
    )
    assert after_trust != before_settings


def test_four_host_qualification_recipe_lifecycle_and_binary_gates(
    manual_cases_fixture, monkeypatch
):
    from types import SimpleNamespace

    import four_host_qualification as recipe_mod

    recipe, context, _, _, _, _ = manual_cases_fixture
    manifest = json.loads(
        (
            REPOSITORY / "tests/vm/fixtures/four-host-qualification/cases.json"
        ).read_bytes()
    )
    monkeypatch.setattr(
        recipe,
        "load_cases",
        lambda *args, **kwargs: (manifest, "verified-four-host-digest"),
    )
    monkeypatch.setattr(recipe, "seed_squad_fixture", recipe.seed)
    context.host = "agy"
    for host in recipe_mod.HOST_NAMES:
        binary = context.root / "bin" / host
        binary.parent.mkdir(parents=True, exist_ok=True)
        binary.write_text("#!/bin/sh\necho ok\n")
        binary.chmod(0o755)
        setattr(context, host, str(binary))
        host_dir = context.root / "host-artifacts" / host
        host_dir.mkdir(parents=True, exist_ok=True)
        (host_dir / "payload.txt").write_text(f"{host}-sealed\n")

    monkeypatch.setattr(
        recipe_mod.lib,
        "run",
        lambda argv, **kwargs: SimpleNamespace(
            returncode=0, stdout=f"{Path(argv[0]).name} 1.0.0\n", stderr=""
        ),
    )
    assert recipe_mod.run(context, "prepare") == 0
    results = context.root / "results" / recipe_mod.SUITE
    prepared = json.loads((results / "prepared.json").read_bytes())
    assert set(prepared["hosts"]) == set(recipe_mod.HOST_NAMES)
    binding = {
        key: prepared[key]
        for key in (
            "job",
            "candidate",
            "fixture",
            "fixture_paths",
            "fixture_sha256",
            "profile_sha256",
        )
    }
    originals = results / "originals"
    originals.mkdir()
    evidence = originals / "four-host.txt"
    evidence.write_bytes(b"original")
    pin = {
        "path": evidence.relative_to(context.root).as_posix(),
        "bytes": 8,
        "sha256": hashlib.sha256(b"original").hexdigest(),
    }

    def emit_original(name, checks, *, case=None):
        recipe.publish(
            originals / f"{name}.json",
            {
                **binding,
                **({"case": case} if case else {}),
                "outcome": "pass",
                "observations": {
                    key: {"status": "pass", "evidence": [pin]} for key in checks
                },
            },
        )

    emit_original("released-baseline", ["four-host-baseline"])
    assert recipe_mod.run(context, "released-baseline") == 0
    context.installed_version = context.dev_version.removeprefix("v")
    assert recipe_mod.run(context, "candidate") == 0
    candidate_doc = json.loads((results / "candidate.json").read_bytes())
    assert set(candidate_doc["host_artifacts"]) == set(recipe_mod.HOST_NAMES)
    for case_id, checks in manifest["cases"].items():
        emit_original(case_id, checks, case=case_id)
        assert recipe_mod.run(context, "capture", case_id) == 0
    assert recipe_mod.run(context, "stage-evidence") == 0
    context.installed_version = "0.1.23"
    assert recipe_mod.run(context, "consumer-cleanup") == 0
    result = json.loads((results / "result.json").read_bytes())
    assert (result["outcome"], result["consumer_cleanup"]) == ("pass", "verified")

    # L2: Sealed host-artifact digest mismatch fails closed in observe_sealed_host_artifacts.
    context.inputs["host_artifact_tree_sha256"] = {"agy": "0" * 64}
    with pytest.raises(recipe_mod.lib.RecipeError, match="differs from inputs.json"):
        recipe_mod.observe_sealed_host_artifacts(context)
    context.inputs.pop("host_artifact_tree_sha256", None)

    # Missing any host binary fails closed.
    context.zcode = ""
    monkeypatch.delenv("AQUARIUM_GUEST_ZCODE", raising=False)
    with pytest.raises(recipe_mod.lib.RecipeError, match="AQUARIUM_GUEST_ZCODE"):
        recipe_mod.observe_host_binaries(context)


@pytest.mark.parametrize("host", ["agy", "codex", "claude", "zcode"])
@pytest.mark.parametrize("suite", ["haeryong-adoption", "single-host-qualification"])
def test_selected_host_manual_qualification(
    monkeypatch, manual_cases_fixture, host, suite
):
    from types import SimpleNamespace

    import guest_main
    import haeryong_adoption as haeryong
    import recipe_lib as lib
    import selected_host

    recipe_mod = haeryong if suite == haeryong.SUITE else selected_host

    recipe, fixture, _, _, _, _ = manual_cases_fixture
    context = object.__new__(guest_main.Context)
    context.root, context.inputs = fixture.root, fixture.inputs
    context._checkout, context.home = fixture.checkout, fixture.home
    context.dev_version, context.marketplace = fixture.dev_version, "root-kernel"
    context.job = {"job_id": "fixture-job", "lease_generation": "17"}
    context.profile_digest = lambda name: "4" * 64
    context.agy = context.claude = context._codex = context.zcode = None
    setattr(context, host, f"/bin/{host}")
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    monkeypatch.delenv("ZCODE_STORAGE_DIR", raising=False)
    if host in selected_host.CONFIG_ENV and suite == haeryong.SUITE:
        context.inputs["config_root"] = str(context.home / "isolated")
        monkeypatch.setenv(
            selected_host.CONFIG_ENV[host], context.inputs["config_root"]
        )
    manifest = json.loads(
        (REPOSITORY / "tests/vm/fixtures" / suite / "cases.json").read_bytes()
    )
    manifest_file = context.checkout / "tests/vm/fixtures" / suite / "cases.json"
    manifest_file.parent.mkdir(parents=True)
    manifest_file.write_text(json.dumps(manifest))
    monkeypatch.setattr(recipe, "seed_squad_fixture", recipe.seed)
    context.host = host
    context.inputs["requested_host"] = host
    stage = context.root / "host-artifacts" / host
    package = stage / ("plugin" if host == "agy" else "marketplace/plugins/aquarium")
    package.mkdir(parents=True)
    (package / "skill.md").write_text("sealed")
    context.inputs["host_artifact_tree_sha256"] = {
        host: lib.tree_sha256_from_directory(stage)
    }
    released = context.root / "prior-artifact/plugins/aquarium"
    (released / ".codex-plugin").mkdir(parents=True)
    (released / ".codex-plugin/plugin.json").write_text('{"version":"0.1.23"}')
    baseline_cache = lib.installed_plugin_dir(
        context.home, "codex", context.marketplace, "0.1.23"
    )
    shutil.copytree(released, baseline_cache)
    version = context.dev_version.removeprefix("v")
    target = context.installed_plugin_dir(version)
    if host in selected_host.CONFIG_ENV:
        registry = selected_host.plugin_root(context) / "installed_plugins.json"
        assert target.is_relative_to(
            context.home / ("isolated" if suite == haeryong.SUITE else f".{host}")
        )

    if suite == haeryong.SUITE:
        payload_dir = context.root / recipe_mod.PAYLOAD_ROOT
        payload_dir.mkdir(parents=True, exist_ok=True)
        sealed_file = payload_dir / "SHA256SUMS"
        sealed_file.write_text("synthetic\n", encoding="utf-8")
        sealed_sha = hashlib.sha256(sealed_file.read_bytes()).hexdigest()
        context.inputs["haeryong_adoption"] = {
            "payload_root": recipe_mod.PAYLOAD_ROOT,
            "haeryong_version": recipe_mod.HAERYONG_VERSION,
            "archive_sha256": "a" * 64,
            "skill_sha256": "b" * 64,
            "stack_diagram_version": recipe_mod.STACK_DIAGRAM_VERSION,
            "stack_diagram_tree_sha256": "c" * 64,
            "files": {"SHA256SUMS": sealed_sha},
        }

    def native(args, **kwargs):
        if args[0] == "git":
            return SimpleNamespace(returncode=0, stdout=manifest_file.read_text())
        if host == "agy" and args == ["/bin/agy", "plugin", "list", "--json"]:
            rows = [{"name": "aquarium", "version": version}] if target.exists() else []
            return SimpleNamespace(returncode=0, stdout=json.dumps(rows))
        if host == "codex" and args == [
            "/bin/codex",
            "plugin",
            "list",
            "--marketplace",
            "root-kernel",
            "--json",
        ]:
            row = {
                "name": "aquarium",
                "version": version if target.exists() else "0.1.23",
            }
            return SimpleNamespace(
                returncode=0, stdout=json.dumps({"installed": [row]})
            )
        assert args == [f"/bin/{host}", "--version"]
        return SimpleNamespace(returncode=0, stdout=f"{host} 1.2.3", stderr="")

    monkeypatch.setattr(lib, "run", native)

    with monkeypatch.context() as patch:
        patch.setattr(
            lib,
            "run",
            lambda *args, **kwargs: SimpleNamespace(
                returncode=1, stdout="", stderr="no CLI"
            ),
        )
        with pytest.raises(lib.RecipeError, match="Cannot identify"):
            recipe_mod.observe_environment(context, "released-baseline")
    if host == "agy":
        baseline_file = baseline_cache / ".codex-plugin/plugin.json"
        pristine = baseline_file.read_bytes()
        baseline_file.write_text("{}")
        with pytest.raises(lib.RecipeError, match="differs from its seal"):
            recipe_mod.run(context, "prepare")
        baseline_file.write_bytes(pristine)
        agy_manifest = released / ".antigravity-plugin/plugin.json"
        agy_manifest.parent.mkdir()
        agy_manifest.write_bytes(pristine)
        with pytest.raises(lib.RecipeError, match="sealed Aquarium"):
            recipe_mod.run(context, "prepare")
        agy_manifest.unlink()
    assert recipe_mod.run(context, "prepare") == 0
    results = context.root / "results" / recipe_mod.SUITE
    prepared = json.loads((results / "prepared.json").read_bytes())
    assert prepared["aquarium"]["primary_host"] == host
    if host == "agy":
        assert prepared["aquarium"]["version"] is None
        assert prepared["aquarium"]["legacy_codex_version"] == "0.1.23"
    if suite == haeryong.SUITE:
        assert prepared["haeryong_baseline"]["local_bin_haeryong"] == {"present": False}
    binding = {
        key: prepared[key]
        for key in (
            "requested_host",
            "job",
            "candidate",
            "fixture",
            "fixture_paths",
            "fixture_sha256",
            "profile_sha256",
        )
    }
    originals = results / "originals"
    originals.mkdir()
    evidence = originals / "structural.txt"
    evidence.write_bytes(b"original")
    pin = {
        "path": evidence.relative_to(context.root).as_posix(),
        "bytes": 8,
        "sha256": hashlib.sha256(b"original").hexdigest(),
    }

    def emit_original(name, checks, *, case=None):
        original = {
            **binding,
            **({"case": case} if case else {}),
            "outcome": "pass",
            "observations": {
                key: {"status": "pass", "evidence": [pin]} for key in checks
            },
        }
        check = selected_host.LIVE_CHECKS[suite].get(case)
        if check:
            with pytest.raises(lib.RecipeError, match="native execution"):
                recipe.verify_case(context.root, original, checks, suite=suite)
            proof = originals / f"{case}.native"
            proof.write_bytes(b"synthetic transcript")
            original["observations"][check]["evidence"] = [
                {
                    "path": proof.relative_to(context.root).as_posix(),
                    "bytes": proof.stat().st_size,
                    "sha256": lib.sha256_file(proof),
                }
            ]
            turn = {
                "authenticated": True,
                "observed_host": host,
                "session_id": "a",
                "model": "unknown",
                "effort": "unknown",
            }
            original["execution"] = turn
            if case != "direct-execution":
                assert not selected_host.valid_turn(suite, original, host)
                turn["child_id" if case == "delegated-execution" else "draft_id"] = "b"
            live = original["observations"][check]
            refs = live["evidence"]
            live["evidence"] = [pin]
            assert not selected_host.valid_turn(suite, original, host)
            live["evidence"] = refs
            missing = {
                **original,
                "observations": {
                    **original["observations"],
                    check: {"status": "unobserved", "evidence": []},
                },
            }
            assert not selected_host.valid_turn(suite, missing, host)
            assert selected_host.valid_turn(
                suite, {**missing, "outcome": "incomplete"}, host
            )
            assert not selected_host.valid_turn(
                suite, {**missing, "outcome": "fail"}, host
            )
            failed = {
                **original,
                "outcome": "fail",
                "observations": {
                    **original["observations"],
                    check: {**live, "status": "fail"},
                },
            }
            assert selected_host.valid_turn(suite, failed, host)
            assert not selected_host.valid_turn(
                suite, {**failed, "outcome": "incomplete"}, host
            )
            assert not selected_host.valid_turn(
                suite, {**failed, "execution": {**turn, "observed_host": "other"}}, host
            )
            failed["observations"][check]["evidence"] = [pin]
            assert not selected_host.valid_turn(suite, failed, host)
            if case == "delegated-execution":
                assert not selected_host.valid_turn(
                    suite, {**original, "execution": {**turn, "child_id": "a "}}, host
                )
            for wrong in (
                {"observed_host": "other"},
                {"authenticated": False},
                {"session_id": ""},
            ):
                with pytest.raises(lib.RecipeError, match="native execution"):
                    recipe.verify_case(
                        context.root,
                        {**original, "execution": {**turn, **wrong}},
                        checks,
                        suite=suite,
                    )
        recipe.publish(originals / f"{name}.json", original)

    check = (
        "haeryong-adoption-baseline"
        if suite == haeryong.SUITE
        else "selected-host-baseline"
    )
    emit_original("released-baseline", [check])
    assert recipe_mod.run(context, "released-baseline") == 0
    shutil.copytree(package, target)
    if host in selected_host.CONFIG_ENV:
        entry = {"version": version, "installPath": str(target)}
        registry.write_text(
            json.dumps(
                {
                    "plugins": {
                        "aquarium@root-kernel": [entry] if host == "claude" else entry
                    }
                }
            )
        )
    (target / "skill.md").write_text("tampered")
    with pytest.raises(lib.RecipeError, match="differs from its seal"):
        recipe_mod.run(context, "candidate")
    (target / "skill.md").write_text("sealed")
    assert recipe_mod.run(context, "candidate") == 0
    candidate_doc = json.loads((results / "candidate.json").read_bytes())
    assert (
        candidate_doc["aquarium"]["artifact_sha256"]
        == context.inputs["host_artifact_tree_sha256"][host]
    )
    if suite == haeryong.SUITE:
        assert candidate_doc["haeryong_payload"]["haeryong_version"] == "v0.1.0"
    for case_id, checks in manifest["cases"].items():
        emit_original(case_id, checks, case=case_id)
        assert recipe_mod.run(context, "capture", case_id) == 0
    assert recipe_mod.run(context, "stage-evidence") == 0
    shutil.rmtree(target)
    if host in selected_host.CONFIG_ENV:
        registry.unlink()
    assert recipe_mod.run(context, "consumer-cleanup") == 0
    result = json.loads((results / "result.json").read_bytes())
    assert (result["outcome"], result["consumer_cleanup"]) == ("pass", "verified")

    # Feed the actual guest exports into the host verifier using the declared
    # output inventory, including the original native turn receipts.
    monkeypatch.syspath_prepend(str(RECIPES_ROOT.parent))
    wrapper = load_module("vm_selected_export", RECIPES_ROOT.parent / "host_wrapper.py")
    outputs = wrapper.host_bundle.load_suites()["suites"][suite]["required_outputs"]
    export = context.root / "export"
    shutil.copytree(results, export / "artifacts/results" / suite)
    declared = {
        path: {"sha256": lib.sha256_file(context.root / path)} for path in outputs
    }
    sealed = {
        "development_version": context.dev_version,
        "profile_sha256": context.profile_digest("candidate"),
        "config_root": context.inputs.get(
            "config_root", str(context.home / f".{host}")
        ),
        "config_explicit": "config_root" in context.inputs,
        "requested_host": host,
        "host_artifact_sha256": context.inputs["host_artifact_tree_sha256"][host],
        "haeryong_payload": candidate_doc.get("haeryong_payload"),
    }

    def verify():
        return wrapper._verify_manual_case_outputs(
            export,
            outputs,
            declared,
            result,
            {**context.job, "lease_generation": 17, "final_verdict": "PASS"},
            suite=suite,
            sealed_candidate=sealed,
        )

    assert verify()
    if host in selected_host.CONFIG_ENV:
        sealed["config_explicit"] = not sealed["config_explicit"]
        assert not verify()
        sealed["config_explicit"] = not sealed["config_explicit"]
    sealed["profile_sha256"] = "f" * 64
    assert not verify()
    sealed["profile_sha256"] = context.profile_digest("candidate")
    sealed["requested_host"] = "codex" if host == "agy" else "agy"
    assert not verify()

    context.host = "codex" if host == "agy" else "agy"
    with pytest.raises(lib.RecipeError, match="sealed request"):
        recipe_mod.observe_environment(context, "released-baseline")


@pytest.mark.parametrize("host", ["claude", "zcode"])
def test_selected_registration_does_not_use_codex(tmp_path, monkeypatch, host):
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    monkeypatch.delenv("ZCODE_STORAGE_DIR", raising=False)
    import guest_main
    import recipe_lib as lib

    context = object.__new__(guest_main.Context)
    context.host = host
    context.home = tmp_path.resolve()
    context.inputs = {"requested_host": host}
    context.marketplace = "root-kernel"
    path = (
        context.home
        / (".claude" if host == "claude" else ".zcode/cli")
        / "plugins/installed_plugins.json"
    )
    assert context.established_plugin_version() is None
    path.parent.mkdir(parents=True)
    row = {"version": "0.1.23"}
    path.write_text(
        json.dumps(
            {"plugins": {"aquarium@root-kernel": [row] if host == "claude" else row}}
        )
    )
    assert context.established_plugin_version() == "0.1.23"
    path.write_text(json.dumps({"plugins": {"aquarium@root-kernel": []}}))
    assert context.established_plugin_version() is None
    path.write_text(json.dumps({"plugins": {"aquarium@root-kernel": [row, row]}}))
    with pytest.raises(lib.RecipeError, match="Ambiguous"):
        context.established_plugin_version()


@pytest.mark.parametrize(
    "exit_code,stdout", [(1, "[]"), (0, "bad"), (0, "{}"), (0, '[{"name":"aquarium"}]')]
)
def test_selected_agy_lookup_failure_is_not_absence(monkeypatch, exit_code, stdout):
    import recipe_lib as lib

    monkeypatch.setattr(
        lib,
        "run",
        lambda *a, **kw: subprocess.CompletedProcess([], exit_code, stdout, ""),
    )
    with pytest.raises(lib.RecipeError, match="AGY"):
        lib.installed_aquarium_agy("/bin/agy", strict=True)


@pytest.mark.parametrize("custom", [True, False])
def test_selected_claude_settings_drift(tmp_path, monkeypatch, custom):
    import guest_main
    import recipe_lib as lib

    context = object.__new__(guest_main.Context)
    context.home = tmp_path.resolve()
    context.host = "claude"
    config = context.home / ("custom" if custom else ".claude")
    context.inputs = {"requested_host": "claude"}
    if custom:
        context.inputs["config_root"] = str(config)
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(config))
    else:
        monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    config.mkdir()
    before = context.inventory_entries()
    settings = config / "settings.json"
    settings.write_text('{"enabledPlugins":{"aquarium@root-kernel":true}}')
    after = context.inventory_entries()
    assert len(lib.postcondition_violations(before, after, lambda *_: False)) == 1
    settings.write_text('{"enabledPlugins":{"aquarium@root-kernel":false}}')
    assert (
        len(
            lib.postcondition_violations(
                after, context.inventory_entries(), lambda *_: False
            )
        )
        == 1
    )
    settings.unlink()
    assert context.inventory_entries() == before
    if custom:
        default_settings = context.home / ".claude/settings.json"
        default_settings.parent.mkdir(parents=True, exist_ok=True)
        default_settings.write_text('{"enabledPlugins":{"aquarium@root-kernel":true}}')
        assert (
            len(
                lib.postcondition_violations(
                    before, context.inventory_entries(), lambda *_: False
                )
            )
            == 1
        )
        default_settings.unlink()
        assert context.inventory_entries() == before
        monkeypatch.delenv("CLAUDE_CONFIG_DIR")
    else:
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(config))
    with pytest.raises(lib.RecipeError, match="CLAUDE_CONFIG_DIR"):
        context.inventory_entries()


def test_selected_zcode_custom_storage_tracks_default_home_and_strips_volatile_config(
    tmp_path, monkeypatch
):
    import guest_main
    import recipe_lib as lib

    context = object.__new__(guest_main.Context)
    context.home = tmp_path.resolve()
    context.host = "zcode"
    custom = context.home / "custom-zcode"
    (custom / "cli").mkdir(parents=True)
    custom_cfg = custom / "cli/config.json"
    custom_cfg.write_text('{"theme":"dark","lastUpdated":"2026-12-12T00:00:00Z"}\n')
    default_trust = context.home / ".zcode/security/workspace-hook-trust-v1.json"
    default_trust.parent.mkdir(parents=True)
    default_trust.write_text('{"trusted":[]}\n')
    context.inputs = {"requested_host": "zcode", "config_root": str(custom)}
    monkeypatch.setenv("ZCODE_STORAGE_DIR", str(custom))

    before = context.inventory_entries()
    custom_cfg.write_text('{"theme":"dark","lastUpdated":"2026-12-12T12:34:56Z"}\n')
    assert (
        lib.postcondition_violations(
            before, context.inventory_entries(), lambda *_: False
        )
        == []
    )
    custom_cfg.write_text('{"theme":"light","lastUpdated":"2026-12-12T12:34:56Z"}\n')
    assert (
        len(
            lib.postcondition_violations(
                before, context.inventory_entries(), lambda *_: False
            )
        )
        == 1
    )
    custom_cfg.write_text('{"theme":"dark","lastUpdated":"2026-12-12T00:00:00Z"}\n')
    default_trust.write_text('{"trusted":["/tmp/leak"]}\n')
    assert (
        len(
            lib.postcondition_violations(
                before, context.inventory_entries(), lambda *_: False
            )
        )
        == 1
    )


def test_haeryong_adoption_zero_drift_surfaces(monkeypatch, manual_cases_fixture):
    import haeryong_adoption as recipe_mod

    _, context, *_ = manual_cases_fixture
    # Leftover ~/.local/bin/haeryong must flip ONLY local_bin_haeryong, and chmod changes must trigger mode drift (#9).
    baseline_surfaces = recipe_mod.observe_haeryong_surfaces(context.home)
    leftover = context.home / ".local/bin/haeryong"
    leftover.parent.mkdir(parents=True, exist_ok=True)
    leftover.write_bytes(b"leftover")
    leftover.chmod(0o755)
    drifted = recipe_mod.observe_haeryong_surfaces(context.home)
    assert drifted["local_bin_haeryong"]["present"] is True
    assert drifted["local_bin_haeryong"]["mode"] == "0o755"
    assert {key for key in drifted if drifted[key] != baseline_surfaces[key]} == {
        "local_bin_haeryong"
    }
    leftover.chmod(0o644)
    mode_drifted = recipe_mod.observe_haeryong_surfaces(context.home)
    assert mode_drifted["local_bin_haeryong"]["mode"] == "0o644"
    assert mode_drifted["local_bin_haeryong"] != drifted["local_bin_haeryong"]
    leftover.unlink()

    # LaunchAgent, Application Support, and custom CLAUDE_CONFIG_DIR residue are each isolated.
    plist = context.home / "Library/LaunchAgents/io.haeryong.daemon.plist"
    plist.parent.mkdir(parents=True, exist_ok=True)
    plist.write_text("<plist/>", encoding="utf-8")
    la_drifted = recipe_mod.observe_haeryong_surfaces(context.home)
    assert {key for key in la_drifted if la_drifted[key] != baseline_surfaces[key]} == {
        "launch_agents_haeryong"
    }
    assert la_drifted["launch_agents_haeryong"]["present"] is True
    plist.unlink()

    app_support = context.home / "Library/Application Support/haeryong/library.db"
    app_support.parent.mkdir(parents=True, exist_ok=True)
    app_support.write_bytes(b"sqlite-not-read")
    as_drifted = recipe_mod.observe_haeryong_surfaces(context.home)
    assert {key for key in as_drifted if as_drifted[key] != baseline_surfaces[key]} == {
        "app_support_haeryong"
    }
    assert as_drifted["app_support_haeryong"]["entries"] == [
        {"path": "library.db", "kind": "file", "size": len(b"sqlite-not-read")}
    ]
    app_support.unlink()
    app_support.parent.rmdir()

    custom_claude = context.root / "custom-claude"
    (custom_claude / "skills/use-haeryong").mkdir(parents=True, exist_ok=True)
    (custom_claude / "skills/use-haeryong/SKILL.md").write_text("x", encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(custom_claude))
    cc_drifted = recipe_mod.observe_haeryong_surfaces(context.home)
    assert {key for key in cc_drifted if cc_drifted[key] != baseline_surfaces[key]} == {
        "claude_use_haeryong"
    }


@pytest.mark.legacy_v01_adaptive
def test_migrated_handoff_assertions_haepari_env_and_document_update_discovery(
    monkeypatch, tmp_path
):
    from copy import deepcopy

    import guest_main
    import recipe_lib as lib

    # M1 / haepari-combination behavioral handoff:
    # 1) Wrong-UUID guest identity fails closed with IdentityError.
    monkeypatch.setenv(
        "AQUARIUM_EXPECTED_GUEST_UUID", "11111111-2222-3333-4444-555555555555"
    )
    monkeypatch.setattr(lib.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(
        lib.subprocess,
        "run",
        lambda argv, **_kwargs: subprocess.CompletedProcess(
            argv,
            0,
            "1\n"
            if "sysctl" in argv[0]
            else '"IOPlatformUUID" = "99999999-8888-7777-6666-555555555555"\n',
            "",
        ),
    )
    with pytest.raises(lib.IdentityError, match="dedicated guest identity mismatch"):
        lib.verify_guest_identity()
    monkeypatch.undo()

    # 2) Haepari job_identity requires managed Job identity and preserves HAEPARI_* env.
    monkeypatch.delenv("AQUARIUM_VM_JOB_ID", raising=False)
    monkeypatch.delenv("AQUARIUM_VM_LEASE_GENERATION", raising=False)
    with pytest.raises(lib.RecipeError, match="Job identity is required"):
        lib.job_identity()
    monkeypatch.setenv("HAEPARI_HOME", str(tmp_path / "haepari-home"))
    monkeypatch.setenv("HAEPARI_LOCK_GRANT", "grant-123")
    monkeypatch.setenv("AQUARIUM_VM_JOB_ID", "job-1")
    monkeypatch.setenv("AQUARIUM_VM_LEASE_GENERATION", "1")
    monkeypatch.setenv(
        "HAEPARI_PARENT_CONTEXT",
        json.dumps([{"job_id": "job-1", "lease_generation": 1}]),
    )
    ident = lib.job_identity()
    assert ident["job_id"] == "job-1" and ident["lease_generation"] == "1"
    completed = lib.run(
        [
            sys.executable,
            "-c",
            "import json, os; print(json.dumps({k: os.environ.get(k) for k in ('HAEPARI_HOME', 'HAEPARI_LOCK_GRANT', 'HAEPARI_PARENT_CONTEXT')}))",
        ],
        timeout=30,
    )
    assert completed.returncode == 0
    inherited = json.loads(completed.stdout)
    assert inherited["HAEPARI_HOME"] == str(tmp_path / "haepari-home")
    assert inherited["HAEPARI_LOCK_GRANT"] == "grant-123"

    # M1 / role-foundations behavioral handoff:
    # 3) Real adaptive_roles.reserve exercises reserved -> recover-original -> held conflict.
    monkeypatch.syspath_prepend(str(REPOSITORY / "plugins/aquarium/shared"))
    monkeypatch.syspath_prepend(str(REPOSITORY / "tests/unit"))
    from adaptive_roles import reserve
    from test_adaptive_roles_unit import reservation_case

    args = reservation_case("native")
    args["instance"]["observation"]["initialization_settled"] = True
    first = reserve(**args)
    assert first["status"] == "reserved"
    pending = [first["reservation"]]
    args["context"]["pending_operations"] = pending
    args["context"]["observation_basis"] = "lookup"
    assert reserve(**args) == {"status": "recover-original", "reservation": pending[0]}
    conflicting = deepcopy(args)
    conflicting["request"]["idempotency_key"] = "conflicting-key"
    assert reserve(**conflicting) == {
        "status": "held",
        "reason": "conflicting-pending-operation",
        "pending_operations": pending,
    }

    # 4) Real document-update skill discovery via guest_main._declared_skill_name.
    doc_update_dir = REPOSITORY / "plugins/aquarium/skills/document-update"
    assert guest_main._declared_skill_name(doc_update_dir) == "document-update"


def test_ensure_host_artifact_tar_gz_extraction_and_fail_closed(tmp_path, monkeypatch):
    import gzip
    import io
    import stat
    import tarfile
    from types import SimpleNamespace

    import four_host_qualification as fhq
    import recipe_lib as lib

    spec = importlib.util.spec_from_file_location(
        "vm_host_bundle_for_recipes", REPOSITORY / "tests/vm/host_bundle.py"
    )
    assert spec is not None and spec.loader is not None
    host_bundle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(host_bundle)

    # 1. Deterministic pack -> safe extract preserves modes and matches tree_sha256.
    src_dir = tmp_path / "src/agy"
    (src_dir / "plugin/scripts").mkdir(parents=True)
    (src_dir / "plugin/manifest.json").write_text('{"name":"aquarium"}\n')
    script = src_dir / "plugin/scripts/run.sh"
    script.write_text("#!/bin/sh\necho ok\n")
    script.chmod(0o755)
    expected_tree = lib.tree_sha256_from_directory(src_dir)

    root = tmp_path / "job-root"
    tar_path = root / "host-artifacts/agy.tar.gz"
    archive_sha = host_bundle._pack_host_artifact_tar_gz(src_dir, tar_path)
    inputs = {
        "host_artifact_archive_sha256": {"agy": archive_sha},
        "host_artifact_tree_sha256": {"agy": expected_tree},
    }

    extracted = lib.ensure_host_artifact(root, "agy", inputs)
    assert extracted == root / "host-artifacts/agy"
    assert (extracted / "plugin/manifest.json").read_text() == '{"name":"aquarium"}\n'
    assert stat.S_IMODE((extracted / "plugin/scripts/run.sh").stat().st_mode) == 0o755
    assert stat.S_IMODE((extracted / "plugin/manifest.json").stat().st_mode) == 0o644
    assert lib.tree_sha256_from_directory(extracted) == expected_tree
    # Subsequent call hits Case A (already extracted dir) and verifies tree digest cleanly.
    assert lib.ensure_host_artifact(root, "agy", inputs) == extracted

    # Case A mismatch fails closed.
    with pytest.raises(lib.RecipeError, match="differs from inputs.json"):
        lib.ensure_host_artifact(
            root, "agy", {"host_artifact_tree_sha256": {"agy": "0" * 64}}
        )

    # Case B: missing archive pin and archive digest mismatch fail closed.
    root_bad_pin = tmp_path / "job-bad-pin"
    host_bundle._pack_host_artifact_tar_gz(
        src_dir, root_bad_pin / "host-artifacts/agy.tar.gz"
    )
    with pytest.raises(lib.RecipeError, match="missing host_artifact_archive_sha256"):
        lib.ensure_host_artifact(root_bad_pin, "agy", {})
    with pytest.raises(lib.RecipeError, match="archive digest differs"):
        lib.ensure_host_artifact(
            root_bad_pin,
            "agy",
            {"host_artifact_archive_sha256": {"agy": "0" * 64}},
        )
    with pytest.raises(lib.RecipeError, match="differs from inputs.json"):
        lib.ensure_host_artifact(
            root_bad_pin,
            "agy",
            {
                "host_artifact_archive_sha256": {"agy": archive_sha},
                "host_artifact_tree_sha256": {"agy": "0" * 64},
            },
        )
    assert not (root_bad_pin / "host-artifacts/agy").exists()

    # Case B: malicious tar members (symlink, hardlink, .., absolute path) fail closed.
    def make_malicious_tar(dest: Path, builder_fn) -> str:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with (
            dest.open("wb") as raw,
            gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz,
            tarfile.TarFile(fileobj=gz, mode="w") as tf,
        ):
            builder_fn(tf)
        return lib.sha256_file(dest)

    def add_symlink(tf):
        info = tarfile.TarInfo("plugin/link")
        info.type = tarfile.SYMTYPE
        info.linkname = "/etc/passwd"
        tf.addfile(info)

    def add_hardlink(tf):
        info = tarfile.TarInfo("plugin/hard")
        info.type = tarfile.LNKTYPE
        info.linkname = "plugin/manifest.json"
        tf.addfile(info)

    def add_traversal(tf):
        info = tarfile.TarInfo("../escape.txt")
        info.size = 3
        tf.addfile(info, io.BytesIO(b"bad"))

    def add_absolute(tf):
        info = tarfile.TarInfo("/tmp/escape.txt")
        info.size = 3
        tf.addfile(info, io.BytesIO(b"bad"))

    for label, fn, pattern in (
        ("symlink", add_symlink, "unsafe non-regular member"),
        ("hardlink", add_hardlink, "unsafe non-regular member"),
        ("traversal", add_traversal, "path traversal"),
        ("absolute", add_absolute, "unsafe member path"),
    ):
        mal_root = tmp_path / f"mal-{label}"
        mal_tar = mal_root / "host-artifacts/agy.tar.gz"
        mal_sha = make_malicious_tar(mal_tar, fn)
        with pytest.raises(lib.RecipeError, match=pattern):
            lib.ensure_host_artifact(
                mal_root,
                "agy",
                {"host_artifact_archive_sha256": {"agy": mal_sha}},
            )
        assert not (mal_root / "host-artifacts/agy").exists()

    # Symlinked archive file and missing artifact fail closed.
    sym_root = tmp_path / "sym-archive"
    (sym_root / "host-artifacts").mkdir(parents=True)
    (sym_root / "host-artifacts/agy.tar.gz").symlink_to(tar_path)
    with pytest.raises(lib.RecipeError, match="unsafe symlinked"):
        lib.ensure_host_artifact(sym_root, "agy", inputs)

    empty_root = tmp_path / "empty-root"
    empty_root.mkdir()
    with pytest.raises(lib.RecipeError, match="missing sealed agy"):
        lib.ensure_host_artifact(empty_root, "agy", {})

    # four_host_qualification.observe_sealed_host_artifacts unpacks all 4 `.tar.gz` archives cleanly.
    fhq_root = tmp_path / "fhq-tar-root"
    fhq_inputs: dict[str, dict[str, str]] = {
        "host_artifact_archive_sha256": {},
        "host_artifact_tree_sha256": {},
    }
    for host in fhq.HOST_NAMES:
        h_src = tmp_path / f"fhq-src/{host}"
        h_src.mkdir(parents=True)
        (h_src / "marker.txt").write_text(f"sealed-{host}\n")
        fhq_inputs["host_artifact_tree_sha256"][host] = lib.tree_sha256_from_directory(
            h_src
        )
        fhq_inputs["host_artifact_archive_sha256"][host] = (
            host_bundle._pack_host_artifact_tar_gz(
                h_src, fhq_root / "host-artifacts" / f"{host}.tar.gz"
            )
        )
    observed = fhq.observe_sealed_host_artifacts(
        SimpleNamespace(root=fhq_root, inputs=fhq_inputs)
    )
    assert observed == fhq_inputs["host_artifact_tree_sha256"]


def test_task252_effective_configuration_bridges_legacy_codex_prior(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    import guest_main
    import podway_upgrade

    home = tmp_path / "home"
    home.mkdir()
    agy_row = None

    monkeypatch.setattr(guest_main.lib, "installed_aquarium_agy", lambda _bin: agy_row)
    monkeypatch.setattr(
        guest_main.lib,
        "marketplace_registrations",
        lambda _codex: {"root-kernel": "/tmp/prior"},
    )
    monkeypatch.setattr(
        guest_main.lib,
        "installed_aquarium",
        lambda _codex, _mkt: {"name": "aquarium", "version": "0.1.23"},
    )
    monkeypatch.setattr(
        guest_main.lib,
        "inspect_codex_hooks_config",
        lambda _home: {"enabled": False},
    )

    context = SimpleNamespace(
        home=home,
        agy="/usr/local/bin/agy",
        codex="/usr/local/bin/codex",
        _codex="/usr/local/bin/codex",
        marketplace="root-kernel",
        is_agy=lambda: True,
        uses_legacy_codex_prior=lambda: True,
    )

    record = guest_main.effective_configuration_record(context)
    assert record["marketplaces"] == {"root-kernel": "/tmp/prior"}
    assert record["installed_plugin"] == {"name": "aquarium", "version": "0.1.23"}
    state = podway_upgrade.restoration_state(
        {
            "effective_configuration": record,
            "scopes": [{"scope": "codex-rules", "entries": None}],
        }
    )
    assert state["configuration"] == record

    agy_row = {"name": "aquarium", "version": "0.1.24", "source": "/tmp/cand"}
    cand_record = guest_main.effective_configuration_record(context)
    assert cand_record["marketplaces"] == {}
    assert cand_record["installed_plugin"] == agy_row


def test_task252_squad_channel_prior_uses_context_installed_plugin_dir(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    import guest_main
    import podway_upgrade
    import squad_channel

    home = tmp_path / "home"
    root = tmp_path / "job"
    bundle = root / "prior-artifact/plugins/aquarium"
    codex_installed = home / ".codex/plugins/cache/root-kernel/aquarium/0.1.23"
    for directory in (bundle, codex_installed):
        directory.mkdir(parents=True)
        (directory / "plugin.json").write_text('{"name": "aquarium"}\n')

    observed_dirs: list[str] = []

    def fake_installed_dir(version=None):
        observed_dirs.append(str(version))
        return codex_installed

    context = SimpleNamespace(
        host="agy",
        home=home,
        root=root,
        checkout=tmp_path,
        marketplace="root-kernel",
        dev_version="v0.1.24-dev.deadbeef",
        inputs={"prior": {"version": "v0.1.23"}},
        established_plugin_version=lambda: "0.1.23",
        installed_plugin_dir=fake_installed_dir,
    )

    monkeypatch.setattr(
        guest_main,
        "skill_identity_document",
        lambda *args, **kwargs: {
            "skill_trees": {
                "installed-plugin-skills": {"match": True, "sha256": "b" * 64}
            }
        },
    )
    monkeypatch.setattr(podway_upgrade, "restoration_state", lambda _: "prior")

    env = squad_channel.observe_environment(context, "prior")
    assert observed_dirs == ["0.1.23"]
    assert env["aquarium"]["host"] == "agy"
    assert env["aquarium"]["version"] == "0.1.23"
    assert env["aquarium"]["registration"] == "prior"


def test_task252_mulgae_registration_snapshot_handles_empty_agy_mcp_config(
    tmp_path, monkeypatch
):
    import mulgae_adoption

    home = tmp_path / "home"
    agy_dir = home / ".gemini/config"
    agy_dir.mkdir(parents=True)
    (agy_dir / "mcp_config.json").write_bytes(b"")

    monkeypatch.setattr(mulgae_adoption.lib, "installed_aquarium_agy", lambda _b: None)
    context = mock.Mock(host="agy", agy="/usr/local/bin/agy", home=home)
    snap = mulgae_adoption.registration_snapshot(context)
    assert snap["plugin_enabled"] is False
    assert (
        isinstance(snap["protected_sha256"], str)
        and len(snap["protected_sha256"]) == 64
    )


def test_task252_mulgae_approved_marketplace_legacy_codex_prior(tmp_path):
    import mulgae_adoption
    import recipe_lib as lib

    home = tmp_path / "home"
    root = tmp_path / "job"
    staged = lib.marketplace_dir(home, "prior-artifact")
    staged.mkdir(parents=True)
    (staged / "marker.txt").write_text("prior\n")
    digest = lib.tree_sha256_from_directory(staged)
    job = {"job_id": "job-123"}
    lib.owner_sidecar_path(home, "prior-artifact").write_text(
        json.dumps(
            {
                "schema": lib.OWNERSHIP_SCHEMA,
                "kind": "prior-artifact",
                "job_id": job["job_id"],
                "artifact_tree_sha256": digest,
            }
        )
    )
    context = mock.Mock(
        host="agy",
        home=home,
        root=root,
        job=job,
        inputs={"prior": {"artifact_tree_sha256": digest}},
        uses_legacy_codex_prior=lambda: True,
    )
    assert mulgae_adoption.approved_marketplace(context, "prior-artifact") is True


def test_task252_mulgae_registration_snapshot_primary_host_fallback(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    import mulgae_adoption

    home = tmp_path / "home"
    agy_dir = home / ".gemini/config"
    agy_dir.mkdir(parents=True)
    (agy_dir / "config.json").write_text("{}")

    monkeypatch.setattr(
        mulgae_adoption.lib,
        "installed_aquarium_agy",
        lambda _b: {"name": "aquarium", "version": "0.1.24", "source": "local"},
    )
    expected_source = str(home / ".aquarium-vm-marketplaces/artifact")
    context = SimpleNamespace(
        host="agy",
        agy="/usr/local/bin/agy",
        home=home,
        primary_host_registration=lambda: expected_source,
    )
    snap = mulgae_adoption.registration_snapshot(context)
    assert snap["plugin_enabled"] is True
    assert snap["source"] == expected_source
    assert snap["source_type"] == "local"


def test_task252_mulgae_and_herdr_use_context_installed_plugin_dir(tmp_path):
    from types import SimpleNamespace

    import mulgae_adoption

    home = tmp_path / "home"
    root = tmp_path / "job"
    bundle = root / "prior-artifact/plugins/aquarium"
    codex_installed = home / ".codex/plugins/cache/root-kernel/aquarium/0.1.23"
    for directory in (bundle, codex_installed):
        (directory / "skills/s").mkdir(parents=True)
        (directory / "skills/s/SKILL.md").write_text("---\nname: s\n---\n")

    calls: list[str] = []

    def fake_installed_dir(version=None):
        calls.append(str(version))
        return codex_installed

    context = SimpleNamespace(
        host="agy",
        home=home,
        root=root,
        checkout=REPOSITORY,
        marketplace="root-kernel",
        inputs={},
        profile=lambda _name: {
            "components": [
                {
                    "name": "aquarium-plugin",
                    "version": "v0.1.23",
                    "skill_tree": {
                        "sha256": mulgae_adoption.lib.skill_tree_digest(
                            REPOSITORY, codex_installed / "skills"
                        )
                    },
                }
            ]
        },
        established_plugin_version=lambda: "0.1.23",
        installed_plugin_dir=fake_installed_dir,
    )
    assert mulgae_adoption.plugin_verified(context, "stable") is True
    assert calls == ["0.1.23"]


def test_task252_herdr_runtimes_prior_uses_context_installed_plugin_dir(
    t232_runtime_guest, monkeypatch
):
    import podway_upgrade
    import squad_channel

    recipe, context, _results, work, binary, skill, _calls, lib = t232_runtime_guest
    prepared_bytes = (work / "prepared.json").read_bytes()
    (work / "prepared.json").unlink()
    context.host = "agy"
    prior_ver = context.inputs["prior"]["version"].removeprefix("v")
    context.installed_version = prior_ver
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")

    codex_installed = context.home / ".codex/plugins/cache/fixture/aquarium" / prior_ver
    codex_installed.mkdir(parents=True, exist_ok=True)
    seen: list[tuple[str, str]] = []
    monkeypatch.setattr(
        context,
        "installed_plugin_dir",
        lambda version=None: codex_installed,
        raising=False,
    )
    monkeypatch.setattr(
        squad_channel,
        "verify_installed_payload",
        lambda bundle, installed: (
            seen.append((str(bundle), str(installed))) or "same-payload"
        ),
    )
    monkeypatch.setattr(lib, "guard", lambda _root: None)
    monkeypatch.setattr(lib, "verify_sealed_inputs", lambda _root: None)

    def _restore_prepared(*_args, **_kwargs):
        (work / "prepared.json").write_bytes(prepared_bytes)
        return 0

    monkeypatch.setattr(podway_upgrade, "run", _restore_prepared)
    assert recipe.run(context, "prepare") == 0
    assert seen and seen[0][1] == str(codex_installed)


def test_task252_ctx_helpers_delegate_without_isinstance_context(tmp_path):
    from types import SimpleNamespace

    import guest_main

    expected_dir = tmp_path / "codex-cache"
    expected_row = {"name": "aquarium", "version": "0.1.23"}
    expected_reg = str(tmp_path / "marketplace")
    foreign_context = SimpleNamespace(
        host="agy",
        home=tmp_path,
        marketplace="root-kernel",
        installed_plugin_dir=lambda version=None: expected_dir,
        installed_aquarium_row=lambda: expected_row,
        primary_host_registration=lambda: expected_reg,
    )
    assert not isinstance(foreign_context, guest_main.Context)
    assert (
        guest_main._ctx_installed_plugin_dir(foreign_context, "0.1.23") == expected_dir
    )
    assert guest_main._ctx_installed_aquarium_row(foreign_context) == expected_row
    assert guest_main._ctx_primary_host_registration(foreign_context) == expected_reg


def test_task252_agy_python_runtime_inspection_uses_installed_plugin_dir(tmp_path):
    guest_main = load_module("guest_main_agy_python_runtime", MAIN_PATH)
    sealed_req = (
        tmp_path / "job" / guest_main.CANDIDATE_KIND / guest_main.PYTHON_RUNTIME_TOOL
    )
    sealed_req.mkdir(parents=True)
    (sealed_req / "requirements.txt").write_text("pinned==1 --hash=sha256:00\n")

    installed_plugin = tmp_path / "home/.gemini/config/plugins/aquarium"
    installed_tool = installed_plugin / "tools/aquarium-python"
    installed_tool.mkdir(parents=True)
    (installed_tool / "requirements.txt").write_text("pinned==1 --hash=sha256:00\n")
    digest = guest_main.lib.sha256_file(sealed_req / "requirements.txt")

    context = mock.MagicMock()
    context.host = "agy"
    context.root = tmp_path / "job"
    context.home = tmp_path / "home"
    context.python = sys.executable
    context.installed_plugin_dir.return_value = installed_plugin
    context.marketplace_path.side_effect = AssertionError(
        "AGY python_runtime_inspection must not use marketplace_path"
    )

    payload = json.dumps(
        {
            "status": "current",
            "environment": "/fixture/env-" + "b" * 32,
            "requirements_sha256": digest,
        }
    )
    with mock.patch(
        "subprocess.run",
        return_value=subprocess.CompletedProcess([], 0, payload, ""),
    ) as run_mock:
        doc = guest_main.python_runtime_inspection(context, tmp_path)

    assert doc["installed_source"] == str(installed_tool)
    assert doc["status"] == "current"
    assert "problem" not in doc
    assert run_mock.call_args.args[0][2] == str(installed_tool / "runtime.py")


def test_task252_agy_acceptance_request_records_legacy_codex_baseline(tmp_path):
    from types import SimpleNamespace

    guest_main = load_module("guest_main_agy_req", MAIN_PATH)
    driver = load_module("agy_req_driver", REPOSITORY / "tests/vm/run_acceptance.py")
    stable = {
        "components": [
            {"name": "aquarium-plugin", "version": "0.1.23"},
            {"name": "agy", "version": "1.5.23"},
            {"name": "codex", "version": "0.172.0"},
            {
                "name": "podway",
                "version": "v0.2.17",
                "executable_sha256": "sha256:" + "a" * 64,
            },
        ]
    }
    home = tmp_path / "home"
    context = SimpleNamespace(
        host="agy",
        root=tmp_path / "job",
        home=home,
        marketplace="root-kernel",
        python=sys.executable,
        agy="/tools/agy",
        codex="/tools/codex",
        inputs={
            "prior": {"version": "0.1.23"},
            "podway_upgrade": {
                "version": "v0.2.20",
                "binary_sha256": "b" * 64,
                "contract_generation": 2,
                "previous_release": {
                    "version": "v0.2.17",
                    "binary_sha256": "a" * 64,
                    "contract_generation": 2,
                },
            },
        },
        profile=lambda _: stable,
        marketplace_path=lambda _: tmp_path / "prior-marketplace",
        uses_legacy_codex_prior=lambda: True,
        require_host_binary=lambda h: "/tools/agy" if h == "agy" else "/tools/codex",
        installed_plugin_dir=lambda v=None: (
            home / ".codex/plugins/cache/root-kernel/aquarium/0.1.23"
        ),
    )
    with (
        mock.patch.object(guest_main.lib, "context_value", return_value="synthetic"),
        mock.patch.dict(sys.modules, {"run_acceptance": driver}),
    ):
        path = guest_main.acceptance_request(context)

    req = json.loads(path.read_text())
    assert req["host"] == "agy"
    assert set(req["tools"]) == {"agy", "podway", "python"}
    assert req["baseline_host"] == "codex"
    assert req["baseline_codex"] == "/tools/codex"


def test_manual_cases_and_herdr_runtimes_worktree_dirty_guard(
    manual_cases_fixture, monkeypatch
):
    import herdr_runtimes

    recipe, context, *_ = manual_cases_fixture
    context.inputs["candidate"]["dirty_harness_snapshot"] = True

    # Committed mode refuses dirty_harness_snapshot for all manual_cases suites.
    context.inputs["candidate"]["source_mode"] = "committed"
    with pytest.raises(recipe.lib.RecipeError, match="clean candidate"):
        recipe.run(
            context,
            "prepare",
            suite="single-host-qualification",
            case_ids=("installation-discovery",),
        )

    # Worktree mode still refuses committed-only suites (four-host, haeryong).
    context.inputs["candidate"]["source_mode"] = "worktree"
    for blocked in ("four-host-qualification", "haeryong-adoption"):
        with pytest.raises(recipe.lib.RecipeError, match="clean candidate"):
            recipe.run(context, "prepare", suite=blocked, case_ids=("c1",))

    # Worktree mode passes the dirty guard for allowed dev suites (reaches load_cases).
    sentinel = RuntimeError("reached-load-cases")
    monkeypatch.setattr(
        recipe, "load_cases", lambda *args, **kwargs: (_ for _ in ()).throw(sentinel)
    )
    with pytest.raises(RuntimeError, match="reached-load-cases"):
        recipe.run(
            context,
            "prepare",
            suite="single-host-qualification",
            case_ids=("installation-discovery",),
        )

    # herdr_runtimes enforces dirty_harness_snapshot in committed mode, relaxes in worktree mode.
    monkeypatch.setattr(
        herdr_runtimes,
        "physical",
        lambda p: (_ for _ in ()).throw(RuntimeError("reached-herdr")),
    )
    context.inputs["candidate"]["source_mode"] = "committed"
    with pytest.raises(recipe.lib.RecipeError, match="clean candidate"):
        herdr_runtimes.run(context, "prepare")
    context.inputs["candidate"]["source_mode"] = "worktree"
    with pytest.raises(RuntimeError, match="reached-herdr"):
        herdr_runtimes.run(context, "prepare")
