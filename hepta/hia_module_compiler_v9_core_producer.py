"""Explicit current-source composition of HIA Core admission and v9 codegen.

The existing whole primitive Core image owns declaration/body policy. Strict
decoding, snapshots, normalization, VerifiedProgram custody, process ownership
and publication remain hosted. Neither a manifest nor a retained observation
is a general refinement proof or execution authority.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import ctypes
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import threading
import time
from uuid import uuid4

from . import hia_module_compiler_v9_producer as module
from . import hia_core_admission_native as core
from . import hia_native_helpers as helpers
from .hia_program_selfhost import SelfhostBuildRejected
from .hia_producer_scope_state import COMPILER_PRODUCER
from .hia_current_module_sources import (module_profile_for_producer,
    module_native_core_source_count_contract, MODULE_CORE_SOURCE_COUNT_V1,
    MODULE_CORE_SOURCE_COUNT_V2, MODULE_CORE_SOURCE_COUNT_V3)

ROOT = module.ROOT
PROFILE = "hia.current-v9-module-native-core-compiler-linux-x86_64.v1"
WORKER_PROFILE = module_profile_for_producer(__name__.rsplit(".", 1)[-1])["profile"]
SCHEMA = "hepta.audit.current-v9-module-native-core-installation.v1"
SOURCE_MAP_SCHEMA = "hepta.audit.current-v9-module-native-core-source-map.v1"
BUILD_SCHEMA = "hepta.audit.current-v9-module-native-core-build.v1"
OBSERVATION_SCHEMA = "hepta.hia.module-v9-native-core-observation.v1"
SOURCE_COUNT_V1, SOURCE_COUNT_V2 = MODULE_CORE_SOURCE_COUNT_V1, MODULE_CORE_SOURCE_COUNT_V2
PROFILE_V2 = "hia.current-v9-module-native-core-compiler-linux-x86_64.v2"
SCHEMA_V2 = "hepta.audit.current-v9-module-native-core-installation.v2"
SOURCE_MAP_SCHEMA_V2 = "hepta.audit.current-v9-module-native-core-source-map.v2"
BUILD_SCHEMA_V2 = "hepta.audit.current-v9-module-native-core-build.v2"
SOURCE_COUNT_V3 = MODULE_CORE_SOURCE_COUNT_V3
PROFILE_V3 = "hia.current-v9-module-native-core-compiler-linux-x86_64.v3"
SCHEMA_V3 = "hepta.audit.current-v9-module-native-core-installation.v3"
SOURCE_MAP_SCHEMA_V3 = "hepta.audit.current-v9-module-native-core-source-map.v3"
BUILD_SCHEMA_V3 = "hepta.audit.current-v9-module-native-core-build.v3"
# Only v3 applies this complete-capture count, including the one SUPPORT.
# Retained v1/v2 keep their original count and byte-bound semantics.
MAX_CORE_SOURCE_FILES = 4096
CORE_SOURCE = "examples/hia_bootstrap/core_admission.hepta"
# Complete output of the current Core author, including its native diagnostics.
# This binds new builds; it does not relabel an earlier Core compilation.
CORE_SOURCE_SHA = "8cc5460de17b1f3a56cf2e74952fbc4100f9a499c9d8ed20a296eba4ede75d83"
MODULE_FILES = tuple(sorted((*module.IMAGE_FILES, *module.RECORD_FILES,
                             "compiler-manifest.json", "module-manifest.json")))
CORE_FILES = ("core-source-map.json", "core-helpers.json", "core-build-observation.json",
    "core-admission.manifest.json", "core-admission.build.json", "core-admission.image.bin",
    "core-admission.input.bin", "core-admission.output.bin", "core-admission.request.json",
    "core-admission.receipt.json", "core-admission.stdout.log", "core-admission.stderr.log",
    "core-admission-owner.json")
FILES = tuple(sorted((*MODULE_FILES, *CORE_FILES)))
EMPTY_FILES = frozenset({"core-admission.stderr.log"})
LIMIT, SOURCE_FILE_LIMIT = module.LIMIT, module.SOURCE_FILE_LIMIT
canonical, same_json, digest = module.canonical, module.same_json, module.digest


def require(condition, message):
    if not condition:
        raise SelfhostBuildRejected("E_HIA_MODULE_V9_CORE_INSTALLATION", message)


def read_artifact(path, *, allow_empty=False):
    """Retain the existing file policy; only the named stderr may be empty."""
    if not allow_empty:
        return module._read(path, LIMIT)
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid in (0, os.getuid()) and not before.st_mode & 0o022
            and 0 <= before.st_size <= LIMIT, "ordinary bounded native stderr required")
        raw = stream.read(LIMIT + 1)
        after = os.fstat(stream.fileno())
    fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns", "st_mode", "st_uid", "st_nlink")
    identity = tuple(getattr(before, name) for name in fields)
    require(len(raw) == before.st_size and identity == tuple(getattr(after, name) for name in fields),
            "native stderr changed during capture")
    return helpers._Snapshot(path, raw, identity)


def _capture_sources_v1():
    from tools.hia_selfhost_contract import CONTRACT_PATH, validated_snapshot
    contract, expected = validated_snapshot()
    source_identity = contract.get("source_identity") if type(contract) is dict else None
    cold_files = source_identity.get("files") if type(source_identity) is dict else None
    # The original bound counts source members. The one fixed generated
    # contract is separately bound by the same validated snapshot and remains
    # in the complete capture, final map and every source recheck below.
    require(type(cold_files) is dict and CONTRACT_PATH not in cold_files
        and 0 < len(cold_files) <= module.MAX_SOURCE_FILES
        and type(expected) is dict and set(expected) == set(cold_files) | {CONTRACT_PATH}
        and all(expected[name] == pin for name, pin in cold_files.items())
        and helpers._digest(expected[CONTRACT_PATH])
        and set(module.source_paths()) <= set(expected) and CORE_SOURCE in expected,
        "complete current compiler and Core source inventory required")
    captures, files = [], {}
    for name, expected_sha in sorted(expected.items()):
        item = module._read(ROOT / name, SOURCE_FILE_LIMIT)
        require(digest(item.raw) == expected_sha, "current composition source differs: " + name)
        files[name] = {"bytes": len(item.raw), "sha256": expected_sha}
        captures.append(item)
    require(files[CORE_SOURCE]["sha256"] == CORE_SOURCE_SHA,
            "explicit composition requires its existing v9-capable Core owner source")
    raw = canonical({"schema": SOURCE_MAP_SCHEMA, "files": files})
    require(len(raw) <= LIMIT, "current Core composition source map exceeds its original bound")
    for item in captures:
        require(module._read(item.path, SOURCE_FILE_LIMIT) == item, "composition source changed during capture")
    return raw, tuple(captures)


def source_count_schemas(selection):
    require(type(selection) is str and selection in (SOURCE_COUNT_V1, SOURCE_COUNT_V2, SOURCE_COUNT_V3),
            "explicit supported Core source-count contract required")
    if selection == SOURCE_COUNT_V1:
        return SCHEMA, PROFILE, SOURCE_MAP_SCHEMA, BUILD_SCHEMA
    if selection == SOURCE_COUNT_V2:
        return SCHEMA_V2, PROFILE_V2, SOURCE_MAP_SCHEMA_V2, BUILD_SCHEMA_V2
    return SCHEMA_V3, PROFILE_V3, SOURCE_MAP_SCHEMA_V3, BUILD_SCHEMA_V3


def source_count_contract_for_manifest(value):
    require(type(value) is dict, "closed current native Core composition required")
    if value.get("schema") == SCHEMA and value.get("profile") == PROFILE:
        require("source_count_contract" not in value,
                "v1 Core composition cannot select a v2 source-count contract")
        return SOURCE_COUNT_V1
    if value.get("schema") == SCHEMA_V3 and value.get("profile") == PROFILE_V3:
        require(same_json(value.get("source_count_contract"),
                         module_native_core_source_count_contract(SOURCE_COUNT_V3)),
                "closed current native Core composition source-count contract required")
        return SOURCE_COUNT_V3
    require(value.get("schema") == SCHEMA_V2 and value.get("profile") == PROFILE_V2
        and same_json(value.get("source_count_contract"),
                      module_native_core_source_count_contract(SOURCE_COUNT_V2)),
        "closed current native Core composition source-count contract required")
    return SOURCE_COUNT_V2


def _source_graph_v2(files, module_names, cold_names):
    declaration = module_native_core_source_count_contract(SOURCE_COUNT_V2)
    contract_path = declaration["generated_contract_path"]
    domains = {
        "module": {"members": list(module_names), "files": len(module_names),
                   "bytes": sum(files[name]["bytes"] for name in module_names)},
        "cold": {"members": list(cold_names), "files": len(cold_names),
                 "bytes": sum(files[name]["bytes"] for name in cold_names)},
        "generated_contract": {"path": contract_path, **files[contract_path]},
        "complete_capture": {"files": len(files),
                             "bytes": sum(row["bytes"] for row in files.values())}}
    return canonical({"schema": SOURCE_MAP_SCHEMA_V2,
        "source_count_contract": declaration, "source_domains": domains, "files": files})


def _capture_sources_v2():
    from tools.hia_selfhost_contract import CONTRACT_PATH, validated_snapshot
    contract, expected = validated_snapshot()
    source_identity = contract.get("source_identity") if type(contract) is dict else None
    cold_files = source_identity.get("files") if type(source_identity) is dict else None
    module_names = module.source_paths()
    declaration = module_native_core_source_count_contract(SOURCE_COUNT_V2)
    require(declaration["module_maximum_files"] == module.MAX_SOURCE_FILES
        and declaration["maximum_source_file_bytes"] == SOURCE_FILE_LIMIT
        and declaration["maximum_source_map_bytes"] == LIMIT
        and declaration["maximum_manifest_bytes"] == module.MANIFEST_LIMIT
        and declaration["generated_contract_path"] == CONTRACT_PATH
        and type(module_names) is tuple and 0 < len(module_names) <= module.MAX_SOURCE_FILES
        and all(type(name) is str for name in module_names)
        and module_names == tuple(sorted(set(module_names)))
        and type(cold_files) is dict and cold_files and CONTRACT_PATH not in cold_files
        and all(type(name) is str and helpers._digest(pin) for name, pin in cold_files.items())
        and type(expected) is dict and set(expected) == set(cold_files) | {CONTRACT_PATH}
        and all(expected[name] == pin for name, pin in cold_files.items())
        and helpers._digest(expected[CONTRACT_PATH])
        and set(module_names) <= set(expected) and CONTRACT_PATH in module_names
        and CORE_SOURCE in cold_files,
        "complete separate module and cold source domains required")
    cold_names = tuple(sorted(cold_files))
    # A zero-size lower bound rejects an oversized whole map before any file
    # capture. It is never returned as a source identity or used as a file pin.
    minimum = {name: {"bytes": 0, "sha256": pin} for name, pin in expected.items()}
    require(len(_source_graph_v2(minimum, module_names, cold_names)) <= LIMIT,
            "current Core composition source map exceeds its original bound")
    captures, files = [], {}
    for name, expected_sha in sorted(expected.items()):
        item = module._read(ROOT / name, SOURCE_FILE_LIMIT)
        require(digest(item.raw) == expected_sha, "current composition source differs: " + name)
        files[name] = {"bytes": len(item.raw), "sha256": expected_sha}
        captures.append(item)
    require(files[CORE_SOURCE]["sha256"] == CORE_SOURCE_SHA,
            "explicit composition requires its existing v9-capable Core owner source")
    raw = _source_graph_v2(files, module_names, cold_names)
    require(len(raw) <= LIMIT, "current Core composition source map exceeds its original bound")
    require(module.source_paths() == module_names, "composition source members changed during capture")
    for item in captures:
        require(module._read(item.path, SOURCE_FILE_LIMIT) == item, "composition source changed during capture")
    return raw, tuple(captures)


def _source_graph_v3(files, module_names, cold_names):
    declaration = module_native_core_source_count_contract(SOURCE_COUNT_V3)
    contract_path = declaration["generated_contract_path"]
    domains = {
        "module": {"members": list(module_names), "files": len(module_names),
                   "bytes": sum(files[name]["bytes"] for name in module_names)},
        "cold": {"members": list(cold_names), "files": len(cold_names),
                 "bytes": sum(files[name]["bytes"] for name in cold_names)},
        "generated_contract": {"path": contract_path, **files[contract_path]},
        "complete_capture": {"files": len(files),
                             "bytes": sum(row["bytes"] for row in files.values())}}
    return canonical({"schema": SOURCE_MAP_SCHEMA_V3,
        "source_count_contract": declaration, "source_domains": domains, "files": files})


def _capture_sources_v3():
    from tools.hia_selfhost_contract import CONTRACT_PATH, validated_snapshot
    contract, expected = validated_snapshot()
    source_identity = contract.get("source_identity") if type(contract) is dict else None
    cold_files = source_identity.get("files") if type(source_identity) is dict else None
    module_names = module.source_paths()
    declaration = module_native_core_source_count_contract(SOURCE_COUNT_V3)
    require(declaration["module_maximum_files"] == module.MAX_SOURCE_FILES
        and declaration["maximum_source_file_bytes"] == SOURCE_FILE_LIMIT
        and declaration["maximum_source_map_bytes"] == LIMIT
        and declaration["maximum_manifest_bytes"] == module.MANIFEST_LIMIT
        and declaration["generated_contract_path"] == CONTRACT_PATH
        and type(module_names) is tuple and 0 < len(module_names) <= module.MAX_SOURCE_FILES
        and all(type(name) is str for name in module_names)
        and module_names == tuple(sorted(set(module_names)))
        and type(cold_files) is dict and cold_files and CONTRACT_PATH not in cold_files
        and all(type(name) is str and helpers._digest(pin) for name, pin in cold_files.items())
        and declaration["complete_capture_maximum_files"] == MAX_CORE_SOURCE_FILES
        and declaration["generated_contract_included_in_complete_capture_count"] is True
        and type(expected) is dict and 0 < len(expected) <= MAX_CORE_SOURCE_FILES
        and set(expected) == set(cold_files) | {CONTRACT_PATH}
        and all(expected[name] == pin for name, pin in cold_files.items())
        and helpers._digest(expected[CONTRACT_PATH])
        and set(module_names) <= set(expected) and CONTRACT_PATH in module_names
        and CORE_SOURCE in cold_files,
        "complete current compiler and Core source inventory required by explicit v3 domains")
    cold_names = tuple(sorted(cold_files))
    # A zero-size lower bound rejects an oversized whole map before any file
    # capture. It is never returned as a source identity or used as a file pin.
    minimum = {name: {"bytes": 0, "sha256": pin} for name, pin in expected.items()}
    require(len(_source_graph_v3(minimum, module_names, cold_names)) <= LIMIT,
            "current Core composition source map exceeds its original bound")
    captures, files = [], {}
    for name, expected_sha in sorted(expected.items()):
        item = module._read(ROOT / name, SOURCE_FILE_LIMIT)
        require(digest(item.raw) == expected_sha, "current composition source differs: " + name)
        files[name] = {"bytes": len(item.raw), "sha256": expected_sha}
        captures.append(item)
    require(files[CORE_SOURCE]["sha256"] == CORE_SOURCE_SHA,
            "explicit composition requires its existing v9-capable Core owner source")
    raw = _source_graph_v3(files, module_names, cold_names)
    require(len(raw) <= LIMIT, "current Core composition source map exceeds its original bound")
    require(module.source_paths() == module_names, "composition source members changed during capture")
    for item in captures:
        require(module._read(item.path, SOURCE_FILE_LIMIT) == item, "composition source changed during capture")
    return raw, tuple(captures)


def capture_sources(*, source_count_contract=SOURCE_COUNT_V1):
    source_count_schemas(source_count_contract)
    if source_count_contract == SOURCE_COUNT_V1:
        return _capture_sources_v1()
    if source_count_contract == SOURCE_COUNT_V2:
        return _capture_sources_v2()
    return _capture_sources_v3()


def composition_manifest_value(source_map_sha256, files, *, source_count_contract=SOURCE_COUNT_V1):
    schema, profile, _source_schema, _build_schema = source_count_schemas(source_count_contract)
    value = {"schema": schema, "profile": profile, "target": module.TARGET,
        "qualification": "development", "source_map_sha256": source_map_sha256, "files": files}
    if source_count_contract in (SOURCE_COUNT_V2, SOURCE_COUNT_V3):
        value["source_count_contract"] = module_native_core_source_count_contract(source_count_contract)
    return value


def helper_value(core_manifest_sha256):
    require(helpers._digest(core_manifest_sha256), "exact Core manifest pin required")
    return {"schema": helpers.SCHEMA, "target": helpers.TARGET, "abi": helpers.ABI,
        "helpers": [{"selector": core.SELECTOR, "manifest_path": "core-admission.manifest.json",
                     "manifest_sha256": core_manifest_sha256}]}


def _composition_scope_v1():
    return {"primitive_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
        "core_declarations_and_body_policy": "selected existing HIA whole primitive Core owner",
        "native_core_helpers": 1, "module_native_build_calls": 38, "core_native_compile_calls": 1,
        "core_native_compile_wall_seconds": 20, "core_native_compile_cpu_seconds": 10,
        "core_native_compile_address_bytes": 256 << 20, "core_native_compile_stack_bytes": 8 << 20,
        "cleanup_seconds": 3, "output_kinds": ["object"], "codegen_kinds": ["canonical"],
        "hosted_boundaries": ["strict decode", "bounded snapshots", "normalization",
            "VerifiedProgram custody", "scratch allocation", "process ownership", "publication", "worker journal"],
        "retained_observation_restores_physical_custody": False, "default_selected": False,
        "whole_worker_self_hosted": False, "general_refinement_proved": False,
        "full_cold_qualification_passed": False, "execution_authority": False}


def composition_scope(*, source_count_contract=SOURCE_COUNT_V1):
    source_count_schemas(source_count_contract)
    result = _composition_scope_v1()
    if source_count_contract in (SOURCE_COUNT_V2, SOURCE_COUNT_V3):
        result["source_count_contract"] = module_native_core_source_count_contract(source_count_contract)
    return result


def check_core_build(files, source_map, module_selection, *, source_count_contract=SOURCE_COUNT_V1):
    _schema, _profile, _source_schema, build_schema = source_count_schemas(source_count_contract)
    manifest = module._decode(files["core-admission.manifest.json"])
    image = files["core-admission.image.bin"]
    require(same_json(manifest, {"schema": core.SCHEMA, "source_sha256": CORE_SOURCE_SHA,
        "image_path": "core-admission.image.bin", "image_sha256": digest(image),
        "compiler_sha256": module.COLD_IMAGE_SHA}), "current Core owner manifest differs")
    source = files["core-admission.input.bin"]
    require(source == module._read(ROOT / CORE_SOURCE, SOURCE_FILE_LIMIT).raw and digest(source) == CORE_SOURCE_SHA,
            "Core compiler input differs from the complete existing HIA owner")
    request = module._decode(files["core-admission.request.json"])
    expected_keys = {"format", "image", "image_sha256", "source", "source_sha256",
                     "capacity", "workspace_size", "workspace_fill", "output"}
    require(type(request) is dict and set(request) == expected_keys
        and request["format"] == "flat-x86-64" and request["image_sha256"] == module.COLD_IMAGE_SHA
        and request["source_sha256"] == CORE_SOURCE_SHA
        and type(request["capacity"]) is int and request["capacity"] == LIMIT
        and type(request["workspace_size"]) is int and request["workspace_size"] == LIMIT
        and type(request["workspace_fill"]) is int and request["workspace_fill"] == 0,
        "Core compilation request changed its original profile or capacities")
    for field, basename in (("image", "cold-compiler.image.bin"),
            ("source", "core-admission.input.bin"), ("output", "core-admission.output.bin")):
        value = request[field]
        require(type(value) is str and Path(value).is_absolute() and ".." not in Path(value).parts
            and Path(value).name == basename, "original Core build request path differs")
    build = module._decode(files["core-admission.build.json"])
    receipt = module._decode(files["core-admission.receipt.json"])
    raw_result = module._decode(files["core-admission.stdout.log"])
    require(type(build) is dict and build.get("schema") == "hepta.hia.core-admission-build.v1"
        and build.get("status") == "NATIVE_CANDIDATE_BUILT"
        and same_json(build.get("manifest"), manifest)
        and same_json(build.get("source_manifest"), {name: row["sha256"] for name, row in source_map.items()})
        and build.get("cold_report_sha256") == digest(files["cold-report.json"])
        and same_json(build.get("native_compile_receipt"), receipt)
        and build.get("production_activated") is False and build.get("whole_stack_rewritten_in_hia") is False,
        "Core owner build does not consume this current module cold source")
    from tools.hia_selfhost_contract import PROFILE as COLD_PROFILE
    require(build.get("profile") == COLD_PROFILE, "Core owner used another compiler profile")
    require(type(receipt) is dict and receipt.get("status") == "returned"
        and type(receipt.get("abi_status")) is int and receipt["abi_status"] == 0
        and type(receipt.get("core_u32")) is int and receipt["core_u32"] == len(image)
        and 0 < len(image) <= LIMIT and receipt.get("source_unchanged") is True
        and receipt.get("forbidden_compiler_modules_loaded") == []
        and receipt.get("input_sha256") == receipt.get("source_sha256") == CORE_SOURCE_SHA
        and type(receipt.get("input_bytes")) is int and receipt["input_bytes"] == len(source)
        and receipt.get("artifact_sha256") == receipt.get("image_sha256") == module.COLD_IMAGE_SHA
        and receipt.get("format") == "flat-x86-64" and receipt.get("case") == "core-admission"
        and receipt.get("runner_sha256") == source_map["tools/hia_selfhost_child.py"]["sha256"]
        and receipt.get("produced_sha256") == digest(image)
        and type(receipt.get("produced_bytes")) is int and receipt["produced_bytes"] == len(image),
        "Core owner lacks its exact successful native compiler observation")
    native_fields = {"status", "result_u64", "abi_status", "return_encoding", "core_u32",
        "source_sha256", "image_sha256", "output_sha256", "source_unchanged", "output_unchanged",
        "workspace_header", "native_elapsed_ns", "forbidden_compiler_modules_loaded",
        "loader_operations", "limits"}
    retained_fields = {"case", "input_sha256", "input_bytes", "artifact_sha256", "format",
        "runner_sha256", "wall_elapsed_ns", "produced_image", "produced_bytes", "produced_sha256"}
    require(type(raw_result) is dict and set(raw_result) == native_fields
        and set(receipt) == native_fields | retained_fields
        and all(same_json(receipt.get(k), v) for k, v in raw_result.items())
        and raw_result["status"] == "returned" and raw_result["core_u32"] == len(image)
        and type(raw_result["result_u64"]) is int and raw_result["result_u64"] == len(image)
        and raw_result["return_encoding"] == "zero-extended-u32"
        and raw_result["output_unchanged"] is False
        and type(raw_result["native_elapsed_ns"]) is int
        and type(receipt["wall_elapsed_ns"]) is int
        and 0 <= raw_result["native_elapsed_ns"] <= receipt["wall_elapsed_ns"]
        and files["core-admission.stderr.log"] == b"", "Core raw native result differs")
    produced = receipt["produced_image"]
    require(type(produced) is str and Path(produced).is_absolute()
        and ".." not in Path(produced).parts and Path(produced).name == "core-admission.image.bin"
        and Path(produced).parent == Path(request["source"]).parent == Path(request["output"]).parent,
        "Core native output lineage differs")
    expected_limits = {"cpu_seconds": 10, "address_bytes": 256 << 20, "core_dumpable": False,
        "stack_bytes": 8 << 20, "output_capacity": LIMIT, "workspace_bytes": LIMIT}
    require(same_json(receipt.get("limits"), expected_limits), "Core compiler resource limits differ")
    output = files["core-admission.output.bin"]
    require(len(output) == LIMIT and digest(output) == receipt.get("output_sha256")
        and output[:len(image)] == image and output[len(image):] == b"\xa5" * (LIMIT - len(image)),
        "Core image differs from its original native output prefix or retained tail")
    observation = module._decode(files["core-build-observation.json"])
    owner = observation.get("owner") if type(observation) is dict else None
    require(type(observation) is dict and set(observation) == {"schema", "status", "head", "scope",
        "source_map_sha256", "module_manifest_sha256", "core_manifest_sha256", "owner", "source_unchanged",
        "original_output_reconciled_after_ECHILD", "physical_custody_restored_by_publication"}
        and observation["schema"] == build_schema and observation["status"] == "CURRENT_V9_NATIVE_CORE_BUILT"
        and observation["head"] == module_selection.proof["head"]
        and observation["source_map_sha256"] == digest(files["core-source-map.json"])
        and observation["module_manifest_sha256"] == digest(files["module-manifest.json"])
        and observation["core_manifest_sha256"] == digest(files["core-admission.manifest.json"])
        and same_json(observation["scope"], composition_scope(source_count_contract=source_count_contract))
        and observation["source_unchanged"] is True
        and observation["original_output_reconciled_after_ECHILD"] is True
        and observation["physical_custody_restored_by_publication"] is False
        and module.completed_owner(owner)
        and owner.get("receipt_sha256") == digest(files["core-admission-owner.json"])
        and same_json({k: v for k, v in owner.items() if k not in ("receipt_sha256", "supervisor_returncode")},
                      module._decode(files["core-admission-owner.json"])),
        "Core composition lacks its original completed bounded owner")
    return manifest


class ModuleV9CoreSelection:
    """Validate the complete package before any additional Core image mapping."""
    def __init__(self, path, expected_sha256):
        path = Path(path).absolute()
        require(helpers._digest(expected_sha256), "exact native Core composition pin required")
        manifest = module._read(path, module.MANIFEST_LIMIT)
        require(digest(manifest.raw) == expected_sha256, "Core composition differs from its operator pin")
        value = module._decode(manifest.raw)
        source_count_contract = source_count_contract_for_manifest(value)
        schema, profile, _source_schema, _build_schema = source_count_schemas(source_count_contract)
        fields = {"schema", "profile", "target", "qualification", "source_map_sha256", "files"}
        if source_count_contract in (SOURCE_COUNT_V2, SOURCE_COUNT_V3):
            fields.add("source_count_contract")
        require(type(value) is dict and set(value) == fields
            and value["schema"] == schema and value["profile"] == profile
            and value["target"] == module.TARGET and value["qualification"] == "development"
            and helpers._digest(value["source_map_sha256"]) and type(value["files"]) is dict
            and set(value["files"]) == set(FILES), "closed current native Core composition required")
        self.root, self.value, self.sha256 = path.parent, value, expected_sha256
        self.snapshots = [(manifest, False)]
        files = {}
        for name in FILES:
            item = read_artifact(path.parent / name, allow_empty=name in EMPTY_FILES)
            require(same_json(value["files"][name], {"bytes": len(item.raw), "sha256": digest(item.raw)}),
                    "native Core composition artifact differs: " + name)
            files[name] = item.raw
            self.snapshots.append((item, name in EMPTY_FILES))
        source_raw, self.sources = capture_sources(source_count_contract=source_count_contract)
        require(files["core-source-map.json"] == source_raw
            and value["source_map_sha256"] == digest(source_raw), "complete Core composition source closure differs")
        self.module_source_names = module.source_paths()
        self.module_path = path.parent / "module-manifest.json"
        self.module_selection = module.ModuleV9Selection(self.module_path, digest(files["module-manifest.json"]))
        self.core_manifest = check_core_build(files, module._decode(source_raw)["files"], self.module_selection,
            source_count_contract=source_count_contract)
        self.core_manifest_path = path.parent / "core-admission.manifest.json"
        self.helper_path = path.parent / "core-helpers.json"
        self.helper_sha256 = digest(files["core-helpers.json"])
        require(files["core-helpers.json"] == canonical(helper_value(digest(files["core-admission.manifest.json"]))),
                "composition must select exactly its single original HIA Core owner")
        self._preimage = canonical({"manifest": value, "core": self.core_manifest})
        self.check()

    def _check_requirements(self):
        requirements = self.module_selection._check_requirements()
        require(module.source_paths() == self.module_source_names, "composition source members changed")
        require(canonical({"manifest": self.value, "core": self.core_manifest}) == self._preimage,
                "composition metadata changed")
        for item, empty in self.snapshots:
            require(read_artifact(item.path, allow_empty=empty) == item, "Core composition artifact changed")
        return requirements + [(item, SOURCE_FILE_LIMIT, "E_HIA_MODULE_V9_CORE_INSTALLATION",
                                "Core composition source changed") for item in self.sources]

    def check(self):
        module._check_observations(self._check_requirements())

    def _identity_fields_v1(self, module_identity):
        return deepcopy({"schema": SCHEMA, "profile": PROFILE, "manifest_sha256": self.sha256,
            "source_map_sha256": self.value["source_map_sha256"],
            "module_installation": module_identity,
            "native_helpers_sha256": self.helper_sha256,
            "core_admission": {"schema": core.SCHEMA,
                "manifest_sha256": self.value["files"]["core-admission.manifest.json"]["sha256"],
                "source_sha256": CORE_SOURCE_SHA, "image_sha256": self.core_manifest["image_sha256"],
                "compiler_sha256": module.COLD_IMAGE_SHA},
            "qualification": "development", "scope": composition_scope()})

    def _identity_fields(self, module_identity):
        selection = source_count_contract_for_manifest(self.value)
        result = self._identity_fields_v1(module_identity)
        if selection == SOURCE_COUNT_V2:
            result.update(schema=SCHEMA_V2, profile=PROFILE_V2,
                source_count_contract=module_native_core_source_count_contract(selection),
                scope=composition_scope(source_count_contract=selection))
        if selection == SOURCE_COUNT_V3:
            result.update(schema=SCHEMA_V3, profile=PROFILE_V3,
                source_count_contract=module_native_core_source_count_contract(selection),
                scope=composition_scope(source_count_contract=selection))
        return result

    def identity(self):
        self.check()
        return self._identity_fields(self.module_selection.identity())


def validate_observation(observation, program, binding):
    require(type(observation) is dict and set(observation) == {"schema", "observation_scope", "invocation",
        "canonical_core_sha256", "canonical_bytes", "native_entry_completed", "return_status",
        "owner_binding", "hosted_declaration_or_body_policy_used", "receipt_authorizes_execution"}
        and observation["schema"] == OBSERVATION_SCHEMA
        and type(observation["observation_scope"]) is str
        and re.fullmatch(r"[0-9a-f]{32}", observation["observation_scope"]) is not None
        and type(observation["invocation"]) is int and 1 <= observation["invocation"] <= 0xffffffffffffffff
        and observation["canonical_core_sha256"] == program.sha256
        and type(observation["canonical_bytes"]) is int and observation["canonical_bytes"] == len(program.canonical_bytes)
        and observation["native_entry_completed"] is True
        and type(observation["return_status"]) is int and observation["return_status"] == 0
        and same_json(observation["owner_binding"], binding)
        and observation["hosted_declaration_or_body_policy_used"] is False
        and observation["receipt_authorizes_execution"] is False,
        "retained native Core observation differs from its original input and composition")


class ModuleV9CoreProducer(module.ModuleV9Producer):
    native_core_admission = True

    def __init__(self, manifest, manifest_sha256):
        self.composition = ModuleV9CoreSelection(manifest, manifest_sha256)
        self.module_selection = self.composition.module_selection
        module.SelfhostProducer.__init__(self, self.module_selection.base_path,
                                        self.module_selection.value["compiler_manifest_sha256"])
        self.binding = None
        self.core_image = None
        self.owner = (os.getpid(), threading.get_ident())
        self.observation_scope, self.sequence = uuid4().hex, 0

    def bind(self, binding):
        require(self.binding is None and type(binding) is helpers.NativeHelpersBinding
            and binding.sha256 == self.composition.helper_sha256,
            "exact single-Core original helper scope required")
        self.binding = binding
        self.core_image = core.installed_core_admission(str(self.composition.core_manifest_path))
        self.check_selection()

    def check_selection(self):
        require(self.owner == (os.getpid(), threading.get_ident()) and self.binding is not None,
                "native Core composition belongs to its original process and thread")
        require(self.module_selection is self.composition.module_selection,
                "native Core composition child selection changed")
        self.composition.check()
        self.binding.check()
        require(self.binding.selections == {core.SELECTOR: str(self.composition.core_manifest_path)}
            and core.installed_core_admission(str(self.composition.core_manifest_path)) is self.core_image
            and type(self.core_image) is core.NativeCoreAdmission
            and isinstance(self.core_image._entry, ctypes._CFuncPtr)
            and self.core_image._observation_identity() == {
                "manifest_sha256": self.composition.value["files"]["core-admission.manifest.json"]["sha256"],
                "source_sha256": CORE_SOURCE_SHA, "image_sha256": self.composition.core_manifest["image_sha256"]},
            "current mapped HIA Core owner differs from the captured composition")

    def description(self):
        # The composition owns this exact child selection. Assemble its pure
        # fields once between complete source, package and mapped-owner checks;
        # do not re-admit the same child separately for each nested identity.
        self.check_selection()
        value = module.SelfhostProducer.description(self)
        module_identity = self.module_selection._identity_fields()
        value["module_installation"] = module_identity
        value["native_core_installation"] = self.composition._identity_fields(module_identity)
        self.check_selection()
        return value

    def core_admission_evidence(self, program):
        self.check_selection()
        program = self.require_core(program)
        self.sequence += 1
        require(self.sequence <= 0xffffffffffffffff, "native Core observation sequence exhausted")
        # A configuration or previous success is never an admission observation.
        self.core_image.admit(program.canonical_bytes)
        self.check_selection()
        binding = self.composition._identity_fields(self.module_selection._identity_fields())
        observation = {"schema": OBSERVATION_SCHEMA, "observation_scope": self.observation_scope,
            "invocation": self.sequence, "canonical_core_sha256": program.sha256,
            "canonical_bytes": len(program.canonical_bytes), "native_entry_completed": True,
            "return_status": 0, "owner_binding": binding,
            "hosted_declaration_or_body_policy_used": False, "receipt_authorizes_execution": False}
        validate_observation(observation, program, binding)
        self.check_selection()
        return observation

    def check_core_admission_evidence(self, evidence, program):
        from .hia_agent_store import reject
        self.check_selection()
        try:
            require(type(evidence) is dict and evidence.get("checker") == "hepta.hia_program.verify_program"
                and evidence.get("core_sha256") == program.sha256
                and evidence.get("input_sha256") == program.input_sha256
                and evidence.get("canonical_bytes") == str(len(program.canonical_bytes))
                and evidence.get("core_admission_owner") == "HIA",
                "retained Core evidence differs from its exact input")
            validate_observation(evidence.get("module_native_core_admission"), program, self.composition.identity())
        except SelfhostBuildRejected as exc:
            reject("E_HIA_RECEIPT_BINDING", str(exc), "verification")

    def build(self, program, output, **kwargs):
        deadline = time.monotonic() + kwargs["timeout_seconds"]
        program = self.require_core(program)
        observation = self.core_admission_evidence(program)
        kwargs["timeout_seconds"] = deadline - time.monotonic()
        require(kwargs["timeout_seconds"] > 0, "native Core admission exhausted the original compiler deadline")
        result = super().build(program, output, **kwargs)
        result["native_core_installation"] = self.composition.identity()
        result["native_core_admission"] = observation
        require(time.monotonic() < deadline, "native Core composition exhausted the original compiler deadline")
        return result

    def check_receipt(self, receipt, program, data):
        super().check_receipt(receipt, program, data)
        self.check_selection()
        binding = self.composition._identity_fields(self.module_selection._identity_fields())
        require(same_json(receipt.get("native_core_installation"), binding),
                "compiler receipt belongs to another Core composition")
        validate_observation(receipt.get("native_core_admission"), program, binding)
        self.check_selection()


@contextmanager
def module_compiler_v9_core_scope(manifest, manifest_sha256):
    require(COMPILER_PRODUCER.get() is None, "another compiler producer is selected")
    producer = ModuleV9CoreProducer(manifest, manifest_sha256)
    with helpers.native_helpers_scope(str(producer.composition.helper_path),
                                      producer.composition.helper_sha256) as binding:
        producer.bind(binding)
        token = COMPILER_PRODUCER.set(producer)
        try:
            yield producer
            producer.check_selection()
        finally:
            COMPILER_PRODUCER.reset(token)
