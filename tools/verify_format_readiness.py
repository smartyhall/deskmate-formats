"""Read-only validation of the format research readiness matrix.

Advisory planning data: a valid matrix is structurally consistent and its
evidence paths exist, but validation never asserts scientific correctness,
native acceptance or live campaign state.
"""
import argparse
import json
from pathlib import Path, PurePosixPath
import re

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "docs/research/format-readiness-matrix.json"

LEVELS = (
    "not-investigated", "identified", "evidence-acquired", "preliminary",
    "bounded", "repeatable", "independently-reproduced",
)
DIMENSIONS = (
    "historical_identification", "native_environment", "native_specimen_generation",
    "structural_understanding", "independent_decoding", "independent_encoding",
    "native_interoperability", "cross_version_interoperability", "workbench_integration",
)
TOP = {
    "schema_version", "campaign", "as_of", "base_revision", "purpose", "scope_note",
    "authority", "outstanding_unmerged_evidence", "readiness_levels", "dimensions",
    "profiles", "families", "hypotheses", "campaigns", "parallelization",
}
PROFILE_TEXT = (
    "id", "family", "application", "product", "release", "platform",
    "private_media", "native_environment", "native_launch", "input_navigation",
    "native_creation", "cold_reopen", "cross_version", "native_acceptance",
    "next_experiment", "uncertainty",
)
PROFILE_LIST = (
    "extensions", "signatures", "fixtures_committed", "differential_experiments",
    "executable_analysis", "documentation", "known_regions", "unresolved", "blockers",
    "resources", "depends_on", "evidence",
)
PROFILE_OBJECT = ("known_tools", "readiness", "fixtures_private")
PROFILE_BOOL_TEXT = ("independent_reader", "independent_writer")
PROFILE_FIELDS = PROFILE_TEXT + PROFILE_LIST + PROFILE_OBJECT + PROFILE_BOOL_TEXT
TOOL_KEYS = {"readers", "writers", "converters", "repair"}
CAMPAIGN_FIELDS = (
    "id", "rank", "title", "spec", "value", "readiness_gain", "resources",
    "exclusive_resources", "depends_on",
)
HYPOTHESIS_FIELDS = {
    "id", "question", "evidence", "competing", "discriminating_experiment", "campaign",
}
SLUG = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
SPEC_SLUG = re.compile(r"\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*\.md")
HYPOTHESIS_ID = re.compile(r"H-[A-Z]{2,4}\d{1,2}")
MAX_BYTES = 512 * 1024


class MatrixError(ValueError):
    """Invalid readiness data."""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise MatrixError(f"duplicate JSON property: {key}")
        result[key] = value
    return result


def require(condition, message):
    if not condition:
        raise MatrixError(message)


def text(value, label):
    require(type(value) is str and bool(value.strip()), f"invalid {label}")


def text_list(value, label, *, nonempty=False):
    require(type(value) is list and all(type(item) is str and item.strip() for item in value),
            f"invalid {label}")
    require(len(value) == len(set(value)), f"duplicate {label}")
    if nonempty:
        require(bool(value), f"empty {label}")


def repo_path(value, root):
    trimmed = value[:-1] if value.endswith("/") else value
    path = PurePosixPath(trimmed)
    require(not path.is_absolute() and "\\" not in value
            and all(part not in ("", ".", "..") for part in trimmed.split("/"))
            and path.as_posix() == trimmed, f"invalid path: {value}")
    candidate = root / path
    require(candidate.resolve().is_relative_to(root.resolve()), f"out-of-tree path: {value}")
    require(candidate.exists(), f"missing path: {value}")


def validate(data, root=ROOT):
    require(type(data) is dict and set(data) == TOP, "invalid top-level fields")
    require(data["schema_version"] == 1, "unsupported schema version")
    require(re.fullmatch(r"\d{4}-\d{2}-\d{2}", data["as_of"]), "invalid as_of")
    require(re.fullmatch(r"[0-9a-f]{40}", data["base_revision"]), "invalid base revision")
    text(data["purpose"], "purpose")
    text(data["scope_note"], "scope_note")
    text_list(data["authority"], "authority", nonempty=True)
    for value in data["authority"]:
        repo_path(value, root)

    for item in data["outstanding_unmerged_evidence"]:
        require(type(item) is dict and set(item) == {"reference", "campaign", "content"},
                "invalid outstanding evidence entry")
        for key in ("reference", "campaign", "content"):
            text(item[key], f"outstanding {key}")

    levels = data["readiness_levels"]
    require([level["id"] for level in levels] == list(LEVELS), "invalid level order or IDs")
    require([level["rank"] for level in levels] == list(range(len(LEVELS))),
            "invalid level ranks")
    for level in levels:
        require(set(level) == {"id", "rank", "definition", "required_evidence"},
                "invalid level fields")
        text(level["definition"], "level definition")
        text(level["required_evidence"], "level evidence requirement")

    dimensions = data["dimensions"]
    require([dimension["id"] for dimension in dimensions] == list(DIMENSIONS),
            "invalid dimension order or IDs")
    for dimension in dimensions:
        require(set(dimension) == {"id", "definition", "evidence_required"},
                "invalid dimension fields")
        text(dimension["definition"], "dimension definition")
        text(dimension["evidence_required"], "dimension evidence requirement")

    profiles = data["profiles"]
    require(type(profiles) is list and 0 < len(profiles) <= 500, "invalid profile list")
    by_profile = {}
    for profile in profiles:
        require(type(profile) is dict and set(profile) == set(PROFILE_FIELDS),
                f"invalid profile fields: {profile.get('id')}")
        key = profile["id"]
        require(type(key) is str and "." in key and SLUG.fullmatch(key.replace(".", "-")),
                f"invalid profile ID: {key}")
        require(key not in by_profile, f"duplicate profile ID: {key}")
        by_profile[key] = profile
        for field in PROFILE_TEXT:
            text(profile[field], f"{key}.{field}")
        for field in PROFILE_LIST:
            text_list(profile[field], f"{key}.{field}", nonempty=field in {"extensions", "signatures"})
        require(type(profile["fixtures_private"]) is int and profile["fixtures_private"] >= 0
                or profile["fixtures_private"] is None, f"{key}.fixtures_private")
        for field in PROFILE_BOOL_TEXT:
            text(profile[field], f"{key}.{field}")
        tools = profile["known_tools"]
        require(type(tools) is dict and set(tools) == TOOL_KEYS, f"{key}.known_tools")
        for name, values in tools.items():
            text_list(values, f"{key}.tools.{name}")
        readiness = profile["readiness"]
        require(type(readiness) is dict and set(readiness) == set(DIMENSIONS),
                f"{key}.readiness dimensions")
        for name, value in readiness.items():
            require(value in LEVELS, f"{key}.readiness.{name}: {value}")
        for value in profile["documentation"] + profile["fixtures_committed"] + profile["evidence"]:
            repo_path(value, root)

    families = data["families"]
    require(type(families) is list and bool(families), "invalid family list")
    family_ids = set()
    for family in families:
        require(type(family) is dict and set(family) == {"id", "name", "profiles", "shared_structure", "note"},
                "invalid family fields")
        require(SLUG.fullmatch(family["id"]), f"invalid family ID: {family['id']}")
        require(family["id"] not in family_ids, f"duplicate family ID: {family['id']}")
        family_ids.add(family["id"])
        text(family["name"], "family name")
        text(family["shared_structure"], "family shared_structure")
        text(family["note"], "family note")
        text_list(family["profiles"], "family profiles", nonempty=True)
        for key in family["profiles"]:
            require(key in by_profile, f"unknown profile in family {family['id']}: {key}")
    covered = {key for family in families for key in family["profiles"]}
    require(covered == set(by_profile), "profiles missing from or unknown to families")

    campaign_ids = set()
    for campaign in data["campaigns"]:
        require(type(campaign) is dict and set(campaign) == set(CAMPAIGN_FIELDS),
                "invalid campaign fields")
        require(SLUG.fullmatch(campaign["id"]), f"invalid campaign ID: {campaign['id']}")
        require(campaign["id"] not in campaign_ids, f"duplicate campaign ID: {campaign['id']}")
        campaign_ids.add(campaign["id"])
        require(type(campaign["rank"]) is int and campaign["rank"] >= 1, "invalid campaign rank")
        text(campaign["title"], "campaign title")
        text(campaign["value"], "campaign value")
        text(campaign["readiness_gain"], "campaign readiness_gain")
        spec = PurePosixPath(campaign["spec"])
        require(spec.parent.as_posix() == "docs/research/format-readiness/campaigns"
                and SPEC_SLUG.fullmatch(spec.name), f"invalid spec path: {campaign['spec']}")
        repo_path(campaign["spec"], root)
        text_list(campaign["resources"], "campaign resources", nonempty=True)
        text_list(campaign["exclusive_resources"], "campaign exclusive resources")
        text_list(campaign["depends_on"], "campaign depends_on")
        for key in campaign["depends_on"]:
            require(key in campaign_ids, f"unknown campaign dependency: {key}")
    ranks = sorted(campaign["rank"] for campaign in data["campaigns"])
    require(ranks == list(range(1, len(ranks) + 1)), "campaign ranks must be unique and contiguous")

    hypothesis_ids = set()
    for hypothesis in data["hypotheses"]:
        require(type(hypothesis) is dict and set(hypothesis) == HYPOTHESIS_FIELDS,
                "invalid hypothesis fields")
        require(HYPOTHESIS_ID.fullmatch(hypothesis["id"]), f"invalid hypothesis ID: {hypothesis['id']}")
        require(hypothesis["id"] not in hypothesis_ids, f"duplicate hypothesis ID: {hypothesis['id']}")
        hypothesis_ids.add(hypothesis["id"])
        text(hypothesis["question"], "hypothesis question")
        text_list(hypothesis["evidence"], "hypothesis evidence", nonempty=True)
        text_list(hypothesis["competing"], "hypothesis competing", nonempty=True)
        text(hypothesis["discriminating_experiment"], "hypothesis experiment")
        require(hypothesis["campaign"] in campaign_ids,
                f"unknown hypothesis campaign: {hypothesis['campaign']}")

    parallel = data["parallelization"]
    require(type(parallel) is dict
            and set(parallel) == {"exclusive_native_guest", "offline_only", "documentation_only",
                                  "parallel_native_and_static", "blinded_proposals",
                                  "blocked_or_deferred"},
            "invalid parallelization fields")
    for key in ("exclusive_native_guest", "offline_only", "documentation_only", "blocked_or_deferred"):
        text_list(parallel[key], f"parallelization.{key}")
    for key in parallel["exclusive_native_guest"]:
        require(key in campaign_ids, f"unknown exclusive-native campaign: {key}")
    for item in parallel["parallel_native_and_static"]:
        require(type(item) is dict and set(item) == {"format", "native", "static", "isolation"},
                "invalid parallel native/static entry")
        for key in ("format", "static", "isolation"):
            text(item[key], f"parallel {key}")
        require(item["native"] in campaign_ids, f"unknown native campaign: {item['native']}")
    for item in parallel["blinded_proposals"]:
        require(type(item) is dict and set(item) == {"id", "rationale", "exclusions", "unblinding"},
                "invalid blinded proposal")
        for key in ("id", "rationale", "exclusions", "unblinding"):
            text(item[key], f"blinded {key}")
    return True


def load(path=DEFAULT, root=ROOT):
    path = Path(path)
    require(path.is_file(), "matrix file missing")
    require(path.stat().st_size <= MAX_BYTES, "matrix file too large")
    try:
        raw = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise MatrixError("invalid UTF-8 matrix") from error
    try:
        data = json.loads(raw, object_pairs_hook=unique_object)
    except json.JSONDecodeError as error:
        raise MatrixError(f"invalid JSON: {error.strerror}") from error
    validate(data, root)
    return data


def report(data, worker=None):
    family_count = len(data["families"])
    profile_count = len(data["profiles"])
    ranked = sorted(data["campaigns"], key=lambda row: row["rank"])
    lines = [
        f"{data['campaign']} as of {data['as_of']} at {data['base_revision'][:12]}",
        f"{family_count} families, {profile_count} profiles, {len(ranked)} campaigns",
    ]
    counts = {level: 0 for level in LEVELS}
    for profile in data["profiles"]:
        for value in profile["readiness"].values():
            counts[value] += 1
    for level in LEVELS:
        lines.append(f"  {level}: {counts[level]}")
    if worker:
        if worker == "offline":
            lines.append("Offline-only work: " + ", ".join(data["parallelization"]["offline_only"]))
        elif worker == "native":
            lines.append("Exclusive-guest campaigns: "
                         + ", ".join(data["parallelization"]["exclusive_native_guest"]))
        elif worker == "documentation":
            lines.append("Documentation work: "
                         + ", ".join(data["parallelization"]["documentation_only"]))
        else:
            lines.append(f"Unknown worker role: {worker}")
    for campaign in ranked:
        lines.append(f"  {campaign['rank']}. {campaign['id']}: {campaign['title']}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", default=[str(DEFAULT)])
    parser.add_argument("--worker", choices=("offline", "native", "documentation"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = load(args.paths[0])
    except MatrixError as error:
        print(f"invalid: {error}")
        return 1
    if args.json:
        print(json.dumps({"campaign": data["campaign"], "profiles": len(data["profiles"]),
                          "families": len(data["families"]),
                          "campaigns": [row["id"] for row in sorted(
                              data["campaigns"], key=lambda row: row["rank"])]},
                         indent=2, sort_keys=True))
    else:
        print(report(data, args.worker))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
