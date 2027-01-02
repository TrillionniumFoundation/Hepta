"""An explicitly installed, source-bound default for the ordinary HIA CLI.

The installation selects the existing native control/format owner. Semantic
actions, file policy, publication and successful pretty JSON retain their
existing foreign owners. An absent installation keeps the development entry;
an incomplete or changed installation is a refusal, never a hosted fallback.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

SCHEMA = "hepta.hia.cli-native-installation.v1"
SUBDIRECTORY = "_data/hia-native-cli"
MANIFEST_LIMIT = 16384
BUILD_LIMIT = 8 << 20
IMAGE_LIMIT = 1 << 20
MEMBERS = {
    "manifest.json": MANIFEST_LIMIT,
    "build.json": BUILD_LIMIT,
    "control/manifest.json": MANIFEST_LIMIT,
    "control/cli-control.image.bin": IMAGE_LIMIT,
    "format/manifest.json": MANIFEST_LIMIT,
    "format/cli-format.image.bin": IMAGE_LIMIT,
}
FOREIGN_OWNERS = ["semantic action bodies", "read_bounded file policy",
                  "publication bodies", "ordinary successful pretty-JSON presentation"]
_STAT = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
         "st_size", "st_mtime_ns", "st_ctime_ns")


def native_cli_installation_profile():
    """Describe the ordinary selection route without observing or activating it."""
    from .hia_optimization import native_optimization_cli_profile
    return {
        "schema": "hepta.hia.cli-native-installation-profile.v1",
        "entry": "hia",
        "selection_order": [
            "explicit HEPTA_HIA_CLI_MANIFEST",
            "recorded native CLI in this installed package",
            "original hosted development entry when no installation is present",
        ],
        "environment_selector": "HEPTA_HIA_CLI_MANIFEST",
        "installation_record": SUBDIRECTORY + "/installation.json",
        "record_schema": SCHEMA,
        "installation_author": "tools/install_hia_cli_native.py",
        "installation_operation": "explicit create-only",
        "requires_matching_source_cold_build": True,
        "ordinary_entry_without_manifest_environment": True,
        "invalid_or_unreadable_installation": "reject",
        "unsupported_native_action_or_owner": "original native refusal",
        "hosted_fallback_after_selected_refusal": False,
        "selected_owner": "native-cli-control-format",
        "native_owner_profile": native_optimization_cli_profile(),
        "retained_foreign_owners": list(FOREIGN_OWNERS),
        "discovery_observes_or_activates_installation": False,
        "qualification_granted": False,
        "whole_cli_native": False,
        "whole_core_native": False,
        "worker_native": False,
    }


def _require(value, message):
    if not value:
        raise ValueError(message)


def _digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _pairs(values):
    result = {}
    for name, value in values:
        _require(name not in result, "duplicate native CLI installation key")
        result[name] = value
    return result


def _document(raw):
    def invalid(value):
        raise ValueError("nonfinite native CLI installation JSON")
    return json.loads(raw, object_pairs_hook=_pairs, parse_constant=invalid)


def _native(st):
    return tuple(getattr(st, name) for name in _STAT)


def _read(path, limit):
    path = Path(path)
    _require(path.is_absolute() and path.resolve(strict=True) == path,
             "native CLI installation input must have an ordinary absolute path")
    before = path.lstat()
    _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
             "native CLI installation input must be a single-link regular file")
    _require(0 <= before.st_size <= limit, "native CLI installation input exceeds its extent")
    with path.open("rb") as stream:
        _require(_native(os.fstat(stream.fileno())) == _native(before),
                 "native CLI installation input changed while opening")
        raw = stream.read(limit + 1)
        _require(len(raw) == before.st_size and _native(os.fstat(stream.fileno())) == _native(before),
                 "native CLI installation input changed while reading")
    _require(_native(path.lstat()) == _native(before), "native CLI installation input changed")
    return raw, _native(before)


def _owner_names(profile):
    names = set(profile["route_source_files"])
    names.update(("cli.py", "hia_cli_native.py", "hia_cli_installation.py",
                  "hia_json_preflight_native.py", "hia_native_helpers.py"))
    _require(all(type(name) is str and Path(name).name == name for name in names),
             "invalid native CLI installation owner paths")
    return tuple(sorted(names))


def _admit_payload(payload, owners, sources):
    from .hia_cli_native import CLI_PROFILE, CONTROL_SCHEMA, FORMAT_SCHEMA, SCHEMA as BUNDLE_SCHEMA
    _require(set(payload) == set(MEMBERS), "native CLI installation needs both complete companions")
    bundle = _document(payload["manifest.json"])
    build = _document(payload["build.json"])
    keys = {"schema", "profile", "route_sources", "control_manifest", "control_manifest_sha256",
            "format_manifest", "format_manifest_sha256"}
    _require(type(bundle) is dict and set(bundle) == keys and bundle["schema"] == BUNDLE_SCHEMA
             and bundle["profile"] == CLI_PROFILE, "native CLI installation bundle profile differs")
    _require(type(build) is dict and build.get("schema") in
             ("hepta.hia.cli-native-build.v1", "hepta.hia.cli-native-build.v2")
             and build.get("scope") == "MATCHING_SOURCE_COLD_BUILD",
             "native CLI installation requires a matching-source cold build")
    _require(build.get("bundle") == bundle and build.get("optimization_control_profile") == CLI_PROFILE,
             "native CLI installation build and bundle differ")
    _require(build.get("retained_foreign_owners") == FOREIGN_OWNERS
             and build.get("optimization_semantic_checker_owned_by_HIA") is False
             and build.get("native_compiler_profile_expanded") is False
             and build.get("whole_cli_native") is False
             and build.get("whole_native_delivery_qualified") is False
             and build.get("production_activated") is False,
             "native CLI installation cannot expand the retained owner scope")
    _require(_digest(build.get("compiler_sha256")) and _digest(build.get("cold_report_sha256")),
             "native CLI installation requires exact compiler and cold identities")
    manifest = build.get("source_manifest")
    _require(type(manifest) is dict and manifest and
             all(type(name) is str and _digest(value) for name, value in manifest.items()),
             "native CLI installation lacks its complete source manifest")
    _require(type(build.get("owner_sources_before")) is dict and build["owner_sources_before"]
             and build["owner_sources_before"] == build.get("owner_sources_after")
             and all(manifest.get(name) == value for name, value in build["owner_sources_before"].items()),
             "native CLI installation build owner identity differs")
    _require(_digest(manifest.get("tools/install_hia_cli_native.py")),
             "native CLI installation author is outside the cold source domain")
    _require(set(owners) == set(_owner_names(CLI_PROFILE)), "native CLI installation owner domain differs")
    for name, raw in owners.items():
        _require(manifest.get("hepta/" + name) == sha256(raw).hexdigest(),
                 "native CLI installation package owner source differs: " + name)
    _require(bundle["route_sources"] == {name: sha256(owners[name]).hexdigest()
             for name in CLI_PROFILE["route_source_files"]}, "native CLI installation route differs")
    _require(set(sources) == {"control", "format"}, "native CLI installation source domain differs")
    children = build.get("children")
    _require(type(children) is dict and set(children) == {"control", "format"},
             "native CLI installation child build domain differs")
    for name, schema in (("control", CONTROL_SCHEMA), ("format", FORMAT_SCHEMA)):
        member = name + "/manifest.json"
        child = _document(payload[member])
        image_name = "cli-" + name + ".image.bin"
        _require(bundle[name + "_manifest"] == member
                 and bundle[name + "_manifest_sha256"] == sha256(payload[member]).hexdigest(),
                 "native CLI installation child manifest differs")
        _require(type(child) is dict and set(child) ==
                 {"schema", "source_sha256", "image_path", "image_sha256", "compiler_sha256"}
                 and child["schema"] == schema and child["image_path"] == image_name
                 and child["image_sha256"] == sha256(payload[name + "/" + image_name]).hexdigest()
                 and child["compiler_sha256"] == build["compiler_sha256"]
                 and child["source_sha256"] == sha256(sources[name]).hexdigest(),
                 "native CLI installation companion identity differs")
        _require(manifest.get("examples/hia_bootstrap/cli_" + name + ".hepta") == child["source_sha256"]
                 and type(children[name]) is dict and children[name].get("manifest") == child,
                 "native CLI installation companion is outside the cold source build")
    return build


def _capture_package(package, profile):
    owners = {}; sources = {}; captured = {}
    for name in _owner_names(profile):
        path = package / name
        captured[path] = _read(path, 4 << 20)
        owners[name] = captured[path][0]
    for name in ("control", "format"):
        path = package / "_data/examples/hia_bootstrap" / ("cli_" + name + ".hepta")
        captured[path] = _read(path, 1 << 20)
        sources[name] = captured[path][0]
    return owners, sources, captured


def _recheck(captured):
    for path, (raw, identity) in captured.items():
        _require(_read(path, len(raw)) == (raw, identity),
                 "native CLI installation capture changed: " + str(path))


def _admit_installation(package):
    root = package / SUBDIRECTORY
    for directory in (package / "_data", root):
        try:
            observed_directory = directory.lstat()
        except FileNotFoundError:
            return None
        _require(stat.S_ISDIR(observed_directory.st_mode)
                 and directory.resolve(strict=True) == directory,
                 "native CLI installation root must be an ordinary directory")
    from .hia_cli_native import CLI_PROFILE
    marker = root / "installation.json"
    captured = {marker: _read(marker, MANIFEST_LIMIT)}
    record = _document(captured[marker][0])
    _require(type(record) is dict and set(record) ==
             {"schema", "members", "owner_sources", "compiler_sha256", "cold_report_sha256",
              "selected_owner", "retained_foreign_owners", "whole_cli_native",
              "whole_core_native", "worker_native"}
             and record["schema"] == SCHEMA, "invalid native CLI installation record")
    payload = {}
    for name, limit in MEMBERS.items():
        path = root / "bundle" / name
        captured[path] = _read(path, limit)
        payload[name] = captured[path][0]
    owners, sources, package_capture = _capture_package(package, CLI_PROFILE)
    captured.update(package_capture)
    build = _admit_payload(payload, owners, sources)
    _require(record["members"] == {name: sha256(raw).hexdigest() for name, raw in payload.items()}
             and record["owner_sources"] == {name: sha256(raw).hexdigest() for name, raw in owners.items()}
             and record["compiler_sha256"] == build["compiler_sha256"]
             and record["cold_report_sha256"] == build["cold_report_sha256"]
             and record["selected_owner"] == "native-cli-control-format"
             and record["retained_foreign_owners"] == FOREIGN_OWNERS
             and record["whole_cli_native"] is False
             and record["whole_core_native"] is False
             and record["worker_native"] is False,
             "native CLI installation record changed its bound owner or artifact")
    _recheck(captured)
    return root / "bundle/manifest.json", captured


def installed_default_cli():
    """Select only this installed package's complete recorded native CLI bundle."""
    admitted = _admit_installation(Path(__file__).resolve().parent)
    if admitted is None:
        return None
    manifest, captured = admitted
    from .hia_cli_native import installed_cli
    owner = installed_cli(str(manifest))
    _recheck(captured)
    owner._selection_binding = (*owner._selection_binding,
                                *((path, value[0]) for path, value in captured.items()))
    owner._recorded_installation = True
    return owner
