"""Collect installed Epic Squad and Channel evidence in one manual Job."""

import re
import shutil

import manual_cases
import recipe_lib as lib
from sorage_adoption import TARGET_VERSION as SORAGE_TARGET_VERSION
from sorage_adoption import observe_installation

# observe_installation() is shared with sorage_adoption.py: candidate mode
# requires official Sorage v0.2.0 and all five v0.2.0 Sorage skills
# (use-sorage, start-exchange, join-exchange, supervise-channel, report-channel).

SUITE = "squad-channel"
CASE_IDS = (
    "native-packaged-squad",
    "mixed-channel-delivery",
    "plan-mode-allow",
    "plan-mode-refusal",
    "participant-retirement",
    "upstream-recovery",
    "busy-instance",
    "successor-and-resume",
    "resume-review-evidence",
    "review-and-record-only-closeout",
    "correction-seams",
    "negative-evidence",
    "candidate-finalization-recovery",
    "rendered-ui-consumer",
    "retained-and-opt-out-upgrade",
)


def observe_herdr():
    executable = shutil.which("hc") or shutil.which("herdr-core")
    if executable is None:
        raise lib.RecipeError(
            "The mixed cases need installed herdr-core (hc)", "incomplete"
        )
    result = lib.run([executable, "--version"], timeout=30)
    version = re.fullmatch(r"(?:hc|herdr-core) v?(\d+)\.(\d+)\.(\d+)\s*", result.stdout)
    if result.returncode or version is None:
        raise lib.RecipeError(
            "The mixed cases require a readable herdr-core (hc) version", "incomplete"
        )
    return {"executable": executable, "version": ".".join(version.groups())}


def verify_installed_payload(bundle, installed):
    """Match each sealed plugin file in the installed cache."""
    fingerprint = lib.inventory_tree_sha256_from_directory(bundle)
    for source in sorted(bundle.rglob("*")):
        if source.is_dir():
            continue
        relative = source.relative_to(bundle).as_posix()
        actual = lib.physical_file(installed, relative)
        if lib.sha256_file(actual) != lib.sha256_file(source) or bool(
            actual.stat().st_mode & 0o111
        ) != bool(source.stat().st_mode & 0o111):
            raise lib.RecipeError(
                f"Installed Aquarium file differs from its seal: {relative}",
                "incomplete",
            )
    return fingerprint


def observe_environment(context, phase):
    from guest_main import skill_identity_document
    from podway_upgrade import restoration_state

    candidate = phase == "candidate"
    stage = "candidate" if candidate else "prior"
    expected = context.dev_version if candidate else context.inputs["prior"]["version"]
    version = context.established_plugin_version()
    if version != expected.removeprefix("v"):
        raise lib.RecipeError(
            f"{phase} needs the sealed Aquarium installation", "incomplete"
        )
    skills = skill_identity_document(
        context, stage, candidate_profile="podway-candidate"
    )
    tree = skills["skill_trees"]["installed-plugin-skills"]
    if not tree["match"]:
        raise lib.RecipeError(
            "Installed Aquarium skill tree differs from its seal", "incomplete"
        )
    host = getattr(context, "host", "codex")
    host_bundle_dir = (
        lib.ensure_host_artifact(context.root, host, context.inputs)
        if candidate
        and lib.has_sealed_host_artifact(context.root, host, context.inputs)
        else None
    )
    if (
        candidate
        and host == "agy"
        and host_bundle_dir is not None
        and (host_bundle_dir / "plugin").is_dir()
    ):
        bundle = host_bundle_dir / "plugin"
    elif (
        candidate
        and host_bundle_dir is not None
        and (host_bundle_dir / "marketplace/plugins/aquarium").is_dir()
    ):
        bundle = host_bundle_dir / "marketplace/plugins/aquarium"
    else:
        bundle = (
            context.root
            / ("artifact" if candidate else "prior-artifact")
            / "plugins/aquarium"
        )
    installed = (
        context.installed_plugin_dir(version)
        if callable(getattr(context, "installed_plugin_dir", None))
        else lib.installed_plugin_dir(context.home, host, context.marketplace, version)
    )
    fingerprint = verify_installed_payload(bundle, installed)
    result = {
        "aquarium": {
            "host": host,
            "version": version,
            "skill_tree_sha256": tree["sha256"],
            "payload_tree_sha256": fingerprint,
            "registration": restoration_state(skills),
        },
    }
    if candidate:
        sorage = observe_installation(context, candidate=True)
        if sorage["version"] != SORAGE_TARGET_VERSION:
            raise lib.RecipeError(
                f"The mixed cases require Sorage {SORAGE_TARGET_VERSION}", "incomplete"
            )
        result.update(sorage=sorage, herdr=observe_herdr())
    return result


def run(context, phase, case=None):
    return manual_cases.run(
        context,
        phase,
        case,
        suite=SUITE,
        case_ids=CASE_IDS,
        observe_environment=observe_environment,
    )
