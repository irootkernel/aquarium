"""Unit tests for plugins/aquarium/assets/schemas/tool-catalog-v1.schema.json (TASK-302)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "plugins/aquarium/assets/schemas/tool-catalog-v1.schema.json"

EXPECTED_TOOLS = {
    "aquarium",
    "gul",
    "podway",
    "sorage",
    "mulgae",
    "gaori",
    "dolgorae",
    "haeryong",
    "haepari",
    "sanho",
    "gaebokchi",
    "herdr-zcode",
}
EXPECTED_SLOTS = {
    "docs-governance",
    "terminal-bridge",
    "ui-design-verification",
}


@pytest.fixture
def schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


@pytest.fixture
def validator(schema: dict) -> Draft202012Validator:
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _tool(
    name: str,
    *,
    naming_class: str = "active_domain_actor",
    repository: str | None = None,
    tier: str = "ecosystem_optional",
    minimum: str = "0.1.0",
    upper_bound_exclusive: str = "0.2.0",
    home_env: str | None = None,
    home_subpath: str | None = None,
    probe_mode: str = "legacy_inspector",
    paired_skills: list[dict] | None = None,
    mcp_supported: bool = False,
    default_scope: str = "none",
    max_default_tools: int = 0,
    max_default_schema_bytes: int = 0,
    persistent_install_env_vars: list[str] | None = None,
    invocation_only_env_vars: list[str] | None = None,
    profiles: list[str] | None = None,
    has_background_service: bool = False,
    uds_relative_path: str | None = None,
) -> dict:
    return {
        "name": name,
        "naming_class": naming_class,
        "repository": repository or f"irootkernel/{name}",
        "tier": tier,
        "supported_versions": {
            "minimum": minimum,
            "upper_bound_exclusive": upper_bound_exclusive,
        },
        "home": {
            "env_var": home_env,
            "default_subpath": home_subpath,
        },
        "probe_mode": probe_mode,
        "paired_skills": paired_skills or [],
        "mcp": {
            "supported": mcp_supported,
            "default_scope": default_scope,
            "max_default_tools": max_default_tools,
            "max_default_schema_bytes": max_default_schema_bytes,
            "persistent_install_env_vars": persistent_install_env_vars or [],
            "invocation_only_env_vars": invocation_only_env_vars or [],
            "profiles": profiles or [],
        },
        "daemon": {
            "has_background_service": has_background_service,
            "uds_relative_path": uds_relative_path,
        },
    }


def _digest(char: str) -> str:
    return f"sha256:{char * 64}"


def _catalog_fixture() -> dict:
    tools = {
        "aquarium": _tool(
            "aquarium",
            naming_class="passive_infrastructure",
            tier="baseline_required",
            minimum="0.1.24",
            upper_bound_exclusive="0.2.0",
            home_env="AQUARIUM_HOME",
            home_subpath="aquarium",
            probe_mode="legacy_inspector",
        ),
        "gul": _tool(
            "gul",
            tier="ui_shell",
            minimum="0.1.1",
            upper_bound_exclusive="0.2.0",
            home_env="GUL_HOME",
            home_subpath="gul",
            probe_mode="tide_v1",
            has_background_service=True,
            uds_relative_path="gul/gul.sock",
        ),
        "podway": _tool(
            "podway",
            naming_class="passive_infrastructure",
            tier="baseline_required",
            minimum="0.2.20",
            upper_bound_exclusive="0.3.0",
            home_env="PODWAY_HOME",
            home_subpath="podway",
            paired_skills=[
                {
                    "name": "use-podway",
                    "relative_source_dir": "skills/use-podway",
                    "required": True,
                    "expected_tree_digest": _digest("1"),
                },
                {
                    "name": "create-podway-procedure",
                    "relative_source_dir": "skills/create-podway-procedure",
                    "required": False,
                    "expected_tree_digest": None,
                },
            ],
        ),
        "sorage": _tool(
            "sorage",
            minimum="0.2.0",
            upper_bound_exclusive="0.3.0",
            home_env="SORAGE_HOME",
            home_subpath="sorage",
            paired_skills=[
                {
                    "name": "use-sorage",
                    "relative_source_dir": "skills/use-sorage",
                    "required": True,
                    "expected_tree_digest": _digest("2"),
                },
                {
                    "name": "start-exchange",
                    "relative_source_dir": "skills/start-exchange",
                    "required": False,
                    "expected_tree_digest": None,
                },
                {
                    "name": "join-exchange",
                    "relative_source_dir": "skills/join-exchange",
                    "required": False,
                    "expected_tree_digest": None,
                },
                {
                    "name": "supervise-channel",
                    "relative_source_dir": "skills/supervise-channel",
                    "required": False,
                    "expected_tree_digest": None,
                },
                {
                    "name": "report-channel",
                    "relative_source_dir": "skills/report-channel",
                    "required": False,
                    "expected_tree_digest": None,
                },
            ],
            mcp_supported=True,
            default_scope="global",
            max_default_tools=12,
            max_default_schema_bytes=16384,
            profiles=["core", "full"],
            has_background_service=True,
            uds_relative_path="sorage/run/daemon.sock",
        ),
        "mulgae": _tool(
            "mulgae",
            minimum="0.1.28+pathfix",
            upper_bound_exclusive="0.2.0",
            home_env="MULGAE_HOME",
            home_subpath="mulgae",
            paired_skills=[
                {
                    "name": "use-mulgae",
                    "relative_source_dir": "skills/use-mulgae",
                    "required": True,
                    "expected_tree_digest": _digest("3"),
                }
            ],
            mcp_supported=True,
            default_scope="global",
            max_default_tools=10,
            max_default_schema_bytes=12288,
            persistent_install_env_vars=["HAEPARI_HOME"],
            invocation_only_env_vars=["HAEPARI_LOCK_GRANT", "HAEPARI_PARENT_CONTEXT"],
            profiles=["global-stdio", "local-scoped-stdio"],
        ),
        "gaori": _tool(
            "gaori",
            minimum="0.2.1",
            upper_bound_exclusive="0.3.0",
            home_env="GAORI_HOME",
            home_subpath="gaori",
            paired_skills=[
                {
                    "name": "use-gaori",
                    "relative_source_dir": "skills/use-gaori",
                    "required": True,
                    "expected_tree_digest": _digest("4"),
                },
                {
                    "name": "use-gaori-status",
                    "relative_source_dir": "skills/use-gaori-status",
                    "required": False,
                    "expected_tree_digest": None,
                },
            ],
            mcp_supported=True,
            default_scope="local_scoped",
            max_default_tools=8,
            max_default_schema_bytes=8192,
            profiles=["local-scoped"],
        ),
        "dolgorae": _tool(
            "dolgorae",
            minimum="0.2.1",
            upper_bound_exclusive="0.3.0",
            home_env="DOLGORAE_HOME",
            home_subpath="dolgorae",
            paired_skills=[
                {
                    "name": "use-dolgorae",
                    "relative_source_dir": "skills/use-dolgorae",
                    "required": False,
                    "expected_tree_digest": None,
                }
            ],
        ),
        "haeryong": _tool(
            "haeryong",
            minimum="0.1.1",
            upper_bound_exclusive="0.2.0",
            home_env="HAERYONG_HOME",
            home_subpath="haeryong",
            paired_skills=[
                {
                    "name": "use-haeryong",
                    "relative_source_dir": "skills/use-haeryong",
                    "required": False,
                    "expected_tree_digest": _digest("5"),
                }
            ],
        ),
        "haepari": _tool(
            "haepari",
            minimum="0.1.0",
            upper_bound_exclusive="0.2.0",
            home_env="HAEPARI_HOME",
            home_subpath="haepari",
            paired_skills=[
                {
                    "name": "use-haepari",
                    "relative_source_dir": "skill/use-haepari",
                    "required": True,
                    "expected_tree_digest": _digest("6"),
                }
            ],
            has_background_service=True,
            uds_relative_path="haepari/controller.sock",
        ),
        "sanho": _tool(
            "sanho",
            minimum="0.2.11",
            upper_bound_exclusive="0.3.0",
            home_env="SANHO_HOME",
            home_subpath="sanho",
            paired_skills=[
                {
                    "name": "use-sanho",
                    "relative_source_dir": "skills/use-sanho",
                    "required": True,
                    "expected_tree_digest": _digest("7"),
                }
            ],
        ),
        "gaebokchi": _tool(
            "gaebokchi",
            minimum="0.1.0",
            upper_bound_exclusive="0.2.0",
            home_env="GAEBOKCHI_HOME",
            home_subpath="gaebokchi",
            probe_mode="tide_v1",
        ),
        "herdr-zcode": _tool(
            "herdr-zcode",
            naming_class="upstream_adapter",
            minimum="0.1.0",
            upper_bound_exclusive="0.2.0",
            home_env=None,
            home_subpath=None,
            paired_skills=[
                {
                    "name": "use-herdr-zcode",
                    "relative_source_dir": "skills/use-herdr-zcode",
                    "required": False,
                    "expected_tree_digest": None,
                }
            ],
        ),
    }
    capability_slots = {
        "docs-governance": {
            "slot_id": "docs-governance",
            "provider": "seachart",
            "required": False,
            "fallback_when_absent": "builtin:inspect_docs.py",
            "capabilities_expected": [
                "docs.inspect/v1",
                "docs.brief/v1",
                "docs.sot-audit/v1",
            ],
            "onboarding_window": "unactivated",
        },
        "terminal-bridge": {
            "slot_id": "terminal-bridge",
            "provider": "airlock",
            "required": False,
            "fallback_when_absent": "none",
            "capabilities_expected": ["terminal.attach/v1"],
            "onboarding_window": "window_a_v020",
        },
        "ui-design-verification": {
            "slot_id": "ui-design-verification",
            "provider": "bulgasari",
            "required": False,
            "fallback_when_absent": "none",
            "capabilities_expected": ["ui.snapshot/v1", "ui.diff/v1"],
            "onboarding_window": "window_b_post_v020",
        },
    }
    return {
        "schema": "aquarium.tool-catalog/v1",
        "catalog_revision": 1,
        "root_kernel_home_env": "ROOT_KERNEL_HOME",
        "default_root_kernel_home": "~/.root-kernel",
        "tools": tools,
        "capability_slots": capability_slots,
        "trusted_upstream_skills": [
            {
                "name": "lore-commits",
                "repository": "irootkernel/lore",
                "source_dir": "skills/lore-commits",
            },
            {
                "name": "lore-query",
                "repository": "irootkernel/lore",
                "source_dir": "skills/lore-query",
            },
            {
                "name": "deslop",
                "repository": "upstream/deslop",
                "source_dir": "skills/deslop",
                "notes": "Task cleanup skill",
            },
            {
                "name": "humanizer",
                "repository": "upstream/humanizer",
                "source_dir": "skills/humanizer",
            },
            {
                "name": "humanize-korean",
                "repository": "upstream/im-not-ai",
                "source_dir": "skills/humanize-korean",
            },
            {
                "name": "stack-diagram",
                "repository": "caru-ini/stack-diagram",
                "source_dir": "skills/stack-diagram",
            },
        ],
    }


def _collect_refs(node: object) -> list[str]:
    refs: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref" and isinstance(value, str):
                refs.append(value)
            else:
                refs.extend(_collect_refs(value))
    elif isinstance(node, list):
        for item in node:
            refs.extend(_collect_refs(item))
    return refs


def test_schema_is_self_contained_draft_2020_12(schema: dict) -> None:
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    Draft202012Validator.check_schema(schema)
    refs = _collect_refs(schema)
    assert refs
    assert all(ref.startswith("#/$defs/") for ref in refs)
    assert "tide" not in json.dumps(refs).lower()


def test_positive_15_component_catalog_fixture(validator: Draft202012Validator) -> None:
    catalog = _catalog_fixture()
    assert set(catalog["tools"]) == EXPECTED_TOOLS
    assert len(catalog["tools"]) == 12
    assert "tide" not in catalog["tools"]
    assert set(catalog["capability_slots"]) == EXPECTED_SLOTS
    assert len(catalog["capability_slots"]) == 3

    validator.validate(catalog)

    # Confirm key conventions exercised by the positive fixture.
    assert catalog["tools"]["gul"]["supported_versions"]["minimum"] == "0.1.1"
    assert (
        catalog["tools"]["gul"]["supported_versions"]["upper_bound_exclusive"]
        == "0.2.0"
    )
    assert (
        catalog["tools"]["haepari"]["paired_skills"][0]["relative_source_dir"]
        == "skill/use-haepari"
    )
    assert (
        "HAEPARI_LOCK_GRANT"
        in catalog["tools"]["mulgae"]["mcp"]["invocation_only_env_vars"]
    )
    assert (
        "HAEPARI_HOME"
        in catalog["tools"]["mulgae"]["mcp"]["persistent_install_env_vars"]
    )


def test_capability_slots_are_extensible(validator: Draft202012Validator) -> None:
    catalog = _catalog_fixture()
    catalog["capability_slots"]["release-signing"] = {
        "slot_id": "release-signing",
        "provider": "signer",
        "required": False,
        "fallback_when_absent": "none",
        "capabilities_expected": ["release.sign/v1"],
        "onboarding_window": "unactivated",
    }
    validator.validate(catalog)


def test_activated_slot_may_be_required(validator: Draft202012Validator) -> None:
    catalog = _catalog_fixture()
    catalog["capability_slots"]["terminal-bridge"]["required"] = True
    validator.validate(catalog)


def test_rejects_missing_upper_bound_exclusive(validator: Draft202012Validator) -> None:
    catalog = _catalog_fixture()
    del catalog["tools"]["podway"]["supported_versions"]["upper_bound_exclusive"]
    with pytest.raises(ValidationError):
        validator.validate(catalog)


def test_rejects_supported_versions_extra_field(
    validator: Draft202012Validator,
) -> None:
    catalog = _catalog_fixture()
    catalog["tools"]["podway"]["supported_versions"]["allow_prerelease"] = True
    with pytest.raises(ValidationError):
        validator.validate(catalog)


def test_accepts_unbounded_max_default_tools(validator: Draft202012Validator) -> None:
    catalog = _catalog_fixture()
    catalog["tools"]["sorage"]["mcp"]["max_default_tools"] = 59
    validator.validate(catalog)


def test_accepts_unbounded_max_default_schema_bytes(
    validator: Draft202012Validator,
) -> None:
    catalog = _catalog_fixture()
    catalog["tools"]["sorage"]["mcp"]["max_default_schema_bytes"] = 96000
    validator.validate(catalog)


def test_rejects_negative_max_default_tools(validator: Draft202012Validator) -> None:
    catalog = _catalog_fixture()
    catalog["tools"]["sorage"]["mcp"]["max_default_tools"] = -1
    with pytest.raises(ValidationError):
        validator.validate(catalog)


def test_rejects_negative_max_default_schema_bytes(
    validator: Draft202012Validator,
) -> None:
    catalog = _catalog_fixture()
    catalog["tools"]["sorage"]["mcp"]["max_default_schema_bytes"] = -1
    with pytest.raises(ValidationError):
        validator.validate(catalog)


def test_accepts_code_intelligence_slot_and_codegraph_entry(
    schema: dict, validator: Draft202012Validator
) -> None:
    assert "code-intelligence" in schema["properties"]["capability_slots"]["properties"]
    assert schema["properties"]["capability_slots"]["properties"][
        "code-intelligence"
    ] == {"$ref": "#/$defs/capability_slot_entry"}
    catalog = _catalog_fixture()
    catalog["tools"]["codegraph"] = _tool(
        "codegraph",
        naming_class="upstream_adapter",
        repository="colbymchenry/codegraph",
        tier="ecosystem_optional",
        minimum="1.6.7",
        upper_bound_exclusive="2.0.0",
        home_env=None,
        home_subpath=None,
        probe_mode="legacy_inspector",
        mcp_supported=True,
        default_scope="global",
        max_default_tools=59,
        max_default_schema_bytes=96000,
    )
    catalog["capability_slots"]["code-intelligence"] = {
        "slot_id": "code-intelligence",
        "provider": "codegraph",
        "required": False,
        "fallback_when_absent": "none",
        "capabilities_expected": ["code.explore/v1"],
        "onboarding_window": "window_a_v020",
    }
    validator.validate(catalog)


@pytest.mark.parametrize(
    "mutator",
    [
        lambda slot: slot.__setitem__("capabilities_expected", []),
        lambda slot: slot.__setitem__("extra_slot_field", "nope"),
        lambda slot: slot.__setitem__("fallback_when_absent", "invalid"),
    ],
)
def test_rejects_invalid_code_intelligence_slot(
    validator: Draft202012Validator, mutator
) -> None:
    catalog = _catalog_fixture()
    slot = {
        "slot_id": "code-intelligence",
        "provider": "codegraph",
        "required": False,
        "fallback_when_absent": "none",
        "capabilities_expected": ["code.explore/v1"],
        "onboarding_window": "window_a_v020",
    }
    mutator(slot)
    catalog["capability_slots"]["code-intelligence"] = slot
    with pytest.raises(ValidationError):
        validator.validate(catalog)


def test_rejects_invalid_codegraph_tool_entry(
    validator: Draft202012Validator,
) -> None:
    catalog = _catalog_fixture()
    catalog["tools"]["codegraph"] = _tool(
        "codegraph",
        naming_class="upstream_adapter",
        repository="colbymchenry/codegraph",
        tier="ecosystem_optional",
        minimum="1.6.7",
        upper_bound_exclusive="2.0.0",
        home_env=None,
        home_subpath=None,
        probe_mode="legacy_inspector",
        mcp_supported=True,
        default_scope="global",
        max_default_tools=59,
        max_default_schema_bytes=96000,
    )
    del catalog["tools"]["codegraph"]["supported_versions"]["upper_bound_exclusive"]
    with pytest.raises(ValidationError):
        validator.validate(catalog)


def test_rejects_haepari_lock_grant_in_persistent_env_vars(
    validator: Draft202012Validator,
) -> None:
    catalog = _catalog_fixture()
    catalog["tools"]["mulgae"]["mcp"]["persistent_install_env_vars"].append(
        "HAEPARI_LOCK_GRANT"
    )
    with pytest.raises(ValidationError):
        validator.validate(catalog)


@pytest.mark.parametrize(
    "mutator",
    [
        lambda c: c.__setitem__("extra_top_level", True),
        lambda c: c["tools"]["podway"].__setitem__("extra_tool_field", "nope"),
        lambda c: c["capability_slots"]["docs-governance"].__setitem__(
            "extra_slot_field", "nope"
        ),
        lambda c: c["trusted_upstream_skills"][0].__setitem__("extra_skill", "nope"),
    ],
)
def test_rejects_unknown_properties(validator: Draft202012Validator, mutator) -> None:
    catalog = _catalog_fixture()
    mutator(catalog)
    with pytest.raises(ValidationError):
        validator.validate(catalog)


def test_rejects_required_true_on_unactivated_slot(
    validator: Draft202012Validator,
) -> None:
    catalog = _catalog_fixture()
    catalog["capability_slots"]["docs-governance"]["required"] = True
    with pytest.raises(ValidationError):
        validator.validate(catalog)


@pytest.mark.parametrize(
    "bad_digest",
    [
        "sha256:" + "a" * 63,
        "sha256:" + "A" * 64,
        "md5:" + "a" * 32,
        "a" * 64,
        "sha256:" + "a" * 64 + "\n",
    ],
)
def test_rejects_invalid_expected_tree_digest(
    validator: Draft202012Validator, bad_digest: str
) -> None:
    catalog = _catalog_fixture()
    catalog["tools"]["podway"]["paired_skills"][0]["expected_tree_digest"] = bad_digest
    with pytest.raises(ValidationError):
        validator.validate(catalog)


def test_rejects_empty_capabilities_expected(validator: Draft202012Validator) -> None:
    catalog = _catalog_fixture()
    catalog["capability_slots"]["docs-governance"]["capabilities_expected"] = []
    with pytest.raises(ValidationError):
        validator.validate(catalog)


def test_rejects_tide_with_invalid_naming_or_missing_fields(
    validator: Draft202012Validator,
) -> None:
    bad_naming = _catalog_fixture()
    bad_naming["tools"]["tide"] = _tool(
        "tide",
        naming_class="wire_protocol",
    )
    with pytest.raises(ValidationError):
        validator.validate(bad_naming)

    missing_fields = _catalog_fixture()
    incomplete = copy.deepcopy(missing_fields["tools"]["aquarium"])
    incomplete["name"] = "tide"
    del incomplete["supported_versions"]
    missing_fields["tools"]["tide"] = incomplete
    with pytest.raises(ValidationError):
        validator.validate(missing_fields)


@pytest.mark.parametrize(
    "bad_key", ["Tide", "a", "has_underscore", "tool-with-\nnewline"]
)
def test_rejects_invalid_tool_key_pattern(
    validator: Draft202012Validator, bad_key: str
) -> None:
    catalog = _catalog_fixture()
    catalog["tools"][bad_key] = _tool("aquarium")
    with pytest.raises(ValidationError):
        validator.validate(catalog)


@pytest.mark.parametrize("bad_path", ["/abs/skill", "../escape", "skills/../escape"])
def test_rejects_unsafe_relative_source_dir(
    validator: Draft202012Validator, bad_path: str
) -> None:
    catalog = _catalog_fixture()
    catalog["tools"]["podway"]["paired_skills"][0]["relative_source_dir"] = bad_path
    with pytest.raises(ValidationError):
        validator.validate(catalog)
