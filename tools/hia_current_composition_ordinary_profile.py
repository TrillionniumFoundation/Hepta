"""Closed current1913 entry with complete fixed-data adapter dispatch.

The registry remains UNBOUND until actual supplier records are frozen. Neither
the declaration nor a caller can create data pins or select Python code. Old
1888/1889 callers keep their original entries and full acceptance domains.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_composition_ordinary_profile.py"
DOCUMENT = "docs/HIA_CURRENT_COMPOSITION_ORDINARY_V1.json"
SOURCE_PROFILE = "native-current-composition-1913-v1"
INPUT_PROFILE = "current-composition-1913-post-release-and-publication-v1"
SOURCES = (SELF, DOCUMENT)
EXECUTED_SOURCE = Path(__file__).read_bytes()
DOCUMENT_PIN = {"bytes":1738,"sha256":"9c29a33b4ed62ef767b673317a0d756edc07b57cc29724f32dab24c4f3b73ca0"}
DECLARATION_BYTES = "{\n  \"binding_policy\": \"No caller-supplied descriptor or pin; a reviewed successor must bind actual same-source records and explicit adapters before either entry may execute.\",\n  \"bindings\": {\n    \"ordinary_adapter\": null,\n    \"physical_component\": null,\n    \"source_relation\": null,\n    \"supplier\": null\n  },\n  \"budgets\": {\n    \"cleanup_seconds\": 3,\n    \"cold_seconds\": 180,\n    \"component_seconds\": 1830,\n    \"per_native_call_seconds\": 120,\n    \"release_observer_seconds\": 1830,\n    \"release_seconds\": 1800\n  },\n  \"input_profile\": \"current-composition-1913-post-release-and-publication-v1\",\n  \"native_domain\": {\n    \"authority_path\": \"docs/HIA_NATIVE_SOURCE_AUTHORITY.json\",\n    \"authority_paths\": 1913,\n    \"authority_pin\": {\n      \"bytes\": 114992,\n      \"sha256\": \"0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924\"\n    },\n    \"cold_source_files\": 1912,\n    \"contract_path\": \"docs/HIA_SELFHOST_CORE_SUPPORT.json\"\n  },\n  \"obligations\": {\n    \"chain_commands\": 6,\n    \"cold_checks\": 14,\n    \"cold_phases\": 60,\n    \"compiler_generations\": 3,\n    \"component_replays\": 6,\n    \"ordinary_graphs\": 14,\n    \"portable_assets\": 13,\n    \"publication_stages\": 7,\n    \"qualification_families\": 19\n  },\n  \"qualification\": {\n    \"cold_qualified\": false,\n    \"component_qualified\": false,\n    \"interface_only\": true,\n    \"native_execution_authorized\": false,\n    \"ordinary_qualified\": false,\n    \"whole_delivery_qualified\": false\n  },\n  \"retained_input_profiles\": [\n    \"enum-workspace-1888-post-release-and-publication-v1\",\n    \"unified-runtime-1889-post-release-and-publication-v1\"\n  ],\n  \"schema\": \"hepta.hia.current-composition-ordinary-interface.v1\",\n  \"source_profile\": \"native-current-composition-1913-v1\",\n  \"state\": \"UNBOUND\"\n}\n".encode("utf-8")
MISSING_BINDINGS = ("source_relation", "supplier", "physical_component", "ordinary_adapter")
_FILE_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid",
                "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
_DIR_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid")


class ProfileUnbound(ValueError):
    """A declared interface has no authority to execute the requested phase."""
    def __init__(self, operation):
        self.operation = operation
        self.profile = SOURCE_PROFILE
        self.missing = MISSING_BINDINGS
        self.native_execution_authorized = False
        super().__init__("current1913 ordinary profile is UNBOUND for " + operation
                         + ": " + ", ".join(self.missing))


def require(ok, message):
    if not ok:
        raise ValueError("current1913 ordinary interface: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _unique(pairs):
    result = {}
    for key, value in pairs:
        require(type(key) is str and key not in result, "duplicate or non-string JSON key")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError("current1913 ordinary interface: non-finite JSON value")


def declaration(raw):
    """Admit a complete source-fixed declaration, never a caller's receipt."""
    require(type(raw) is bytes and pin(raw) == DOCUMENT_PIN
            and raw == DECLARATION_BYTES, "complete registered declaration differs")
    value = json.loads(raw, object_pairs_hook=_unique, parse_constant=_invalid_constant)
    require((json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode() == raw,
            "canonical complete declaration required")
    require(value["state"] in ("UNBOUND", "BOUND") and value["source_profile"] == SOURCE_PROFILE
            and value["input_profile"] == INPUT_PROFILE
            and set(value["bindings"]) == set(MISSING_BINDINGS)
            and (value["state"] != "UNBOUND"
                 or all(item is None for item in value["bindings"].values()))
            and value["qualification"] == {
                "interface_only": value["state"] == "UNBOUND", "native_execution_authorized": False,
                "cold_qualified": False, "component_qualified": False,
                "ordinary_qualified": False, "whole_delivery_qualified": False},
            "an interface declaration cannot grant execution qualification")
    return value


def _physical_read(root, name):
    """Capture either fixed registered input through bounded no-follow descriptors."""
    require(type(name) is str and name in SOURCES, "undeclared source path")
    relative = PurePosixPath(name)
    require(not relative.is_absolute() and ".." not in relative.parts,
            "canonical relative source path required")
    folders, descriptors = [], []
    try:
        parent = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW)
        descriptors.append(parent)
        folders.append(tuple(getattr(os.fstat(parent), key) for key in _DIR_FIELDS))
        for part in relative.parts[:-1]:
            parent = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW,
                             dir_fd=parent)
            descriptors.append(parent)
            folders.append(tuple(getattr(os.fstat(parent), key) for key in _DIR_FIELDS))
        fd = os.open(relative.name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=parent)
        descriptors.append(fd)
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 < before.st_size <= 1 << 20, "bounded single-link regular source required")
        raw = b"".join(os.pread(fd, min(1 << 20, before.st_size - at), at)
                       for at in range(0, before.st_size, 1 << 20))
        stamp = tuple(getattr(before, key) for key in _FILE_FIELDS)
        require(len(raw) == before.st_size
                and tuple(getattr(os.fstat(fd), key) for key in _FILE_FIELDS) == stamp
                and tuple(getattr(os.stat(relative.name, dir_fd=parent, follow_symlinks=False), key)
                          for key in _FILE_FIELDS) == stamp,
                "registered input changed while captured")
        return raw, stamp, tuple(folders)
    finally:
        for fd in reversed(descriptors):
            os.close(fd)


def _capture_declaration(root):
    require(Path(root).resolve(strict=True) == ROOT, "entry belongs to another executing checkout")
    captured = {name: _physical_read(ROOT, name) for name in SOURCES}
    require(captured[SELF][0] == EXECUTED_SOURCE, "executing profile source differs")
    value = declaration(captured[DOCUMENT][0])
    return value, captured


def _verify(captured):
    require(type(captured) is dict and set(captured) == set(SOURCES),
            "complete registered capture required")
    for name, before in captured.items():
        require(_physical_read(ROOT, name) == before, "registered input changed after admission")
    require(captured[SELF][0] == EXECUTED_SOURCE, "executing profile source changed")


def _refuse_unbound(root, operation):
    require(operation in ("ordinary", "component"), "unknown operation")
    value, captured = _capture_declaration(root)
    failure = None
    try:
        require(value["state"] == "UNBOUND", "undeclared binding state")
        raise ProfileUnbound(operation)
    except BaseException as error:
        failure = error
        raise
    finally:
        try:
            _verify(captured)
        except BaseException as error:
            if failure is None:
                raise
            failure.add_note("postflight registered source verification failed: " + repr(error))


def _request(root, operation, *, write=False, args=None):
    from tools import hia_current_composition_ordinary_binding as binding
    if binding.REGISTRY[SOURCE_PROFILE] is None:
        return _refuse_unbound(root, operation)
    value, captured = _capture_declaration(root)
    failure = None
    try:
        selected = binding.registry(SOURCE_PROFILE)
        expected = {"source_relation": binding.pin(binding.canonical(selected["relations"])),
            "supplier": binding.pin(binding.canonical(selected["supplier"])),
            "physical_component": selected["physical"]["current_record"],
            "ordinary_adapter": binding.pin(binding.canonical(selected["adapters"]))}
        require(value["state"] == "BOUND" and value["bindings"] == expected,
                "fixed declaration and complete registry differ")
        return binding.dispatch(root, operation, profile=SOURCE_PROFILE, write=write, args=args)
    except BaseException as error:
        failure = error
        raise
    finally:
        try:
            _verify(captured)
        except BaseException as error:
            if failure is None:
                raise
            failure.add_note("postflight registered source verification failed: " + repr(error))


def prepare(root=ROOT, *, write=False, profile=SOURCE_PROFILE):
    require(type(profile) is str and profile == SOURCE_PROFILE, "unknown source profile")
    require(type(write) is bool, "write must be a bool")
    return _request(root, "ordinary", write=write)


def component(args):
    profile = getattr(args, "native_input_profile", None)
    require(type(profile) is str and profile == INPUT_PROFILE, "unknown native input profile")
    return _request(ROOT, "component", args=args)
