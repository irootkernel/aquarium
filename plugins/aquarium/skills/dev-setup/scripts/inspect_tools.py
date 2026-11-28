#!/usr/bin/env python3
"""Inspect local Aquarium development-tool state without mutating it."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

try:
    import yaml
except ModuleNotFoundError as error:
    if error.name != "yaml":
        raise
    yaml = None  # type: ignore[assignment]

SCHEMA_VERSION = "aquarium-dev-setup-inspection.v25"
DOLGORAE_INVOCATION_ID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
)
MULGAE_MINIMUM_VERSION = (0, 1, 28)
MULGAE_NATIVE_CONTRACT: dict[str, Any] = {
    "minimum_command_schema": 26,
    "minimum_doctor_schema": 9,
    "provider_compatibility_fields": (
        "cli_compatible",
        "application_compatible",
    ),
}
MULGAE_PREREQUISITE_CODES = {
    "herdr_zcode": {
        "herdr_zcode_missing",
        "herdr_zcode_unsafe_identity",
        "herdr_zcode_observation_failed",
        "herdr_zcode_cli_observation_failed",
        "herdr_zcode_desktop_observation_failed",
    },
    "herdr_core": {
        "herdr_core_missing",
        "herdr_core_unsafe_identity",
        "herdr_core_observation_failed",
    },
}
MULGAE_MCP_TOOL_TIMEOUT_SEC = 7501
MAX_COMMAND_TIMEOUT_SECONDS = 86_400.0
PODWAY_MINIMUM_VERSION = (0, 2, 17)
CONFLICT_STATUSES = {"DD", "AU", "UD", "UA", "DU", "AA", "UU"}
CANONICAL_NUMERIC_COMPONENT = r"(?:0|[1-9][0-9]*)"
CANONICAL_SEMVER = re.compile(
    rf"v?{CANONICAL_NUMERIC_COMPONENT}\."
    rf"{CANONICAL_NUMERIC_COMPONENT}\."
    rf"{CANONICAL_NUMERIC_COMPONENT}(?:[-+][0-9A-Za-z.-]+)?"
)
HERDR_ZCODE_NUMERIC_VERSION = (
    rf"{CANONICAL_NUMERIC_COMPONENT}\.{CANONICAL_NUMERIC_COMPONENT}\."
    rf"{CANONICAL_NUMERIC_COMPONENT}"
)
HERDR_ZCODE_PRERELEASE_ID = (
    rf"(?:{CANONICAL_NUMERIC_COMPONENT}|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
)
HERDR_ZCODE_SEMVER = re.compile(
    rf"v?{HERDR_ZCODE_NUMERIC_VERSION}"
    rf"(?:-{HERDR_ZCODE_PRERELEASE_ID}(?:\.{HERDR_ZCODE_PRERELEASE_ID})*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
)
HERDR_ZCODE_PROBE_ENV_REMOVE = frozenset(
    {
        "NODE_OPTIONS",
        "NODE_PATH",
        "ELECTRON_RUN_AS_NODE",
        "NVM_DIR",
        "HERDR_ZCODE_APP_BUNDLE",
        "BASH_ENV",
        "ENV",
        "PERL5OPT",
        "PERL5LIB",
        "PERLLIB",
        "PERL_UNICODE",
        "PERL5DB",
        "PERL5DB_CMD",
        "PERL_USE_UNSAFE_INC",
    }
)
HERDR_ZCODE_PATH_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
SORAGE_ERROR_CODE = re.compile(r"[A-Z][A-Z0-9_]{0,63}")
DOLGORAE_SKILL_FILES = (
    "SKILL.md",
    "references/configuration.md",
    "references/lifecycle.md",
    "references/recovery.md",
)
SANHO_SKILL_FILES = (
    "SKILL.md",
    "references/authoring.md",
    "references/inspection.md",
    "references/lifecycle.md",
    "references/recovery.md",
)
GAORI_SKILL_FILES = (
    "SKILL.md",
    "references/authoring.md",
    "references/existing-logs.md",
    "references/fallbacks.md",
    "references/lifecycle.md",
    "references/recovery.md",
    "references/retention.md",
)
GAORI_STATUS_SKILL_FILES = ("SKILL.md",)
MULGAE_SKILL_FILES = (
    "SKILL.md",
    "references/lifecycle.md",
    "references/authoring.md",
    "references/recovery.md",
    "references/legacy.md",
    "references/verified-reads.md",
)
HERDR_ZCODE_SKILL_FILES = ("SKILL.md", "references/herdr-core.md")
PODWAY_SKILL_FILES = (
    "SKILL.md",
    "references/delegation.md",
    "references/lifecycle.md",
    "references/goal.md",
    "references/recovery.md",
)
SORAGE_SKILL_FILES = (
    "SKILL.md",
    "references/handoffs.md",
    "references/project-memos.md",
    "references/channels.md",
)
HAEPARI_SKILL_FILES = ("SKILL.md",)
HAEPARI_CAPABILITIES = (
    "managed-execution/v1",
    "durable-observation/v1",
    "advisory-lock/v1",
    "managed-recovery/v1",
    "artifact-delivery/v1",
    "evidence-retention/v1",
)
SORAGE_DOCTOR_CATALOG = (
    "home.permissions",
    "config.schema",
    "config.lock",
    "vault.marker",
    "vault.gitattributes",
    "vault.writable",
    "db.integrity",
    "db.pendingIntents",
    "db.migrations",
    "artifacts.checksums",
    "content.checksums",
    "bindings.exist",
    "bindings.nested",
    "bindings.ambiguous",
    "daemon.reachable",
    "daemon.port",
    "token.permissions",
    "service.installed",
    "backup.schedule",
    "git.state",
    "platform.tcc",
)


SORAGE_PREFLIGHT_CHECKS = (
    "home.state",
    "source.snapshot",
    "config.schema",
    "db.schema",
    "db.integrity",
    "vault.marker",
    "installation.identity",
    "upgrade.preparation",
)
SORAGE_PREFLIGHT_EXITS = {
    "fresh": 0,
    "compatible": 0,
    "upgrade_required": 78,
    "recovery_required": 78,
    "unsupported": 78,
    "unverifiable": 75,
}


def sorage_preflight(
    executable: str, cwd: Path, timeout: float
) -> tuple[dict[str, Any], str]:
    probe = json_probe(
        [executable, "preflight", "--json"], cwd, timeout, error_json_on_stderr=True
    )
    normalized, data = sorage_envelope_data(probe)
    status = data.get("status") if data else None
    checks = data.get("checks") if data else None
    valid = (
        data is not None
        and type(data.get("contractVersion")) is int
        and data["contractVersion"] == 1
        and isinstance(status, str)
        and status in SORAGE_PREFLIGHT_EXITS
        and type(probe.get("exit_code")) is int
        and probe["exit_code"] == SORAGE_PREFLIGHT_EXITS[status]
        and not probe.get("timed_out")
        and isinstance(checks, list)
        and len(checks) == len(SORAGE_PREFLIGHT_CHECKS)
        and all(
            isinstance(row, dict)
            and row.get("id") == expected
            and isinstance(row.get("severity"), str)
            and row["severity"] in {"ok", "warning", "blocking"}
            and isinstance(row.get("message"), str)
            and bool(row["message"].strip())
            for row, expected in zip(checks, SORAGE_PREFLIGHT_CHECKS, strict=False)
        )
    )
    normalized["contract_valid"] = bool(valid)
    if not valid:
        return normalized, "unverifiable"
    normalized["result"] = {
        "status": status,
        "counts": {
            severity: sum(row["severity"] == severity for row in checks)
            for severity in ("ok", "warning", "blocking")
        },
    }
    return normalized, status


def sorage_upgrade_skip_reason(state: str, preflight_complete: bool) -> str | None:
    if state == "compatible":
        return None
    if state == "fresh":
        return "initialization_required"
    if state == "upgrade_required":
        return (
            "upgrade_migration_required"
            if preflight_complete
            else "upgrade_preflight_required"
        )
    if state == "recovery_required":
        return "installation_recovery_required"
    if state == "unsupported":
        return "unsupported_storage"
    return "upgrade_state_unverifiable"


HUMANIZER_SKILL_FILES = (
    "SKILL.md",
    "LICENSE",
)
HUMANIZER_MINIMUM_VERSION = "2.11.1"
HUMANIZE_KOREAN_SKILL_FILES = (
    "SKILL.md",
    "LICENSE",
    "references/ai-tell-taxonomy.md",
    "references/baseline.json",
    "references/baseline_v2.json",
    "references/design-notes.md",
    "references/diagnosis-rules.md",
    "references/empirical-validation.md",
    "references/metrics.py",
    "references/metrics_v2.py",
    "references/quick-rules.footer.md",
    "references/quick-rules.header.md",
    "references/quick-rules.md",
    "references/rewriting-playbook.md",
    "references/scholarship.md",
    "references/web-service-spec.md",
)
IM_NOT_AI_MINIMUM_VERSION = "2.3.2"
PODWAY_PROCEDURES = (
    "aquarium-task-v2.yaml",
    "aquarium-goal-v2.yaml",
    "aquarium-validation-v2.yaml",
    "aquarium-design-v2.yaml",
    "aquarium-war-room-v2.yaml",
)
PODWAY_PRIOR_CANONICAL_SHA256 = {
    "aquarium-task-v2.yaml": {
        "42c10cab6c412c5a63c8ebfde3f91e46b838ba999825989bb0c5bd7e64f4ee3f",
        "79a1430528934d2941551432703a68be28047bc3e8095bc52acf24c7a057466f",
        "90c8e7df6a20f8b27134be4a3507db49af4de23b5506cd7a2bfe9ae2a2836731",
        "c1a4271f89beb98f90d0280ccd42c68350fc778262a1eb24385ea171205c5541",
        "9a4aae4994333dea3b719bb8439bd453c2665146b16cae495e26b858136658f3",
        "6f5ff6992aeca1a9cb6fcf28ca39d3dc2b778f087ec6016b5720b652d865ebbe",
        "aea7cb5b93fbaaf0bcd94de2d981621afd1f547fcecd370649a8d2e6fb2f4ea6",
        "529c046037db1d3d0ec72a6e5829cca5e777be7e8d4058cac0dd498c18715042",
        "9034dc4a36ce991cc75ee5b4f8f1a15f21649e435651621acc5463ad8a9b0efc",
        "44992bc7e1efc048b2041e448bcdbc3dcedb3d1f70815b1ac379404a6c830e39",
        "bc5ab9bcb7b7aa665280e41819ad84465be41777c04d4e8c6bf8daf5a4a6c895",
        "087555f42fd748066fce3820f32436cbd048ce78b79f440c570a8f0ac3bd1838",
        "d56c421dd964f3aa83279da879245042f8135e9792af7171b9e49ecfd0cc6339",
        "6a76bbc00cc8fca87a26acbfe00688c0302addef06a8494f875b2e6bd6e032d9",
        "27758a88c1c2c0e696bb5e14d68f37c6588215a5ea6f1ee85fef7dcd3de991aa",
        "aa916a0e0dfa49384da1bb1affede4af58dd4dbc43e17f248d69537db6aeda52",
        "76fbe6842b178524d8c19ce17a58d1eb1fffa13dac07e9a9ae57fe98474194a6",
        "ff32214898ddb5a737e7a4c55447a16976d42da34b70cacc11c3b286d695cc77",
        "6bb336f321a83bba429c4173942eb977000014c627245839b3434da7d1055602",
        "c666f17cf41e8a9403f610f89b0b7397352d8ac6e2e5e05e1c268fc0e6ece3d9",
        "0ae730df9ca5854ff61b02679e3ac58aa4508ee35c5a09ba76c35e7d0ef3d45d",
        "b703da6c798801a396d144be1c9c71e0fdb05c95e9e293386bf83c0d238ef927",
        "35adb91998294f3c271e4ca7cba5ee1c8b94ce1265a828ff92cd206bc68d6e9c",
        "fb3d9a05dca7b09e34164b7a3022f0ab3fc2c742d1a3771064ac9174d0de43e7",
        "fac0b829ad7ec179ad02d8d098e633cfed44659ee1d93ae36cdb806a9110236a",
        "a1661abed9aac01e10cd0475707d8e8f6e060eeaf6cc495ceb9f4b1ea91ef516",
        "0f32062f6a28202f3a8ad16dde36039a9b0db5d91f80268330e3019feb418824",
        "a003e94b26e4d4702d6bb6a7f8f0cfb98a5df61a62c358cae3660cba917f18f3",
        "ecbd6b3388746eac2fb03e2971a518d210e15567975f930ce9bd7db89b165203",
        "fd08ef0db9bf78d3557dd4c89c3f600c864b57930a01491e3ea2dc39a0985655",
        "865c6c6a6c4e7784e296d16bf261fd125524d773329f3344cc63cfc7b7e12d63",
    },
    "aquarium-goal-v2.yaml": {
        "28a5db7b520372b5b97685c1c9f9a8503e0680f530a016a3a4857645c1d56d3f",
        "99ae1a42372ec91c8de98cfc61e99c1defc4c99615610bd598c57418c01ea9b5",
        "8ae119c01a94dae12b02ff17ddee6aab90f377aadd0bc3bb08e701861e87f0cc",
        "e22e244ad35dc856ddc93837fa46094aa7a6812af2996a7204da0db2360ba58a",
        "21a988ceb6c741f97711624323732143a1a1f13bb43010ec0289dc0341898e95",
        "f286964245e92c7fbedd9aa6d187a8afba3253f63c81c434d9fcd003683a292f",
        "5f8d17becb9b673365cb01614a5ab9563b3c459ded93da60d18990eaa70e73b9",
        "430c5423c1ddea224561970e7e5ba5c6d1b7c62c03887e9eee888e6c648a4635",
        "f4ad2b0e66be4f141c73ff8c325c494c212dba269be499dfddca26b47540e0e2",
        "99048bb6dba1e44446f986cb7afe0704aa05fb71177ad3cc3950aa781979506a",
        "46ada0b0482a86ad71c09d5a5cf35c8e47f025584b87af0d4d1444b84953c0de",
        "c17020907a437817b8a3c139a510e1cecf73b7f23e82240a58adb9a8c32aff39",
        "0bdb966f8ee054a0312c536edbf42e6d81f0a6da35d8cd6bac4d3e13f1e0c2d7",
        "a7b1d024de777e5535e71fa86d1bb23ce31ff69ffec1e0be20829a88ae3b2b94",
        "a022cef14eb4f9112336c6dc20d35ebeb0abf7f08d586fc148353cb75a0d5986",
        "b215c60ad2555d9d7f4f970fb80541278b340e93536ff32ce3ea656fadf21c4d",
        "99dfe92a75accee69717154a13ea18b6e25a493e2674d78543f3780b8993a375",
        "2921280e4a57e02896efb126abbd56829b6a2c99867d357ecc98413aadd15b7b",
        "5150a2ad3b33823a8935bd445155054bb0de037436c2d4121ae0892bd94e08c4",
        "f6d456438ba69a06fb322e4c2220bb824233c2ab239df1f68157c139ebb3a8c5",
        "7bf4460688335c1d1985fc1171313ac42ba7f82a64d8bc8733826a4fdd116e38",
        "90411e16758cb79a01294e008d9a091a52b341fc1e9bb968ce9521fed2910ec3",
        "8ca12a8ba36e9dd035bc70c903b8a5a0a9e4fd6db00cf75e2448f66082ab6ac6",
        "42eee85a406f46c3c7c40a467bfa1764d1e0b3042247b0604564ea20547f8d96",
        "97e73a08bb10167dc93da803ba899f19388affec000b4b3014a4e032ca57569b",
        "9ee8fb5c63ca3129e1a104c54c2e0dde0beb7939b70ab7da66431cde4ba490c7",
        "0a9753d144c46db9e6ea81c9355545c76455a66c66f22352448d7e3d650391e7",
        "967bf58ee75d3647c8fba3317cade43050cd3a8f39372a51b26cf56692075c21",
        "fd247c06de794254d5785c84520e1feaa570ce273559208946a28bc84b057163",
        "bf0eaa45855755136f9fc439ec654c6351cbec5cb1d7b50999c104bf0dda56b2",
        "67b2faa3736b4e1a9c8264c20d39968c6f47e6e194d73ae8f49044f7561d154f",
    },
    "aquarium-validation-v2.yaml": {
        "e2eeb06b55b33abf48d2acae96eee675ffb57daf580280a8db1c1e5d66e26c93",
        "23ce1dff7afe24fc3e2aa0438db6e9c3b7a162f1e131061181018d5ec80a769a",
        "aa9bc9da3445c795af71bcc9f558977ec9e53fa48391335dbc3a493159eabba6",
        "71734334901b2f83788b5b87df6f1bc0506ee315ffaa423174c08e25f1d02d0c",
        "0a5713f79a0dae3a5c39a44956ba112bda21ffe02ee0e55af55286d67b87a106",
        "acf7498f908955a8f61632c70d57667e792d4989521f70686086e08f29879a52",
        "a9b225b36bddbdd2e44cd0d37b9ed5967f59b222fa182bed91ab7698a46896e1",
        "cb5cad2c4d29f72f365b7a4f95274f9cfe9d1cf112154daf529b0c4efdae5867",
        "75d083e2812ea3cdee6774970bf5a2335607903468cb7c7554834c05d2a30e6c",
        "c036abf9ef161b2e8a52e8dbd5e88f8565d1010dd9becfcfa33fd54d4b72d29e",
        "16ccd090b0cf02ecb0420b6b58c5e8af14c56cc77e6407114d69a40e36ed7c50",
        "e8048c5146a1d4ec17ca4811f6b76fa82d316bbe682b4198155b42d83586774f",
        "0c040e6f0bd70c169b22a58a3930ec9287879a84d44a907c8ce6e5297c9966b1",
        "17e76602d597a761720f44341de8ab33508be6dfe4bbe8ba3eaa395ea6ef9f97",
        "78e14eff9899b2507b4a5a6f91c5353e84da792f284eb127bfe30cb8c37235e9",
        "a9d59ad628e77a0f3131b4dcb9bb40fc3d83bb4c35ec077666caf4379c49a7a0",
        "d3108415bc54a96c200a1189149c514428f53367eae3778c4440d23f8b55a800",
        "2d1e9995216ac4fcdf3b08baba80a31662485fc4daa3f0bfd42e4f1ff2f4c788",
        "423655c9d8b14c97820f36738c1ef32905bc26452113c69d886058f2bb54f8b3",
        "46a30dc2747ccd1985d50fce95c232b38e5e566326ad9f518a388647bdadb63f",
        "bc454955ef56d9607a9128a085177eb8557f8b24774cba59ddca3c0db88428e8",
        "45192a644087b811eb34952576798ae4f3e85ebdf87c77fc8dc097d3c8bb2f50",
        "9f3c0a0628f6ea820dbffee2355b949a2d2459e595ea3044d9aa53d81482eb5c",
        "53a20b71169bb206237474342f9c33f205e347f82686a7729b1c6447312523df",
        "aa89b01cd7007563861789304f11853e969fa0312676b8a256013dee808b7904",
        "cc21bb59f494db3b2d0f2096809e6163aa0c98ead61c4cbdd6ad31a0dc403163",
        "4c355c2ec35caed6e454d32364fb8d849f1a02f3772879e314e15fc20c42469b",
        "0a70a6e7d8dc39c88a37b425256ec9b1be88d9326cd3d9a170a4aeac7e4eddef",
        "170f0eb407c03c590f7f56314287c684ba2bd083c3e1f47831a14bf5eabe4647",
    },
    "aquarium-design-v2.yaml": {
        "3ca2e4d6bd7506033a575eada996a15853334ec5e9570b86894e7ded28e94a08",
        "932f0f1e9625a029c3d5a553ce82bd37856a57e119e612c9bd1e966cb488ccd0",
        "d7c6dd3a2cff72bd80f85a5bc0a0e015ad0e027bffe64b01c073560913b8475a",
        "2c01c3665e555b947d4098d19a79abbc4129daa1ce1d53427325c3e76a553bb3",
        "0765991ad1fd1e3398c8ab07e8c852be0593c69efc65a89f9107caead5f04f43",
        "3003bd1afb18d43c4f3d636572b78db5b911171e0eeb6add4b1bc2c7014511ae",
        "15afa90fbf532baf8cfc5c3bd25d0aa8dc6e64a0b2b262e03dac1c4f25af580c",
        "0f24c740ab09d4668036b26ca0958b705b35d3eb8e73fdab77553245f1a6a624",
        "3ec77c9593427753d51b21a12c2c067554aff751f4dbc2632dada0762853dc58",
        "4ec653b2b4d740d77bcd4826f40288d9fadd7d696a3939c197b9789dbba824b6",
        "7582829afbb5c188c349e8f57c486a8de5eae2327e331680d7ccc09e1c6ecda8",
    },
    "aquarium-war-room-v2.yaml": {
        "07e0f59d3681b37584199ba94bb37a3c0d0ead7f527b1af934cac0202f13dcc9",
        "e370766f3ef8e057b818eca42e2757844950b4536a3d7ac8c41624154ec41cd2",
        "0a52672bec69ead2b733b44a860bbf60c3b0028e0c8f1faf6d5827cbc0035ead",
        "5bd3bd87eb508961d654eb66e5c210b647681d1a61e33c37fd3ae2a8d97ea65e",
        "3866de3ecc6b101f7ac10933221f711964dd3a9a77030f3c90baf3dd739fb4f6",
        "2a665a79048c7a4bb239ba348d77fc8d578e0edf82d50d301bae7843f48a18a8",
        "96b5972a45e8288539e63972cd34f1a1868f334f5b60f494d3105fb0ea8d2436",
        "d151627d3f4dc4d58b9ac35ad9dc67f627bbf39b6f475a3817458fc926adb8ad",
        "422f063e6aa126cdb49590e1565f0927f07a70b4d7f02c574d5bebb9839bcd2b",
        "ca9f2363107b315e829ba9f0357d35cbc242d07fbbf5a4702868bbb781dee1cb",
        "c8ce6585a735eb3a159a6f14f40d3dd413cc33812b254e10703c76b3d49dddd9",
    },
}

# Current handler compatibility is derived from the canonical Procedure structure.
# Prior canonical digests identify preserved source snapshots; current handler
# readiness separately checks the required branches and acceptance evidence.
LEGACY_PODWAY_PROCEDURES = (
    "root-kernel-task-v2.yaml",
    "root-kernel-goal-v2.yaml",
    "root-kernel-validation-v2.yaml",
)
PODWAY_SOURCE_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "assets" / "podway" / "procedures"
)
OUROBOROS_UVX_MCP_ARGS = (
    "--isolated",
    "--python",
    ">=3.12",
    "--from",
    "ouroboros-ai[mcp]",
    "ouroboros",
    "mcp",
    "serve",
)
OUROBOROS_CODEX_MCP_SUFFIX = (
    "--runtime",
    "codex",
    "--llm-backend",
    "codex",
)
OUROBOROS_CODEX_MCP_ENV = {
    "OUROBOROS_AGENT_RUNTIME": "codex",
    "OUROBOROS_LLM_BACKEND": "codex",
}
OUROBOROS_RUNTIME_SELECTOR_KEYS = {
    *OUROBOROS_CODEX_MCP_ENV,
    "OUROBOROS_RUNTIME",
}
OUROBOROS_MCP_PACKAGE = re.compile(
    rf"ouroboros-ai\[mcp\](?:==({CANONICAL_NUMERIC_COMPONENT}\.{CANONICAL_NUMERIC_COMPONENT}\.{CANONICAL_NUMERIC_COMPONENT}))?"
)


class InspectionError(Exception):
    def __init__(self, code: str, message: str, exit_code: int = 2) -> None:
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise InspectionError("invalid_arguments", "invalid command-line arguments")


def strict_json_loads(content: str) -> Any:
    def object_from_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    def reject_constant(_value: str) -> None:
        raise ValueError("invalid JSON constant")

    def finite_float(value: str) -> float:
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("non-finite JSON number")
        return parsed

    return json.loads(
        content,
        object_pairs_hook=object_from_pairs,
        parse_constant=reject_constant,
        parse_float=finite_float,
    )


def finite_number(value: Any) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def run_command(
    arguments: list[str],
    cwd: Path,
    timeout_seconds: float,
    environment_overrides: dict[str, str] | None = None,
    input_text: str | None = None,
) -> dict[str, Any]:
    environment = os.environ.copy()
    for name in tuple(environment):
        if name.startswith("GIT_"):
            del environment[name]
    environment["LANG"] = "C"
    environment["LC_ALL"] = "C"
    if environment_overrides:
        environment.update(environment_overrides)
    try:
        completed = subprocess.run(
            arguments,
            cwd=cwd,
            env=environment,
            check=False,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout_seconds,
            input=input_text,
        )
    except subprocess.TimeoutExpired:
        return {
            "attempted": True,
            "ok": False,
            "exit_code": None,
            "timed_out": True,
            "stdout": "",
            "stderr": "",
        }
    except OSError as error:
        return {
            "attempted": True,
            "ok": False,
            "exit_code": None,
            "timed_out": False,
            "stdout": "",
            "stderr": "",
            "error_code": "execution_failed",
            "error_type": type(error).__name__,
        }
    return {
        "attempted": True,
        "ok": completed.returncode == 0,
        "exit_code": completed.returncode,
        "timed_out": False,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def skipped_probe(reason: str) -> dict[str, Any]:
    return {
        "attempted": False,
        "ok": False,
        "exit_code": None,
        "timed_out": False,
        "reason": reason,
    }


def parse_json_probe(raw_probe: dict[str, Any]) -> dict[str, Any]:
    probe = {
        key: raw_probe[key] for key in ("attempted", "ok", "exit_code", "timed_out")
    }
    if raw_probe.get("error_code"):
        probe["error_code"] = raw_probe["error_code"]
        return probe
    if not raw_probe["attempted"] or raw_probe["timed_out"]:
        return probe
    try:
        probe["result"] = strict_json_loads(raw_probe["stdout"])
    except (json.JSONDecodeError, ValueError):
        probe["ok"] = False
        probe["error_code"] = "invalid_json"
    return probe


def json_probe(
    arguments: list[str],
    repository: Path,
    timeout_seconds: float,
    environment_overrides: dict[str, str] | None = None,
    *,
    error_json_on_stderr: bool = False,
) -> dict[str, Any]:
    raw = (
        run_command(arguments, repository, timeout_seconds)
        if environment_overrides is None
        else run_command(arguments, repository, timeout_seconds, environment_overrides)
    )
    # Sorage emits failure envelopes on stderr; completed preflight reports
    # remain on stdout even when their status has a nonzero exit code.
    if error_json_on_stderr and not raw["ok"] and not raw["stdout"].strip():
        raw = {**raw, "stdout": raw["stderr"]}
    return parse_json_probe(raw)


def herdr_zcode_numeric_version(value: Any) -> str | None:
    if isinstance(value, str) and re.fullmatch(HERDR_ZCODE_NUMERIC_VERSION, value):
        return value
    return None


def herdr_zcode_semver(value: Any) -> str | None:
    if isinstance(value, str) and HERDR_ZCODE_SEMVER.fullmatch(value):
        return value
    return None


def herdr_zcode_stable_core(value: str) -> str | None:
    return herdr_zcode_numeric_version(value.removeprefix("v").partition("+")[0])


def herdr_zcode_version_at_least(
    value: str | None, minimum: tuple[int, int, int]
) -> bool:
    core = herdr_zcode_stable_core(value) if value else None
    return core is not None and canonical_numeric_components_at_least(
        tuple(core.split(".")), minimum
    )


def herdr_zcode_version_from_payload(payload: Any) -> str | None:
    if isinstance(payload, dict) and payload.get("name") == "herdr-zcode":
        return herdr_zcode_semver(payload.get("version"))
    return None


def herdr_zcode_probe_environment() -> dict[str, str]:
    environment = {
        key: value
        for key, value in os.environ.items()
        if key not in HERDR_ZCODE_PROBE_ENV_REMOVE
        and not key.upper().startswith("NPM_CONFIG_")
    }
    environment["PATH"] = os.pathsep.join(
        entry
        for entry in environment.get("PATH", "").split(os.pathsep)
        if herdr_zcode_absolute_path(entry)
    )
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        environment.update(project_toolchain_inspector().NO_INSTALL)
    finally:
        sys.dont_write_bytecode = previous_bytecode
    environment["NPM_CONFIG_UPDATE_NOTIFIER"] = "false"
    return environment


def herdr_zcode_absolute_path(value: Any) -> bool:
    return (
        isinstance(value, str)
        and value.startswith("/")
        and not HERDR_ZCODE_PATH_CONTROL.search(value)
    )


def herdr_zcode_canonical_launcher() -> Path | None:
    try:
        path = Path.home() / ".local/bin/herdr-zcode"
    except (OSError, RuntimeError):
        return None
    return path if herdr_zcode_absolute_path(str(path)) else None


def herdr_zcode_executable(
    path: Path, canonical: Path | None = None
) -> tuple[Path | None, str | None]:
    if not herdr_zcode_absolute_path(str(path)):
        return None, "unsafe_executable"
    try:
        if canonical is not None and path.name == canonical.name:
            parent = path.parent.resolve(strict=True)
            try:
                canonical_parent = canonical.parent.resolve(strict=True)
            except (OSError, RuntimeError):
                canonical_parent = None
            if parent == canonical_parent:
                path = canonical
        resolved = path.resolve(strict=True)
        mode = resolved.stat().st_mode
        if not stat.S_ISREG(mode) or not os.access(resolved, os.X_OK):
            return None, "unsafe_executable"
        if path == canonical:
            prefix = path.parent.parent.resolve(strict=True)
            if path.parent.resolve(strict=True) != prefix / "bin":
                return None, "unsafe_executable"
            if path.is_symlink() and resolved != (
                prefix / "lib/node_modules/herdr-zcode/bin/herdr-zcode"
            ):
                return None, "unsafe_executable"
    except (OSError, RuntimeError, ValueError):
        return None, "unsafe_executable"
    return path, None


def herdr_zcode_find_on_path(
    command: str, environment: dict[str, str], canonical: Path | None = None
) -> tuple[Path | None, str | None]:
    search_path = environment["PATH"]
    try:
        selected = shutil.which(command, path=search_path) if search_path else None
    except (OSError, RuntimeError, ValueError):
        return None, "unsafe_executable"
    if selected is None:
        return None, "executable_missing"
    return herdr_zcode_executable(Path(selected), canonical)


def herdr_zcode_probe(
    executable: Path | None,
    arguments: tuple[str, ...],
    timeout: float,
    environment: dict[str, str],
    *,
    skip_reason: str | None,
    json_output: bool = True,
    desktop_refusal: bool = False,
) -> tuple[dict[str, Any], Any]:
    probe = {
        "attempted": executable is not None,
        "ok": False,
        "exit_code": None,
        "timed_out": False,
        "reason": skip_reason,
    }
    if executable is None:
        return probe, None
    try:
        completed = subprocess.run(
            [str(executable), *arguments],
            cwd="/",
            env={**environment, "PATH": environment["PATH"] or "/usr/bin:/bin"},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {**probe, "timed_out": True, "reason": "timeout"}, None
    except (OSError, ValueError):
        return {**probe, "reason": "execution_failed"}, None
    probe["exit_code"] = completed.returncode
    if completed.returncode:
        probe["reason"] = "nonzero_exit"
        if completed.returncode != 1 or not desktop_refusal:
            return probe, None
    try:
        output = completed.stdout.decode("utf-8", errors="strict")
    except UnicodeError:
        return {**probe, "reason": "invalid_utf8"}, None
    if not json_output:
        return {**probe, "ok": True}, output.strip()
    try:
        payload = strict_json_loads(output)
    except (ValueError, RecursionError):
        return {**probe, "reason": "invalid_json"}, None
    if not isinstance(payload, dict):
        return {**probe, "reason": "invalid_response"}, None
    return {**probe, "ok": completed.returncode == 0}, payload


def version_from_probe(probe: dict[str, Any]) -> str | None:
    result = probe.get("result")
    version = result.get("version") if isinstance(result, dict) else None
    if isinstance(version, str) and CANONICAL_SEMVER.fullmatch(version):
        return version
    return None


def normalized_version(version: str | None) -> str | None:
    if not version:
        return None
    return version.removeprefix("v")


def codex_version_from_output(output: str) -> str | None:
    match = re.search(
        r"\bcodex(?:-cli)?\s+v?(\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)\b", output
    )
    return match.group(1) if match else None


def supported_podway_version(version: str | None) -> bool:
    return supported_stable_version(version, PODWAY_MINIMUM_VERSION)


def podway_v025_workaround_bytes(name: str, source: bytes) -> bytes | None:
    if name == "aquarium-goal-v2.yaml":
        declaration = b"        max_total_length: 1000000\n"
        if source.count(declaration) != 1:
            return None
        return source.replace(declaration, b"", 1)
    if name in {"aquarium-task-v2.yaml", "aquarium-validation-v2.yaml"}:
        declaration = (
            b"        max_item_length: 1200\n        max_total_length: 1000000\n"
        )
        if source.count(declaration) != 1:
            return None
        return source.replace(declaration, b"        max_item_length: 1000\n", 1)
    return None


def podway_handler_structure(value: Any) -> Any:
    prose_keys = {
        "criteria",
        "description",
        "evidence_guidance",
        "help",
        "instructions",
        "intent",
        "label",
        "name",
        "objective",
        "prompt",
        "purpose",
        "title",
    }
    if isinstance(value, dict):
        return {
            key: podway_handler_structure(item)
            for key, item in value.items()
            if key not in prose_keys
        }
    if isinstance(value, list):
        return [podway_handler_structure(item) for item in value]
    return value


def podway_handler_shape_reasons(
    definitions: dict[Any, Any], raw_nodes: list[Any]
) -> list[str]:
    """Return bounded diagnostics for nested containers consumed below."""
    reasons: list[str] = []
    for definition_id, definition in definitions.items():
        if not isinstance(definition_id, str) or not isinstance(definition, dict):
            reasons.append(f"malformed_definition:{definition_id}")
            continue
        if "items" in definition:
            items = definition["items"]
            if not isinstance(items, list):
                reasons.append(f"malformed_items:{definition_id}")
                continue
            for index, item in enumerate(items):
                if not isinstance(item, dict):
                    reasons.append(f"malformed_item:{definition_id}:{index}")
                    continue
                if "choices" in item:
                    choices = item["choices"]
                    if not (
                        isinstance(choices, list)
                        and choices
                        and all(
                            isinstance(choice, str) and choice.strip()
                            for choice in choices
                        )
                    ):
                        item_id = item.get("id")
                        reasons.append(
                            f"malformed_choices:{definition_id}:{item_id or index}"
                        )

    for index, node in enumerate(raw_nodes):
        if not isinstance(node, dict):
            reasons.append(f"malformed_graph_node:{index}")
            continue
        node_id = node.get("id")
        node_label = node_id if isinstance(node_id, str) else str(index)
        if "evidence_from" not in node:
            continue
        evidence_from = node["evidence_from"]
        if not isinstance(evidence_from, list):
            reasons.append(f"malformed_evidence_from:{node_label}")
            continue
        for evidence_index, entry in enumerate(evidence_from):
            if not isinstance(entry, dict) or not isinstance(entry.get("node"), str):
                reasons.append(
                    f"malformed_evidence_source:{node_label}:{evidence_index}"
                )
                continue
            if "items" not in entry:
                continue
            selected_items = entry["items"]
            if not (
                isinstance(selected_items, list)
                and selected_items
                and all(
                    isinstance(item_id, str) and item_id.strip()
                    for item_id in selected_items
                )
            ):
                reasons.append(
                    f"malformed_evidence_items:{node_label}:{evidence_index}"
                )
    return reasons


def inspect_podway_review_routes(
    content: bytes | None, *, qualified: bool = False
) -> dict[str, str]:
    """Qualify current routes from every review-route declaration in the snapshot."""
    routes = ("mulgae", "herdr", "subagent-review", "waived")
    unverified = dict.fromkeys(routes, "unverified")
    if content is None or yaml is None or not qualified:
        return unverified
    try:
        document = yaml.safe_load(content)
    except (UnicodeDecodeError, yaml.YAMLError):
        return unverified
    if not isinstance(document, dict):
        return unverified
    definitions = document.get("node_definitions")
    if not isinstance(definitions, dict):
        return unverified
    declarations = []
    for definition in definitions.values():
        if not isinstance(definition, dict):
            return unverified
        items = definition.get("items", [])
        if not isinstance(items, list):
            return unverified
        for item in items:
            if not isinstance(item, dict):
                return unverified
            if item.get("id") != "review-route":
                continue
            choices = item.get("choices")
            if (
                item.get("type") != "choice"
                or not isinstance(choices, list)
                or not choices
                or not all(isinstance(choice, str) for choice in choices)
            ):
                return unverified
            declarations.append(set(choices))
    if not declarations:
        return unverified
    supported = set.intersection(*declarations)
    return {route: "ready" if route in supported else "unavailable" for route in routes}


def inspect_podway_handler_contract(
    name: str, content: bytes | None, canonical_content: bytes | None
) -> tuple[str, list[str]]:
    """Check only the structural Procedure surface consumed by Aquarium handlers."""
    if content is None:
        return "not_checked", ["procedure_bytes_unavailable"]
    if yaml is None:
        return "not_checked", ["pyyaml_unavailable"]
    try:
        document = yaml.safe_load(content)
    except (UnicodeDecodeError, yaml.YAMLError):
        return "not_checked", ["procedure_yaml_unreadable"]
    if not isinstance(document, dict):
        return "incompatible", ["procedure_document_invalid"]

    if canonical_content is None:
        return "not_checked", ["canonical_procedure_unavailable"]
    try:
        canonical = yaml.safe_load(canonical_content)
    except (UnicodeDecodeError, yaml.YAMLError):
        return "not_checked", ["canonical_procedure_unreadable"]
    if not isinstance(canonical, dict):
        return "not_checked", ["canonical_procedure_invalid"]

    definitions = document.get("node_definitions")
    graph = document.get("graph")
    raw_nodes = graph.get("nodes") if isinstance(graph, dict) else None
    if not isinstance(definitions, dict) or not isinstance(raw_nodes, list):
        return "incompatible", ["procedure_structure_missing"]

    shape_reasons = podway_handler_shape_reasons(definitions, raw_nodes)
    if shape_reasons:
        return "incompatible", sorted(set(shape_reasons))

    nodes = {
        node.get("id"): node
        for node in raw_nodes
        if isinstance(node, dict) and isinstance(node.get("id"), str)
    }
    canonical_definitions = canonical.get("node_definitions")
    canonical_graph = canonical.get("graph")
    canonical_nodes = (
        canonical_graph.get("nodes") if isinstance(canonical_graph, dict) else None
    )
    if not isinstance(canonical_definitions, dict) or not isinstance(
        canonical_nodes, list
    ):
        return "not_checked", ["canonical_procedure_structure_missing"]

    contract: dict[str, Any] = {
        "nodes": {
            node["id"]
            for node in canonical_nodes
            if isinstance(node, dict) and isinstance(node.get("id"), str)
        },
        "definition_items": {},
        "definition_choices": {},
        "check_results": {},
        "routes": {},
        "evidence": {},
        "delegation": {},
    }
    for definition_id, definition in canonical_definitions.items():
        if not isinstance(definition_id, str) or not isinstance(definition, dict):
            continue
        items = definition.get("items")
        if not isinstance(items, list):
            continue
        required_items = {
            item["id"]
            for item in items
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        }
        if required_items:
            contract["definition_items"][definition_id] = required_items
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                continue
            choices = item.get("choices")
            if isinstance(choices, list) and choices:
                contract["definition_choices"][(definition_id, item["id"])] = set(
                    choices
                )
            if item.get("type") == "check_result":
                contract["check_results"][(definition_id, item["id"])] = {
                    "operation_id": item.get("operation_id"),
                    "operation_digest": item.get("operation_digest"),
                    "required": item.get("required"),
                    "required_when": item.get("required_when"),
                }
    for node in canonical_nodes:
        if not isinstance(node, dict) or not isinstance(node.get("id"), str):
            continue
        node_id = node["id"]
        if "delegation" in node:
            contract["delegation"][node_id] = node["delegation"]
        routes = node.get("routes")
        if isinstance(routes, dict) and routes:
            contract["routes"][node_id] = {
                option: route.get("to")
                for option, route in routes.items()
                if isinstance(option, str) and isinstance(route, dict)
            }
        evidence_from = node.get("evidence_from")
        if isinstance(evidence_from, list) and evidence_from:
            contract["evidence"][node_id] = {
                (entry["node"], item)
                for entry in evidence_from
                if isinstance(entry, dict) and isinstance(entry.get("node"), str)
                for item in (entry.get("items") or [None])
            }
    reasons: list[str] = []
    for node_id in sorted(contract["nodes"]):
        node = nodes.get(node_id)
        if isinstance(node, dict) and node.get("delegation") != contract[
            "delegation"
        ].get(node_id):
            reasons.append(f"incompatible_delegation:{node_id}")
    missing_nodes = sorted(contract.get("nodes", set()) - nodes.keys())
    if missing_nodes:
        reasons.append("missing_required_nodes:" + ",".join(missing_nodes))

    for definition_id, required_items in contract.get("definition_items", {}).items():
        definition = definitions.get(definition_id)
        items = definition.get("items") if isinstance(definition, dict) else None
        present_items = {
            item.get("id")
            for item in items or []
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        }
        missing_items = sorted(required_items - present_items)
        if missing_items:
            reasons.append(
                f"missing_required_items:{definition_id}:" + ",".join(missing_items)
            )

    for (definition_id, item_id), required_choices in contract.get(
        "definition_choices", {}
    ).items():
        definition = definitions.get(definition_id)
        items = definition.get("items") if isinstance(definition, dict) else None
        item = next(
            (
                candidate
                for candidate in items or []
                if isinstance(candidate, dict) and candidate.get("id") == item_id
            ),
            None,
        )
        observed_choices = (
            set(item.get("choices", [])) if isinstance(item, dict) else set()
        )
        if not required_choices.issubset(observed_choices):
            reasons.append(f"missing_required_choices:{definition_id}:{item_id}")

    for (definition_id, item_id), expected in contract.get("check_results", {}).items():
        definition = definitions.get(definition_id)
        items = definition.get("items") if isinstance(definition, dict) else None
        item = next(
            (
                candidate
                for candidate in items or []
                if isinstance(candidate, dict) and candidate.get("id") == item_id
            ),
            None,
        )
        observed = (
            {
                "operation_id": item.get("operation_id"),
                "operation_digest": item.get("operation_digest"),
                "required": item.get("required"),
                "required_when": item.get("required_when"),
            }
            if isinstance(item, dict)
            else None
        )
        if observed != expected:
            reasons.append(f"incompatible_check_result:{definition_id}:{item_id}")

    for node_id, required_routes in contract.get("routes", {}).items():
        node = nodes.get(node_id)
        routes = node.get("routes") if isinstance(node, dict) else None
        for option, destination in required_routes.items():
            route = routes.get(option) if isinstance(routes, dict) else None
            if not isinstance(route, dict) or route.get("to") != destination:
                reasons.append(f"incompatible_route:{node_id}:{option}")

    for node_id, required_evidence in contract.get("evidence", {}).items():
        node = nodes.get(node_id)
        evidence_from = node.get("evidence_from") if isinstance(node, dict) else None
        observed_evidence = {
            (entry.get("node"), item)
            for entry in evidence_from or []
            if isinstance(entry, dict) and isinstance(entry.get("node"), str)
            for item in (entry.get("items") or [None])
        }
        missing_evidence = sorted(
            required_evidence - observed_evidence,
            key=lambda item: (item[0], item[1] or ""),
        )
        if missing_evidence:
            reasons.append(
                f"missing_required_evidence:{node_id}:"
                + ",".join(
                    f"{source}:{item or '*'}" for source, item in missing_evidence
                )
            )

    used_definitions = {
        node.get("use")
        for node in raw_nodes
        if isinstance(node, dict) and isinstance(node.get("use"), str)
    }
    missing_instructions = sorted(
        definition_id
        for definition_id in used_definitions
        if isinstance(definitions.get(definition_id), dict)
        and definitions[definition_id].get("type") == "action"
        and not (
            isinstance(definitions[definition_id].get("instructions"), list)
            and definitions[definition_id]["instructions"]
            and all(
                isinstance(instruction, str) and instruction.strip()
                for instruction in definitions[definition_id]["instructions"]
            )
        )
    )
    if missing_instructions:
        reasons.append("missing_action_instructions:" + ",".join(missing_instructions))

    if reasons:
        return "incompatible", reasons
    if podway_handler_structure(document) != podway_handler_structure(canonical):
        return "unqualified", ["unrecognized_semantic_customization"]
    return "compatible", []


def podway_delegated_placements(content: bytes | None) -> list[str] | None:
    if content is None or yaml is None:
        return None
    try:
        document = yaml.safe_load(content)
    except (UnicodeDecodeError, yaml.YAMLError):
        return None
    graph = document.get("graph") if isinstance(document, dict) else None
    nodes = graph.get("nodes") if isinstance(graph, dict) else None
    if not isinstance(nodes, list):
        return None
    return [
        node["id"]
        for node in nodes
        if isinstance(node, dict)
        and isinstance(node.get("id"), str)
        and "delegation" in node
    ]


def supported_sanho_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(rf"v?0\.2\.({CANONICAL_NUMERIC_COMPONENT})", version)
    return bool(match and int(match.group(1)) >= 10)


def supported_dolgorae_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(rf"v?0\.1\.({CANONICAL_NUMERIC_COMPONENT})", version)
    return bool(match and int(match.group(1)) >= 2)


def supported_gaori_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(rf"v?0\.1\.({CANONICAL_NUMERIC_COMPONENT})", version)
    return bool(match and int(match.group(1)) >= 20)


def canonical_numeric_components_at_least(
    components: tuple[str, ...], minimum: tuple[int, ...] | tuple[str, ...]
) -> bool:
    if len(components) != len(minimum):
        return False
    observed_key = tuple((len(component), component) for component in components)
    minimum_key = tuple(
        (len(minimum_component), minimum_component)
        for minimum_component in map(str, minimum)
    )
    return observed_key >= minimum_key


def supported_mulgae_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(
        rf"v?({CANONICAL_NUMERIC_COMPONENT})\."
        rf"({CANONICAL_NUMERIC_COMPONENT})\."
        rf"({CANONICAL_NUMERIC_COMPONENT})"
        r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?",
        version,
    )
    return bool(
        match
        and canonical_numeric_components_at_least(
            match.groups(), MULGAE_MINIMUM_VERSION
        )
    )


def mulgae_native_contract(version: str | None) -> dict[str, Any] | None:
    return MULGAE_NATIVE_CONTRACT if supported_mulgae_version(version) else None


def supported_sorage_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(rf"v?0\.1\.({CANONICAL_NUMERIC_COMPONENT})", version)
    return bool(match and int(match.group(1)) >= 4)


def supported_haepari_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(rf"v?0\.1\.({CANONICAL_NUMERIC_COMPONENT})", version)
    return bool(match and int(match.group(1)) >= 0)


def supported_mulgae_go_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(
        rf"go({CANONICAL_NUMERIC_COMPONENT})\."
        rf"({CANONICAL_NUMERIC_COMPONENT})\."
        rf"({CANONICAL_NUMERIC_COMPONENT})",
        version,
    )
    return bool(
        match and canonical_numeric_components_at_least(match.groups(), (1, 27, 1))
    )


def supported_ouroboros_version(version: str | None) -> bool:
    return supported_stable_version(version, (0, 51, 1))


def supported_stable_version(
    version: str | None, minimum: tuple[int, int, int]
) -> bool:
    if not version:
        return False
    match = re.fullmatch(
        rf"v?({CANONICAL_NUMERIC_COMPONENT})\."
        rf"({CANONICAL_NUMERIC_COMPONENT})\."
        rf"({CANONICAL_NUMERIC_COMPONENT})",
        version,
    )
    return bool(match and tuple(map(int, match.groups())) >= minimum)


def ouroboros_version_from_output(output: str) -> str | None:
    plain = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", output)
    match = re.search(
        r"\bOuroboros\b.*?\bversion\s+v?(\d+\.\d+\.\d+)\b",
        plain,
        re.IGNORECASE | re.DOTALL,
    )
    return match.group(1) if match else None


def file_sha256(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def file_bytes(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def git_output(repository: Path, timeout_seconds: float, *arguments: str) -> str | None:
    probe = run_command(["git", *arguments], repository, timeout_seconds)
    if not probe["ok"]:
        return None
    return probe["stdout"].strip()


def resolve_repository(requested_path: str, timeout_seconds: float) -> Path:
    candidate = Path(requested_path).expanduser().resolve()
    if not candidate.is_dir():
        raise InspectionError(
            "invalid_repository_path", "repository path must be an existing directory"
        )
    root = git_output(candidate, timeout_seconds, "rev-parse", "--show-toplevel")
    if not root:
        raise InspectionError(
            "not_a_git_repository", "repository path is not inside a Git worktree"
        )
    return Path(root).resolve()


def worktree_counts(repository: Path, timeout_seconds: float) -> dict[str, int]:
    probe = run_command(
        ["git", "--no-optional-locks", "status", "--porcelain=v1", "-z"],
        repository,
        timeout_seconds,
    )
    if not probe["ok"]:
        raise InspectionError("git_status_failed", "unable to inspect Git worktree", 1)
    entries = probe["stdout"].split("\0")
    counts = {"staged": 0, "unstaged": 0, "untracked": 0, "conflicted": 0}
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if not entry:
            continue
        status = entry[:2]
        if status == "??":
            counts["untracked"] += 1
            continue
        if status in CONFLICT_STATUSES:
            counts["conflicted"] += 1
        else:
            if status[0] != " ":
                counts["staged"] += 1
            if status[1] != " ":
                counts["unstaged"] += 1
        if "R" in status or "C" in status:
            index += 1
    return counts


def repository_inventory(repository: Path, timeout_seconds: float) -> dict[str, Any]:
    branch = git_output(
        repository, timeout_seconds, "symbolic-ref", "--quiet", "--short", "HEAD"
    )
    if branch is None:
        branch = git_output(repository, timeout_seconds, "rev-parse", "--short", "HEAD")
    upstream = git_output(
        repository,
        timeout_seconds,
        "rev-parse",
        "--abbrev-ref",
        "--symbolic-full-name",
        "@{upstream}",
    )
    return {
        "root": str(repository),
        "branch": branch,
        "upstream": upstream,
        "worktree": worktree_counts(repository, timeout_seconds),
    }


def ignored_by_git(
    repository: Path, relative_path: str, timeout_seconds: float
) -> bool:
    probe = run_command(
        ["git", "check-ignore", "--quiet", "--", relative_path],
        repository,
        timeout_seconds,
    )
    return probe["exit_code"] == 0


def ignored_by_root_gitignore(
    repository: Path, relative_path: str, timeout_seconds: float
) -> bool:
    probe = run_command(
        ["git", "check-ignore", "--verbose", "--no-index", "-z", "--stdin"],
        repository,
        timeout_seconds,
        input_text=f"{relative_path}\0",
    )
    if not probe["ok"]:
        return False
    fields = probe["stdout"].split("\0")
    if len(fields) != 5 or fields[-1] or not fields[1].isdigit():
        return False
    source_text, _, pattern, pathname, _ = fields
    if pathname != relative_path or pattern.startswith("!"):
        return False
    source = Path(source_text)
    if not source.is_absolute():
        source = repository / source
    return os.path.normpath(source) == os.path.normpath(repository / ".gitignore")


def tracked_by_git(
    repository: Path, relative_path: str, timeout_seconds: float
) -> bool:
    probe = run_command(
        ["git", "ls-files", "--error-unmatch", "--", relative_path],
        repository,
        timeout_seconds,
    )
    return probe["exit_code"] == 0


def tracked_under_git(
    repository: Path, relative_path: str, timeout_seconds: float
) -> bool:
    probe = run_command(
        ["git", "ls-files", "--", relative_path], repository, timeout_seconds
    )
    return bool(probe["ok"] and probe.get("stdout", "").strip())


def untracked_under_git(
    repository: Path, relative_path: str, timeout_seconds: float
) -> bool:
    probe = run_command(
        ["git", "ls-files", "--others", "--exclude-standard", "--", relative_path],
        repository,
        timeout_seconds,
    )
    return bool(probe["ok"] and probe.get("stdout", "").strip())


def configuration_entry(
    repository: Path,
    relative_path: str,
    timeout_seconds: float,
    ignore_probe_path: str | None = None,
    ignored: bool | None = None,
) -> dict[str, Any]:
    path = repository.joinpath(relative_path)
    present, symlinked = safe_managed_file_state(path, repository)
    if relative_path.endswith("/") and not symlinked:
        present = path.is_dir()
    return {
        "path": relative_path,
        "present": present,
        "symlinked": symlinked,
        "ignored": (
            ignored
            if ignored is not None
            else ignored_by_git(
                repository, ignore_probe_path or relative_path, timeout_seconds
            )
        ),
    }


def base_tool(
    name: str, catalog_status: str = "active", setup_supported: bool = True
) -> dict[str, Any]:
    executable = shutil.which(name)
    return {
        "catalog_status": catalog_status,
        "setup_supported": setup_supported,
        "installed": executable is not None,
        "executable": str(Path(executable).resolve()) if executable else None,
        "version": None,
        "status": "installed" if executable else "missing",
        "configuration": [],
        "probes": {},
    }


def normalized_probe(probe: dict[str, Any]) -> dict[str, Any]:
    normalized = {
        key: probe[key] for key in ("attempted", "ok", "exit_code", "timed_out")
    }
    if probe.get("error_code"):
        normalized["error_code"] = probe["error_code"]
    if probe.get("reason"):
        normalized["reason"] = probe["reason"]
    return normalized


def resolved_executable(command: Any) -> Path | None:
    if not isinstance(command, str) or not command:
        return None
    try:
        candidate = Path(command).expanduser()
        if candidate.is_absolute():
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return candidate.resolve()
            return None
        discovered = shutil.which(command)
        return Path(discovered).resolve() if discovered else None
    except (OSError, ValueError, RuntimeError):
        return None


def ouroboros_direct_launcher_matches(
    transport: Any, ouroboros_executable: str | None
) -> bool:
    if not isinstance(transport, dict) or not ouroboros_executable:
        return False
    resolved_command = resolved_executable(transport.get("command"))
    return bool(
        transport.get("type") == "stdio"
        and transport.get("args") == ["mcp", "serve"]
        and resolved_command
        and resolved_command == Path(ouroboros_executable).resolve()
    )


def ouroboros_isolated_launcher_matches(transport: Any) -> bool:
    if not isinstance(transport, dict) or transport.get("type") != "stdio":
        return False
    resolved_command = resolved_executable(transport.get("command"))
    selected_uvx = shutil.which("uvx")
    if not resolved_command or not selected_uvx:
        return False
    if resolved_command != Path(selected_uvx).resolve():
        return False

    args = transport.get("args")
    if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
        return False
    normalized_args = list(args)
    if len(normalized_args) < 5:
        return False
    package_match = OUROBOROS_MCP_PACKAGE.fullmatch(normalized_args[4])
    if not package_match:
        return False
    pinned_version = package_match.group(1)
    if pinned_version and not supported_ouroboros_version(pinned_version):
        return False
    normalized_args[4] = "ouroboros-ai[mcp]"

    env = transport.get("env", {})
    if not isinstance(env, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in env.items()
    ):
        return False
    if "_OUROBOROS_NESTED" in env:
        return False
    if set(env) - (OUROBOROS_RUNTIME_SELECTOR_KEYS | {"CODEX_HOME"}):
        return False
    if any(
        env.get(key) not in {None, "codex"} for key in OUROBOROS_RUNTIME_SELECTOR_KEYS
    ):
        return False

    normalized = tuple(normalized_args)
    if normalized == OUROBOROS_UVX_MCP_ARGS:
        return all(
            env.get(key) == value for key, value in OUROBOROS_CODEX_MCP_ENV.items()
        )
    return normalized == (*OUROBOROS_UVX_MCP_ARGS, *OUROBOROS_CODEX_MCP_SUFFIX)


def classify_ouroboros_registration(
    registration_probe: dict[str, Any], ouroboros_executable: str | None
) -> dict[str, Any]:
    probe = {
        key: registration_probe[key]
        for key in ("attempted", "ok", "exit_code", "timed_out")
    }
    if not registration_probe["ok"]:
        missing = registration_probe.get("presence") == "missing"
        if registration_probe.get("error_code") and (
            registration_probe["error_code"] != "invalid_json"
            or registration_probe.get("response_invalid")
        ):
            probe["error_code"] = registration_probe["error_code"]
        probe["reason"] = (
            "registration_not_found"
            if missing
            else "registration_probe_timed_out"
            if registration_probe["timed_out"]
            else "registration_invalid_json"
            if registration_probe.get("response_invalid")
            else "registration_probe_failed"
        )
        return {
            "status": "missing" if missing else "degraded",
            "probe": probe,
        }

    result = registration_probe.get("result")
    if not isinstance(result, dict):
        probe["reason"] = "registration_result_invalid"
        return {"status": "degraded", "probe": probe}
    transport = result.get("transport")
    direct_registration_matches = bool(
        result.get("name") == "ouroboros"
        and result.get("enabled") is True
        and ouroboros_direct_launcher_matches(transport, ouroboros_executable)
    )
    isolated_registration_matches = bool(
        result.get("name") == "ouroboros"
        and result.get("enabled") is True
        and ouroboros_isolated_launcher_matches(transport)
    )
    if direct_registration_matches or isolated_registration_matches:
        return {"status": "configured", "probe": probe}
    if result.get("enabled") is True:
        probe["reason"] = "registration_mismatch"
        return {"status": "degraded", "probe": probe}
    if result.get("enabled") is False:
        probe["reason"] = "registration_disabled"
    elif "enabled" not in result:
        probe["reason"] = "registration_enabled_missing"
    else:
        probe["reason"] = "registration_enabled_invalid"
    return {"status": "degraded", "probe": probe}


def selected_fields(value: Any, names: tuple[str, ...]) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    return {name: value[name] for name in names if name in value}


def normalize_sanho_status(probe: dict[str, Any]) -> dict[str, Any]:
    normalized = normalized_probe(probe)
    result = probe.get("result")
    if not isinstance(result, dict) or isinstance(result.get("error"), dict):
        return normalized
    safe: dict[str, Any] = {}
    relation = result.get("relation")
    if (
        isinstance(relation, dict)
        and isinstance(relation.get("known"), bool)
        and all(
            isinstance(relation.get(name), int)
            and not isinstance(relation.get(name), bool)
            and relation[name] >= 0
            for name in ("behind", "ahead")
        )
    ):
        safe["relation"] = selected_fields(relation, ("known", "behind", "ahead"))
    for name, fields in (
        ("publication", ("known", "pending")),
        ("working_copy", ("known", "docs_clean")),
    ):
        source = result.get(name)
        if isinstance(source, dict) and all(
            isinstance(source.get(field), bool) for field in fields
        ):
            safe[name] = selected_fields(source, fields)
    raw_preview = result.get("sync_preview")
    preview = {}
    if isinstance(raw_preview, dict) and all(
        isinstance(raw_preview.get(field), bool) for field in ("known", "clean")
    ):
        preview = selected_fields(raw_preview, ("known", "clean"))
    if isinstance(raw_preview, dict) and isinstance(raw_preview.get("conflicts"), list):
        preview["conflict_count"] = len(raw_preview["conflicts"])
    if preview:
        safe["sync_preview"] = preview
    readiness = result.get("local_readiness")
    if isinstance(readiness, dict):
        safe_readiness = {}
        for operation in ("sync", "pull"):
            source = readiness.get(operation)
            if (
                isinstance(source, dict)
                and isinstance(source.get("ready"), bool)
                and isinstance(source.get("blocked_by"), list)
            ):
                safe_readiness[operation] = {
                    "ready": source["ready"],
                    "blocked_by_count": len(source["blocked_by"]),
                }
        if safe_readiness:
            safe["local_readiness"] = safe_readiness
    if isinstance(result.get("sync_in_progress"), bool):
        safe["sync_in_progress"] = result["sync_in_progress"]
    normalized["contract_valid"] = {
        "relation",
        "publication",
        "working_copy",
        "sync_preview",
        "local_readiness",
        "sync_in_progress",
    }.issubset(safe)
    if safe:
        normalized["result"] = safe
    return normalized


def normalize_sanho_doctor(probe: dict[str, Any]) -> dict[str, Any]:
    normalized = normalized_probe(probe)
    result = probe.get("result")
    if not isinstance(result, dict) or isinstance(result.get("error"), dict):
        return normalized
    safe: dict[str, Any] = {}
    if (
        isinstance(result.get("warnings"), int)
        and not isinstance(result.get("warnings"), bool)
        and result["warnings"] >= 0
    ):
        safe["warnings"] = result["warnings"]
    checks = result.get("checks")
    checks_valid = False
    if isinstance(checks, list):
        checks_valid = all(
            isinstance(check, dict)
            and isinstance(check.get("name"), str)
            and bool(check["name"])
            and check.get("severity") in {"ok", "info", "warning"}
            for check in checks
        )
        if checks_valid:
            safe["check_count"] = len(checks)
            safe["warning_check_count"] = sum(
                1 for check in checks if check.get("severity") == "warning"
            )
    normalized["contract_valid"] = (
        "warnings" in safe
        and checks_valid
        and safe["warnings"] == safe.get("warning_check_count")
    )
    if safe:
        normalized["result"] = safe
    return normalized


def sorage_envelope_data(
    probe: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    normalized = normalized_probe(probe)
    envelope = probe.get("result")
    if not isinstance(envelope, dict) or not isinstance(envelope.get("ok"), bool):
        normalized["contract_valid"] = False
        return normalized, None
    if envelope["ok"] is False:
        error = envelope.get("error")
        code = error.get("code") if isinstance(error, dict) else None
        valid_code = isinstance(code, str) and bool(SORAGE_ERROR_CODE.fullmatch(code))
        normalized["contract_valid"] = valid_code
        normalized["error_code"] = code if valid_code else "invalid_error"
        return normalized, None
    data = envelope.get("data")
    normalized["contract_valid"] = isinstance(data, dict)
    return normalized, data if isinstance(data, dict) else None


def normalize_sorage_version(probe: dict[str, Any]) -> dict[str, Any]:
    normalized = normalized_probe(probe)
    result = probe.get("result")
    version = result.get("version") if isinstance(result, dict) else None
    normalized["contract_valid"] = bool(
        probe.get("ok")
        and isinstance(result, dict)
        and result.get("name") == "sorage"
        and isinstance(version, str)
        and CANONICAL_SEMVER.fullmatch(version)
    )
    if normalized["contract_valid"]:
        normalized["result"] = {"name": "sorage", "version": version}
    return normalized


def normalize_sorage_doctor(
    probe: dict[str, Any],
) -> tuple[dict[str, Any], bool | None, int | None]:
    normalized, data = sorage_envelope_data(probe)
    if data is None:
        return normalized, None, None
    checks = data.get("checks")
    if not isinstance(checks, list) or len(checks) != len(SORAGE_DOCTOR_CATALOG):
        normalized["contract_valid"] = False
        return normalized, None, None
    counts = {"ok": 0, "warning": 0, "blocking": 0}
    for expected_id, check in zip(SORAGE_DOCTOR_CATALOG, checks, strict=False):
        if not isinstance(check, dict):
            normalized["contract_valid"] = False
            return normalized, None, None
        check_id = check.get("id")
        severity = check.get("severity")
        message = check.get("message")
        recovery = check.get("recovery")
        if (
            check_id != expected_id
            or not isinstance(severity, str)
            or severity not in counts
            or not isinstance(message, str)
            or not message
            or (
                recovery is not None
                and (
                    not isinstance(recovery, dict)
                    or not isinstance(recovery.get("suggestedCommand"), str)
                    or not recovery["suggestedCommand"]
                )
            )
        ):
            normalized["contract_valid"] = False
            return normalized, None, None
        counts[severity] += 1
    not_initialized = all(
        check["severity"] == "blocking"
        and isinstance(check.get("recovery"), dict)
        and check["recovery"].get("suggestedCommand") == "sorage init"
        for check in checks
    )
    expected_exit_code = 1 if counts["blocking"] else 0
    if probe.get("timed_out") or probe.get("exit_code") != expected_exit_code:
        normalized["contract_valid"] = False
        return normalized, None, None
    normalized["contract_valid"] = True
    normalized["result"] = {
        "check_count": len(checks),
        "ok_count": counts["ok"],
        "warning_count": counts["warning"],
        "blocking_count": counts["blocking"],
    }
    return normalized, not not_initialized, counts["blocking"]


def valid_sorage_project_slug(value: Any) -> bool:
    return bool(
        isinstance(value, str)
        and value
        and value == value.lower()
        and not value.startswith("-")
        and not value.endswith("-")
        and all(character == "-" or character.isalnum() for character in value)
    )


def normalize_sorage_project_resolution(
    probe: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    normalized, data = sorage_envelope_data(probe)
    if data is None or not probe.get("ok"):
        if data is not None:
            normalized["contract_valid"] = False
        return normalized, None
    kind = data.get("kind")
    if kind == "unregistered_workspace":
        normalized["contract_valid"] = True
        normalized["result"] = {"kind": kind}
        return normalized, normalized["result"]
    if kind != "registered_project":
        normalized["contract_valid"] = False
        return normalized, None
    project = data.get("project")
    binding = data.get("binding")
    if not isinstance(project, dict) or not isinstance(binding, dict):
        normalized["contract_valid"] = False
        return normalized, None
    slug = project.get("slug")
    project_status = project.get("status")
    binding_kind = binding.get("bindingKind")
    if (
        not valid_sorage_project_slug(slug)
        or not isinstance(project_status, str)
        or project_status not in {"active", "archived"}
        or not isinstance(binding_kind, str)
        or binding_kind not in {"git_repository", "directory"}
    ):
        normalized["contract_valid"] = False
        return normalized, None
    result = {
        "kind": kind,
        "project_slug": slug,
        "project_status": project_status,
        "binding_kind": binding_kind,
    }
    normalized["contract_valid"] = True
    normalized["result"] = result
    return normalized, result


def skill_root_symlinked(root: Path) -> bool:
    try:
        anchor = Path(os.path.commonpath((Path.home(), root)))
        relative = root.relative_to(anchor)
    except (ValueError, OSError):
        return True
    current = anchor
    if current.is_symlink():
        return True
    for part in relative.parts:
        if part == "..":
            current = current.parent
            continue
        if part == ".":
            continue
        current = current / part
        if current.is_symlink():
            return True
    return False


def safe_skill_file_state(directory: Path, relative_path: str) -> tuple[bool, bool]:
    if skill_root_symlinked(directory.parent):
        return False, True
    current = directory
    if current.is_symlink():
        return False, True
    for part in Path(relative_path).parts:
        current = current / part
        if current.is_symlink():
            return False, True
    return current.is_file(), False


def safe_managed_file_state(path: Path, boundary: Path) -> tuple[bool, bool]:
    try:
        relative = path.relative_to(boundary)
    except ValueError:
        return False, True
    current = boundary
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            return False, True
    return current.is_file(), False


def managed_directory_tree_symlinked(path: Path, boundary: Path) -> bool:
    _, symlinked = safe_managed_file_state(path, boundary)
    if symlinked:
        return True
    if not path.is_dir():
        return False
    try:
        for root, directories, files in os.walk(path, followlinks=False):
            root_path = Path(root)
            if any((root_path / name).is_symlink() for name in directories + files):
                return True
    except OSError:
        return True
    return False


def inspect_agent_skill(
    name: str,
    required_files: tuple[str, ...],
    roots: tuple[Path, ...] | None = None,
) -> dict[str, Any]:
    installations: list[dict[str, Any]] = []
    for root in roots if roots is not None else skill_roots():
        directory = root / name
        if skill_root_symlinked(root):
            installations.append(
                {
                    "path": str(directory),
                    "symlinked": True,
                    "frontmatter_valid": False,
                    "files": [
                        {
                            "path": relative_path,
                            "present": False,
                            "symlinked": True,
                            "sha256": None,
                        }
                        for relative_path in required_files
                    ],
                }
            )
            continue
        if not directory.exists() and not directory.is_symlink():
            continue
        files = []
        for relative_path in required_files:
            path = directory / relative_path
            present, symlinked = safe_skill_file_state(directory, relative_path)
            files.append(
                {
                    "path": relative_path,
                    "present": present,
                    "symlinked": symlinked,
                    "sha256": file_sha256(path) if present else None,
                }
            )
        skill_entry = next(entry for entry in files if entry["path"] == "SKILL.md")
        skill_path = directory / "SKILL.md"
        installations.append(
            {
                "path": str(directory),
                "symlinked": any(entry["symlinked"] for entry in files),
                "frontmatter_valid": bool(skill_entry["present"])
                and frontmatter_name(skill_path) == name,
                "files": files,
            }
        )
    if not installations:
        status = "missing"
    elif (
        len(installations) == 1
        and not installations[0]["symlinked"]
        and installations[0]["frontmatter_valid"]
        and all(entry["present"] for entry in installations[0]["files"])
        and not any(entry["symlinked"] for entry in installations[0]["files"])
    ):
        status = "configured"
    else:
        status = "degraded"
    return {
        "status": status,
        "present": bool(installations),
        "duplicate": len(installations) > 1,
        "installations": installations,
    }


def inspect_sanho_skill() -> dict[str, Any]:
    return inspect_agent_skill("use-sanho", SANHO_SKILL_FILES)


def agent_skill_ready(agent_skill: dict[str, Any]) -> bool:
    if agent_skill.get("verification_scope") == "presence_only":
        return agent_skill.get("present") is True
    return agent_skill.get("status") == "configured"


def normalize_podway_envelope(
    probe: dict[str, Any],
    command: str,
    result_schemas: tuple[str, ...] = (),
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    normalized = normalized_probe(probe)
    envelope = probe.get("result")
    if not isinstance(envelope, dict):
        return normalized, None
    schema = envelope.get("schema")
    if schema == "podway.error/v2":
        normalized["ok"] = False
        code = envelope.get("code")
        if code in {
            "SESSION_NOT_FOUND",
            "LEGACY_RUNTIME_STATE_UNSUPPORTED",
            "WORKSPACE_CONTRACT_MISMATCH",
            "WORKSPACE_SCHEMA_UNSUPPORTED",
            "WORKSPACE_STATE_UNREADABLE",
            "WORKSPACE_CONFIG_INVALID",
            "WORKSPACE_NOT_INITIALIZED",
            "WORKSPACE_ID_CONFLICT",
            "WORKSPACE_UUID_MISMATCH",
            "WORKSPACE_BUSY",
            "WORKSPACE_MAINTENANCE",
            "COMMAND_RETIRED",
            "CRITERION_CITATION_INVALID",
            "REQUEST_INVALID",
        }:
            normalized["error_code"] = code
        else:
            normalized["error_code"] = "unrecognized_podway_error"
        normalized["output_schema"] = schema
        if code in {"WORKSPACE_CONTRACT_MISMATCH", "CRITERION_CITATION_INVALID"}:
            details = envelope.get("details")
            if isinstance(details, dict):
                normalized["native_details"] = details
        return normalized, None
    if schema != "podway.output/v4":
        normalized["ok"] = False
        normalized["error_code"] = "unexpected_output_schema"
        return normalized, None
    normalized["output_schema"] = schema
    if envelope.get("command") != command:
        normalized["ok"] = False
        normalized["error_code"] = "unexpected_command"
        return normalized, None
    payload = envelope.get("result")
    if not isinstance(payload, dict):
        normalized["ok"] = False
        normalized["error_code"] = "invalid_result"
        return normalized, None
    result_schema = payload.get("schema")
    if result_schemas and result_schema not in result_schemas:
        normalized["ok"] = False
        normalized["error_code"] = "unexpected_result_schema"
        return normalized, None
    if isinstance(result_schema, str):
        normalized["result_schema"] = result_schema
    return normalized, payload


def normalize_podway_identity(
    probe: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    normalized, identity = normalize_podway_envelope(
        probe, "version", ("podway.version-result/v2",)
    )
    if identity is None or not normalized["ok"]:
        return normalized, None
    source = identity.get("source_commit")
    valid = bool(
        set(identity)
        == {
            "schema",
            "product",
            "version",
            "target",
            "build_identity",
            "source_commit",
            "contract_manifest_schema",
            "contract_manifest_digest",
        }
        and identity.get("product") == "podway"
        and isinstance(identity.get("version"), str)
        and len(identity["version"]) <= 64
        and supported_podway_version(identity["version"])
        and identity.get("target") == "aarch64-apple-darwin"
        and identity.get("contract_manifest_schema") == "podway.contract-manifest/v2"
        and all(
            isinstance(identity.get(field), str)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", identity[field])
            for field in ("build_identity", "contract_manifest_digest")
        )
        and (source is None or isinstance(source, str) and 1 <= len(source) <= 64)
    )
    if not valid:
        normalized["ok"] = False
        normalized["error_code"] = "invalid_podway_identity"
        return normalized, None
    return normalized, identity


def inspect_sanho(
    repository: Path,
    timeout_seconds: float,
    agent_skill: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tool = base_tool("sanho")
    tool["version_supported"] = False
    tool["agent_skill"] = (
        agent_skill if agent_skill is not None else inspect_sanho_skill()
    )
    tool["configuration"] = [
        configuration_entry(repository, ".sanho.json", timeout_seconds),
        configuration_entry(repository, ".sanho_base.json", timeout_seconds),
    ]
    if not tool["installed"]:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        return tool
    version_probe = json_probe(
        [tool["executable"], "version", "--json"], repository, timeout_seconds
    )
    tool["probes"]["version"] = normalized_probe(version_probe)
    tool["version"] = version_from_probe(version_probe)
    tool["version_supported"] = supported_sanho_version(tool["version"])
    if not version_probe["ok"] or not tool["version_supported"]:
        tool["status"] = "degraded"
    if any(entry["symlinked"] for entry in tool["configuration"]):
        tool["probes"]["status"] = skipped_probe("configuration_symlinked")
        tool["probes"]["doctor"] = skipped_probe("configuration_symlinked")
        tool["status"] = "degraded"
        return tool
    if not tool["configuration"][0]["present"]:
        tool["probes"]["status"] = skipped_probe("configuration_missing")
        tool["probes"]["doctor"] = skipped_probe("configuration_missing")
        return tool
    status_probe = json_probe(
        [tool["executable"], "status", "--json"], repository, timeout_seconds
    )
    doctor_probe = json_probe(
        [tool["executable"], "doctor", "--json"], repository, timeout_seconds
    )
    normalized_status = normalize_sanho_status(status_probe)
    normalized_doctor = normalize_sanho_doctor(doctor_probe)
    tool["probes"].update({"status": normalized_status, "doctor": normalized_doctor})
    doctor_result = normalized_doctor.get("result")
    no_doctor_warnings = (
        isinstance(doctor_result, dict) and doctor_result.get("warnings") == 0
    )
    tool["status"] = (
        "configured"
        if version_probe["ok"]
        and tool["version_supported"]
        and normalized_status["ok"]
        and normalized_doctor["ok"]
        and normalized_status.get("contract_valid") is True
        and normalized_doctor.get("contract_valid") is True
        and no_doctor_warnings
        else "degraded"
    )
    return tool


def valid_dolgorae_envelope(
    probe: dict[str, Any], raw_probe: dict[str, Any], command: str
) -> bool:
    envelope = probe.get("result")
    return bool(
        probe["ok"]
        and not raw_probe["stderr"]
        and isinstance(envelope, dict)
        and set(envelope)
        == {"schema_version", "ok", "command", "invocation_id", "data"}
        and type(envelope.get("schema_version")) is int
        and envelope["schema_version"] == 2
        and envelope.get("ok") is True
        and envelope.get("command") == command
        and isinstance(envelope.get("invocation_id"), str)
        and DOLGORAE_INVOCATION_ID_RE.fullmatch(envelope["invocation_id"])
    )


def dolgorae_capabilities_compatible(data: Any, version: str) -> bool:
    if not isinstance(data, dict):
        return False
    protocol_fields = (
        "machine_protocol_version",
        "event_protocol_version",
        "rpc_protocol_version",
        "timeline_protocol_version",
        "event_projection_version",
        "grpc_error_detail_version",
    )
    credential = data.get("controller_credential")
    bounds = data.get("artifact_bounds")
    lanes = data.get("lane_capabilities")
    shared = lanes.get("shared_readonly") if isinstance(lanes, dict) else None
    features = data.get("features")
    interactions = data.get("interactions")
    required_features = (
        "controller_binding",
        "operator_capability",
        "operator_controller_reset",
        "profile_diagnostics",
        "profile_membership_repair",
        "profile_server_migration",
        "worker_controller_revalidation",
    )
    return bool(
        data.get("dolgorae_version") == version
        and all(
            type(data.get(field)) is int and data[field] == 1
            for field in protocol_fields
        )
        and type(data.get("minimum_rpc_client_version")) is int
        and data.get("minimum_rpc_client_version") == 1
        and isinstance(data.get("maximum_rpc_client_version"), int)
        and not isinstance(data["maximum_rpc_client_version"], bool)
        and data["maximum_rpc_client_version"] >= 1
        and isinstance(data.get("rpc_descriptor_sha256"), str)
        and re.fullmatch(r"[0-9a-f]{64}", data["rpc_descriptor_sha256"])
        and data.get("controller_carrier_root") == "home/.dolgorae/controller-carriers"
        and isinstance(data.get("supported_transports"), list)
        and "machine_cli" in data["supported_transports"]
        and data.get("profile_launch_mode") == "dolgorae_owned_direct_executable"
        and isinstance(data.get("control_modes"), list)
        and "managed_agent" in data["control_modes"]
        and isinstance(data.get("execution_lanes"), list)
        and "shared_readonly" in data["execution_lanes"]
        and isinstance(shared, dict)
        and shared.get("writer_support") is False
        and shared.get("codex_mode") == "plan"
        and shared.get("command_execution") == "bounded_best_effort"
        and isinstance(credential, dict)
        and credential.get("schema_id")
        == "https://dolgorae.local/schema/controller-credential/v1"
        and type(credential.get("schema_version")) is int
        and credential.get("schema_version") == 1
        and isinstance(credential.get("schema_sha256"), str)
        and re.fullmatch(r"[0-9a-f]{64}", credential["schema_sha256"])
        and type(credential.get("capability_byte_length")) is int
        and credential.get("capability_byte_length") == 32
        and credential.get("capability_encoding") == "base64url_no_padding"
        and credential.get("same_uid") is True
        and credential.get("regular_file") is True
        and credential.get("symlinks") == "forbidden"
        and credential.get("create_exclusive") is True
        and type(credential.get("maximum_file_bytes")) is int
        and credential.get("maximum_file_bytes") == 4096
        and credential.get("client_descendant_pattern") == "<client>/<installation-id>/"
        and credential.get("normalized_principal")
        == "kind+subject_id_else_kind+instance_id"
        and type(credential.get("initial_generation")) is int
        and credential.get("initial_generation") == 1
        and isinstance(credential.get("accepted_kinds"), list)
        and "workflow_orchestrator" in credential["accepted_kinds"]
        and isinstance(bounds, dict)
        and bounds.get("digest") == "sha256"
        and bounds.get("exact_byte_length") is True
        and all(
            isinstance(bounds.get(field), int)
            and not isinstance(bounds[field], bool)
            and bounds[field] > 0
            for field in (
                "maximum_artifact_bytes",
                "maximum_chunk_bytes",
                "maximum_inline_response_bytes",
            )
        )
        and isinstance(bounds.get("visibility_classes"), list)
        and {"observer", "controller_only"}.issubset(bounds["visibility_classes"])
        and isinstance(features, dict)
        and all(features.get(field) is True for field in required_features)
        and isinstance(interactions, dict)
        and all(
            isinstance(interactions.get(field), int)
            and not isinstance(interactions[field], bool)
            and interactions[field] > 0
            for field in ("maximum_response_bytes", "maximum_safe_payload_bytes")
        )
    )


def is_arm64_macho(path: Path) -> bool:
    try:
        with path.open("rb") as executable:
            header = executable.read(16)
            return bool(
                header[:8] == b"\xcf\xfa\xed\xfe\x0c\x00\x00\x01"
                and header[12:16] == b"\x02\x00\x00\x00"
            )
    except OSError:
        return False


def inspect_dolgorae(
    repository: Path,
    timeout_seconds: float,
) -> dict[str, Any]:
    discovered = shutil.which("dolgorae")
    tool = base_tool("dolgorae")
    tool["version_supported"] = False
    tool["platform"] = {
        "system": platform.system(),
        "machine": platform.machine(),
        "supported": platform.system() == "Darwin"
        and platform.machine() in {"arm64", "aarch64"},
    }
    tool["symlinked"] = bool(discovered and Path(discovered).is_symlink())
    tool["regular_file"] = False
    tool["safe_location"] = False
    tool["arm64_macho"] = False
    tool["executable_sha256"] = None
    tool["file_identity"] = None
    tool["identity_stable"] = False
    tool["capability_sha256"] = None
    tool["capabilities_compatible"] = False
    if not discovered:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["capabilities"] = skipped_probe("executable_missing")
        return tool

    executable = Path(discovered)
    try:
        executable_stat = executable.stat()
        tool["regular_file"] = stat.S_ISREG(executable_stat.st_mode)
        resolved_executable = executable.resolve()
        home = Path.home().resolve()
        tool["safe_location"] = bool(
            executable.is_absolute()
            and not resolved_executable.is_relative_to(home / ".aquarium")
            and not resolved_executable.is_relative_to(home / ".aquarium-dev")
        )
        if (
            not tool["symlinked"]
            and tool["regular_file"]
            and tool["safe_location"]
            and os.access(executable, os.X_OK)
        ):
            digest = hashlib.sha256(executable.read_bytes()).hexdigest()
            tool["executable_sha256"] = digest
            tool["arm64_macho"] = is_arm64_macho(executable)
            tool["file_identity"] = {
                "device": executable_stat.st_dev,
                "inode": executable_stat.st_ino,
            }
    except OSError:
        pass

    if (
        tool["symlinked"]
        or not tool["regular_file"]
        or not tool["safe_location"]
        or not os.access(executable, os.X_OK)
    ):
        tool["probes"]["version"] = skipped_probe("executable_unsafe")
        tool["probes"]["capabilities"] = skipped_probe("executable_unsafe")
        tool["status"] = "degraded"
        return tool

    raw_version_probe = run_command(
        [str(executable.resolve()), "version", "--json"], repository, timeout_seconds
    )
    version_probe = parse_json_probe(raw_version_probe)
    normalized_probe_result = normalized_probe(version_probe)
    version_result = version_probe.get("result")
    valid_envelope = bool(
        version_probe["ok"]
        and not raw_version_probe["stderr"]
        and isinstance(version_result, dict)
        and set(version_result) == {"name", "version"}
        and version_result.get("name") == "dolgorae"
        and isinstance(version_result.get("version"), str)
        and re.fullmatch(
            rf"v{CANONICAL_NUMERIC_COMPONENT}\.{CANONICAL_NUMERIC_COMPONENT}"
            rf"\.{CANONICAL_NUMERIC_COMPONENT}(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
            r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?",
            version_result["version"],
        )
    )
    if valid_envelope:
        tool["version"] = version_result["version"].removeprefix("v")
    if not valid_envelope:
        normalized_probe_result["ok"] = False
        if "error_code" not in normalized_probe_result:
            normalized_probe_result["error_code"] = "unexpected_version_envelope"
    tool["probes"]["version"] = normalized_probe_result
    tool["version_supported"] = supported_dolgorae_version(tool["version"])

    raw_capabilities_probe = run_command(
        [str(executable.resolve()), "runtime", "capabilities"],
        repository,
        timeout_seconds,
    )
    capabilities_probe = parse_json_probe(raw_capabilities_probe)
    normalized_capabilities = normalized_probe(capabilities_probe)
    capability_envelope = capabilities_probe.get("result")
    capability_data = (
        capability_envelope.get("data")
        if isinstance(capability_envelope, dict)
        else None
    )
    valid_capabilities_envelope = valid_dolgorae_envelope(
        capabilities_probe, raw_capabilities_probe, "runtime.capabilities"
    )
    valid_capabilities = bool(
        tool["version"]
        and valid_capabilities_envelope
        and dolgorae_capabilities_compatible(capability_data, tool["version"])
    )
    if valid_capabilities:
        canonical = (
            json.dumps(capability_data, sort_keys=True, separators=(",", ":")).encode(
                "utf-8"
            )
            + b"\n"
        )
        tool["capability_sha256"] = hashlib.sha256(canonical).hexdigest()
        tool["capabilities_compatible"] = True
    else:
        normalized_capabilities["ok"] = False
        if "error_code" not in normalized_capabilities:
            if not valid_capabilities_envelope:
                normalized_capabilities["error_code"] = (
                    "unexpected_capabilities_envelope"
                )
            elif not tool["version"]:
                normalized_capabilities["error_code"] = "version_unknown"
            else:
                normalized_capabilities["error_code"] = "incompatible_capabilities"
    tool["probes"]["capabilities"] = normalized_capabilities
    try:
        final_stat = executable.stat()
        initial_identity = tool["file_identity"]
        tool["identity_stable"] = bool(
            isinstance(initial_identity, dict)
            and final_stat.st_dev == initial_identity["device"]
            and final_stat.st_ino == initial_identity["inode"]
            and hashlib.sha256(executable.read_bytes()).hexdigest()
            == tool["executable_sha256"]
        )
    except OSError:
        tool["identity_stable"] = False
    tool["status"] = (
        "installed"
        if valid_envelope
        and tool["version_supported"]
        and tool["platform"]["supported"]
        and tool["arm64_macho"]
        and tool["identity_stable"]
        and valid_capabilities
        else "degraded"
    )
    return tool


def valid_haepari_envelope(
    probe: dict[str, Any], raw_probe: dict[str, Any], operation: str
) -> bool:
    envelope = probe.get("result")
    return bool(
        probe["ok"]
        and not raw_probe["stderr"]
        and isinstance(envelope, dict)
        and envelope.get("schema") == "haepari.envelope/v1"
        and envelope.get("operation") == operation
        and envelope.get("ok") is True
        and isinstance(envelope.get("data"), dict)
    )


def haepari_capabilities_compatible(data: Any) -> bool:
    if not isinstance(data, dict):
        return False
    capabilities = data.get("capabilities")
    compiled = data.get("compiled_backends")
    qualified = data.get("qualified_backends")
    protocols = data.get("protocol_versions")
    return bool(
        isinstance(capabilities, list)
        and set(HAEPARI_CAPABILITIES).issubset(capabilities)
        and isinstance(compiled, list)
        and "local" in compiled
        and isinstance(qualified, list)
        and isinstance(protocols, list)
        and "managed-execution/v1" in protocols
    )


def inspect_haepari_cli(repository: Path, timeout_seconds: float) -> dict[str, Any]:
    discovered = shutil.which("haepari")
    tool = base_tool("haepari")
    tool["version_supported"] = False
    tool["platform"] = {
        "system": platform.system(),
        "machine": platform.machine(),
        "supported": platform.system() == "Darwin"
        and platform.machine() in {"arm64", "aarch64"},
    }
    tool["symlinked"] = bool(discovered and Path(discovered).is_symlink())
    tool["regular_file"] = False
    tool["safe_location"] = False
    tool["arm64_macho"] = False
    tool["executable_sha256"] = None
    tool["reported_executable_sha256"] = None
    tool["validated_executable"] = None
    tool["file_identity"] = None
    tool["identity_stable"] = False
    tool["capabilities_compatible"] = False
    if not discovered:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["capabilities"] = skipped_probe("executable_missing")
        return tool

    executable = Path(discovered)
    try:
        executable_stat = executable.stat()
        tool["regular_file"] = stat.S_ISREG(executable_stat.st_mode)
        resolved_executable = executable.resolve()
        home = Path.home().resolve()
        tool["safe_location"] = bool(
            executable.is_absolute()
            and not resolved_executable.is_relative_to(home / ".aquarium")
            and not resolved_executable.is_relative_to(home / ".aquarium-dev")
        )
        if (
            not tool["symlinked"]
            and tool["regular_file"]
            and tool["safe_location"]
            and os.access(executable, os.X_OK)
        ):
            digest = hashlib.sha256(executable.read_bytes()).hexdigest()
            tool["executable_sha256"] = digest
            tool["arm64_macho"] = is_arm64_macho(executable)
            tool["file_identity"] = {
                "device": executable_stat.st_dev,
                "inode": executable_stat.st_ino,
            }
    except OSError:
        pass

    if (
        tool["symlinked"]
        or not tool["regular_file"]
        or not tool["safe_location"]
        or not os.access(executable, os.X_OK)
    ):
        tool["probes"]["version"] = skipped_probe("executable_unsafe")
        tool["probes"]["capabilities"] = skipped_probe("executable_unsafe")
        tool["status"] = "degraded"
        return tool

    resolved = str(executable.resolve())
    tool["validated_executable"] = resolved
    raw_version_probe = run_command(
        [resolved, "version", "--json"], repository, timeout_seconds
    )
    version_probe = parse_json_probe(raw_version_probe)
    normalized_version_result = normalized_probe(version_probe)
    version_envelope = version_probe.get("result")
    version_data = (
        version_envelope.get("data") if isinstance(version_envelope, dict) else None
    )
    valid_version = bool(
        valid_haepari_envelope(version_probe, raw_version_probe, "version")
        and isinstance(version_data, dict)
        and isinstance(version_data.get("version"), str)
        and CANONICAL_SEMVER.fullmatch(version_data["version"])
        and version_data.get("platform") == "darwin/arm64"
        and isinstance(version_data.get("executable_sha256"), str)
        and re.fullmatch(r"sha256:[0-9a-f]{64}", version_data["executable_sha256"])
    )
    if valid_version:
        tool["version"] = normalized_version(version_data["version"])
        tool["reported_executable_sha256"] = version_data["executable_sha256"]
    else:
        normalized_version_result["ok"] = False
        if "error_code" not in normalized_version_result:
            normalized_version_result["error_code"] = "unexpected_version_envelope"
    tool["probes"]["version"] = normalized_version_result
    tool["version_supported"] = supported_haepari_version(tool["version"])
    executable_digest_matches = bool(
        valid_version
        and tool["executable_sha256"] is not None
        and version_data["executable_sha256"] == "sha256:" + tool["executable_sha256"]
    )
    if valid_version and not executable_digest_matches:
        normalized_version_result["ok"] = False
        if "error_code" not in normalized_version_result:
            normalized_version_result["error_code"] = "executable_digest_mismatch"

    raw_capabilities_probe = run_command(
        [resolved, "capabilities", "--json"], repository, timeout_seconds
    )
    capabilities_probe = parse_json_probe(raw_capabilities_probe)
    normalized_capabilities = normalized_probe(capabilities_probe)
    capabilities_envelope = capabilities_probe.get("result")
    capabilities_data = (
        capabilities_envelope.get("data")
        if isinstance(capabilities_envelope, dict)
        else None
    )
    valid_capabilities_envelope = valid_haepari_envelope(
        capabilities_probe, raw_capabilities_probe, "capabilities"
    )
    valid_capabilities = bool(
        tool["version"]
        and valid_capabilities_envelope
        and haepari_capabilities_compatible(capabilities_data)
    )
    if not valid_capabilities:
        normalized_capabilities["ok"] = False
        if "error_code" not in normalized_capabilities:
            if not valid_capabilities_envelope:
                normalized_capabilities["error_code"] = (
                    "unexpected_capabilities_envelope"
                )
            elif not tool["version"]:
                normalized_capabilities["error_code"] = "version_unknown"
            else:
                normalized_capabilities["error_code"] = "incompatible_capabilities"
    tool["probes"]["capabilities"] = normalized_capabilities
    tool["capabilities_compatible"] = valid_capabilities
    if valid_capabilities_envelope and isinstance(capabilities_data, dict):
        observed: dict[str, Any] = {}
        for field in (
            "capabilities",
            "compiled_backends",
            "qualified_backends",
            "protocol_versions",
        ):
            value = capabilities_data.get(field)
            if isinstance(value, list) and all(isinstance(item, str) for item in value):
                observed[field] = value
        if observed:
            tool["backend_capabilities"] = observed
    try:
        final_stat = executable.stat()
        initial_identity = tool["file_identity"]
        tool["identity_stable"] = bool(
            isinstance(initial_identity, dict)
            and final_stat.st_dev == initial_identity["device"]
            and final_stat.st_ino == initial_identity["inode"]
            and hashlib.sha256(executable.read_bytes()).hexdigest()
            == tool["executable_sha256"]
        )
    except OSError:
        tool["identity_stable"] = False
    tool["status"] = (
        "installed"
        if valid_version
        and tool["version_supported"]
        and tool["platform"]["supported"]
        and tool["arm64_macho"]
        and tool["identity_stable"]
        and executable_digest_matches
        and valid_capabilities
        else "degraded"
    )
    return tool


def haepari_selected_home() -> str | None:
    selected = os.environ.get("HAEPARI_HOME")
    return selected if isinstance(selected, str) and selected else None


def haepari_controller_state(
    cli_tool: dict[str, Any], repository: Path, timeout_seconds: float
) -> dict[str, Any]:
    selected_home = haepari_selected_home()
    state: dict[str, Any] = {
        "selected_home": selected_home,
        "reachable": None,
        "installation_id": None,
        "status": "home_unselected",
        "probe": None,
    }
    if not selected_home:
        state["probe"] = skipped_probe("controller_home_unselected")
        return state
    if not cli_tool.get("installed"):
        state["status"] = "executable_missing"
        state["probe"] = skipped_probe("executable_missing")
        return state
    validated_executable = cli_tool.get("validated_executable")
    if not isinstance(validated_executable, str) or not validated_executable:
        state["status"] = "executable_unsafe"
        state["probe"] = skipped_probe("executable_unsafe")
        return state
    raw_probe = run_command(
        [
            validated_executable,
            "doctor",
            "--projection",
            "--section",
            "queue",
            "--limit",
            "1",
            "--json",
        ],
        repository,
        timeout_seconds,
    )
    probe = parse_json_probe(raw_probe)
    normalized = normalized_probe(probe)
    envelope = probe.get("result")
    data = envelope.get("data") if isinstance(envelope, dict) else None
    valid = bool(
        probe["ok"]
        and not raw_probe["stderr"]
        and isinstance(envelope, dict)
        and envelope.get("schema") == "haepari.envelope/v1"
        and envelope.get("operation") == "operator.projection"
        and envelope.get("ok") is True
        and isinstance(data, dict)
        and data.get("schema") == "haepari.operator-diagnostic/v1"
    )
    installation_id = None
    if (
        valid
        and isinstance(data.get("installation_id"), str)
        and data["installation_id"]
    ):
        installation_id = data["installation_id"]
    state["probe"] = normalized
    if valid:
        state["reachable"] = True
        state["installation_id"] = installation_id
        state["status"] = (
            "reachable" if installation_id else "installation_id_unobserved"
        )
    else:
        state["reachable"] = False
        state["status"] = "controller_unreachable"
    return state


def haepari_resources_state(
    validated_executable: str | None, repository: Path, timeout_seconds: float
) -> dict[str, Any]:
    state: dict[str, Any] = {
        "status": "executable_unsafe",
        "resources": None,
        "more": None,
        "probe": None,
    }
    if not isinstance(validated_executable, str) or not validated_executable:
        state["probe"] = skipped_probe("executable_unsafe")
        return state
    probe = json_probe(
        [validated_executable, "resources", "list", "--json"],
        repository,
        timeout_seconds,
    )
    normalized = normalized_probe(probe)
    envelope = probe.get("result")
    data = envelope.get("data") if isinstance(envelope, dict) else None
    valid = bool(
        probe["ok"]
        and isinstance(envelope, dict)
        and envelope.get("schema") == "haepari.envelope/v1"
        and envelope.get("operation") == "resources.list"
        and envelope.get("ok") is True
        and isinstance(data, dict)
        and isinstance(data.get("resources"), list)
        and isinstance(data.get("more"), bool)
    )
    if not valid:
        # A failed, malformed, or non-native inventory page is not evidence of
        # an absent registration.
        state["status"] = "inventory_unavailable"
        state["probe"] = normalized
        return state
    resources = []
    for entry in data["resources"]:
        if isinstance(entry, dict) and isinstance(entry.get("resource_id"), str):
            row = {"resource_id": entry["resource_id"]}
            if isinstance(entry.get("kind"), str):
                row["kind"] = entry["kind"]
            config_revision = entry.get("config_revision")
            if isinstance(config_revision, int) and not isinstance(
                config_revision, bool
            ):
                row["config_revision"] = config_revision
            resources.append(row)
    more = data["more"]
    state["resources"] = resources
    state["more"] = more
    state["status"] = "partial" if more is True else "inventoried"
    state["probe"] = normalized
    return state


def haepari_resource_state(
    validated_executable: str | None,
    repository: Path,
    timeout_seconds: float,
    resource_id: str,
    resources_state: dict[str, Any],
    controller_installation_id: str | None,
    cli_installed: bool,
) -> dict[str, Any]:
    state: dict[str, Any] = {
        "id": resource_id,
        "status": "executable_unsafe",
        "ready": None,
        "gaps": None,
        "config_revision": None,
        "installation_id": None,
        "probe": None,
    }
    # Gate exactly as the controller gates itself: a CLI that is not installed
    # and one that failed the safety checks are distinct, probe-free gaps.
    if not cli_installed:
        state["status"] = "executable_missing"
        state["probe"] = skipped_probe("executable_missing")
        return state
    if not isinstance(validated_executable, str) or not validated_executable:
        state["probe"] = skipped_probe("executable_unsafe")
        return state
    inventory_status = resources_state.get("status")
    if inventory_status not in ("inventoried", "partial"):
        # Without a valid inventory, absence cannot be established, so the
        # doctor probe never runs.
        state["status"] = "inventory_unavailable"
        reason = inventory_status if isinstance(inventory_status, str) else "unknown"
        state["probe"] = skipped_probe(reason)
        return state
    inventory = resources_state.get("resources")
    known = bool(
        isinstance(inventory, list)
        and any(
            isinstance(row, dict) and row.get("resource_id") == resource_id
            for row in inventory
        )
    )
    if not known:
        state["status"] = (
            "resource_unknown_partial_inventory"
            if resources_state.get("more") is True
            else "resource_unknown"
        )
        state["probe"] = skipped_probe(state["status"])
        return state
    raw_probe = run_command(
        [validated_executable, "doctor", "--resource", resource_id, "--json"],
        repository,
        timeout_seconds,
    )
    probe = parse_json_probe(raw_probe)
    normalized = normalized_probe(probe)
    envelope = probe.get("result")
    data = envelope.get("data") if isinstance(envelope, dict) else None
    valid_envelope = bool(
        isinstance(envelope, dict)
        and envelope.get("schema") == "haepari.envelope/v1"
        and envelope.get("operation") == "doctor"
        and envelope.get("ok") is True
        and isinstance(data, dict)
        and data.get("schema") == "haepari.doctor/v1"
    )
    # A diagnostic gap makes `doctor --resource` exit 2 while still printing a
    # valid envelope, so exit 0 and 2 both carry readiness.
    acceptable_exit = bool(
        not raw_probe["timed_out"]
        and raw_probe["exit_code"] in (0, 2)
        and not raw_probe["stderr"]
    )
    state["probe"] = normalized
    if not (acceptable_exit and valid_envelope):
        state["status"] = "doctor_unavailable"
        return state
    installation_id = None
    if isinstance(data.get("installation_id"), str) and data["installation_id"]:
        installation_id = data["installation_id"]
    state["installation_id"] = installation_id
    resource_projection = data.get("resource")
    if (
        isinstance(resource_projection, dict)
        and isinstance(resource_projection.get("config_revision"), int)
        and not isinstance(resource_projection["config_revision"], bool)
    ):
        state["config_revision"] = resource_projection["config_revision"]
    if isinstance(data.get("ready"), bool):
        state["ready"] = data["ready"]
    gaps = data.get("gaps")
    if isinstance(gaps, list):
        state["gaps"] = [
            gap["code"]
            for gap in gaps
            if isinstance(gap, dict) and isinstance(gap.get("code"), str)
        ]
    resource_identity = data.get("resource_id")
    if isinstance(resource_projection, dict):
        projected_identity = resource_projection.get("resource_id")
    else:
        projected_identity = None
    if installation_id is None or controller_installation_id is None:
        state["status"] = "installation_id_unobserved"
    elif installation_id != controller_installation_id:
        state["status"] = "installation_id_mismatch"
    elif resource_identity != resource_id or projected_identity != resource_id:
        state["status"] = "resource_identity_mismatch"
    elif state["ready"] is True:
        state["status"] = "ready"
    else:
        state["status"] = "not_ready"
    return state


def inspect_haepari(
    repository: Path,
    timeout_seconds: float,
    *,
    resource_id: str | None = None,
    agent_skill: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tool = inspect_haepari_cli(repository, timeout_seconds)
    if agent_skill is not None:
        tool["agent_skill"] = agent_skill
    controller = haepari_controller_state(tool, repository, timeout_seconds)
    tool["controller"] = controller
    skipped_resources_status = {
        "home_unselected": "controller_home_unselected",
        "executable_missing": "executable_missing",
        "executable_unsafe": "executable_unsafe",
        "controller_unreachable": "controller_unreachable",
    }.get(controller["status"])
    if skipped_resources_status is not None:
        tool["resources"] = {
            "status": skipped_resources_status,
            "resources": None,
            "more": None,
            "probe": skipped_probe(skipped_resources_status),
        }
    else:
        tool["resources"] = haepari_resources_state(
            tool.get("validated_executable"), repository, timeout_seconds
        )
    if resource_id is not None:
        tool["resource"] = haepari_resource_state(
            tool.get("validated_executable"),
            repository,
            timeout_seconds,
            resource_id,
            tool["resources"],
            controller.get("installation_id"),
            bool(tool.get("installed")),
        )
    # The validated path is internal coordination between the CLI inspection
    # and the dependent probes; the public member exposes `executable` and the
    # per-probe statuses instead.
    tool.pop("validated_executable", None)
    return tool


def normalize_mulgae_command_envelope(
    probe: dict[str, Any],
    contract: dict[str, Any] | None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    normalized = normalized_probe(probe)
    if contract is None:
        normalized["error_code"] = "unsupported_native_version"
        return normalized, None
    envelope = probe.get("result")
    if not isinstance(envelope, dict):
        return normalized, None
    schema = envelope.get("schema_version")
    if numbered_schema_at_least(schema, "mulgae-command-result.v", 0):
        normalized["output_schema"] = schema
    if not numbered_schema_at_least(
        schema,
        "mulgae-command-result.v",
        contract["minimum_command_schema"],
    ):
        normalized["error_code"] = "unsupported_output_schema"
        return normalized, None
    return normalized, envelope


def numbered_schema_at_least(value: Any, prefix: str, minimum: int) -> bool:
    if not isinstance(value, str):
        return False
    match = re.fullmatch(rf"{re.escape(prefix)}({CANONICAL_NUMERIC_COMPONENT})", value)
    return bool(
        match
        and canonical_numeric_components_at_least(
            (match.group(1),),
            (minimum,),
        )
    )


def valid_mulgae_reason_code(value: Any) -> bool:
    return (
        isinstance(value, str)
        and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", value) is not None
    )


def mulgae_reason_codes(entries: Any) -> list[str]:
    if not isinstance(entries, list):
        return []
    return [
        entry["code"]
        for entry in entries
        if isinstance(entry, dict) and valid_mulgae_reason_code(entry.get("code"))
    ]


def normalize_mulgae_diagnostic_check(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    status = value.get("status")
    reason_codes = value.get("reason_codes")
    if not isinstance(status, str) or status not in {
        "verified",
        "failed",
        "unverifiable",
        "not_applicable",
    }:
        return None
    if not isinstance(reason_codes, list) or not all(
        valid_mulgae_reason_code(reason) for reason in reason_codes
    ):
        return None
    return {"status": status, "reason_codes": reason_codes}


def normalize_mulgae_readiness(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    state = value.get("state")
    exit_code = value.get("exit_code")
    reason_codes = value.get("reason_codes")
    exits = {"ready": 0, "degraded": 0, "unverified": 4, "unsafe": 8}
    if (
        not isinstance(state, str)
        or type(exit_code) is not int
        or exits.get(state) != exit_code
        or not isinstance(reason_codes, list)
        or bool(reason_codes) != (state != "ready")
        or not all(valid_mulgae_reason_code(reason) for reason in reason_codes)
    ):
        return None
    return {"state": state, "exit_code": exit_code, "reason_codes": reason_codes}


def normalize_mulgae_cli_compatibility(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    status = value.get("status")
    if not isinstance(status, str) or status not in {
        "verified",
        "failed",
        "unverifiable",
        "not_applicable",
    }:
        return None
    fields = (
        "observed_version",
        "eligibility",
        "compatibility",
        "minimum_version",
        "verified_latest",
        "reason_code",
    )
    if not all(isinstance(value.get(field), str) for field in fields):
        return None
    if value["eligibility"] not in {"eligible", "ineligible", "not_evaluated"}:
        return None
    if value["compatibility"] not in {
        "verified",
        "newer_than_verified",
        "below_minimum",
        "malformed",
        "not_observed",
    }:
        return None
    version_pattern = r"(?:|\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)"
    if any(
        re.fullmatch(version_pattern, value[field]) is None
        for field in ("observed_version", "minimum_version", "verified_latest")
    ):
        return None
    if (
        value["reason_code"]
        and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", value["reason_code"]) is None
    ):
        return None
    return {"status": status, **{field: value[field] for field in fields}}


def normalize_mulgae_provider_inventory(
    value: Any,
    compatibility_fields: tuple[str, ...],
) -> list[dict[str, Any]] | None:
    if not isinstance(value, list) or not value or len(value) > 64:
        return None
    inventory: list[dict[str, Any]] = []
    families: set[str] = set()
    for row in value:
        if not isinstance(row, dict):
            return None
        family = row.get("family")
        configured = row.get("configured")
        referenced_by_roles = row.get("referenced_by_roles")
        state = row.get("state")
        reason = row.get("reason")
        binary_available = normalize_mulgae_diagnostic_check(
            row.get("binary_available")
        )
        compatibility = {
            field: normalize_mulgae_cli_compatibility(row.get(field))
            for field in compatibility_fields
        }
        if (
            not isinstance(family, str)
            or re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", family) is None
            or family in families
            or not isinstance(configured, bool)
            or not isinstance(referenced_by_roles, list)
            or len(referenced_by_roles) > 64
            or not all(
                isinstance(role, str)
                and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", role) is not None
                for role in referenced_by_roles
            )
            or len(set(referenced_by_roles)) != len(referenced_by_roles)
            or not isinstance(state, str)
            or not valid_mulgae_reason_code(reason)
            or binary_available is None
            or any(value is None for value in compatibility.values())
        ):
            return None
        families.add(family)
        inventory.append(
            {
                "family": family,
                "configured": configured,
                "referenced_by_roles": referenced_by_roles,
                "state": state
                if state
                in {"eligible", "unavailable", "not_configured", "not_observed"}
                else "not_observed",
                "reason": reason,
                "binary_available": binary_available,
                **compatibility,
            }
        )
    return inventory


def normalize_mulgae_doctor_payload(
    doctor: dict[str, Any], compatibility_fields: tuple[str, ...], process_exit: Any
) -> dict[str, Any] | None:
    raw_config = doctor.get("config")
    if not isinstance(raw_config, dict):
        return None
    config: dict[str, Any] = {}
    for name, allowed in (
        ("status", {"ready", "missing", "invalid", "unsafe", "drifted"}),
        ("locality", {"verified", "rejected", "not_observed", "drifted"}),
        ("provenance_state", {"accepted", "rejected", "not_observed"}),
    ):
        if name in raw_config:
            value = raw_config[name]
            if not isinstance(value, str):
                return None
            if value in allowed:
                config[name] = value
    if "reason_codes" in raw_config:
        reasons = raw_config["reason_codes"]
        if not isinstance(reasons, list):
            return None
        safe_reasons = [code for code in reasons if valid_mulgae_reason_code(code)]
        if not reasons or safe_reasons:
            config["reason_codes"] = safe_reasons

    inventory = normalize_mulgae_provider_inventory(
        doctor.get("provider_inventory"), compatibility_fields
    )
    configured = doctor.get("configured_provider_ids")
    if inventory is None or configured != [
        row["family"] for row in inventory if row["configured"]
    ]:
        return None
    safe: dict[str, Any] = {
        "schema_version": doctor["schema_version"],
        "provider_inventory": inventory,
        "configured_provider_ids": configured,
    }
    if config:
        safe["config"] = config
    for name in ("config_v3", "local_configuration", "provider_identity"):
        check = normalize_mulgae_diagnostic_check(doctor.get(name))
        if check is None:
            return None
        safe[name] = check
    for name in ("readiness", "configured_readiness", "role_route_readiness"):
        readiness = normalize_mulgae_readiness(doctor.get(name))
        if readiness is None:
            return None
        safe[name] = readiness
    if type(process_exit) is not int or safe["readiness"]["exit_code"] != process_exit:
        return None

    if "assignment" in doctor:
        raw_assignment = doctor["assignment"]
        if not isinstance(raw_assignment, dict):
            return None
        assignment = {}
        for name in ("state", "resilience"):
            if name in raw_assignment:
                value = raw_assignment[name]
                if not isinstance(value, str):
                    return None
                if value in {"ready", "unavailable", "not_observed"}:
                    assignment[name] = value
        if assignment:
            safe["assignment"] = assignment

    if "platform_evidence" in doctor:
        platform_evidence = doctor["platform_evidence"]
        if not isinstance(platform_evidence, list):
            return None
        cells = []
        for evidence in platform_evidence:
            if not isinstance(evidence, dict):
                return None
            cell, native = evidence.get("cell"), evidence.get("native")
            if not isinstance(cell, str) or not isinstance(native, bool):
                return None
            if cell in {"darwin-arm64", "darwin-amd64", "linux-amd64", "linux-arm64"}:
                cells.append({"cell": cell, "native": native})
        safe["platform_evidence"] = cells
    return safe


def normalize_mulgae_doctor(
    probe: dict[str, Any], contract: dict[str, Any] | None
) -> dict[str, Any]:
    normalized, envelope = normalize_mulgae_command_envelope(probe, contract)
    if envelope is None or contract is None:
        return normalized
    result = envelope.get("result")
    if isinstance(result, dict):
        normalized["result"] = {}
        normalized["doctor_capability"] = "unsupported"
        doctor = result.get("doctor")
        if isinstance(doctor, dict):
            schema = doctor.get("schema_version")
            if numbered_schema_at_least(schema, "mulgae-doctor-result.v", 0):
                normalized["result_schema"] = schema
            if not numbered_schema_at_least(
                schema, "mulgae-doctor-result.v", contract["minimum_doctor_schema"]
            ):
                return normalized
            safe = normalize_mulgae_doctor_payload(
                doctor,
                contract["provider_compatibility_fields"],
                normalized["exit_code"],
            )
            if safe is None:
                normalized["doctor_capability"] = "invalid"
                return normalized
            normalized["doctor_capability"] = "supported"
            normalized["result"] = {"doctor": safe}
    reason_codes = mulgae_reason_codes(envelope.get("reasons"))
    if reason_codes:
        normalized["reason_codes"] = reason_codes
    return normalized


def mulgae_prerequisite_gaps(
    doctor: dict[str, Any], diagnostic_codes: list[str]
) -> dict[str, list[str]]:
    codes = set(diagnostic_codes)
    codes.update(doctor["readiness"]["reason_codes"])
    for row in doctor["provider_inventory"]:
        codes.add(row["reason"])
        codes.update(row["binary_available"]["reason_codes"])
        codes.add(row["cli_compatible"]["reason_code"])
        codes.add(row["application_compatible"]["reason_code"])
    return {
        family: sorted(allowed & codes)
        for family, allowed in MULGAE_PREREQUISITE_CODES.items()
    }


def mulgae_provider_offline_ready(row: dict[str, Any]) -> bool:
    cli = row["cli_compatible"]
    application = row["application_compatible"]
    return (
        row["state"] == "eligible"
        and row["binary_available"]["status"] == "verified"
        and cli["status"] == "verified"
        and cli["eligibility"] == "eligible"
        and (
            (
                application["status"] == "verified"
                and application["eligibility"] == "eligible"
            )
            or (
                row["family"] != "zcode"
                and application["status"] == "not_applicable"
                and application["eligibility"] == "not_evaluated"
            )
        )
    )


def mulgae_offline_ready(doctor: dict[str, Any], reason_codes: list[str]) -> bool:
    retired = "config_provider_retired"
    configured = [row for row in doctor["provider_inventory"] if row["configured"]]
    return (
        doctor.get("config", {}).get("status") == "ready"
        and doctor["local_configuration"]["status"] == "verified"
        and retired not in reason_codes
        and not any(
            retired in dimension.get("reason_codes", [])
            for dimension in doctor.values()
            if isinstance(dimension, dict)
        )
        and doctor["readiness"]["state"] == "ready"
        and doctor["configured_readiness"]["state"] == "ready"
        and bool(configured)
        and all(mulgae_provider_offline_ready(row) for row in configured)
    )


def inspect_mulgae_installation_prerequisites(
    repository: Path,
    timeout_seconds: float,
    environment_overrides: dict[str, str] | None = None,
) -> dict[str, Any]:
    go_executable = shutil.which("go")
    prerequisite: dict[str, Any] = {
        "go": {
            "installed": go_executable is not None,
            "version": None,
            "supported": False,
            "minimum": "go1.27.1",
        }
    }
    if not go_executable:
        prerequisite["go"]["probe"] = skipped_probe("executable_missing")
        return prerequisite
    probe = json_probe(
        [go_executable, "env", "-json", "GOVERSION", "GOOS", "GOARCH"],
        repository,
        timeout_seconds,
        environment_overrides,
    )
    normalized = normalized_probe(probe)
    result = probe.get("result")
    if isinstance(result, dict):
        version = result.get("GOVERSION")
        safe_result: dict[str, str] = {}
        if isinstance(version, str) and re.fullmatch(
            rf"go{CANONICAL_NUMERIC_COMPONENT}\."
            rf"{CANONICAL_NUMERIC_COMPONENT}(?:\."
            rf"{CANONICAL_NUMERIC_COMPONENT})?(?:[-+][0-9A-Za-z.-]+)?",
            version,
        ):
            prerequisite["go"]["version"] = version
            prerequisite["go"]["supported"] = supported_mulgae_go_version(version)
            safe_result["GOVERSION"] = version
        goos = result.get("GOOS")
        if goos in {
            "aix",
            "android",
            "darwin",
            "dragonfly",
            "freebsd",
            "illumos",
            "ios",
            "js",
            "linux",
            "netbsd",
            "openbsd",
            "plan9",
            "solaris",
            "wasip1",
            "windows",
        }:
            safe_result["GOOS"] = goos
        goarch = result.get("GOARCH")
        if goarch in {
            "386",
            "amd64",
            "arm",
            "arm64",
            "loong64",
            "mips",
            "mips64",
            "mips64le",
            "mipsle",
            "ppc64",
            "ppc64le",
            "riscv64",
            "s390x",
            "wasm",
        }:
            safe_result["GOARCH"] = goarch
        normalized["result"] = safe_result
    prerequisite["go"]["probe"] = normalized
    return prerequisite


def mulgae_configuration_entry(
    repository: Path, relative_path: str, timeout_seconds: float
) -> dict[str, Any]:
    entry = configuration_entry(repository, relative_path, timeout_seconds)
    entry["tracked"] = tracked_by_git(repository, relative_path, timeout_seconds)
    if relative_path == ".mulgae/local.yaml":
        entry["mode"] = None
        if entry["present"]:
            try:
                entry["mode"] = oct(
                    repository.joinpath(relative_path).stat().st_mode & 0o777
                )
            except OSError:
                pass
        entry["mode_0600"] = entry["mode"] == "0o600"
    return entry


def mcp_registration_probe(
    codex_executable: str,
    name: str,
    cwd: Path,
    timeout_seconds: float,
    environment_overrides: dict[str, str] | None = None,
) -> dict[str, Any]:
    started_at = time.monotonic()
    raw = run_command(
        [codex_executable, "mcp", "get", name, "--json"],
        cwd,
        timeout_seconds,
        environment_overrides,
    )
    probe = parse_json_probe(raw)
    probe["response_invalid"] = bool(
        raw["ok"] and probe.get("error_code") == "invalid_json"
    )
    if probe["ok"] or probe["response_invalid"]:
        return probe
    if probe["timed_out"]:
        probe["presence"] = "unverifiable"
        return probe

    remaining_seconds = timeout_seconds - (time.monotonic() - started_at)
    if remaining_seconds <= 0:
        probe["presence"] = "unverifiable"
        return probe

    list_probe = json_probe(
        [codex_executable, "mcp", "list", "--json"],
        cwd,
        remaining_seconds,
        environment_overrides,
    )
    registrations = list_probe.get("result")
    if not list_probe["ok"] or not isinstance(registrations, list):
        probe["presence"] = "unverifiable"
        return probe

    names: list[str] = []
    for registration in registrations:
        if not isinstance(registration, dict):
            probe["presence"] = "unverifiable"
            return probe
        registered_name = registration.get("name")
        if not isinstance(registered_name, str) or not registered_name:
            probe["presence"] = "unverifiable"
            return probe
        names.append(registered_name)
    if len(names) != len(set(names)):
        probe["presence"] = "unverifiable"
        return probe
    probe["presence"] = "present" if name in names else "missing"
    return probe


def resolve_mcp_command(command: Any) -> Path | None:
    if not isinstance(command, str) or not command:
        return None
    candidate = Path(command).expanduser()
    if (
        candidate.is_absolute()
        and candidate.is_file()
        and os.access(candidate, os.X_OK)
    ):
        return candidate.resolve()
    if not candidate.is_absolute():
        discovered = shutil.which(command)
        if discovered:
            return Path(discovered).resolve()
    return None


def missing_mcp_scope(reason: str = "registration_not_found") -> dict[str, Any]:
    return {"status": "missing", "reason": reason}


def failed_mcp_scope(probe: dict[str, Any]) -> dict[str, Any]:
    if probe.get("presence") == "missing":
        return missing_mcp_scope()
    return {
        "status": "degraded",
        "reason": (
            "registration_probe_timed_out"
            if probe["timed_out"]
            else "registration_probe_failed"
        ),
    }


def classify_mulgae_mcp_scope(
    probe: dict[str, Any],
    mulgae_executable: str | None,
    repository: Path,
    scope: str,
) -> dict[str, Any]:
    if not probe["ok"]:
        return failed_mcp_scope(probe)
    result = probe.get("result")
    transport = result.get("transport") if isinstance(result, dict) else None
    if not isinstance(result, dict) or not isinstance(transport, dict):
        return {"status": "degraded", "reason": "invalid_registration_result"}

    if "required" not in result:
        required = None
        required_verification = "unverifiable"
        required_output_capability = "not_reported"
        compatibility_reason = "required_unverifiable"
    elif isinstance(result["required"], bool):
        required = result["required"]
        required_verification = "verified" if required else "mismatch"
        required_output_capability = "reported"
        compatibility_reason = None
    else:
        return {
            "status": "degraded",
            "reason": "invalid_registration_result",
            "required_output_capability": "invalid",
        }

    resolved_command = resolve_mcp_command(transport.get("command"))
    args = transport.get("args")
    arguments_match = False
    repository_bound = scope == "global"
    if isinstance(args, list) and all(isinstance(argument, str) for argument in args):
        if scope == "global":
            arguments_match = args == ["mcp"]
        elif len(args) == 3 and args[:2] == ["mcp", "--project-root"]:
            try:
                repository_bound = Path(args[2]).expanduser().resolve() == repository
            except OSError:
                repository_bound = False
            arguments_match = repository_bound

    raw_cwd = transport.get("cwd", result.get("cwd"))
    if scope == "global":
        cwd_bound = raw_cwd in {None, ""}
    else:
        try:
            cwd_bound = (
                isinstance(raw_cwd, str)
                and Path(raw_cwd).expanduser().resolve() == repository
            )
        except OSError:
            cwd_bound = False
    startup_timeout = result.get("startup_timeout_sec")
    tool_timeout = result.get("tool_timeout_sec")
    binary_matches = bool(
        resolved_command
        and mulgae_executable
        and resolved_command == Path(mulgae_executable).resolve()
    )
    registration = {
        "status": "degraded",
        "enabled": result.get("enabled") is True,
        "stdio": transport.get("type") == "stdio",
        "repository_bound": repository_bound,
        "arguments_match": arguments_match,
        "cwd_bound": cwd_bound,
        "required": required,
        "required_verification": required_verification,
        "required_output_capability": required_output_capability,
        "compatibility_reason": compatibility_reason,
        "command_resolvable": resolved_command is not None,
        "binary_matches_selected": binary_matches,
        "startup_timeout_sec": startup_timeout,
        "tool_timeout_sec": tool_timeout,
    }
    if (
        registration["enabled"]
        and registration["stdio"]
        and arguments_match
        and cwd_bound
        and required_verification in {"verified", "unverifiable"}
        and binary_matches
        and finite_number(startup_timeout)
        and startup_timeout >= 30
        and finite_number(tool_timeout)
        and tool_timeout >= MULGAE_MCP_TOOL_TIMEOUT_SEC
    ):
        registration["status"] = "configured"
    else:
        registration["reason"] = "registration_mismatch"
    return registration


def mcp_recommendation(global_status: str, local_present: bool) -> str:
    if local_present:
        if global_status == "configured":
            return "confirm_or_remove_local_registration"
        return "confirm_local_intent_or_migrate_to_global"
    if global_status == "configured":
        return "none"
    return "continue_with_dev_setup_global"


def effective_mcp_registration(
    global_registration: dict[str, Any],
    local_registration: dict[str, Any],
    local_symlinked: bool,
    effective_probe: dict[str, Any],
) -> tuple[str, str, str | None]:
    if local_symlinked:
        return "unverifiable", "unverifiable", "project_configuration_symlinked"
    selected_scope = (
        "local"
        if local_registration["status"] != "missing"
        else "global"
        if global_registration["status"] != "missing"
        else "none"
    )
    if selected_scope == "none":
        if effective_probe.get("presence") == "missing":
            return "missing", "none", "registration_not_found"
        if not effective_probe["ok"]:
            return "degraded", "unverifiable", "effective_registration_probe_failed"
        return "degraded", "unverifiable", "unexpected_effective_registration"

    selected = local_registration if selected_scope == "local" else global_registration
    if selected["status"] != "configured":
        return selected["status"], selected_scope, selected.get("reason")
    if not effective_probe["ok"] or effective_probe.get("result") != selected.get(
        "_result"
    ):
        return "degraded", selected_scope, "effective_registration_mismatch"
    return selected["status"], selected_scope, selected.get("reason")


def assess_requested_mcp_scope(
    registration: dict[str, Any], requested_scope: str
) -> dict[str, Any]:
    effective_scope = registration["effective_scope"]
    if requested_scope == "none":
        return {"status": "not_requested", "effective_scope": effective_scope}
    if effective_scope == "unverifiable":
        status = "unverifiable"
    elif effective_scope != requested_scope:
        status = "scope_mismatch"
    elif registration["status"] == "configured":
        status = "ready"
    else:
        status = "registration_degraded"
    return {
        "status": status,
        "requested_scope": requested_scope,
        "effective_scope": effective_scope,
    }


def inspect_mulgae_mcp(
    repository: Path, mulgae_executable: str | None, timeout_seconds: float
) -> dict[str, Any]:
    project_config_present, project_config_symlinked = safe_managed_file_state(
        repository / ".codex" / "config.toml", repository
    )
    registration: dict[str, Any] = {
        "status": "missing",
        "preferred_scope": "global",
        "effective_scope": "none",
        "local_confirmation_required": None,
        "codex_version": None,
    }
    codex_executable = shutil.which("codex")
    if not codex_executable:
        registration.update(
            {
                "status": "unavailable",
                "effective_scope": "unverifiable",
                "reason": "codex_executable_missing",
                "global": {"status": "unavailable"},
                "local": {
                    "status": "unverifiable"
                    if project_config_symlinked
                    else "unavailable",
                    "project_config_present": project_config_present,
                    "project_config_symlinked": project_config_symlinked,
                },
            }
        )
        return registration
    version_probe = run_command(
        [codex_executable, "--version"], repository, timeout_seconds
    )
    if version_probe["ok"]:
        registration["codex_version"] = codex_version_from_output(
            version_probe["stdout"]
        )
    neutral_cwd = Path(repository.anchor)
    global_probe = mcp_registration_probe(
        codex_executable, "mulgae", neutral_cwd, timeout_seconds
    )
    global_registration = classify_mulgae_mcp_scope(
        global_probe, mulgae_executable, repository, "global"
    )
    if global_probe["ok"]:
        global_registration["_result"] = global_probe.get("result")

    if project_config_symlinked:
        local_registration = {
            "status": "unverifiable",
            "reason": "project_configuration_symlinked",
        }
    elif not project_config_present:
        local_registration = missing_mcp_scope("project_configuration_missing")
    else:
        local_probe = mcp_registration_probe(
            codex_executable,
            "mulgae",
            neutral_cwd,
            timeout_seconds,
            {"CODEX_HOME": str(repository / ".codex")},
        )
        local_registration = classify_mulgae_mcp_scope(
            local_probe, mulgae_executable, repository, "local"
        )
        if local_probe["ok"]:
            local_registration["_result"] = local_probe.get("result")
    local_registration.update(
        {
            "project_config_present": project_config_present,
            "project_config_symlinked": project_config_symlinked,
        }
    )

    effective_probe = mcp_registration_probe(
        codex_executable, "mulgae", repository, timeout_seconds
    )
    status, effective_scope, reason = effective_mcp_registration(
        global_registration,
        local_registration,
        project_config_symlinked,
        effective_probe,
    )
    global_registration.pop("_result", None)
    local_registration.pop("_result", None)
    local_confirmable = (
        None if project_config_symlinked else local_registration["status"] != "missing"
    )
    registration.update(
        {
            "status": status,
            "effective_scope": effective_scope,
            "local_confirmation_required": local_confirmable,
            "global": global_registration,
            "local": local_registration,
            "recommendation": (
                "resolve_symlinked_local_configuration"
                if project_config_symlinked
                else mcp_recommendation(
                    global_registration["status"],
                    bool(local_confirmable),
                )
            ),
        }
    )
    if reason:
        registration["reason"] = reason
    return registration


def inspect_mulgae(
    repository: Path,
    timeout_seconds: float,
    require_mcp: bool = False,
    expected_mcp_scope: str | None = None,
    agent_skill: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tool = base_tool("mulgae")
    tool["version_supported"] = False
    tool["platform"] = {
        "system": platform.system(),
        "machine": platform.machine(),
        "supported": platform.system() == "Darwin"
        and platform.machine() in {"arm64", "aarch64"},
    }
    tool["agent_skill"] = (
        agent_skill
        if agent_skill is not None
        else inspect_agent_skill("use-mulgae", MULGAE_SKILL_FILES)
    )
    tool["configuration"] = [
        mulgae_configuration_entry(repository, ".mulgae/config.yaml", timeout_seconds),
        mulgae_configuration_entry(repository, ".mulgae/local.yaml", timeout_seconds),
        configuration_entry(
            repository,
            ".mulgae/runtime/",
            timeout_seconds,
            ".mulgae/runtime/example",
        ),
        configuration_entry(repository, ".codex/config.toml", timeout_seconds),
    ]
    tool["mcp_registration"] = inspect_mulgae_mcp(
        repository, tool["executable"], timeout_seconds
    )
    unavailable_check = {"status": "not_applicable", "reason_codes": []}
    unavailable_readiness = {
        "state": "unverified",
        "exit_code": 4,
        "reason_codes": ["doctor_contract_not_observed"],
    }
    tool["provider_inventory"] = []
    tool["mcp_required_for_status"] = require_mcp
    tool["health"] = {
        "mulgae_cli_compatibility": (
            "unavailable" if not tool["installed"] else "unverifiable"
        ),
        "doctor_contract": "not_observed",
        "config_v3": unavailable_check.copy(),
        "local_configuration": unavailable_check.copy(),
        "provider_identity": unavailable_check.copy(),
        "configured_readiness": unavailable_readiness.copy(),
        "role_route_readiness": unavailable_readiness.copy(),
        "mcp_registration": tool["mcp_registration"]["status"],
    }
    if not tool["installed"]:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["doctor"] = skipped_probe("executable_missing")
        return tool
    version_probe = json_probe(
        [tool["executable"], "version", "--json"], repository, timeout_seconds
    )
    tool["probes"]["version"] = normalized_probe(version_probe)
    tool["version"] = version_from_probe(version_probe)
    mulgae_contract = mulgae_native_contract(tool["version"])
    tool["version_supported"] = mulgae_contract is not None
    unavailable_readiness["reason_codes"] = [
        "doctor_contract_not_observed"
        if not version_probe["ok"] or mulgae_contract
        else "unsupported_native_version"
    ]
    tool["health"]["configured_readiness"] = unavailable_readiness.copy()
    tool["health"]["role_route_readiness"] = unavailable_readiness.copy()
    project_config, local_config = tool["configuration"][:2]
    unsafe_configuration = any(
        entry["symlinked"] for entry in (project_config, local_config)
    )
    missing_configuration = not all(
        entry["present"] for entry in (project_config, local_config)
    )
    if unsafe_configuration or missing_configuration:
        tool["probes"]["doctor"] = skipped_probe(
            "configuration_symlinked"
            if unsafe_configuration
            else "configuration_missing"
        )
        tool["health"]["mulgae_cli_compatibility"] = (
            "compatible"
            if version_probe["ok"]
            and tool["version_supported"]
            and tool["platform"]["supported"]
            else "incompatible"
        )
        both_missing = not project_config["present"] and not local_config["present"]
        tool["status"] = (
            "installed"
            if both_missing
            and not unsafe_configuration
            and tool["health"]["mulgae_cli_compatibility"] == "compatible"
            else "degraded"
        )
        return tool
    if not version_probe["ok"]:
        tool["probes"]["doctor"] = skipped_probe("version_probe_failed")
        tool["health"]["mulgae_cli_compatibility"] = "incompatible"
        tool["status"] = "degraded"
        return tool
    doctor_probe = json_probe(
        [tool["executable"], "doctor", "--output", "json"],
        repository,
        timeout_seconds,
    )
    normalized_doctor = normalize_mulgae_doctor(doctor_probe, mulgae_contract)
    tool["probes"]["doctor"] = normalized_doctor

    both_missing = not project_config["present"] and not local_config["present"]
    doctor_result = normalized_doctor.get("result")
    doctor_payload = (
        doctor_result.get("doctor") if isinstance(doctor_result, dict) else None
    )
    mulgae_cli_compatible = (
        version_probe["ok"]
        and tool["version_supported"]
        and tool["platform"]["supported"]
    )
    health = tool["health"]
    health["mulgae_cli_compatibility"] = (
        "compatible" if mulgae_cli_compatible else "incompatible"
    )
    doctor_supported = normalized_doctor.get("doctor_capability") == "supported"
    doctor_command_ok = normalized_doctor["ok"]
    doctor_capability = normalized_doctor.get("doctor_capability")
    command_error = normalized_doctor.get("error_code")
    if command_error in {"unsupported_native_version", "unsupported_output_schema"}:
        health["doctor_contract"] = "not_observed"
    elif doctor_capability in {"supported", "unsupported", "invalid"}:
        health["doctor_contract"] = doctor_capability
    else:
        health["doctor_contract"] = "not_observed"
    offline_ready = False
    if doctor_supported and isinstance(doctor_payload, dict):
        diagnostic_codes = mulgae_reason_codes(
            doctor_probe["result"]["result"]["doctor"].get("diagnostics")
        )
        gaps = mulgae_prerequisite_gaps(doctor_payload, diagnostic_codes)
        health["prerequisite_gaps"] = gaps
        if gaps["herdr_zcode"]:
            health["prerequisite_continuations"] = {
                "herdr_zcode": {
                    "skill": "aquarium:dev-setup-global",
                    "component": "herdr-zcode",
                }
            }
        offline_ready = mulgae_offline_ready(
            doctor_payload, diagnostic_codes + normalized_doctor.get("reason_codes", [])
        )
        for name in (
            "config_v3",
            "local_configuration",
            "provider_identity",
            "configured_readiness",
            "role_route_readiness",
        ):
            value = doctor_payload.get(name)
            if isinstance(value, dict):
                health[name] = value
        inventory = doctor_payload.get("provider_inventory")
        if isinstance(inventory, list):
            tool["provider_inventory"] = inventory
    else:
        if command_error in {"unsupported_native_version", "unsupported_output_schema"}:
            capability_reason = command_error
        elif health["doctor_contract"] == "invalid":
            capability_reason = "doctor_contract_invalid"
        elif health["doctor_contract"] == "unsupported":
            capability_reason = "doctor_contract_unsupported"
        else:
            capability_reason = "doctor_contract_not_observed"
        unsupported = {
            "status": "unverifiable",
            "reason_codes": [capability_reason],
        }
        health["config_v3"] = unsupported.copy()
        health["local_configuration"] = unsupported.copy()
        health["provider_identity"] = unsupported.copy()
        unsupported_readiness = {
            "state": "unverified",
            "exit_code": 4,
            "reason_codes": [capability_reason],
        }
        health["configured_readiness"] = unsupported_readiness.copy()
        health["role_route_readiness"] = unsupported_readiness.copy()

    mcp_status = tool["mcp_registration"]["status"]
    mcp_blocks = (expected_mcp_scope != "none" and mcp_status == "degraded") or (
        require_mcp and mcp_status != "configured"
    )
    if (
        mulgae_cli_compatible
        and doctor_supported
        and doctor_command_ok
        and offline_ready
        and not mcp_blocks
    ):
        tool["status"] = "configured"
    elif (
        both_missing
        and mulgae_cli_compatible
        and doctor_supported
        and doctor_command_ok
        and not mcp_blocks
    ):
        tool["status"] = "installed"
    else:
        tool["status"] = "degraded"
    return tool


def inspect_sorage(
    repository: Path,
    timeout_seconds: float,
    include_readiness: bool = False,
    agent_skill: dict[str, Any] | None = None,
    upgrade_preflight_complete: bool = False,
) -> dict[str, Any]:
    tool = base_tool("sorage")
    tool["version_supported"] = False
    tool["platform"] = {
        "system": platform.system(),
        "machine": platform.machine(),
        "supported": platform.system() == "Darwin"
        and platform.machine() in {"arm64", "aarch64"},
    }
    tool["agent_skill"] = (
        agent_skill
        if agent_skill is not None
        else inspect_agent_skill("use-sorage", SORAGE_SKILL_FILES)
    )
    tool["mcp_registration"] = inspect_sorage_mcp(
        repository, tool["executable"], timeout_seconds
    )
    configuration = configuration_entry(
        repository,
        ".sorage/",
        timeout_seconds,
        ignored=ignored_by_root_gitignore(repository, ".sorage/", timeout_seconds),
    )
    configuration["tracked"] = tracked_under_git(repository, ".sorage", timeout_seconds)
    configuration["unignored"] = untracked_under_git(
        repository, ".sorage", timeout_seconds
    )
    configuration["tree_symlinked"] = managed_directory_tree_symlinked(
        repository / ".sorage", repository
    )
    tool["configuration"] = [configuration]
    tool["initialization_status"] = "not_applicable"
    tool["project_registration"] = {
        "status": "not_applicable",
        "project_slug": None,
        "project_status": None,
        "binding_kind": None,
    }
    tool["readiness_status"] = "not_applicable"
    if not tool["installed"]:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["doctor"] = skipped_probe("executable_missing")
        tool["probes"]["project_resolve"] = skipped_probe("executable_missing")
        return tool

    version_probe = json_probe(
        [tool["executable"], "version", "--json"],
        repository,
        timeout_seconds,
        error_json_on_stderr=True,
    )
    tool["probes"]["version"] = normalize_sorage_version(version_probe)
    version_result = version_probe.get("result")
    tool["version"] = (
        version_from_probe(version_probe)
        if isinstance(version_result, dict) and version_result.get("name") == "sorage"
        else None
    )
    tool["version_supported"] = supported_sorage_version(tool["version"])
    compatible = bool(
        version_probe["ok"]
        and tool["probes"]["version"]["contract_valid"]
        and tool["version_supported"]
        and tool["platform"]["supported"]
    )
    if not compatible:
        tool["probes"]["doctor"] = skipped_probe("unsupported_runtime")
        tool["probes"]["project_resolve"] = skipped_probe("unsupported_runtime")
        tool["status"] = "degraded"
        tool["readiness_status"] = "degraded"
        return tool

    if not include_readiness:
        tool["probes"]["doctor"] = skipped_probe("not_requested")
        tool["probes"]["project_resolve"] = skipped_probe("not_requested")
        tool["initialization_status"] = "not_inspected"
        tool["project_registration"]["status"] = "not_inspected"
        tool["readiness_status"] = "not_inspected"
        return tool

    preflight_probe, upgrade_state = sorage_preflight(
        tool["executable"], repository, timeout_seconds
    )
    tool["probes"]["preflight"] = preflight_probe
    reason = sorage_upgrade_skip_reason(upgrade_state, upgrade_preflight_complete)
    if reason is not None:
        tool["probes"]["doctor"] = skipped_probe(reason)
        tool["probes"]["project_resolve"] = skipped_probe(reason)
        tool["initialization_status"] = "not_inspected"
        tool["project_registration"]["status"] = "not_inspected"
        tool["readiness_status"] = "not_inspected"
        if upgrade_state == "fresh":
            tool["initialization_status"] = "not_initialized"
            tool["readiness_status"] = "initialization_required"
            tool["status"] = "installed"
        elif upgrade_state in {"unsupported", "unverifiable"}:
            tool["status"] = "degraded"
        return tool

    doctor_probe = json_probe(
        [tool["executable"], "doctor", "--json"],
        repository,
        timeout_seconds,
        error_json_on_stderr=True,
    )
    normalized_doctor, initialized, blocking_count = normalize_sorage_doctor(
        doctor_probe
    )
    tool["probes"]["doctor"] = normalized_doctor
    if initialized is False:
        tool["initialization_status"] = "not_initialized"
        tool["probes"]["project_resolve"] = skipped_probe("not_initialized")
        tool["project_registration"]["status"] = "not_inspected"
        tool["status"] = "installed"
        tool["readiness_status"] = "initialization_required"
        return tool
    if initialized is not True or blocking_count is None:
        tool["initialization_status"] = "unverifiable"
        tool["probes"]["project_resolve"] = skipped_probe("initialization_unverifiable")
        tool["project_registration"]["status"] = "not_inspected"
        tool["status"] = "degraded"
        tool["readiness_status"] = "degraded"
        return tool

    tool["initialization_status"] = "initialized"
    if blocking_count:
        tool["probes"]["project_resolve"] = skipped_probe("doctor_blocking")
        tool["project_registration"]["status"] = "not_inspected"
        tool["status"] = "degraded"
        tool["readiness_status"] = "degraded"
        return tool

    resolution_probe = json_probe(
        [
            tool["executable"],
            "project",
            "resolve",
            "--path",
            str(repository),
            "--json",
        ],
        repository,
        timeout_seconds,
        error_json_on_stderr=True,
    )
    normalized_resolution, resolution = normalize_sorage_project_resolution(
        resolution_probe
    )
    tool["probes"]["project_resolve"] = normalized_resolution
    if resolution is None:
        tool["project_registration"]["status"] = "unverifiable"
        if normalized_resolution.get("contract_valid"):
            tool["status"] = "installed"
            tool["readiness_status"] = "resolution_error"
        else:
            tool["status"] = "degraded"
            tool["readiness_status"] = "degraded"
        return tool
    if resolution["kind"] == "unregistered_workspace":
        tool["project_registration"]["status"] = "unregistered"
        tool["status"] = "installed"
        tool["readiness_status"] = "registration_required"
        return tool

    tool["project_registration"] = {
        "status": "registered",
        "project_slug": resolution["project_slug"],
        "project_status": resolution["project_status"],
        "binding_kind": resolution["binding_kind"],
    }
    ready = bool(
        resolution["project_status"] == "active"
        and resolution["binding_kind"] == "git_repository"
        and agent_skill_ready(tool["agent_skill"])
        and configuration["ignored"]
        and not configuration["tracked"]
        and not configuration["unignored"]
        and not configuration["symlinked"]
        and not configuration["tree_symlinked"]
    )
    tool["status"] = "configured" if ready else "installed"
    tool["readiness_status"] = "ready" if ready else "degraded"
    return tool


def classify_gaori_mcp_scope(
    probe: dict[str, Any],
    gaori_executable: str | None,
    repository: Path,
    scope: str,
) -> dict[str, Any]:
    if not probe["ok"]:
        return failed_mcp_scope(probe)
    result = probe.get("result")
    transport = result.get("transport") if isinstance(result, dict) else None
    if not isinstance(result, dict) or not isinstance(transport, dict):
        return {"status": "degraded", "reason": "invalid_registration_result"}

    args = transport.get("args")
    repository_bound = scope == "global"
    arguments_match = False
    if isinstance(args, list) and all(isinstance(argument, str) for argument in args):
        if scope == "global":
            arguments_match = args == ["mcp"]
        elif len(args) == 3 and args[0] == "--repo" and args[2] == "mcp":
            try:
                repository_bound = Path(args[1]).expanduser().resolve() == repository
            except OSError:
                repository_bound = False
            arguments_match = repository_bound
    raw_cwd = transport.get("cwd", result.get("cwd"))
    cwd_unbound = raw_cwd in {None, ""}
    resolved_command = resolve_mcp_command(transport.get("command"))
    tool_timeout = result.get("tool_timeout_sec")
    binary_matches = bool(
        resolved_command
        and gaori_executable
        and resolved_command == Path(gaori_executable).resolve()
    )
    registration = {
        "status": "degraded",
        "enabled": result.get("enabled") is True,
        "stdio": transport.get("type") == "stdio",
        "repository_bound": repository_bound,
        "arguments_match": arguments_match,
        "cwd_unbound": cwd_unbound,
        "command_resolvable": resolved_command is not None,
        "binary_matches_selected": binary_matches,
        "tool_timeout_sec": tool_timeout,
    }
    if (
        registration["enabled"]
        and registration["stdio"]
        and arguments_match
        and cwd_unbound
        and binary_matches
        and (tool_timeout is None or (finite_number(tool_timeout) and tool_timeout > 0))
    ):
        registration["status"] = "configured"
    else:
        registration["reason"] = "registration_mismatch"
    return registration


def classify_sorage_mcp_scope(
    probe: dict[str, Any], executable: str | None, repository: Path, scope: str
) -> dict[str, Any]:
    if not probe["ok"]:
        return failed_mcp_scope(probe)
    result = probe.get("result")
    transport = result.get("transport") if isinstance(result, dict) else None
    if not isinstance(transport, dict):
        return {"status": "degraded", "reason": "invalid_registration_result"}
    command = resolve_mcp_command(transport.get("command"))
    env = transport.get("env", {})
    if env is None:
        env = {}
    if not isinstance(env, dict):
        return {"status": "degraded", "reason": "invalid_registration_result"}
    # A custom CLI home needs an explicit matching server environment.
    # Default registration remains configuration evidence, not live attachment proof.
    try:
        expected_home = Path(
            os.environ.get("SORAGE_HOME") or Path.home() / ".sorage"
        ).expanduser()
        raw_home = env.get("SORAGE_HOME")
        home_matches = (
            (repository / expected_home).resolve()
            == (Path.home() / ".sorage").resolve()
            if raw_home is None
            else (
                isinstance(raw_home, str)
                and Path(raw_home).is_absolute()
                and Path(raw_home).resolve() == (repository / expected_home).resolve()
            )
        )
    except (OSError, RuntimeError, ValueError):
        home_matches = False
    timeout = result.get("tool_timeout_sec")
    valid = (
        result.get("enabled") is True
        and transport.get("type") == "stdio"
        and transport.get("args") == ["mcp"]
        and command is not None
        and executable is not None
        and command == Path(executable).resolve()
        and home_matches is not False
        and (timeout is None or (finite_number(timeout) and timeout > 0))
    )
    return {
        "status": "configured" if valid else "degraded",
        "installation_matches_selected": home_matches,
        **({} if valid else {"reason": "registration_mismatch"}),
    }


def inspect_global_mcp_scope(
    name: str,
    executable: str | None,
    root: Path,
    timeout_seconds: float,
) -> dict[str, Any]:
    codex_executable = shutil.which("codex")
    if not codex_executable:
        return {"status": "unavailable", "reason": "codex_executable_missing"}
    classifiers = {
        "mulgae": classify_mulgae_mcp_scope,
        "gaori": classify_gaori_mcp_scope,
        "sorage": classify_sorage_mcp_scope,
    }
    classifier = classifiers.get(name)
    if classifier is None:
        raise ValueError(f"unsupported global MCP component: {name}")
    probe = mcp_registration_probe(
        codex_executable, name, Path(root.anchor), timeout_seconds
    )
    return classifier(probe, executable, root, "global")


def inspect_scoped_mcp(
    name: str,
    classifier: Any,
    repository: Path,
    executable: str | None,
    timeout_seconds: float,
) -> dict[str, Any]:
    project_config_present, project_config_symlinked = safe_managed_file_state(
        repository / ".codex" / "config.toml", repository
    )
    registration: dict[str, Any] = {
        "status": "missing",
        "preferred_scope": "global",
        "effective_scope": "none",
        "local_confirmation_required": None,
    }
    codex_executable = shutil.which("codex")
    if not codex_executable:
        registration.update(
            {
                "status": "unavailable",
                "effective_scope": "unverifiable",
                "reason": "codex_executable_missing",
                "global": {"status": "unavailable"},
                "local": {
                    "status": "unverifiable"
                    if project_config_symlinked
                    else "unavailable",
                    "project_config_present": project_config_present,
                    "project_config_symlinked": project_config_symlinked,
                },
            }
        )
        return registration

    neutral_cwd = Path(repository.anchor)
    global_probe = mcp_registration_probe(
        codex_executable, name, neutral_cwd, timeout_seconds
    )
    global_registration = classifier(global_probe, executable, repository, "global")
    if global_probe["ok"]:
        global_registration["_result"] = global_probe.get("result")

    if project_config_symlinked:
        local_registration = {
            "status": "unverifiable",
            "reason": "project_configuration_symlinked",
        }
    elif not project_config_present:
        local_registration = missing_mcp_scope("project_configuration_missing")
    else:
        local_probe = mcp_registration_probe(
            codex_executable,
            name,
            neutral_cwd,
            timeout_seconds,
            {"CODEX_HOME": str(repository / ".codex")},
        )
        local_registration = classifier(local_probe, executable, repository, "local")
        if local_probe["ok"]:
            local_registration["_result"] = local_probe.get("result")
    local_registration.update(
        {
            "project_config_present": project_config_present,
            "project_config_symlinked": project_config_symlinked,
        }
    )

    effective_probe = mcp_registration_probe(
        codex_executable, name, repository, timeout_seconds
    )
    status, effective_scope, reason = effective_mcp_registration(
        global_registration,
        local_registration,
        project_config_symlinked,
        effective_probe,
    )
    global_registration.pop("_result", None)
    local_registration.pop("_result", None)
    local_confirmable = (
        None if project_config_symlinked else local_registration["status"] != "missing"
    )
    registration.update(
        {
            "status": status,
            "effective_scope": effective_scope,
            "local_confirmation_required": local_confirmable,
            "global": global_registration,
            "local": local_registration,
            "recommendation": (
                "resolve_symlinked_local_configuration"
                if project_config_symlinked
                else mcp_recommendation(
                    global_registration["status"],
                    bool(local_confirmable),
                )
            ),
        }
    )
    if reason:
        registration["reason"] = reason
    return registration


def inspect_gaori_mcp(
    repository: Path, executable: str | None, timeout_seconds: float
) -> dict[str, Any]:
    return inspect_scoped_mcp(
        "gaori", classify_gaori_mcp_scope, repository, executable, timeout_seconds
    )


def inspect_sorage_mcp(
    repository: Path, executable: str | None, timeout_seconds: float
) -> dict[str, Any]:
    return inspect_scoped_mcp(
        "sorage", classify_sorage_mcp_scope, repository, executable, timeout_seconds
    )


def inspect_gaori(
    repository: Path,
    timeout_seconds: float,
    agent_skill: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tool = base_tool("gaori")
    tool["version_supported"] = False
    tool["agent_skill"] = (
        agent_skill
        if agent_skill is not None
        else inspect_agent_skill("use-gaori", GAORI_SKILL_FILES)
    )
    tool["configuration"] = [
        configuration_entry(repository, ".gaori/tester.yaml", timeout_seconds),
        configuration_entry(
            repository,
            ".gaori/tester/rules/",
            timeout_seconds,
            ".gaori/tester/rules/example.yaml",
        ),
        configuration_entry(repository, ".gaori/toolchain.yaml", timeout_seconds),
        configuration_entry(repository, ".codex/config.toml", timeout_seconds),
    ]
    tool["configuration"][1]["tree_symlinked"] = managed_directory_tree_symlinked(
        repository / ".gaori/tester/rules", repository
    )
    tool["mcp_registration"] = inspect_gaori_mcp(
        repository, tool["executable"], timeout_seconds
    )
    if not tool["installed"]:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["config_check"] = skipped_probe("executable_missing")
        return tool
    version_probe = json_probe(
        [tool["executable"], "version", "--json"], repository, timeout_seconds
    )
    tool["probes"]["version"] = normalized_probe(version_probe)
    tool["version"] = version_from_probe(version_probe)
    tool["version_supported"] = supported_gaori_version(tool["version"])
    if not version_probe["ok"] or not tool["version_supported"]:
        tool["status"] = "degraded"
    if (
        any(entry["symlinked"] for entry in tool["configuration"][:3])
        or tool["configuration"][1]["tree_symlinked"]
    ):
        tool["probes"]["config_check"] = skipped_probe("configuration_symlinked")
        tool["status"] = "degraded"
        return tool
    if not tool["configuration"][0]["present"]:
        tool["probes"]["config_check"] = skipped_probe("configuration_missing")
        return tool
    config_probe = json_probe(
        [tool["executable"], "--json", "config", "check"],
        repository,
        timeout_seconds,
    )
    tool["probes"]["config_check"] = normalized_probe(config_probe)
    tool["status"] = (
        "configured"
        if version_probe["ok"] and tool["version_supported"] and config_probe["ok"]
        else "degraded"
    )
    return tool


def skill_roots() -> list[Path]:
    candidates: list[Path] = []
    codex_home = os.environ.get("CODEX_HOME")
    if codex_home:
        try:
            candidates.append(Path(codex_home).expanduser().joinpath("skills"))
        except (OSError, ValueError, RuntimeError):
            pass
    candidates.extend(
        [Path.home().joinpath(".codex/skills"), Path.home().joinpath(".agents/skills")]
    )
    roots: list[Path] = []
    for candidate in candidates:
        lexical = candidate if candidate.is_absolute() else Path.cwd() / candidate
        if lexical not in roots:
            roots.append(lexical)
    return roots


def humanizer_skill_roots() -> tuple[Path, ...]:
    return tuple(
        dict.fromkeys((effective_codex_skill_root(), Path.home() / ".agents/skills"))
    )


def effective_codex_skill_root() -> Path:
    codex_home = os.environ.get("CODEX_HOME")
    root = Path(codex_home).expanduser() if codex_home else Path.home() / ".codex"
    return (root if root.is_absolute() else Path.cwd() / root) / "skills"


def humanizer_expected_target() -> Path:
    shared = Path.home() / ".agents/skills/humanizer"
    active = effective_codex_skill_root() / "humanizer"
    if (active.exists() or active.is_symlink()) and not (
        shared.exists() or shared.is_symlink()
    ):
        return active
    return shared


def frontmatter_name(skill_path: Path) -> str | None:
    try:
        content = skill_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    match = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", content, re.DOTALL)
    if not match:
        return None
    name_match = re.search(
        r"^name:\s*[\"']?([^\"'#\n]+?)[\"']?\s*$", match.group(1), re.MULTILINE
    )
    return name_match.group(1).strip() if name_match else None


def frontmatter_version(skill_path: Path) -> str | None:
    try:
        content = skill_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    match = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", content, re.DOTALL)
    if not match:
        return None
    version_match = re.search(
        r"^(?:  )?version:\s*[\"']?([^\"'#\n]+?)[\"']?\s*$",
        match.group(1),
        re.MULTILINE,
    )
    return version_match.group(1).strip() if version_match else None


def unexpected_skill_entries(
    directory: Path, expected_files: tuple[str, ...], allow_extra: bool = False
) -> list[str]:
    expected_file_set = set(expected_files)
    expected_directories = {
        str(parent)
        for relative_path in expected_files
        for parent in Path(relative_path).parents
        if str(parent) != "."
    }
    actual_files: set[str] = set()
    actual_directories: set[str] = set()
    unsafe_entries: set[str] = set()
    walk_errors: list[OSError] = []
    if directory.is_symlink() or not directory.is_dir():
        return ["<unsafe-or-unreadable>"]
    try:
        for root, directories, files in os.walk(
            directory, followlinks=False, onerror=walk_errors.append
        ):
            root_path = Path(root)
            retained_directories = []
            for name in directories:
                path = root_path / name
                relative = str(path.relative_to(directory))
                if path.is_symlink():
                    unsafe_entries.add(relative)
                else:
                    actual_directories.add(relative)
                    retained_directories.append(name)
            directories[:] = retained_directories
            for name in files:
                path = root_path / name
                relative = str(path.relative_to(directory))
                if path.is_symlink() or not path.is_file():
                    unsafe_entries.add(relative)
                else:
                    actual_files.add(relative)
    except OSError:
        return ["<unsafe-or-unreadable>"]
    if walk_errors:
        return ["<unsafe-or-unreadable>"]
    if allow_extra:
        return sorted(unsafe_entries)
    return sorted(
        unsafe_entries
        | (actual_files - expected_file_set)
        | (actual_directories - expected_directories)
    )


def inspect_writing_skill(
    *,
    skill_name: str,
    expected_files: tuple[str, ...],
    expected_target: Path | None,
    supported_release: str | None = None,
    minimum_version: str | None = None,
    require_version: bool = True,
    roots: tuple[Path, ...] | None = None,
) -> dict[str, Any]:
    agent_skill = inspect_agent_skill(skill_name, expected_files, roots)
    for installation in agent_skill["installations"]:
        installation["unexpected_entries"] = (
            ["<unsafe-or-unreadable>"]
            if installation["symlinked"]
            else unexpected_skill_entries(
                Path(installation["path"]),
                expected_files,
                allow_extra=minimum_version is not None,
            )
        )
    structurally_ready = bool(
        agent_skill["status"] == "configured"
        and len(agent_skill["installations"]) == 1
        and Path(agent_skill["installations"][0]["path"]) == expected_target
        and all(
            not installation["unexpected_entries"]
            for installation in agent_skill["installations"]
        )
    )
    version = None
    if (
        len(agent_skill["installations"]) == 1
        and not agent_skill["installations"][0]["symlinked"]
    ):
        installation = agent_skill["installations"][0]
        skill_entry = next(
            entry for entry in installation["files"] if entry["path"] == "SKILL.md"
        )
        if skill_entry["present"] and not skill_entry["symlinked"]:
            version = frontmatter_version(Path(installation["path"]) / "SKILL.md")
    version_supported = None
    if minimum_version is not None and (version is not None or require_version):
        version_supported = supported_stable_version(
            version, tuple(map(int, minimum_version.split(".")))
        )
    ready = structurally_ready and (version_supported is not False)
    return {
        "catalog_status": "active",
        "setup_supported": True,
        "installed": ready,
        "complete_tree_verified": False,
        "verification_scope": "structure_only",
        "expected_target": str(expected_target)
        if expected_target is not None
        else None,
        **(
            {"supported_range": f">={minimum_version}"}
            if minimum_version is not None
            else {"supported_release": supported_release}
        ),
        "executable": None,
        "version": version,
        "version_supported": version_supported,
        "status": (
            "unverifiable"
            if ready or expected_target is None
            else ("missing" if agent_skill["status"] == "missing" else "degraded")
        ),
        "agent_skill": agent_skill,
        "configuration": [],
        "probes": {},
    }


def inspect_humanizer() -> dict[str, Any]:
    return inspect_writing_skill(
        skill_name="humanizer",
        expected_files=HUMANIZER_SKILL_FILES,
        expected_target=humanizer_expected_target(),
        minimum_version=HUMANIZER_MINIMUM_VERSION,
        roots=humanizer_skill_roots(),
    )


def inspect_im_not_ai() -> dict[str, Any]:
    try:
        root = effective_codex_skill_root()
        target = root / "humanize-korean"
        shared_root = Path.home() / ".agents/skills"
        roots = (root, shared_root) if root != shared_root else (root,)
    except (OSError, ValueError, RuntimeError):
        target = None
        roots = None
    result = inspect_writing_skill(
        skill_name="humanize-korean",
        expected_files=HUMANIZE_KOREAN_SKILL_FILES,
        expected_target=target,
        minimum_version=IM_NOT_AI_MINIMUM_VERSION,
        require_version=False,
        roots=roots,
    )
    if target is None:
        result["reason"] = "home_resolution_failed"
    return result


def inspect_lora() -> dict[str, Any]:
    expected_names = ("lore-commits", "lore-query", "lore-setup")
    skills: dict[str, dict[str, Any]] = {}
    for name in expected_names:
        installations: list[dict[str, Any]] = []
        for root in skill_roots():
            skill_directory = root.joinpath(name)
            skill_path = skill_directory.joinpath("SKILL.md")
            if skill_root_symlinked(root):
                installations.append(
                    {
                        "location": str(skill_directory),
                        "skill_file_present": False,
                        "frontmatter_valid": False,
                        "symlinked": True,
                    }
                )
                continue
            if not (skill_directory.exists() or skill_directory.is_symlink()):
                continue
            skill_file_present, symlinked = safe_skill_file_state(
                skill_directory, "SKILL.md"
            )
            installations.append(
                {
                    "location": str(skill_directory),
                    "skill_file_present": skill_file_present,
                    "frontmatter_valid": skill_file_present
                    and frontmatter_name(skill_path) == name,
                    "symlinked": symlinked,
                }
            )
        skills[name] = {
            "present": bool(installations),
            "duplicate": len(installations) > 1,
            "locations": [entry["location"] for entry in installations],
            "frontmatter_valid": bool(installations)
            and all(entry["frontmatter_valid"] for entry in installations),
            "symlinked": any(entry["symlinked"] for entry in installations),
            "installations": installations,
        }
    required_ready = all(
        len(skills[name]["installations"]) == 1
        and skills[name]["installations"][0]["location"]
        == str(Path.home() / ".agents/skills" / name)
        and skills[name]["installations"][0]["skill_file_present"]
        and skills[name]["frontmatter_valid"]
        and not skills[name]["symlinked"]
        for name in ("lore-commits", "lore-query")
    )
    any_present = any(skill["present"] for skill in skills.values())
    return {
        "catalog_status": "active",
        "setup_supported": True,
        "installed": required_ready,
        "complete_tree_verified": False,
        "verification_scope": "structure_only",
        "executable": None,
        "version": None,
        "status": "unverifiable"
        if required_ready
        else ("degraded" if any_present else "missing"),
        "skills": skills,
        "lore_setup_present": skills["lore-setup"]["present"],
        "configuration": [],
        "probes": {},
    }


def inspect_deslop() -> dict[str, Any]:
    name = "deslop"
    expected_entries = {"SKILL.md", "LICENSE"}
    installations: list[dict[str, Any]] = []
    for root in skill_roots():
        skill_directory = root.joinpath(name)
        skill_path = skill_directory.joinpath("SKILL.md")
        if skill_root_symlinked(root):
            installations.append(
                {
                    "location": str(skill_directory),
                    "skill_file_present": False,
                    "license_file_present": False,
                    "frontmatter_valid": False,
                    "symlinked": True,
                    "unexpected_entries": [],
                }
            )
            continue
        if not (skill_directory.exists() or skill_directory.is_symlink()):
            continue
        skill_file_present, skill_symlinked = safe_skill_file_state(
            skill_directory, "SKILL.md"
        )
        license_file_present, license_symlinked = safe_skill_file_state(
            skill_directory, "LICENSE"
        )
        symlinked = skill_symlinked or license_symlinked
        try:
            unexpected_entries = sorted(
                entry.name
                for entry in skill_directory.iterdir()
                if entry.name not in expected_entries
            )
        except OSError:
            unexpected_entries = ["<unreadable>"]
        installations.append(
            {
                "location": str(skill_directory),
                "skill_file_present": skill_file_present,
                "license_file_present": license_file_present,
                "frontmatter_valid": skill_file_present
                and frontmatter_name(skill_path) == name,
                "symlinked": symlinked,
                "unexpected_entries": unexpected_entries,
            }
        )

    ready = (
        len(installations) == 1
        and installations[0]["location"] == str(Path.home() / ".agents/skills/deslop")
        and installations[0]["skill_file_present"]
        and installations[0]["license_file_present"]
        and installations[0]["frontmatter_valid"]
        and not installations[0]["symlinked"]
        and not installations[0]["unexpected_entries"]
    )
    return {
        "catalog_status": "active",
        "setup_supported": True,
        "installed": ready,
        "complete_tree_verified": False,
        "verification_scope": "structure_only",
        "executable": None,
        "version": None,
        "status": "unverifiable"
        if ready
        else ("degraded" if installations else "missing"),
        "agent_skill": {
            "present": bool(installations),
            "duplicate": len(installations) > 1,
            "installations": installations,
        },
        "configuration": [],
        "probes": {},
    }


def inspect_ouroboros_cli(repository: Path, timeout_seconds: float) -> dict[str, Any]:
    tool = base_tool("ooo")
    tool["version_supported"] = False
    tool["probes"]["version"] = skipped_probe("executable_missing")
    if tool["installed"]:
        version_raw = run_command(
            [tool["executable"], "--version"], repository, timeout_seconds
        )
        tool["version"] = ouroboros_version_from_output(
            f"{version_raw.get('stdout', '')}\n{version_raw.get('stderr', '')}"
        )
        tool["version_supported"] = version_raw["ok"] and supported_ouroboros_version(
            tool["version"]
        )
        tool["probes"]["version"] = {
            key: version_raw[key]
            for key in ("attempted", "ok", "exit_code", "timed_out")
        }
    return tool


def inspect_ouroboros(
    repository: Path,
    timeout_seconds: float,
    *,
    codex_home: Path | None = None,
    cli_observation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tool = (
        dict(cli_observation)
        if cli_observation is not None
        else inspect_ouroboros_cli(repository, timeout_seconds)
    )
    tool["supported_range"] = ">=0.51.1"
    environment = {"CODEX_HOME": str(codex_home)} if codex_home else None
    tool["home_binding"] = {
        "status": "unverifiable",
        "reason": "registration_unavailable",
    }
    tool["runtime_package"] = {"status": "unverifiable", "version": None}
    if codex_home is not None and codex_home.exists() and not codex_home.is_dir():
        reason = "home_not_a_directory"
        tool["status"] = "degraded"
        for key in ("codex_integration", "mcp_registration", "mcp_runtime"):
            tool[key] = {"status": "unverifiable", "probe": skipped_probe(reason)}
        tool["home_binding"] = {"status": "unverifiable", "reason": reason}
        tool["runtime_package"] = {
            "status": "unverifiable",
            "version": None,
            "reason": reason,
        }
        return tool
    codex = shutil.which("codex")
    direct_runtime_configured = False
    isolated_runtime_configured = False
    if codex:
        registration_probe = mcp_registration_probe(
            str(Path(codex).resolve()),
            "ouroboros",
            repository,
            timeout_seconds,
            environment,
        )
        tool["mcp_registration"] = classify_ouroboros_registration(
            registration_probe, tool["executable"]
        )
        registration_result = registration_probe.get("result")
        registration_transport = (
            registration_result.get("transport")
            if isinstance(registration_result, dict)
            else None
        )
        if isinstance(registration_transport, dict):
            registered_env = registration_transport.get("env", {})
            registered_home = (
                registered_env.get("CODEX_HOME")
                if isinstance(registered_env, dict)
                else None
            )
            if codex_home is not None:
                if registered_home is None:
                    tool["home_binding"] = {
                        "status": "unverifiable",
                        "reason": "home_not_explicit",
                    }
                elif (
                    isinstance(registered_home, str)
                    and Path(registered_home).is_absolute()
                ):
                    try:
                        matches = (
                            Path(registered_home).resolve() == codex_home.resolve()
                        )
                        if not matches:
                            try:
                                matches = Path(registered_home).samefile(codex_home)
                            except FileNotFoundError:
                                matches = False
                        tool["home_binding"] = {
                            "status": "configured" if matches else "degraded",
                            "reason": "home_matches" if matches else "home_mismatch",
                        }
                    except (OSError, ValueError, RuntimeError):
                        tool["home_binding"] = {
                            "status": "degraded",
                            "reason": "home_invalid",
                        }
                else:
                    tool["home_binding"] = {
                        "status": "degraded",
                        "reason": "home_invalid",
                    }
            args = registration_transport.get("args", [])
            if isinstance(args, list) and len(args) > 4 and isinstance(args[4], str):
                package = OUROBOROS_MCP_PACKAGE.fullmatch(args[4])
                if package:
                    tool["runtime_package"] = {
                        "status": "pinned" if package.group(1) else "unverifiable",
                        "version": package.group(1),
                    }
        direct_runtime_configured = tool["mcp_registration"][
            "status"
        ] == "configured" and ouroboros_direct_launcher_matches(
            registration_transport, tool["executable"]
        )
        isolated_runtime_configured = tool["mcp_registration"][
            "status"
        ] == "configured" and ouroboros_isolated_launcher_matches(
            registration_transport
        )
    else:
        tool["mcp_registration"] = {
            "status": "unverifiable",
            "probe": skipped_probe("codex_executable_missing"),
        }

    if not tool["installed"]:
        tool["version_supported"] = False
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["codex_integration"] = {
            "status": "missing",
            "probe": skipped_probe("executable_missing"),
        }
        if isolated_runtime_configured:
            runtime_probe = normalized_probe(registration_probe)
            runtime_probe["reason"] = "isolated_launcher_configured"
            tool["mcp_runtime"] = {
                "status": "configured",
                "probe": runtime_probe,
            }
        elif codex:
            registration_reason = (
                tool["mcp_registration"].get("probe", {}).get("reason")
            )
            runtime_reason = (
                "registration_not_supported_launcher"
                if registration_reason in {None, "registration_mismatch"}
                else registration_reason
            )
            tool["mcp_runtime"] = {
                "status": "unverifiable",
                "probe": skipped_probe(runtime_reason),
            }
        else:
            tool["mcp_runtime"] = {
                "status": "missing",
                "probe": skipped_probe("executable_missing"),
            }
        return tool

    codex_doctor = run_command(
        [tool["executable"], "codex", "doctor"],
        repository,
        timeout_seconds,
        environment_overrides=environment,
    )
    tool["codex_integration"] = {
        "status": "configured" if codex_doctor["ok"] else "degraded",
        "probe": {
            key: codex_doctor[key]
            for key in ("attempted", "ok", "exit_code", "timed_out")
        },
    }

    if isolated_runtime_configured:
        runtime_probe = normalized_probe(registration_probe)
        runtime_probe["reason"] = "isolated_launcher_configured"
        tool["mcp_runtime"] = {
            "status": "configured",
            "probe": runtime_probe,
        }
    elif direct_runtime_configured:
        mcp_doctor = json_probe(
            [tool["executable"], "mcp", "doctor", "--json"],
            repository,
            timeout_seconds,
            environment_overrides=environment,
        )
        tool["mcp_runtime"] = {
            "status": "configured" if mcp_doctor["ok"] else "degraded",
            "probe": normalized_probe(mcp_doctor),
        }
    else:
        registration_reason = tool["mcp_registration"].get("probe", {}).get("reason")
        runtime_reason = (
            "registration_not_supported_launcher"
            if registration_reason in {None, "registration_mismatch"}
            else registration_reason
        )
        tool["mcp_runtime"] = {
            "status": "unverifiable",
            "probe": skipped_probe(runtime_reason),
        }

    if direct_runtime_configured:
        tool["runtime_package"] = {"status": "selected_cli", "version": tool["version"]}
    if (
        tool["runtime_package"]["status"] == "pinned"
        and tool["runtime_package"]["version"] != tool["version"]
    ):
        tool["runtime_package"]["status"] = "different"
    components_ready = (
        tool["version_supported"]
        and (codex_home is None or tool["home_binding"]["status"] == "configured")
        and tool["codex_integration"]["status"] == "configured"
        and tool["mcp_runtime"]["status"] == "configured"
        and tool["mcp_registration"]["status"] == "configured"
    )
    tool["status"] = "configured" if components_ready else "degraded"
    return tool


def inspect_podway(
    repository: Path,
    timeout_seconds: float,
    agent_skill: dict[str, Any] | None = None,
    executable: str | None = None,
) -> dict[str, Any]:
    tool = base_tool("podway")
    if executable is not None:
        tool["executable"] = executable
        tool["installed"] = True
    tool["agent_skill"] = (
        agent_skill
        if agent_skill is not None
        else inspect_agent_skill("use-podway", PODWAY_SKILL_FILES)
    )
    tool["platform"] = {
        "system": platform.system(),
        "machine": platform.machine(),
        "supported": platform.system() == "Darwin"
        and platform.machine() in {"arm64", "aarch64"},
    }
    managed: list[dict[str, Any]] = []
    review_route_bytes: dict[str, bytes | None] = {}
    legacy_managed: list[dict[str, Any]] = []
    present_count = 0
    legacy_present_count = 0
    tracked_count = 0
    for name in PODWAY_PROCEDURES:
        source = PODWAY_SOURCE_DIRECTORY / name
        target = repository / ".podway" / "procedures" / name
        relative_path = str(target.relative_to(repository))
        source_present, source_symlinked = safe_managed_file_state(
            source, PODWAY_SOURCE_DIRECTORY
        )
        present, symlinked = safe_managed_file_state(target, repository)
        source_digest = file_sha256(source) if source_present else None
        target_digest = file_sha256(target) if present else None
        source_bytes = file_bytes(source) if source_present else None
        target_bytes = file_bytes(target) if present else None
        if name in {
            "aquarium-task-v2.yaml",
            "aquarium-goal-v2.yaml",
            "aquarium-validation-v2.yaml",
        }:
            review_route_bytes[relative_path] = target_bytes
        matching = (
            present
            and not symlinked
            and source_present
            and not source_symlinked
            and source_digest is not None
            and target_digest == source_digest
        )
        workaround = (
            podway_v025_workaround_bytes(name, source_bytes)
            if source_bytes is not None
            else None
        )
        if symlinked or source_symlinked:
            source_state = "unsafe"
            update_explanation = "unsafe"
        elif not present:
            source_state = "missing"
            update_explanation = "missing"
        elif not source_present:
            source_state = "unsafe"
            update_explanation = "unsafe"
        elif matching:
            source_state = "canonical"
            update_explanation = "current_canonical"
        elif target_digest in PODWAY_PRIOR_CANONICAL_SHA256[name]:
            source_state = "pending_validation"
            update_explanation = "prior_canonical"
        elif workaround is not None and target_bytes == workaround:
            source_state = "pending_validation"
            update_explanation = "podway_v0.2.5_workaround"
        else:
            source_state = "pending_validation"
            update_explanation = "local_customization"
        tracked = present and tracked_by_git(repository, relative_path, timeout_seconds)
        handler_contract_status, handler_contract_reasons = (
            inspect_podway_handler_contract(name, target_bytes, source_bytes)
        )
        present_count += int(present or symlinked)
        tracked_count += int(tracked)
        managed.append(
            {
                "path": relative_path,
                "present": present,
                "symlinked": symlinked,
                "tracked": tracked,
                "source_sha256": source_digest,
                "installed_sha256": target_digest,
                "matches_source": matching,
                "source_state": source_state,
                "update_explanation": update_explanation,
                "expected_procedure_id": Path(name).stem,
                "handler_contract_status": handler_contract_status,
                "handler_contract_reasons": handler_contract_reasons,
                "delegated_placements": podway_delegated_placements(target_bytes),
                "review_route_readiness": (
                    inspect_podway_review_routes(None)
                    if relative_path in review_route_bytes
                    else {}
                ),
            }
        )
    for name in LEGACY_PODWAY_PROCEDURES:
        target = repository / ".podway" / "procedures" / name
        relative_path = str(target.relative_to(repository))
        present, symlinked = safe_managed_file_state(target, repository)
        legacy_present_count += int(present or symlinked)
        legacy_managed.append(
            {
                "path": relative_path,
                "present": present,
                "symlinked": symlinked,
                "tracked": present
                and tracked_by_git(repository, relative_path, timeout_seconds),
            }
        )
    tool["configuration"] = [
        configuration_entry(repository, ".podway/config.yaml", timeout_seconds),
        configuration_entry(repository, ".podway/.gitignore", timeout_seconds),
        configuration_entry(repository, ".podway/runtime/", timeout_seconds),
    ]
    tool["managed_procedures"] = managed
    tool["legacy_managed_procedures"] = legacy_managed
    tool["migration_kinds"] = {
        "product_rename": legacy_present_count > 0,
        "runtime_contract": False,
    }
    tool["migration_required"] = any(tool["migration_kinds"].values())
    tool["readiness_status"] = (
        "not_configured"
        if present_count == 0 and legacy_present_count == 0
        else "degraded"
    )
    tool["legacy_state_detected"] = False
    tool["version_supported"] = False
    tool["identity"] = None
    tool["runtime_readiness"] = {
        "state": "unavailable",
        "session_procedure": None,
        "session_lifecycle": None,
        "session_contract_supported": None,
    }
    if not tool["installed"]:
        for entry in managed:
            if entry["source_state"] in {"canonical", "pending_validation"}:
                entry["source_state"] = "unverifiable"
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["identity"] = skipped_probe("executable_missing")
        tool["probes"]["doctor"] = skipped_probe("executable_missing")
        tool["probes"]["session_status"] = skipped_probe("executable_missing")
        if present_count or legacy_present_count:
            tool["status"] = "degraded"
            tool["readiness_status"] = "degraded"
        return tool
    version_probe = json_probe(
        [tool["executable"], "--contract-generation", "2", "version", "--json"],
        repository,
        timeout_seconds,
    )
    tool["probes"]["version"] = normalized_probe(version_probe)
    tool["version"] = version_from_probe(version_probe)
    tool["version_supported"] = supported_podway_version(tool["version"])

    identity_probe = (
        json_probe(
            [
                tool["executable"],
                "--contract-generation",
                "2",
                "--json",
                "version",
                "--identity",
            ],
            repository,
            timeout_seconds,
        )
        if tool["version_supported"]
        else skipped_probe("unsupported_version")
    )
    normalized_identity, identity = normalize_podway_identity(identity_probe)
    tool["probes"]["identity"] = normalized_identity
    tool["identity"] = identity
    identity_ok = bool(
        normalized_identity["ok"]
        and identity is not None
        and normalized_version(identity["version"])
        == normalized_version(tool["version"])
    )

    initialized = tool["configuration"][0]["present"]
    session_contract_ok = True
    native_session_contract_ok = True
    native_session_procedure = None
    native_session_lifecycle = None
    if initialized:
        doctor_probe = json_probe(
            [
                tool["executable"],
                "--contract-generation",
                "2",
                "--worktree",
                str(repository),
                "doctor",
                "--json",
            ],
            repository,
            timeout_seconds,
        )
        session_probe = json_probe(
            [
                tool["executable"],
                "--contract-generation",
                "2",
                "--worktree",
                str(repository),
                "--json",
                "status",
            ],
            repository,
            timeout_seconds,
        )
        normalized_doctor, doctor_payload = normalize_podway_envelope(
            doctor_probe, "workspace.doctor"
        )
        normalized_session, session_result = normalize_podway_envelope(
            session_probe,
            "session.status",
            (
                "podway.status-result/v5",
                "podway.compact-status-result/v5",
            ),
        )
        if isinstance(doctor_payload, dict) and isinstance(
            doctor_payload.get("healthy"), bool
        ):
            normalized_doctor["result"] = {"healthy": doctor_payload["healthy"]}
        session_payload_valid = False
        native_session_payload_valid = False
        if isinstance(session_result, dict):
            procedure = session_result.get("procedure")
            session = session_result.get("session")
            current = session_result.get("current")
            node = current.get("node") if isinstance(current, dict) else None
            delegation = session_result.get("delegation")
            delegation_valid = delegation is None or (
                isinstance(delegation, dict)
                and isinstance(delegation.get("state"), str)
                and bool(delegation["state"])
            )
            normalized_session["result"] = {
                "procedure_present": isinstance(procedure, dict),
                "procedure_schema_valid": isinstance(procedure, dict)
                and procedure.get("schema") == "podway.procedure/v2",
                "goal_revision": session_result.get("goal_revision")
                if isinstance(session_result.get("goal_revision"), int)
                and not isinstance(session_result.get("goal_revision"), bool)
                else None,
                "session_present": isinstance(session, dict),
                "session_lifecycle": session.get("lifecycle")
                if isinstance(session, dict)
                and isinstance(session.get("lifecycle"), str)
                and session.get("lifecycle")
                in {"prepared", "running", "completed", "cancelled"}
                else None,
                "session_revision": session.get("revision")
                if isinstance(session, dict)
                and isinstance(session.get("revision"), int)
                and not isinstance(session.get("revision"), bool)
                else None,
                "current_graph_node_present": isinstance(node, dict)
                and isinstance(node.get("graph_node_id"), str),
            }
            allowed_procedure_ids = {Path(name).stem for name in PODWAY_PROCEDURES}
            native_session_payload_valid = bool(
                delegation_valid
                and isinstance(procedure, dict)
                and procedure.get("schema") == "podway.procedure/v2"
                and isinstance(procedure.get("id"), str)
                and re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", procedure["id"])
                and len(procedure["id"]) <= 64
                and isinstance(procedure.get("version"), str)
                and 1 <= len(procedure["version"]) <= 64
                and isinstance(procedure.get("digest"), str)
                and re.fullmatch(r"sha256:[0-9A-Za-z._-]{1,128}", procedure["digest"])
                and isinstance(session, dict)
                and isinstance(session.get("id"), str)
                and re.fullmatch(
                    r"[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                    session["id"],
                    re.IGNORECASE,
                )
                and isinstance(session.get("lifecycle"), str)
                and session.get("lifecycle")
                in {"prepared", "running", "completed", "cancelled"}
                and isinstance(session.get("revision"), int)
                and not isinstance(session.get("revision"), bool)
            )
            session_payload_valid = native_session_payload_valid and (
                procedure["id"] in allowed_procedure_ids
                and re.fullmatch(r"\d+", procedure["version"]) is not None
            )
            if native_session_payload_valid:
                native_session_procedure = {
                    field: procedure[field] for field in ("id", "version", "digest")
                }
                native_session_lifecycle = session["lifecycle"]
        tool["probes"]["doctor"] = normalized_doctor
        tool["probes"]["session_status"] = normalized_session
        session_contract_ok = (
            normalized_session["ok"] and session_payload_valid
        ) or normalized_session.get("error_code") == "SESSION_NOT_FOUND"
        native_session_contract_ok = (
            normalized_session["ok"] and native_session_payload_valid
        ) or normalized_session.get("error_code") == "SESSION_NOT_FOUND"
        tool["migration_kinds"]["runtime_contract"] = any(
            probe.get("error_code")
            in {"LEGACY_RUNTIME_STATE_UNSUPPORTED", "WORKSPACE_CONTRACT_MISMATCH"}
            for probe in (normalized_doctor, normalized_session)
        )
        tool["migration_required"] = any(tool["migration_kinds"].values())
        tool["legacy_state_detected"] = any(
            probe.get("error_code") == "LEGACY_RUNTIME_STATE_UNSUPPORTED"
            for probe in (normalized_doctor, normalized_session)
        )
    else:
        tool["probes"]["doctor"] = skipped_probe("workspace_not_initialized")
        tool["probes"]["session_status"] = skipped_probe("workspace_not_initialized")

    valid_managed_count = 0
    for entry in managed:
        if entry["source_state"] not in {"canonical", "pending_validation"}:
            continue
        check = json_probe(
            [
                tool["executable"],
                "--contract-generation",
                "2",
                "--json",
                "procedure",
                "check",
                "--warnings-as-errors",
                entry["path"],
            ],
            repository,
            timeout_seconds,
        )
        normalized_check, payload = normalize_podway_envelope(
            check,
            "procedure.check",
            ("podway.procedure-diagnostics-result/v1",),
        )
        entry["check"] = normalized_check
        if isinstance(payload, dict):
            entry["check"]["valid"] = payload.get("valid") is True
        check_valid = (
            normalized_check["ok"]
            and isinstance(payload, dict)
            and payload.get("valid") is True
        )
        preview_payload = None
        preview_valid = False
        if check_valid:
            preview = json_probe(
                [
                    tool["executable"],
                    "--contract-generation",
                    "2",
                    "--json",
                    "procedure",
                    "preview",
                    entry["path"],
                ],
                repository,
                timeout_seconds,
            )
            normalized_preview, preview_payload = normalize_podway_envelope(
                preview,
                "procedure.preview",
                (
                    "podway.procedure-preview-result/v2"
                    if entry["delegated_placements"]
                    else "podway.procedure-preview-result/v1",
                ),
            )
            entry["preview"] = normalized_preview
            if isinstance(preview_payload, dict):
                entry["preview"]["admissible"] = (
                    preview_payload.get("admissible") is True
                )
                procedure_id = preview_payload.get("procedure_id")
                entry["preview"]["procedure_id"] = (
                    procedure_id if isinstance(procedure_id, str) else None
                )
                if entry["delegated_placements"] and (
                    preview_payload.get("delegated_placements")
                    != entry["delegated_placements"]
                    or preview_payload.get("delegated_placement_count")
                    != len(entry["delegated_placements"])
                ):
                    normalized_preview["ok"] = False
                    normalized_preview["error_code"] = "incompatible_delegated_preview"
            preview_valid = (
                normalized_preview["ok"]
                and isinstance(preview_payload, dict)
                and preview_payload.get("admissible") is True
                and preview_payload.get("procedure_id")
                == entry["expected_procedure_id"]
                and entry["delegated_placements"] is not None
            )
        check_rejected = isinstance(payload, dict) and payload.get("valid") is False
        preview_rejected = isinstance(preview_payload, dict) and (
            preview_payload.get("admissible") is False
            or isinstance(preview_payload.get("procedure_id"), str)
            and preview_payload["procedure_id"] != entry["expected_procedure_id"]
        )
        procedure_valid = check_valid and preview_valid
        if procedure_valid:
            entry["source_state"] = (
                "canonical" if entry["matches_source"] else "valid_customization"
            )
            if entry["handler_contract_status"] == "compatible":
                valid_managed_count += 1
        elif check_rejected or preview_rejected:
            entry["source_state"] = "invalid"
        else:
            entry["source_state"] = "unverifiable"

    doctor_ok = not initialized
    doctor_payload = tool["probes"]["doctor"].get("result") if initialized else None
    if initialized:
        doctor_ok = bool(
            tool["probes"]["doctor"]["ok"]
            and isinstance(doctor_payload, dict)
            and doctor_payload.get("healthy") is True
        )
    healthy = (
        version_probe["ok"]
        and tool["version_supported"]
        and tool["platform"]["supported"]
        and identity_ok
        and doctor_ok
        and session_contract_ok
    )
    tool["runtime_readiness"] = {
        "state": "ready"
        if initialized
        and version_probe["ok"]
        and tool["version_supported"]
        and tool["platform"]["supported"]
        and identity_ok
        and doctor_ok
        and native_session_contract_ok
        else "degraded",
        "session_procedure": native_session_procedure,
        "session_lifecycle": native_session_lifecycle,
        "session_contract_supported": native_session_contract_ok
        if initialized
        else None,
    }
    if present_count == 0:
        tool["status"] = "installed" if healthy else "degraded"
    elif (
        valid_managed_count == len(PODWAY_PROCEDURES)
        and tracked_count == len(PODWAY_PROCEDURES)
        and all(
            entry["present"]
            and tracked_by_git(repository, entry["path"], timeout_seconds)
            for entry in tool["configuration"][:2]
        )
        and healthy
        and legacy_present_count == 0
    ):
        tool["readiness_status"] = "ready"
        tool["status"] = "configured"
    else:
        tool["readiness_status"] = "degraded"
        tool["status"] = "degraded"
    for entry in managed:
        if entry["path"] in review_route_bytes:
            entry["review_route_readiness"] = inspect_podway_review_routes(
                review_route_bytes[entry["path"]],
                qualified=tool["readiness_status"] == "ready",
            )
    return tool


def inspect_selected_podway(
    repository,
    timeout_seconds,
    *,
    source=None,
    roots=(),
    entrypoint=None,
    route=None,
    resume=False,
    bootstrap=None,
    customization_basis=None,
    executable=None,
    binding_path=None,
    qualification=None,
    graph=False,
    package_locator=None,
):
    """Inspect only selected Podway capabilities; keep broad library diagnostics."""
    shared = Path(__file__).resolve().parents[3] / "shared"
    sys.path.insert(0, str(shared))
    try:
        from adaptive_admission import (
            NativeClient,
            selected_session,
            selected_source,
            session_context,
        )
        from adaptive_bundles import BundleError

        if qualification is not None:
            __import__("adaptive_suitability")
            from adaptive_execution import invocation_assignment

            try:
                invocation_assignment(qualification)
            except BundleError as error:
                return {
                    "schema_version": SCHEMA_VERSION,
                    "selected_procedure": {"status": error.code, "message": str(error)},
                    "tools": {},
                }
    except ModuleNotFoundError as error:
        return {
            "schema_version": SCHEMA_VERSION,
            "selected_procedure": {
                "status": "missing-prerequisite",
                "dependency": error.name,
                "continuation": {
                    "skill": "aquarium:dev-setup-global",
                    "component": "aquarium-python",
                },
                "interpreter": sys.executable,
            },
            "tools": {},
        }
    finally:
        sys.path.remove(str(shared))
    tool = (
        inspect_podway(repository, timeout_seconds, executable=executable)
        if executable is not None
        else inspect_podway(repository, timeout_seconds)
    )
    result = {
        "schema_version": SCHEMA_VERSION,
        "repository": repository_inventory(repository, timeout_seconds),
        "inspection_scope": "selected-podway",
        "tools": {"podway": tool},
    }
    runtime = tool["runtime_readiness"]
    client = NativeClient(repository, tool.get("executable"), timeout_seconds)
    # Selected admission can import additional shared helpers during qualification.
    sys.path.insert(0, str(shared))
    try:
        if runtime["state"] != "ready":
            raise BundleError(
                "runtime-unavailable",
                "Native CLI/workspace/session health is not established",
                {
                    "runtime_readiness": runtime,
                    "probes": {
                        name: tool.get("probes", {}).get(name)
                        for name in ("version", "identity", "doctor", "session_status")
                    },
                    "migration_kinds": tool.get("migration_kinds", {}),
                    "identity": tool.get("identity"),
                    "version_supported": tool.get("version_supported"),
                    "platform": tool.get("platform"),
                },
            )
        if graph and resume:
            raise BundleError(
                "invalid-arguments", "Graph projection requires source inspection"
            )
        observed = client.health() if graph else None
        if resume:
            if runtime.get("session_procedure") is None:
                raise BundleError(
                    "missing-session", "There is no selected native session to resume"
                )
            admission = selected_session(
                repository,
                runtime["session_procedure"],
                roots=roots,
                entrypoint=entrypoint,
                route=route,
                client=client,
                bootstrap=bootstrap,
                qualification=qualification,
            )
            source = str(Path(admission["retention"]["path"]) / "procedure.yaml")
        else:
            admission = selected_source(
                repository,
                Path(source) if source is not None else None,
                roots=roots,
                entrypoint=entrypoint,
                route=route,
                runtime_ready=True,
                client=client,
                binding_path=binding_path,
                qualification=qualification,
                **({"graph": True} if graph else {}),
                **(
                    {"package_locator": package_locator}
                    if package_locator is not None
                    else {}
                ),
            )
            source = admission.get("source_path", source)
        family = admission["binding"]["family"]
        adopted = [
            entry
            for entry in tool["managed_procedures"]
            if entry["update_explanation"] == "local_customization"
            and (
                Path(entry["path"]).stem
                == "aquarium-"
                + ("war-room" if family == "diagnosis" else family)
                + "-v2"
            )
        ]
        if adopted and not customization_basis and not resume:
            raise BundleError(
                "not-established",
                "Selected alternative needs the existing envelope's adopted-customization obligation disposition",
            )
        procedure = runtime.get("session_procedure")
        key = admission["binding"]["procedure"]
        conflict = procedure is not None and any(
            procedure[field] != key[field] for field in ("id", "version", "digest")
        )
        result["selected_procedure"] = {
            "status": "session-conflict" if conflict else "ready",
            "source": str(source),
            "binding": admission["binding"],
            "retention_status": admission["retention"]["status"],
            "retention": {
                field: admission["retention"][field]
                for field in ("status", "diagnostics", "aliases")
            },
            "session": {
                "state": runtime.get("session_lifecycle")
                if procedure is not None
                else "none",
                "procedure": procedure,
                "definition_conflict": conflict,
                "work_identity_reconciliation_required": procedure is not None,
            },
            "session_mode": "selected-resume" if resume else "source-inspection",
            "adopted_customizations": adopted,
            "customization_basis": customization_basis,
            "provider_readiness": "owned-by-selected-review-route",
            "work_identity_reconciliation_required": procedure is not None,
            "interpreter": sys.executable,
        }
        if graph:
            session = session_context(observed, admission["binding"])
            if observed is not None:
                session.update(observed["status"]["session"])
            result["selected_procedure"].update(
                status="session-conflict"
                if session.get("definition_conflict")
                else admission["status"],
                session=session,
                work_identity_reconciliation_required=observed is not None,
                qualification_status=admission["qualification_status"],
                graph=admission["graph"],
                preview={
                    key: val
                    for key, val in admission["preview"].items()
                    if key
                    in {
                        "schema",
                        "file",
                        "admissible",
                        "checks",
                        "procedure_id",
                        "procedure_version",
                        "procedure_digest",
                    }
                },
                **(
                    {"assessment": admission["assessment"]}
                    if "assessment" in admission
                    else {}
                ),
                **(
                    {"structural": admission["structural"]}
                    if "structural" in admission
                    else {}
                ),
            )
    except (BundleError, ValueError) as error:
        result["selected_procedure"] = {
            "status": getattr(error, "code", "corrupt"),
            "message": str(error),
            "interpreter": sys.executable,
            "details": getattr(error, "details", {}),
        }
    finally:
        sys.path.remove(str(shared))
    return result


def project_toolchain_inspector():
    source = Path(__file__).with_name("project_toolchains.py")
    spec = importlib.util.spec_from_file_location("aquarium_project_toolchains", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def inspect_mise(timeout_seconds):
    return project_toolchain_inspector().inspect_mise(
        base_tool,
        run_command,
        timeout_seconds,
    )


def inspect_project_toolchains(repository, timeout_seconds):
    return project_toolchain_inspector().inspect_project(
        repository, safe_managed_file_state, run_command, base_tool, timeout_seconds
    )


def inspect(
    requested_path: str,
    timeout_seconds: float,
    include_podway: bool = False,
    include_sorage: bool = False,
    sorage_upgrade_preflight_complete: bool = False,
    require_mulgae_mcp: bool = False,
    expected_mulgae_mcp: str | None = None,
    expected_gaori_mcp: str | None = None,
    expected_sorage_mcp: str | None = None,
    include_haepari: bool = False,
    haepari_resource: str | None = None,
    include_project_toolchains: bool = False,
) -> dict[str, Any]:
    repository = resolve_repository(requested_path, timeout_seconds)
    trusted_global_skills = {
        name: {
            "canonical_path": str(path),
            "present": path.exists(),
            "verification_scope": "presence_only",
        }
        for name, path in {
            "use-sanho": Path.home() / ".agents/skills/use-sanho",
            "use-dolgorae": Path.home() / ".agents/skills/use-dolgorae",
            "use-mulgae": Path.home() / ".agents/skills/use-mulgae",
            "use-herdr-zcode": Path.home() / ".agents/skills/use-herdr-zcode",
            "use-gaori": Path.home() / ".agents/skills/use-gaori",
            "use-gaori-status": Path.home() / ".agents/skills/use-gaori-status",
            "use-sorage": Path.home() / ".agents/skills/use-sorage",
            "use-podway": Path.home() / ".agents/skills/use-podway",
            "use-haepari": Path.home() / ".agents/skills/use-haepari",
            "lore-commits": Path.home() / ".agents/skills/lore-commits",
            "lore-query": Path.home() / ".agents/skills/lore-query",
            "deslop": Path.home() / ".agents/skills/deslop",
            "humanizer": humanizer_expected_target(),
            "humanize-korean": effective_codex_skill_root() / "humanize-korean",
        }.items()
    }
    tools = {
        "sanho": inspect_sanho(
            repository,
            timeout_seconds,
            agent_skill=trusted_global_skills.get("use-sanho"),
        ),
        "mulgae": inspect_mulgae(
            repository,
            timeout_seconds,
            require_mcp=require_mulgae_mcp,
            expected_mcp_scope=expected_mulgae_mcp,
            agent_skill=trusted_global_skills.get("use-mulgae"),
        ),
        "gaori": inspect_gaori(
            repository,
            timeout_seconds,
            agent_skill=trusted_global_skills.get("use-gaori"),
        ),
        "sorage": inspect_sorage(
            repository,
            timeout_seconds,
            include_readiness=include_sorage,
            agent_skill=trusted_global_skills.get("use-sorage"),
            upgrade_preflight_complete=sorage_upgrade_preflight_complete,
        ),
    }
    if include_podway:
        tools["podway"] = inspect_podway(
            repository,
            timeout_seconds,
            agent_skill=trusted_global_skills["use-podway"],
        )
    if include_haepari:
        tools["haepari"] = inspect_haepari(
            repository,
            timeout_seconds,
            resource_id=haepari_resource,
            agent_skill=trusted_global_skills.get("use-haepari"),
        )
    requested_mcp = {
        name: assess_requested_mcp_scope(tools[name]["mcp_registration"], scope)
        for name, scope in (
            ("mulgae", expected_mulgae_mcp),
            ("gaori", expected_gaori_mcp),
            ("sorage", expected_sorage_mcp),
        )
        if scope is not None
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "repository": repository_inventory(repository, timeout_seconds),
        **(
            {
                "project_toolchains": inspect_project_toolchains(
                    repository, timeout_seconds
                )
            }
            if include_project_toolchains
            else {}
        ),
        "trusted_global_skills": trusted_global_skills,
        "tools": tools,
        **({"requested_mcp": requested_mcp} if requested_mcp else {}),
    }


def parse_arguments() -> argparse.Namespace:
    parser = JsonArgumentParser(description=__doc__)
    parser.add_argument(
        "--include-project-toolchains",
        action="store_true",
        help="Include project-local toolchain discovery for general or mise-scoped setup",
    )
    parser.add_argument(
        "--repository", required=True, help="Path inside the Git worktree to inspect"
    )
    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=10.0,
        help="Timeout for each read-only command",
    )
    parser.add_argument(
        "--include-sorage",
        action="store_true",
        help="Include explicitly selected Sorage readiness diagnostics",
    )
    parser.add_argument(
        "--sorage-upgrade-preflight-complete",
        action="store_true",
        help="Confirm that the selected older Sorage installation passed backup and restore preflight",
    )
    parser.add_argument(
        "--include-podway",
        action="store_true",
        help="Include explicitly requested Podway readiness diagnostics",
    )
    parser.add_argument(
        "--include-haepari",
        action="store_true",
        help="Include explicitly requested Haepari readiness diagnostics",
    )
    parser.add_argument(
        "--haepari-resource",
        help="One registered Haepari resource id narrowed onto --include-haepari",
    )
    parser.add_argument(
        "--require-mulgae-mcp",
        action="store_true",
        help="Require an explicitly selected Mulgae MCP registration for status",
    )
    parser.add_argument("--expected-mulgae-mcp", choices=("global", "local", "none"))
    parser.add_argument("--expected-gaori-mcp", choices=("global", "local", "none"))
    parser.add_argument("--expected-sorage-mcp", choices=("global", "local", "none"))
    selected = parser.add_mutually_exclusive_group()
    selected.add_argument(
        "--selected-podway-source",
        help="Inspect one explicit selected Procedure without other provider probes",
    )
    selected.add_argument(
        "--resume-selected-podway",
        action="store_true",
        help="Resolve the existing selected session by its native tuple",
    )
    parser.add_argument(
        "--podway-root",
        action="append",
        default=[],
        help="One approved searched Procedure root; supply every root",
    )
    parser.add_argument(
        "--podway-entrypoint",
        choices=(
            "task-handler",
            "epic-handler",
            "epic-squad",
            "epic-validator",
            "new-feature",
            "new-project",
            "refactor",
            "war-room",
        ),
    )
    parser.add_argument(
        "--podway-review-route",
        choices=("mulgae", "herdr", "subagent-review", "waived", "not-required"),
    )
    parser.add_argument(
        "--podway-bootstrap",
        help="Additional selected binding locator to cross-check on resume",
    )
    parser.add_argument(
        "--podway-customization-basis",
        help="Existing approved envelope's adopted-customization obligation disposition",
    )
    parser.add_argument(
        "--podway-binding", help="Exact selected adaptive binding JSON path"
    )
    parser.add_argument(
        "--podway-qualification",
        help="Ordinary assignment/assessment context JSON path",
    )
    arguments = parser.parse_args()
    if arguments.selected_podway_source or arguments.resume_selected_podway:
        if arguments.include_project_toolchains:
            raise InspectionError(
                "invalid_arguments",
                "Selected Podway inspection excludes project toolchain discovery",
            )
        if not arguments.podway_root or not arguments.podway_entrypoint:
            raise InspectionError(
                "invalid_arguments",
                "Selected admission needs all approved --podway-root values and --podway-entrypoint",
            )
    elif (
        arguments.podway_root
        or arguments.podway_entrypoint
        or arguments.podway_review_route
        or arguments.podway_bootstrap
        or arguments.podway_customization_basis
        or arguments.podway_binding
        or arguments.podway_qualification
    ):
        raise InspectionError(
            "invalid_arguments",
            "Selected-source arguments require selected admission or resume",
        )
    if arguments.sorage_upgrade_preflight_complete and not arguments.include_sorage:
        raise InspectionError(
            "invalid_arguments",
            "--sorage-upgrade-preflight-complete requires --include-sorage",
        )
    if arguments.haepari_resource and not arguments.include_haepari:
        raise InspectionError(
            "invalid_arguments",
            "--haepari-resource requires --include-haepari",
        )
    if (
        not math.isfinite(arguments.timeout_seconds)
        or arguments.timeout_seconds <= 0
        or arguments.timeout_seconds > MAX_COMMAND_TIMEOUT_SECONDS
    ):
        raise InspectionError(
            "invalid_arguments",
            f"--timeout-seconds must be greater than zero and at most {MAX_COMMAND_TIMEOUT_SECONDS:g}",
        )
    return arguments


def emit(payload: dict[str, Any]) -> None:
    json.dump(payload, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


def main() -> int:
    try:
        arguments = parse_arguments()
        if arguments.selected_podway_source or arguments.resume_selected_podway:
            result = inspect_selected_podway(
                resolve_repository(arguments.repository, arguments.timeout_seconds),
                arguments.timeout_seconds,
                source=arguments.selected_podway_source,
                roots=arguments.podway_root,
                entrypoint=arguments.podway_entrypoint,
                route=arguments.podway_review_route,
                resume=arguments.resume_selected_podway,
                bootstrap=arguments.podway_bootstrap,
                customization_basis=arguments.podway_customization_basis,
                binding_path=arguments.podway_binding,
                qualification=json.loads(
                    Path(arguments.podway_qualification).read_text()
                )
                if arguments.podway_qualification
                else None,
            )
            emit(result)
            return 0 if result["selected_procedure"]["status"] == "ready" else 2
        emit(
            inspect(
                arguments.repository,
                arguments.timeout_seconds,
                include_podway=arguments.include_podway,
                include_sorage=arguments.include_sorage,
                sorage_upgrade_preflight_complete=arguments.sorage_upgrade_preflight_complete,
                require_mulgae_mcp=arguments.require_mulgae_mcp,
                expected_mulgae_mcp=arguments.expected_mulgae_mcp,
                expected_gaori_mcp=arguments.expected_gaori_mcp,
                expected_sorage_mcp=arguments.expected_sorage_mcp,
                include_haepari=arguments.include_haepari,
                haepari_resource=arguments.haepari_resource,
                include_project_toolchains=arguments.include_project_toolchains,
            )
        )
        return 0
    except InspectionError as error:
        emit(
            {
                "schema_version": SCHEMA_VERSION,
                "error": {"code": error.code, "message": str(error)},
            }
        )
        return error.exit_code
    except Exception as error:  # noqa: BLE001 - keep the CLI error boundary JSON-only
        emit(
            {
                "schema_version": SCHEMA_VERSION,
                "error": {
                    "code": "inspection_failed",
                    "message": "unexpected local inspection failure",
                    "type": type(error).__name__,
                },
            }
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
