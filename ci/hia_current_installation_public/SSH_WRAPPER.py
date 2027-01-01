#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Observe the current installed native Worker through actual Rust MCP and SSH.

This separate operator profile owns one original rootless PrivateLocalSSH fixture
using the official-origin strict Python3.14.10 transport and a copied Cargo seed.
The original GitHub V4 wrapper and all product budgets remain separate.
Operator plan v2 separately binds the actual AI395 v3 dependency constructor.
Operator plan v1 retains its original constructor and complete guards.
This external, opt-in driver owns that one explicitly selected SSH fixture
across the unchanged nine-phase Core installation driver and a new Runtime
debug-build/MCP observation. Runtime build plus MCP share 2700 seconds. The
nine-phase driver retains 10800/+3 and its 10860 transport. This new coordinator
has 13860/+3, with a separate 13920-second metadata transport. These are distinct
observations, not the historical common helper's hosted-Python qualification.

The checked-in plan is ready:false. No unbound identity starts an owner.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import importlib.machinery
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time
import traceback
import tomllib
from types import SimpleNamespace

BUNDLE = Path(__file__).resolve().parent
SCHEMA = "hepta.audit.current-installed-rust-mcp.v1"
PLAN_SCHEMA_V2 = "hepta.audit.current-installed-rust-mcp-plan.v2"
PLAN_SCHEMA_V3 = "hepta.audit.current-installed-rust-mcp-plan.v3"
PLAN_SCHEMA_V4 = "hepta.audit.current-installed-rust-mcp-plan.v4"
PLAN_SCHEMA_OPERATOR = "hepta.audit.current-installed-rust-mcp-operator-official-python-plan.v1"
PLAN_SCHEMA_OPERATOR_AI = "hepta.audit.current-installed-rust-mcp-operator-official-python-plan.v2"
PLAN_SCHEMA_OPERATOR_CURRENT = "hepta.audit.current-installed-rust-mcp-operator-official-python-plan.v3"
CARGO_SEED_PROFILES = {
    PLAN_SCHEMA_OPERATOR: ("hepta.audit.locked-cargo-private-seed.v1", 10052,
        "a1775be83a533ec6b01ce21846e86617d6ea912a0c9ad81f32f659bd9345e53b"),
    PLAN_SCHEMA_OPERATOR_AI: ("hepta.audit.ai395-locked-cargo-private-seed.v3", 18846,
        "e38e9cd885019b3ee39128ce9654e055c5712a50a39da47ea2f135bed5935eea"),
    PLAN_SCHEMA_OPERATOR_CURRENT: ("hepta.audit.ai395-locked-cargo-private-seed.v3", 18846,
        "e38e9cd885019b3ee39128ce9654e055c5712a50a39da47ea2f135bed5935eea"),
}
OFFICIAL_PYTHON_PROFILE = "actions-python-versions-3.14.10-40336797752-linux-26.04-x64"
RUNTIME_API_PROFILE_MODULE_SELFHOST = "hepta.hia.agent.module-selfhost-object.v1"
OWNER_SCHEMA = "hepta.audit.current-installed-rust-mcp-owner.v1"
OWNER_SHA = "8e8e363935e31bdfcb405da71902d94902f745121e35f053e753daed13d91d40"
DRIVER_SHA = "155f5589cd2fbe9c6e918f89853fa9f5e9b48c00262aacfcccca6adbac063370"
RUST_TRANSPORT_SHA = "6d8487692d4c298243dcc8f68f6c3bb3425f8dad8bd2dfdc05c528957db08275"
CARGO_CAPTURE_SHA = "7bcaee9f9483c018c3711306c04e8c4d8c3c6b0f8440269d44083f4eb1c84f47"
SECONDS, OUTER_SECONDS, RUNTIME_SECONDS = 13860, 13920, 2700
EXPECTED_BUDGETS = {
    "coordination_seconds": 13860, "cleanup_seconds": 3,
    "outer_seconds": 13920, "core_transport_seconds": 10860,
    "core_coordination_seconds": 10800, "runtime_build_and_mcp_seconds": 2700,
    "mcp_call_seconds": 180, "worker_request_seconds": 120,
    "fixture_and_metadata_allowance_seconds": 300, "ci_timeout_minutes": 240,
}
SCOPE = {
    "historical_common_helper_scope_changed": False,
    "normal_source19_replayed": False,
    "device_qualified": False, "actual_cancellation_qualified": False,
    "ordinary_service_recovery_qualified": False,
    "default_release_build_qualified": False, "runtime_release_qualified": False,
    "final_runtime_tuple": None,
}
RUNTIME_LEAVES = {
    "tests/hia_native_helper_mcp_integration.py": (529252, "34567ace29e423551195b94a2de4f2bb9fc0b99b9a7df0f8df2fc47cdd53fd43"),
    "tests/hia_private_local_ssh.py": (19331, "67aac151fcc6337766f3e52703ac49a12c700665b21a6ccf9c3725f9ebc7ede9"),
    "src/mcp/hia_provider.rs": (106143, "959a4c8e9d3f5b646e1e87f82d1f98c8781237774955d6e11007a1801ab424ae"),
    "config/hia-worker.example.json": (565, "268ec00d9602b6505ded5da2f712126d481136ea318e4fb005fe793be25a4917"),
}
RUNTIME_MODULE_SELFHOST_LEAVES = {
    "tests/hia_native_helper_mcp_integration.py": (529252, "34567ace29e423551195b94a2de4f2bb9fc0b99b9a7df0f8df2fc47cdd53fd43"),
    "tests/hia_private_local_ssh.py": (19331, "67aac151fcc6337766f3e52703ac49a12c700665b21a6ccf9c3725f9ebc7ede9"),
    "src/mcp/hia_provider.rs": (114906, "6ceb20487fd427bd96fc4516cbfaecbee05fd58d23fb2d5405d382e0c7d129b6"),
    "config/hia-worker.example.json": (565, "fbcf5d6076457ec6e69fcf9522c44a1a6ee11dae177bac25724ac854d8564d8b"),
}
# Unbound preparation only. Replace both with full reviewed final-source pins;
# v4 refuses before any source read while either mapping remains unbound.
RUNTIME_MERGED_LEAVES = {
    "tests/hia_native_helper_mcp_integration.py": (529252, "34567ace29e423551195b94a2de4f2bb9fc0b99b9a7df0f8df2fc47cdd53fd43"),
    "tests/hia_private_local_ssh.py": (19331, "67aac151fcc6337766f3e52703ac49a12c700665b21a6ccf9c3725f9ebc7ede9"),
    "src/mcp/hia_provider.rs": (116889, "3959062dd1b7ebe0edafbeecbc664906aeab803c0152b37797508d00374b58ff"),
    "config/hia-worker.example.json": (565, "fbcf5d6076457ec6e69fcf9522c44a1a6ee11dae177bac25724ac854d8564d8b"),
}
RUNTIME_MERGED_MAIN_ROUTER_PINS = {
    "tools/cloud-compute/router/hepta_compute.py": {
        "bytes": 67640,
        "sha256": "e60cb179f72779827cf3da2a0123a95191320a34df9326ad74d433290e9ddc25",
        "blob": "fb7f3662d7fa79fcbae41b2ee74ea1bdbaff1680"
    },
    "tools/cloud-compute/router/test_hepta_compute.py": {
        "bytes": 51725,
        "sha256": "50c6f9d4bd7db5716c23caa2a8b64041e19344c1fff0950cadf58dde7ce7b0de",
        "blob": "44c5e85753d9304c3e1eac6092026d6b69a893fa"
    }
}
# Explicit current b931/db57 source selection. Earlier maps remain unchanged.
RUNTIME_CURRENT_LEAVES = {
    "tests/hia_native_helper_mcp_integration.py": (529868, "0f5911e8ed4bc9da9c00246835978e19d3adfc1619e40af35abe0626e84e7c52"),
    "tests/hia_private_local_ssh.py": (19331, "67aac151fcc6337766f3e52703ac49a12c700665b21a6ccf9c3725f9ebc7ede9"),
    "src/mcp/hia_provider.rs": (116889, "3959062dd1b7ebe0edafbeecbc664906aeab803c0152b37797508d00374b58ff"),
    "config/hia-worker.example.json": (565, "fbcf5d6076457ec6e69fcf9522c44a1a6ee11dae177bac25724ac854d8564d8b"),
}
RUNTIME_CURRENT_MAIN_ROUTER_PINS = {
    "tools/cloud-compute/router/hepta_compute.py": {
        "bytes": 67640,
        "sha256": "e60cb179f72779827cf3da2a0123a95191320a34df9326ad74d433290e9ddc25",
        "blob": "fb7f3662d7fa79fcbae41b2ee74ea1bdbaff1680"
    },
    "tools/cloud-compute/router/test_hepta_compute.py": {
        "bytes": 51725,
        "sha256": "50c6f9d4bd7db5716c23caa2a8b64041e19344c1fff0950cadf58dde7ce7b0de",
        "blob": "44c5e85753d9304c3e1eac6092026d6b69a893fa"
    }
}
CORE_CLIENT_LEAVES = {
    "tools/hia_agent_native_qualification.py": (26017, "6c3cc066fec04a9a70963c0c974c14a81af73a5dc3a21ae295cfd9dbaab05dbd"),
    "tools/hia_agent_native_transport.py": (14525, "86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4"),
}
MAIN_ROUTER_PINS = {
    "tools/cloud-compute/router/hepta_compute.py": {
        "bytes": 67640, "sha256": "e60cb179f72779827cf3da2a0123a95191320a34df9326ad74d433290e9ddc25",
        "blob": "fb7f3662d7fa79fcbae41b2ee74ea1bdbaff1680"},
    "tools/cloud-compute/router/test_hepta_compute.py": {
        "bytes": 51725, "sha256": "50c6f9d4bd7db5716c23caa2a8b64041e19344c1fff0950cadf58dde7ce7b0de",
        "blob": "44c5e85753d9304c3e1eac6092026d6b69a893fa"},
}
DATA_FIELDS = {
    "schema", "plan", "plan_value", "core_plan", "core_root", "runtime_root", "transport_root",
    "runtime_identity", "transport_identity", "transport_head", "rust_toolchain", "python_report",
    "tools", "tool_aliases", "ssh_tools", "ssh_aliases", "privileged_fixture_tools", "environment",
    "private_ssh", "rust_report", "cargo_workspace", "operator_root_identity",
}
RUNTIME_DATA_FIELDS = DATA_FIELDS | {
    "core_chain", "coordination", "explicit_configuration", "installation", "full37",
    "mcp_workspace", "fixture_identity", "core_output",
}
CONFIG_BIND_FIELDS = ("worker_sha256", "backend_sha256", "catalog_sha256",
                      "native_helpers_sha256", "python_executable", "native_helpers_manifest")
PIN_FIELDS = CONFIG_BIND_FIELDS[:4]
MAX_STREAM_BYTES = 512 * 1024

def require(value, message):
    if not value:
        raise RuntimeError(message)

def initial_native9(info):
    return tuple(getattr(info, name) for name in ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid", "st_size", "st_mtime_ns", "st_ctime_ns"))

def initial_read(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "canonical external source required")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid in (0, os.geteuid()) and before.st_mode & 0o7022 == 0
            and before.st_size <= 1 << 20, "external source physical guard differs")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        require(initial_native9(os.fstat(fd)) == initial_native9(before), "external source open changed")
        chunks = []
        while True:
            data = os.read(fd, 65536)
            if not data:
                break
            chunks.append(data)
        raw = b"".join(chunks)
        require(len(raw) == before.st_size and initial_native9(os.fstat(fd)) == initial_native9(before)
                and initial_native9(path.lstat()) == initial_native9(before), "external source read changed")
    finally:
        os.close(fd)
    return raw

def module_bytes(path, raw, name):
    require(name not in sys.modules, "external module name already imported")
    module = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, path))
    sys.modules[name] = module
    try:
        exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    except BaseException:
        del sys.modules[name]
        raise
    return module

_DRIVER_RAW = initial_read(BUNDLE / "DRIVER.py")
require(hashlib.sha256(_DRIVER_RAW).hexdigest() == DRIVER_SHA, "reviewed explicit-configuration driver differs")
d = module_bytes(BUNDLE / "DRIVER.py", _DRIVER_RAW, "_installed_ssh_core_driver")

def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")

def preload_standard_extensions():
    """Import the admitted scenario's lazy native extensions before map freeze."""
    import array, base64, bz2, ctypes, fcntl, grp, lzma, mmap, multiprocessing
    import pwd, resource, select, selectors, shutil, socket, ssl, struct, tempfile
    import threading, urllib.error, urllib.parse, urllib.request, uuid, zlib

def rust_transport_module(held):
    raw = held.read(BUNDLE / "TRANSPORT_RUST.py")
    require(d.digest(raw) == RUST_TRANSPORT_SHA, "complete Rust transport implementation differs")
    name = "_current_rust_prefix_transport"
    if name not in sys.modules:
        return module_bytes(BUNDLE / "TRANSPORT_RUST.py", raw, name)
    module = sys.modules[name]
    require(Path(module.__file__) == BUNDLE / "TRANSPORT_RUST.py", "Rust helper origin differs")
    return module

def rust_admission(data, held, deadline):
    helper = rust_transport_module(held)
    raw = held.pinned(data["rust_report"])
    report = d.document(raw)
    require(report["schema"] == helper.SCHEMA
            and report["status"] == "PASS_PRIVATE_RUST_PREFIX_TRANSPORT"
            and report["error"] is None and report["closure"] == []
            and report["project_executions"] == 0 and report["metadata_seconds"] == 180
            and report["started_ns"] < report["finished_ns"] < report["deadline_ns"]
            and report["deadline_ns"] == report["started_ns"] + 180_000_000_000
            and report["destination"] == data["rust_toolchain"] == report["sysroot"],
            "actual complete private Rust prefix transport required")
    original = d.document(held.pinned(d.raw_pin(report["source_before"])))
    after = d.document(held.pinned(d.raw_pin(report["source_after"])))
    copied = d.document(held.pinned(d.raw_pin(report["copied"])))
    before = d.document(held.pinned(d.raw_pin(report["private_before"])))
    require(d.same(original, after)
            and d.same(before, d.document(held.pinned(d.raw_pin(report["private_after"]))))
            and copied["source"] == report["source"] and copied["destination"] == report["destination"],
            "complete Rust transport source/copy relation differs")
    prefix = d.canonical(report["destination"])
    probe_root = Path(data["rust_report"]["path"]).parent
    expected_probes = {
        "cargo-version": ([str(prefix / "bin/cargo"), "--version"], report["cargo_version"]),
        "rustc-version": ([str(prefix / "bin/rustc"), "--version", "--verbose"], report["rustc_version"]),
        "sysroot": ([str(prefix / "bin/rustc"), "--print", "sysroot"], report["sysroot"] + "\n"),
        "target-libdir": ([str(prefix / "bin/rustc"), "--print", "target-libdir"], report["target_libdir"] + "\n"),
    }
    require(report["cargo_version"].startswith("cargo 1.95.0 ")
            and "\nrelease: 1.95.0\n" in "\n" + report["rustc_version"]
            and d.canonical(report["target_libdir"]).is_relative_to(prefix),
            "actual private Rust version and library location differ")
    for name, (argv, stdout) in expected_probes.items():
        observed = d.document(held.read(probe_root / (name + ".json")))
        require(observed["argv"] == argv and observed["cwd"] == str(probe_root)
                and observed["timeout_seconds"] == 20 and observed["returncode"] == 0
                and observed["timed_out"] is False
                and report["started_ns"] <= observed["started_ns"] < observed["finished_ns"] < report["deadline_ns"]
                and observed["finished_ns"] - observed["started_ns"] <= 20_000_000_000
                and observed["env"]["PATH"] == "/usr/bin:/bin"
                and set(observed["env"]) == {"PATH", "HOME", "TMPDIR", "LC_ALL", "LANG", "TZ"},
                "complete Rust version probe differs: " + name)
        for stream in ("stdout", "stderr"):
            reference = observed["streams"][stream]
            require(reference["path"] == str(probe_root / (name + "." + stream)),
                    "actual Rust probe stream path differs")
            raw = held.pinned(d.raw_pin(reference))
            require(held.records[reference["path"]]["native9"] == reference["native9"],
                    "actual Rust probe stream physical identity changed")
            require(raw == (stdout.encode() if stream == "stdout" else b""),
                    "complete actual Rust probe stream differs")
    require(not any(prefix.is_relative_to(Path(data[k])) or Path(data[k]).is_relative_to(prefix)
                    for k in ("runtime_root", "core_root", "transport_root")),
            "Rust prefix overlaps an immutable source")
    actual = d.tree_snapshot(prefix, held, maximum=512 << 20)
    require(set(actual["files"]) == set(copied["files"]), "entire private Rust file domain differs")
    for mapping in copied["files"].values():
        destination = mapping["destination"]
        raw = held.pinned(d.raw_pin(destination), 512 << 20)
        require(held.records[destination["path"]]["native9"] == destination["native9"]
                and len(raw) == mapping["source"]["bytes"]
                and d.digest(raw) == mapping["source"]["sha256"], "private Rust source bytes differ")
    require(d.same(helper.inventory(Path(report["source"]), deadline), original)
            and helper.verify_relation(copied, original, deadline)
            and d.same(helper.verify_copy(copied, deadline), before),
            "Rust prefix physical and full-byte readmission differs")
    return {"report": data["rust_report"], "source": report["source"], "prefix": str(prefix),
            "source_before": original, "copy": copied, "private_before": actual,
            "transport_private_before": before}

def rust_recheck(state, held, deadline):
    helper = rust_transport_module(held)
    require(d.same(helper.inventory(Path(state["source"]), deadline), state["source_before"])
            and helper.verify_relation(state["copy"], state["source_before"], deadline)
            and d.same(helper.verify_copy(state["copy"], deadline), state["transport_private_before"])
            and d.same(d.tree_snapshot(Path(state["prefix"]), held, maximum=512 << 20),
                       state["private_before"]), "complete original/private Rust prefix changed")

def cargo_capture_module(held):
    path = BUNDLE / "CARGO_EXECUTABLE.py"
    raw = held.read(path)
    require(d.digest(raw) == CARGO_CAPTURE_SHA, "complete Cargo capture implementation differs")
    name = "_current_cargo_executable_capture"
    if name not in sys.modules:
        return module_bytes(path, raw, name)
    module = sys.modules[name]
    require(Path(module.__file__) == path, "Cargo capture helper origin differs")
    return module

def binary_copy(original, output, held, deadline):
    helper = cargo_capture_module(held)
    return helper.copy_completed_build(original, output / "hepta-runtime", deadline)

def binary_recheck(relation, held, deadline):
    helper = cargo_capture_module(held)
    return helper.recheck(relation, deadline)

def provider_profile(config):
    """Exact serde shape of the captured Rust native profile.

    All other fields are Option with skip_serializing_if=Option::is_none.
    Defaulted vector/timeout/memory and both native-helper Options are supplied.
    """
    profile = config["hia_worker"]
    names = {"host", "python_executable", "working_directory", "state_root",
             "artifact_roots", "worker_sha256", "backend_sha256", "catalog_sha256",
             "native_helpers_manifest", "native_helpers_sha256", "timeout_seconds", "memory_max_bytes"}
    d.exact(profile, names, "complete captured Rust serde native profile required")
    for key in names - {"artifact_roots", "timeout_seconds", "memory_max_bytes"}:
        require(type(profile[key]) is str, "Rust String profile field differs: " + key)
        profile[key].encode("utf-8", errors="strict")
    require(type(profile["artifact_roots"]) is list
            and all(type(x) is str for x in profile["artifact_roots"])
            and type(profile["timeout_seconds"]) is int and 0 <= profile["timeout_seconds"] < 1 << 64
            and type(profile["memory_max_bytes"]) is int and 0 <= profile["memory_max_bytes"] < 1 << 64,
            "Rust vector/u64 profile fields differ")
    for item in profile["artifact_roots"]:
        item.encode("utf-8", errors="strict")
    return profile

def runtime_source_maps(schema):
    """Select only explicitly reviewed versioned API and main-router bytes."""
    if schema == PLAN_SCHEMA_OPERATOR_CURRENT:
        require(type(RUNTIME_CURRENT_LEAVES) is dict
                and set(RUNTIME_CURRENT_LEAVES) == set(RUNTIME_LEAVES)
                and type(RUNTIME_CURRENT_MAIN_ROUTER_PINS) is dict
                and set(RUNTIME_CURRENT_MAIN_ROUTER_PINS) == set(MAIN_ROUTER_PINS),
                "reviewed current Runtime source maps are not bound")
        for name, row in RUNTIME_CURRENT_LEAVES.items():
            require(type(row) is tuple and len(row) == 2
                    and type(row[0]) is int and row[0] > 0 and d.hex_value(row[1], 64),
                    "closed current Runtime API source pin required: " + name)
        for name, row in RUNTIME_CURRENT_MAIN_ROUTER_PINS.items():
            d.exact(row, {"bytes", "sha256", "blob"}, "closed current main router source pin")
            require(type(row["bytes"]) is int and row["bytes"] > 0
                    and d.hex_value(row["sha256"], 64) and d.hex_value(row["blob"], 40),
                    "complete current main router source pin required: " + name)
        return RUNTIME_CURRENT_LEAVES, RUNTIME_CURRENT_MAIN_ROUTER_PINS
    if schema == SCHEMA or schema == PLAN_SCHEMA_V2:
        return RUNTIME_LEAVES, MAIN_ROUTER_PINS
    if schema == PLAN_SCHEMA_V3:
        return RUNTIME_MODULE_SELFHOST_LEAVES, MAIN_ROUTER_PINS
    require(schema in (PLAN_SCHEMA_V4, PLAN_SCHEMA_OPERATOR, PLAN_SCHEMA_OPERATOR_AI), "explicit supported SSH plan schema required")
    require(type(RUNTIME_MERGED_LEAVES) is dict
            and set(RUNTIME_MERGED_LEAVES) == set(RUNTIME_LEAVES)
            and type(RUNTIME_MERGED_MAIN_ROUTER_PINS) is dict
            and set(RUNTIME_MERGED_MAIN_ROUTER_PINS) == set(MAIN_ROUTER_PINS),
            "reviewed merged Runtime source maps are not bound")
    for name, row in RUNTIME_MERGED_LEAVES.items():
        require(type(row) is tuple and len(row) == 2
                and type(row[0]) is int and row[0] > 0 and d.hex_value(row[1], 64),
                "closed merged Runtime API source pin required: " + name)
    for name, row in RUNTIME_MERGED_MAIN_ROUTER_PINS.items():
        d.exact(row, {"bytes", "sha256", "blob"}, "closed merged main router source pin")
        require(type(row["bytes"]) is int and row["bytes"] > 0
                and d.hex_value(row["sha256"], 64) and d.hex_value(row["blob"], 40),
                "complete merged main router source pin required: " + name)
    return RUNTIME_MERGED_LEAVES, RUNTIME_MERGED_MAIN_ROUTER_PINS


def runtime_identity_schema(schema):
    if schema == SCHEMA:
        return d.SCHEMA
    require(schema in (PLAN_SCHEMA_V2, PLAN_SCHEMA_V3, PLAN_SCHEMA_V4, PLAN_SCHEMA_OPERATOR, PLAN_SCHEMA_OPERATOR_AI, PLAN_SCHEMA_OPERATOR_CURRENT), "explicit supported SSH plan schema required")
    return d.PLAN_SCHEMA_V3


def selected_runtime_checkout(runtime, plan, output, environment, held):
    plan_shape(plan)
    return d.selected_checkout(runtime, plan["expected_runtime"], output, environment, held,
                               plan_schema=runtime_identity_schema(plan["schema"]))


def plan_shape(value):
    require(type(value) is dict and value.get("schema") in (PLAN_SCHEMA_OPERATOR, PLAN_SCHEMA_OPERATOR_AI, PLAN_SCHEMA_OPERATOR_CURRENT),
            "this distinct operator transport requires its explicit versioned plan")
    fields = {"schema", "ready", "expected_runtime", "required_main_router",
        "core_plan_sha256", "budgets", "source_format", "environment_profile",
        "rust_version", "final_runtime_tuple", "operator_root", "python_transport_profile", "cargo_seed"}
    if type(value) is dict and value.get("schema") in (PLAN_SCHEMA_V3, PLAN_SCHEMA_V4, PLAN_SCHEMA_OPERATOR, PLAN_SCHEMA_OPERATOR_AI, PLAN_SCHEMA_OPERATOR_CURRENT):
        fields.add("runtime_api_profile")
    d.exact(value, fields, "closed SSH plan required")
    if value["schema"] in (PLAN_SCHEMA_V3, PLAN_SCHEMA_V4, PLAN_SCHEMA_OPERATOR, PLAN_SCHEMA_OPERATOR_AI, PLAN_SCHEMA_OPERATOR_CURRENT):
        require(type(value["runtime_api_profile"]) is str
                and value["runtime_api_profile"] == RUNTIME_API_PROFILE_MODULE_SELFHOST,
                "explicit supported Runtime API profile required")
    require(value["schema"] in (PLAN_SCHEMA_OPERATOR, PLAN_SCHEMA_OPERATOR_AI, PLAN_SCHEMA_OPERATOR_CURRENT) and value["ready"] is True
            and value["final_runtime_tuple"] is None
            and value["source_format"] == "hia-asm.v2"
            and value["environment_profile"] == "private-local-ssh-v1"
            and value["python_transport_profile"] == OFFICIAL_PYTHON_PROFILE
            and type(value["operator_root"]) is str and Path(value["operator_root"]).is_absolute()
            and value["rust_version"] == "1.95.0"
            and d.same(value["budgets"], EXPECTED_BUDGETS)
            and d.hex_value(value["core_plan_sha256"], 64), "unbound or changed SSH plan")
    identity = value["expected_runtime"]
    if value["schema"] == SCHEMA:
        d.exact(identity, {"head", "tree", "parent", "files", "bytes"}, "whole Runtime identity required")
        require(all(d.hex_value(identity[name], 40) for name in ("head", "tree", "parent"))
                and type(identity["files"]) is int and identity["files"] > 0
                and type(identity["bytes"]) is int and identity["bytes"] > 0,
                "actual published Runtime identity is not ready")
    else:
        d.checked_core_identity(identity, runtime_identity_schema(value["schema"]))
    d.exact(value["required_main_router"],
        {"tools/cloud-compute/router/hepta_compute.py", "tools/cloud-compute/router/test_hepta_compute.py"},
        "both independently reconciled main router leaves required")
    _, router_pins = runtime_source_maps(value["schema"])
    require(d.same(value["required_main_router"], router_pins),
            "exact reconciled merged Runtime router bytes are required"
            if value["schema"] in (PLAN_SCHEMA_V4, PLAN_SCHEMA_OPERATOR, PLAN_SCHEMA_OPERATOR_AI, PLAN_SCHEMA_OPERATOR_CURRENT) else "exact reconciled main41091 router bytes are required")
    d.exact(value["cargo_seed"], {"path", "bytes", "sha256"}, "explicit complete dependency seed report required")
    require(type(value["cargo_seed"]["path"]) is str and Path(value["cargo_seed"]["path"]).is_absolute()
            and type(value["cargo_seed"]["bytes"]) is int and 0 < value["cargo_seed"]["bytes"] <= 4 << 20
            and d.hex_value(value["cargo_seed"]["sha256"], 64), "complete dependency seed pin differs")
    return value

def owner_module(held, core):
    original = held.read(core / "tools/hia_selfhost_process_owner.py").decode()
    edits = (
        ('"""Linux-only owner for one cold qualification and its ordinary descendants.\n',
         '"""External owner for one explicit same-runner installed-Worker SSH observation.\n'),
        ('SCHEMA = "hepta.hia.selfhost-process-owner.v1"',
         'SCHEMA = "hepta.audit.current-installed-rust-mcp-owner.v1"'),
        ('QUALIFICATION_SECONDS = 180\n', 'QUALIFICATION_SECONDS = 13860\n'),
    )
    derived = original
    for before, after in edits:
        require(derived.count(before) == 1, "SSH owner original three-edit relation differs")
        derived = derived.replace(before, after)
    raw = held.read(BUNDLE / "SSH_OWNER.py")
    require(raw == derived.encode() and d.digest(raw) == OWNER_SHA, "complete external owner bytes differ")
    inverse = derived
    for before, after in reversed(edits):
        require(inverse.count(after) == 1, "SSH owner inverse cardinality differs")
        inverse = inverse.replace(after, before)
    require(inverse == original, "complete original owner inverse differs")
    owner = module_bytes(BUNDLE / "SSH_OWNER.py", raw, "_installed_ssh_process_owner")
    require(owner.QUALIFICATION_SECONDS == SECONDS and owner.CLEANUP_SECONDS == 3
            and owner.SCHEMA == OWNER_SCHEMA, "external SSH owner limits differ")
    return owner

def runtime_leaves(held, root, plan):
    plan_shape(plan)
    leaves, _ = runtime_source_maps(plan["schema"])
    result = {}
    for name, (size, digest) in leaves.items():
        raw = held.read(root / name)
        require(len(raw) == size and d.digest(raw) == digest, "original Runtime API changed: " + name)
        result[name] = d.pin(raw, root / name)
    for name, ref in plan["required_main_router"].items():
        raw = held.read(root / name)
        require({key: ref[key] for key in ("bytes", "sha256")} ==
                {"bytes": len(raw), "sha256": d.digest(raw)}
                and ref["blob"] == d.git_blob(raw), "main router reconciliation differs: " + name)
        result[name] = d.pin(raw, root / name)
    return result

def operator_root_binding(path):
    root = d.canonical(path)
    info = root.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
            and os.geteuid() != 0 and stat.S_IMODE(info.st_mode) == 0o700,
            "explicit private operator root must be owned by the actual non-root user")
    return {"path": str(root), "native5": {name: getattr(info, name)
        for name in ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid")}}

def operator_environment(tmp):
    require(not any(name in os.environ for name in
        ("GITHUB_ACTIONS", "RUNNER_ENVIRONMENT", "RUNNER_TEMP")),
        "operator profile must not manufacture or inherit GitHub fixture flags")
    return d.clean_environment(tmp)

def command(input_ref, output, request, mode):
    return [str(Path(sys.executable).resolve(strict=True)), "-I", "-B",
        str(BUNDLE / "SSH_WRAPPER.py"), "--" + mode, "--runtime-input", input_ref["path"],
        "--output", str(output), "--owner-request", str(request)]

def check_child_request(held, data_ref, output, request_path, data, mode, seconds):
    raw = held.read(request_path)
    request = d.document(raw)
    expected = command(data_ref, output, request_path, mode)
    d.exact(request, {"schema", "command", "cwd", "env", "stdout_path", "stderr_path",
        "receipt_path", "parent_pid", "started_ns", "deadline_ns", "qualification_seconds",
        "cleanup_seconds", "implementation_sha256"}, "entire actual SSH owner request required")
    require(request["schema"] == OWNER_SCHEMA and request["command"] == expected
            and request["cwd"] == data["core_root"] and d.same(request["env"], data["environment"])
            and request["qualification_seconds"] == seconds and request["cleanup_seconds"] == 3
            and request["implementation_sha256"] == OWNER_SHA
            and type(request["parent_pid"]) is int and request["parent_pid"] > 0
            and type(request["started_ns"]) is int and 0 < request["started_ns"] <= time.monotonic_ns()
            and request["receipt_path"] == str(request_path).removesuffix(".request.json")
            and request["stdout_path"] == str(Path(request_path).parent / "stdout.bin")
            and request["stderr_path"] == str(Path(request_path).parent / "stderr.bin")
            and request["deadline_ns"] == request["started_ns"] + seconds * 1_000_000_000,
            "actual SSH child owner identity differs")
    d.check_time(request["deadline_ns"])
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode
            and os.environ.get("PATH") == data["environment"]["PATH"] == "/usr/bin:/bin"
            and os.environ.get("HOME") == data["environment"]["HOME"]
            and os.environ.get("TMPDIR") == data["environment"]["TMPDIR"],
            "actual isolated child environment differs")
    supervisor = os.getppid()
    require(supervisor > 0 and supervisor != request["parent_pid"], "dedicated owner parent is absent")
    return request, d.pin(raw, request_path)

def terminal_report(output, report, held, deadline, status):
    report["finished_ns"] = time.monotonic_ns()
    if deadline is None or report["finished_ns"] >= deadline:
        report["closure"].append({"absolute_deadline": "absent or exceeded"})
    if report["closure"]:
        report["status"] = "FAIL"
    report["captured_inputs"] = d.new_file(output / "CAPTURED_INPUTS.json", d.wire(held.records))
    if deadline is None or time.monotonic_ns() >= deadline:
        report["status"] = "FAIL"
        report["closure"].append({"publication": "actual final publication deadline exceeded"})
    ref = d.new_file(output / "REPORT.json", d.wire(report))
    print(d.wire({"schema": SCHEMA, "status": report["status"], "report": ref}).decode(), end="", flush=True)
    return 0 if report["status"] == status and time.monotonic_ns() < deadline else 1

def scoped_owner(owner, held, data_ref, child_output, evidence, data, mode, seconds, deadline):
    d.check_time(deadline, seconds + 5)
    evidence = d.new_directory(evidence)
    paths = {name: str(evidence / filename) for name, filename in (
        ("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"), ("receipt_path", "owner.json"))}
    argv = command(data_ref, child_output, paths["receipt_path"] + ".request.json", mode)
    record = {"schema": SCHEMA, "mode": mode, "seconds": seconds, "cleanup_seconds": 3,
              "command": argv, "owner_returned": None, "owner_files": {}, "status": "FAIL",
              "child_report": None}
    try:
        returned = owner.run_owned(argv, cwd=Path(data["core_root"]), env=data["environment"],
                                  **paths, qualification_seconds=seconds, cleanup_seconds=3)
        record["owner_returned"] = returned
        record["returned_file"] = d.new_file(evidence / "RETURNED.json", d.wire(returned))
        actual_paths, originals = d.owner_originals(evidence, "owner.json", "stdout.bin", "stderr.bin", held)
        record["owner_files"] = originals
        child = None
        if (child_output / "REPORT.json").is_file():
            raw = held.read(child_output / "REPORT.json")
            child = d.document(raw)
            record["child_report"] = d.pin(raw, child_output / "REPORT.json")
            record["observed_status"] = child.get("status")
            record["observed_error"] = child.get("error")
        request, receipt = d.validate_completed_owner(returned,
            held.pinned(originals["request"]), held.pinned(originals["receipt_path"]),
            schema=OWNER_SCHEMA, seconds=seconds, command=argv, cwd=Path(data["core_root"]),
            environment=data["environment"], paths=actual_paths, implementation=OWNER_SHA,
            parent_pid=os.getpid())
        require(request["deadline_ns"] + 3_000_000_000 < deadline,
                "complete nested owner did not fit its enclosing original deadline")
        expected_status = {"scenario": "PASS_INSTALLED_NATIVE_WORKER_SSH",
                           "runtime": "PASS_RUNTIME_NATIVE_MCP12_RESTART"}[mode]
        require(type(child) is dict and child["schema"] == SCHEMA
                and child["status"] == expected_status and child["closure"] == []
                and child["error"] is None and child["actual_pid"] == receipt["qualification_pid"]
                and child["actual_parent_pid"] == receipt["supervisor_pid"]
                and child["deadline_ns"] == request["deadline_ns"]
                and request["started_ns"] < child["finished_ns"] < request["deadline_ns"]
                and d.same(child["input"], data_ref)
                and d.same(child["owner_request"], originals["request"])
                and all(d.same(child[key], value) for key, value in SCOPE.items()),
                "complete actual SSH child/owner relation differs")
        require(held.pinned(originals["stderr_path"]) == b""
                and held.pinned(originals["stdout_path"]) == d.wire({
                    "schema": SCHEMA, "status": child["status"], "report": record["child_report"]}),
                "complete original SSH child streams differ")
        record["status"] = "PASS"
        return child, record
    finally:
        for key, path in (("request", evidence / "owner.json.request.json"),
                ("receipt_path", evidence / "owner.json"), ("stdout_path", evidence / "stdout.bin"),
                ("stderr_path", evidence / "stderr.bin"), ("owner_stdout", evidence / "owner.json.stdout.log"),
                ("owner_stderr", evidence / "owner.json.stderr.log")):
            if path.is_file():
                record["owner_files"][key] = d.pin(held.read(path, 64 << 20), path)
        record["report"] = d.new_file(evidence / "PROFILE.json", d.wire(record))

def check_sources(data, held):
    for name in ("runtime", "transport"):
        root = Path(data[name + "_root"])
        d.check_snapshot(root, held, d.document(held.pinned(data[name + "_identity"]["snapshot"])))
    require(d.same(operator_root_binding(data["plan_value"]["operator_root"]),
                   data["operator_root_identity"]), "actual operator root identity changed")

def read_selected_module(held, root, relative, module_name):
    return module_bytes(root / relative, held.read(root / relative), module_name)

def core_pair(held, runtime, core, core_plan):
    catalog = held.read(core / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")
    require(catalog == held.read(runtime / "src/mcp/hia_tool_catalog.json"),
            "ordinary Core and actual Rust source catalog differ")
    pair = d.document(held.read(runtime / "config/hia-source-pair.json"))
    release = d.document(held.read(runtime / "deploy/contracts/hia-release-pair.json"))
    formal = d.document(held.read(runtime / "deploy/contracts/hia-release-formal.json"))
    require(pair["hepta_source_sha"] == release["core"]["commit"] ==
            formal["core_commit"] == core_plan["expected_core"]["head"]
            and release["core"]["tree"] == core_plan["expected_core"]["tree"]
            and pair["catalog_bytes"] == len(catalog) and pair["catalog_sha256"] == d.digest(catalog)
            and pair["language_registry_sha256"] ==
                d.digest(held.read(core / "docs/HIA_LANGUAGE_REGISTRY.json"))
            and pair["selfhost_support_sha256"] ==
                d.digest(held.read(core / "docs/HIA_SELFHOST_CORE_SUPPORT.json"))
            and pair["production_activated"] is False
            and formal["receipt_authorizes_execution"] is False
            and formal["full_language_formally_proved"] is False,
            "actual complete Runtime/Core generated source selection differs")
    return {"source_pair": d.pin(held.read(runtime / "config/hia-source-pair.json"),
                                runtime / "config/hia-source-pair.json"),
            "release_pair": d.pin(held.read(runtime / "deploy/contracts/hia-release-pair.json"),
                                 runtime / "deploy/contracts/hia-release-pair.json"),
            "formal_pair": d.pin(held.read(runtime / "deploy/contracts/hia-release-formal.json"),
                                runtime / "deploy/contracts/hia-release-formal.json"),
            "catalog": d.pin(catalog, core / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"),
            "default_hosted_worker_pins_reused_as_native": False}

def fixture_capture_module_records(state, held):
    """Bind the two actual project modules used by the original SSH callback."""
    core, cache = state["core"], state["cache"]
    expected = state["source_files"]
    names = {name for name in sys.modules if name == "hepta" or name.startswith("hepta.")}
    require(names == set(expected), "original SSH capture imported an undeclared Core module")
    require(sys.path == [str(core), *state["path_before"]]
            and sys.pycache_prefix == str(cache), "selected capture import path or cache changed")
    require(d.native9(cache.lstat()) == state["cache_native9"] and not list(cache.iterdir()),
            "private no-bytecode capture cache changed")
    records = {}
    for name, reference in expected.items():
        module = sys.modules[name]
        require(module is state["modules"][name] and module.__spec__ is not None
                and module.__spec__.name == name
                and module.__loader__ is module.__spec__.loader
                and isinstance(module.__loader__, importlib.machinery.SourceFileLoader),
                "selected capture module identity or loader changed")
        path = Path(reference["path"])
        require(Path(module.__file__) == path and Path(module.__spec__.origin) == path
                and Path(module.__loader__.get_filename(name)) == path
                and Path(module.__cached__).is_relative_to(cache)
                and module.__spec__.cached == module.__cached__
                and not Path(module.__cached__).exists(),
                "selected capture source origin or bytecode cache differs")
        raw = held.read(path)
        require(d.same(d.pin(raw, path), reference), "complete original capture source changed")
        relative = path.relative_to(core).as_posix()
        row = state["rows"][relative]
        require(row["bytes"] == len(raw) and row["sha256"] == d.digest(raw)
                and row["blob"] == d.git_blob(raw), "capture source does not bind the selected Core tree")
        if name == "hepta":
            require(list(module.__path__) == [str(core / "hepta")]
                    and list(module.__spec__.submodule_search_locations) == [str(core / "hepta")],
                    "selected Core package search locations differ")
        else:
            require(module.__spec__.submodule_search_locations is None
                    and not hasattr(module, "__path__"), "capture module unexpectedly became a package")
        records[name] = {"source": reference, "git_blob": row["blob"],
                         "native9": held.records[str(path)]["native9"],
                         "spec_origin": str(path), "cached": module.__cached__}
    require(sys.modules["hepta"].clang_capture is state["modules"]["hepta.clang_capture"],
            "original from-hepta capture binding changed")
    return records


def fixture_capture_imports(held, core, core_plan, directory, environment, deadline):
    """Load selected Core source before the original fixture's lazy callback."""
    d.check_time(deadline)
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode is True,
            "actual isolated no-bytecode capture interpreter required")
    require(not any(name == "hepta" or name.startswith("hepta.") for name in sys.modules)
            and str(core) not in sys.path, "Core capture package was loaded before source admission")
    directory = d.new_directory(directory)
    identity = d.selected_checkout(core, core_plan["expected_core"],
        d.new_directory(directory / "selected-core"), environment, held,
        plan_schema=core_plan["schema"])
    rows = d.document(held.pinned(identity["source_rows"]))
    required = {
        "hepta": ("hepta/__init__.py", 93,
            "43cd8172431b605cf0dde08fded7f88fce808aab7018b2b0158334c114ff7fec"),
        "hepta.clang_capture": ("hepta/clang_capture.py", 20223,
            "9e57d955ec8456ebee4b78148c8542faaf3142f9521b17e171749ca7349733a7"),
    }
    references = {}
    for name, (relative, size, digest) in required.items():
        path = core / relative
        raw = held.read(path)
        require(relative in rows and len(raw) == size and d.digest(raw) == digest
                and rows[relative]["bytes"] == size and rows[relative]["sha256"] == digest
                and rows[relative]["blob"] == d.git_blob(raw),
                "reviewed SSH capture source differs from the actual selected Core")
        references[name] = d.pin(raw, path)
    cache = d.new_directory(directory / "import-cache")
    state = {"core": core, "identity": identity, "rows": rows, "cache": cache,
             "cache_native9": d.native9(cache.lstat()), "path_before": list(sys.path),
             "cache_before": sys.pycache_prefix, "source_files": references, "modules": {}}
    try:
        sys.pycache_prefix = str(cache)
        sys.path.insert(0, str(core))
        spec = importlib.machinery.PathFinder.find_spec("hepta", [str(core)])
        require(spec is not None and isinstance(spec.loader, importlib.machinery.SourceFileLoader)
                and Path(spec.origin) == core / "hepta/__init__.py"
                and list(spec.submodule_search_locations or []) == [str(core / "hepta")],
                "selected normal Core package loader differs")
        capture = importlib.import_module("hepta.clang_capture")
        state["modules"] = {name: sys.modules[name] for name in required}
        require(capture is state["modules"]["hepta.clang_capture"], "actual capture import differs")
        records = fixture_capture_module_records(state, held)
        d.check_snapshot(core, held, d.document(held.pinned(identity["snapshot"])))
        d.check_time(deadline)
        state["evidence"] = {"selected_core": identity, "modules": records,
            "path_before": state["path_before"], "active_path": list(sys.path),
            "private_cache": str(cache), "original_cache_prefix": state["cache_before"],
            "original_callback_unchanged": True}
        return state
    except BaseException:
        sys.path[:] = state["path_before"]
        sys.pycache_prefix = state["cache_before"]
        raise


def close_fixture_capture_imports(state, held):
    try:
        records = fixture_capture_module_records(state, held)
        d.check_snapshot(state["core"], held,
            d.document(held.pinned(state["identity"]["snapshot"])))
        return {"modules": records, "complete_selected_core_unchanged": True,
                "import_path_and_cache_restored": True}
    finally:
        sys.path[:] = state["path_before"]
        sys.pycache_prefix = state["cache_before"]


def original_fixture(helper, data, private, evidence):
    require(data["plan_value"]["schema"] in (PLAN_SCHEMA_OPERATOR, PLAN_SCHEMA_OPERATOR_AI, PLAN_SCHEMA_OPERATOR_CURRENT)
            and helper.PRIVATE_LOCAL_ENVIRONMENT == data["plan_value"]["environment_profile"]
            == "private-local-ssh-v1", "explicit original private-local fixture profile required")
    root = Path(data["plan_value"]["operator_root"])
    require(d.same(operator_root_binding(root), data["operator_root_identity"]),
            "actual operator root changed before fixture")
    args = SimpleNamespace(environment_profile=helper.PRIVATE_LOCAL_ENVIRONMENT,
        allow_disposable_sshd=False, allow_private_local_sshd=True, private_local_root=root,
        existing_dev_root=None, existing_dev_ssh_target=None,
        expected_runtime_source=data["plan_value"]["expected_runtime"]["head"])
    env = data["environment"]
    require(not any(name in env for name in ("GITHUB_ACTIONS", "RUNNER_ENVIRONMENT", "RUNNER_TEMP")),
            "private-local fixture does not accept GitHub authorization flags")
    workspace = helper.environment_workspace(args, env)
    require(private.parent == workspace and evidence.is_relative_to(workspace),
            "private fixture/evidence must belong to the actual operator root")
    fixture = helper.environment_ssh(args, runtime_source=Path(data["runtime_root"]),
        private=private, output=evidence, environment=env)
    leaves, _ = runtime_source_maps(data["plan_value"]["schema"])
    require(type(fixture).__name__ == "PrivateLocalSSH"
            and type(fixture).__module__ == "hia_selected_private_local_ssh"
            and fixture.source_sha256 == leaves["tests/hia_private_local_ssh.py"][1]
            and fixture.env["HOME"] == env["HOME"]
            and fixture.env["PATH"] == env["PATH"] == "/usr/bin:/bin",
            "complete selected original private-local class or actual user environment differs")
    # The original fixture supplies its actual user-systemd bus. Retain it while
    # adding the unchanged explicit metadata/owner environment needed by children.
    fixture.env.update(env)
    return fixture

def fixture_running(fixture):
    require(fixture.started and fixture.child is not None and fixture.child.poll() is None,
            "the one original private SSH daemon did not remain live")
    fixture.check_selection()
    require(fixture.process_identity(fixture.child.pid) == fixture.child_identity,
            "actual private SSH daemon identity changed")
    config = fixture.ssh_config_file
    require(config in fixture.files and config.is_file(),
            "original private SSH configuration is absent")
    return {"profile": "private-local-ssh-v1", "daemon_pid": fixture.child.pid,
            "daemon_identity": list(fixture.child_identity), "target": fixture.target,
            "port": fixture.port, "source_sha256": fixture.source_sha256,
            "ssh_config_file": str(config),
            "private_inputs": {str(path): {"identity": list(identity), "sha256": digest}
                               for path, (identity, digest) in fixture.files.items()}}

def explicit_configuration(core, output, core_output, fixture):
    workspace = d.new_directory(output / "mcp-workspace")
    state = d.new_directory(output / "state")
    for name in ("controller", "remote-owner", "worker"):
        d.new_directory(state / name)
    artifact = core_output / "coordination" / "artifact-roots" / "r"
    value = {
        "state_dir": str(state / "controller"),
        "controller_workspace_roots": [str(workspace)],
        "hosts": {"r": {
            "execution_mode": "operator", "ssh_target": fixture.target,
            "platform": "linux", "remote_state_dir": str(state / "remote-owner"),
            "ssh_config_file": str(fixture.ssh_config_file),
            "allow_execute": True, "allow_write": True, "allow_job_network": True,
            "allow_detached_fallback": False,
            "allowed_read_path_prefixes": [str(core), str(output),
                                           str(Path(sys.executable).parent), "/usr/bin"],
            "allowed_write_path_prefixes": [str(output)],
        }},
        "hia_worker": {
            "host": "r", "working_directory": str(core), "state_root": str(state / "worker"),
            "artifact_roots": [str(artifact)], "timeout_seconds": 120,
            "memory_max_bytes": 1073741824,
        },
    }
    # No placeholder executable, source pin, or helper pin is supplied. The
    # actual mode1 owner writes all six installation-binding fields.
    d.admit_configuration(encoded(value), artifact)
    return value, workspace

def scenario(input_path, output, owner_request):
    held, fixture, binding = d.Held(), None, None
    created, data, deadline, python_state, rust_state = False, None, None, None, None
    capture_state = None
    report = {"schema": SCHEMA, "status": "FAIL", "error": None, "closure": [],
              "actual_pid": os.getpid(), "actual_parent_pid": os.getppid(),
              "actual_mcp12_qualified": False, "same_key_runtime_restart_qualified": False,
              "fixture_started": False, "fixture_closed": False, **SCOPE}
    try:
        raw = held.read(input_path)
        data = d.document(raw)
        d.exact(data, DATA_FIELDS, "closed actual fixture coordination input required")
        require(data["schema"] == SCHEMA, "actual fixture input schema differs")
        data_ref = d.pin(raw, input_path)
        plan = plan_shape(d.document(held.pinned(data["plan"])))
        require(d.same(plan, data["plan_value"]), "complete prepared plan differs")
        core_plan_raw = held.pinned(data["core_plan"])
        require(d.digest(core_plan_raw) == plan["core_plan_sha256"], "bound Core plan differs")
        core_plan = d.plan_shape(d.document(core_plan_raw))
        request, request_ref = check_child_request(held, data_ref, output, owner_request,
                                                  data, "scenario", SECONDS)
        deadline = request["deadline_ns"]
        report.update(input=data_ref, owner_request=request_ref, deadline_ns=deadline,
                      budgets=EXPECTED_BUDGETS)
        output = d.new_directory(output)
        created = True
        check_sources(data, held)
        core, runtime = Path(data["core_root"]), Path(data["runtime_root"])
        runtime_leaves(held, runtime, plan)
        report["source_pair"] = core_pair(held, runtime, core, core_plan)
        helper = read_selected_module(held, runtime, "tests/hia_native_helper_mcp_integration.py",
                                      "_original_disposable_ssh_helper")
        capture_state = fixture_capture_imports(held, core, core_plan,
            output / "core-capture-imports", data["environment"], deadline)
        report["capture_imports_before"] = capture_state["evidence"]
        preload_standard_extensions()
        rust_state = rust_admission(data, held, deadline)
        report["rust_prefix_pre_core"] = data["rust_report"]
        python_state = d.python_admission(data["python_report"], core_plan, held)
        require(helper.FAILED_WORKER_CAPTURE_BYTES == MAX_STREAM_BYTES,
                "original complete worker stream bound changed")
        require(d.same(privileged_fixture_tools(), data["privileged_fixture_tools"]),
                "complete original fixture system tools changed before fixture start")
        fixture_evidence = d.new_directory(output / "ssh")
        private = d.new_directory(Path(data["private_ssh"]))
        fixture = original_fixture(helper, data, private, fixture_evidence)
        fixture.start()
        report["fixture_started"] = True
        report["fixture_start"] = fixture_running(fixture)
        core_output = output / "core-chain"
        config, workspace = explicit_configuration(core, output, core_output, fixture)
        config_ref = d.new_file(output / "EXPLICIT_CONFIGURATION.json", encoded(config))
        held.pinned(config_ref)
        report["explicit_configuration"] = config_ref
        report["mcp_workspace"] = str(workspace)
        d.check_time(deadline, 10860 + RUNTIME_SECONDS + 5 + 50)
        before_core = time.monotonic_ns()
        with d.phase_streams(output / "core-driver.stdout.bin", output / "core-driver.stderr.bin"):
            code = d.outer(SimpleNamespace(plan=Path(data["core_plan"]["path"]), core_root=core,
                transport_root=Path(data["transport_root"]), transport_head=data["transport_head"],
                python_report=Path(data["python_report"]["path"]), tmpdir=Path(data["environment"]["TMPDIR"]),
                configuration=Path(config_ref["path"]), output=core_output))
        core_raw = held.read(core_output / "REPORT.json")
        core_report = d.document(core_raw)
        report["core_chain"] = d.pin(core_raw, core_output / "REPORT.json")
        core_stdout = held.read(output / "core-driver.stdout.bin")
        core_stderr = held.read(output / "core-driver.stderr.bin")
        require(core_stderr == b"" and core_stdout == d.wire({
            "schema": d.SCHEMA, "status": core_report["status"], "report": report["core_chain"], **d.SCOPE}),
            "complete actual Core driver streams differ")
        report["core_driver_streams"] = {
            "stdout": d.pin(core_stdout, output / "core-driver.stdout.bin"),
            "stderr": d.pin(core_stderr, output / "core-driver.stderr.bin")}
        report["core_driver_elapsed_ns"] = time.monotonic_ns() - before_core
        require(code == 0 and core_report["status"] == "PASS_PUBLIC_CURRENT_INSTALLATION_CHAIN"
                and core_report["closure"] == [] and core_report["error"] is None
                and report["core_driver_elapsed_ns"] < 10860_000_000_000
                and core_report["complete_201_member_release_executed"] is True
                and core_report["complete_17_stage_worker_installation_executed"] is True
                and core_report["configuration_mode2_37_qualified"] is True,
                "actual original nine-phase installation driver did not pass")
        coordination = d.document(held.pinned(core_report["coordination"]))
        require(d.same(core_report["configuration_relation"]["input"], config_ref)
                and held.pinned(core_report["configuration_relation"]["native_input"]) ==
                    held.pinned(config_ref), "actual native mode1 did not consume the exact fixture config")
        report["fixture_after_core"] = fixture_running(fixture)
        require(d.same(report["fixture_start"], report["fixture_after_core"]),
                "SSH fixture identity changed across the whole Core installation")
        runtime_data = {**data, "environment": fixture.env,
            "core_chain": report["core_chain"], "coordination": core_report["coordination"],
            "explicit_configuration": config_ref, "installation": coordination["installation"],
            "full37": coordination["full37"], "mcp_workspace": str(workspace),
            "fixture_identity": report["fixture_start"], "core_output": str(core_output)}
        runtime_ref = d.new_file(output / "RUNTIME_INPUT.json", d.wire(runtime_data))
        owner = owner_module(held, core)
        actual, owner_record = scoped_owner(owner, held, runtime_ref, output / "runtime",
            output / "runtime-owner", runtime_data, "runtime", RUNTIME_SECONDS, deadline)
        report["runtime_owner"] = owner_record
        report["runtime_observation"] = owner_record["child_report"]
        report["fixture_after_runtime"] = fixture_running(fixture)
        require(d.same(report["fixture_start"], report["fixture_after_runtime"])
                and actual["actual_mcp12_qualified"] is True
                and actual["same_key_runtime_restart_qualified"] is True,
                "one fixture did not span actual native MCP and restart")
        report.update(status="PASS_INSTALLED_NATIVE_WORKER_SSH", actual_mcp12_qualified=True,
                      same_key_runtime_restart_qualified=True)
    except BaseException as error:
        report.update(status="FAIL", error=repr(error), traceback=traceback.format_exc())
    finally:
        if fixture is not None:
            try:
                errors = fixture.close()
                report["fixture_close_errors"] = errors
                report["fixture_closed"] = not errors
                report["closure"].extend({"original_fixture_cleanup": x} for x in errors)
                require(fixture.child is None or fixture.child.poll() is not None,
                        "original private SSH daemon is still running")
            except BaseException as error:
                report["closure"].append({"fixture": repr(error)})
        if data is not None:
            try:
                check_sources(data, held)
                require(d.same(privileged_fixture_tools(), data["privileged_fixture_tools"]),
                        "original privilege-bearing fixture tools changed")
            except BaseException as error:
                report["closure"].append({"Runtime_and_transport_full_source_Git": repr(error)})
        if capture_state is not None:
            try:
                report["capture_imports_after"] = close_fixture_capture_imports(capture_state, held)
            except BaseException as error:
                report["closure"].append({"selected_Core_capture_imports": repr(error)})
        if rust_state is not None:
            try:
                rust_recheck(rust_state, held, deadline)
            except BaseException as error:
                report["closure"].append({"original_and_private_Rust_prefix": repr(error)})
        if python_state is not None:
            mapping_observation = {}
            report["python_mapping_recheck"] = mapping_observation
            try:
                d.python_recheck_observed(python_state, held, mapping_observation)
            except BaseException as error:
                report["closure"].append({"private_Python_and_mapped_libraries": repr(error)})
        try:
            held.close()
        except BaseException as error:
            report["closure"].append({"all_complete_inputs": repr(error)})
    if created:
        return terminal_report(output, report, held, deadline, "PASS_INSTALLED_NATIVE_WORKER_SSH")
    print(d.wire(report).decode(), end="", flush=True)
    return 1

def retained_command(argv, cwd, environment, output, label, deadline, *, maximum=None, reserve=0):
    directory = d.new_directory(output / label)
    left = (deadline - time.monotonic_ns()) / 1e9 - reserve
    require(left > 0, "command lacks its share of the actual Runtime deadline")
    limit = min(left, maximum) if maximum is not None else left
    record = {"argv": [str(x) for x in argv], "cwd": str(cwd), "environment": dict(environment),
              "timeout_seconds": limit, "started_ns": time.monotonic_ns(),
              "returncode": None, "timed_out": False}
    streams = {}
    try:
        with (directory / "stdout.bin").open("xb") as stdout, (directory / "stderr.bin").open("xb") as stderr:
            os.fchmod(stdout.fileno(), 0o600)
            os.fchmod(stderr.fileno(), 0o600)
            try:
                result = subprocess.run(record["argv"], cwd=cwd, env=environment,
                    stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, timeout=limit)
                record["returncode"] = result.returncode
            except subprocess.TimeoutExpired:
                record["timed_out"] = True
                raise
            finally:
                stdout.flush(); stderr.flush()
                os.fsync(stdout.fileno()); os.fsync(stderr.fileno())
        require(record["returncode"] == 0, "actual command failed: " + label)
    finally:
        local = d.Held()
        try:
            for name in ("stdout", "stderr"):
                path = directory / (name + ".bin")
                if path.is_file():
                    streams[name] = d.pin(local.read(path, 512 << 20), path)
        finally:
            local.close()
        record["finished_ns"] = time.monotonic_ns()
        record["streams"] = streams
        d.new_file(directory / "REPORT.json", d.wire(record))
    d.check_time(deadline, reserve)
    return record

def copy_private_cargo_seed(data, held, cargo_home, output, deadline):
    """Copy immutable seed bytes; all four original Cargo commands still execute."""
    def pinned_native(reference):
        d.exact(reference, {"path", "bytes", "sha256", "native9"}, "complete seed native reference")
        d.exact(reference["native9"], {"st_dev", "st_ino", "st_mode", "st_uid", "st_gid",
            "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"}, "complete seed native9 required")
        require(all(type(v) is int for v in reference["native9"].values()),
                "integer-only complete seed native identity")
        d.check_time(deadline)
        raw = held.pinned(d.raw_pin(reference), 64 << 20)
        require(d.same(held.records[reference["path"]]["native9"], reference["native9"]),
                "immutable seed native9 changed")
        return raw
    reference = data["plan_value"]["cargo_seed"]
    schema = data["plan_value"]["schema"]
    require(schema in CARGO_SEED_PROFILES, "explicit reviewed dependency constructor profile required")
    seed_schema, source_bytes, source_sha256 = CARGO_SEED_PROFILES[schema]
    seed_raw = held.pinned(reference, 4 << 20)
    seed = d.document(seed_raw)
    d.exact(seed, {"actual_python", "archives", "cargo_calls", "closure", "copies",
        "elapsed_seconds", "error", "final_runtime", "input", "input_after", "input_before",
        "input_originals", "lock", "project_executions", "registry_configs", "schema",
        "seed_after", "seed_before", "seed_root", "source", "source_group_write_policy",
        "source_witness", "sparse_indices", "status", "whole_seconds"},
        "entire dependency-only seed observation required")
    require(seed["schema"] == seed_schema
            and seed["status"] == "PASS_COMPLETE_LOCKED_PRIVATE_SEED"
            and seed["closure"] == [] and seed["error"] is None and seed["final_runtime"] is None
            and seed["cargo_calls"] == seed["project_executions"] == 0
            and seed["archives"] == 360 and seed["sparse_indices"] == 352
            and seed["registry_configs"] == 1 and seed["whole_seconds"] == 300
            and 0 <= seed["elapsed_seconds"] < 300,
            "complete dependency-only seed status or scope differs")
    source = pinned_native(seed["source"])
    require(len(source) == source_bytes
            and d.digest(source) == source_sha256,
            "complete reviewed dependency seed preparation differs")
    lock = pinned_native(seed["lock"])
    require(lock == held.read(Path(data["runtime_root"]) / "Cargo.lock"),
            "actual current Runtime lock differs from immutable dependency seed")
    packages = tomllib.loads(lock.decode("utf-8"))["package"]
    require(not any(row.get("source", "").startswith("git+") for row in packages),
            "Git dependencies are outside this explicit registry seed")
    locked = {(row["name"], row["version"]): row["checksum"] for row in packages
        if row.get("source") == "registry+https://github.com/rust-lang/crates.io-index"}
    require(len(locked) == 360, "complete current lock package domain differs")
    before_raw, after_raw = pinned_native(seed["seed_before"]), pinned_native(seed["seed_after"])
    require(before_raw == after_raw, "complete original seed closure differs")
    rows = d.document(before_raw)
    copies = d.document(pinned_native(seed["copies"]))
    require(type(rows) is list and len(rows) == 713
            and type(copies) is list and len(copies) == 713
            and d.same(rows, [record["destination"] for record in copies]),
            "complete dependency copy/list relation differs")
    root = d.canonical(seed["seed_root"])
    require(root != cargo_home and not root.is_relative_to(cargo_home)
            and not cargo_home.is_relative_to(root),
            "immutable seed must be separate from the fresh Cargo cache")
    snapshot = d.tree_snapshot(root, held, maximum=64 << 20)
    expected = {}
    for row in rows:
        relative = Path(row["path"]).relative_to(root).as_posix()
        require(relative not in expected, "duplicate seed member")
        expected[relative] = row
    require(set(snapshot["files"]) == set(expected), "complete immutable seed namespace differs")
    copied, archives, indices, configs = [], set(), {}, 0
    registry = "index.crates.io-1949cf8c6b5b557f"
    for row, original in zip(rows, copies, strict=True):
        raw = pinned_native(row)
        relative = Path(row["path"]).relative_to(root)
        d.relative(relative.as_posix())
        require(relative.parts[0] == "registry"
                and d.same({key: snapshot["files"][relative.as_posix()][key]
                            for key in ("path", "bytes", "sha256", "native9")}, row),
                "complete selected private seed row differs")
        if original["kind"] == "archive":
            key = (original["name"], original["version"])
            require(key in locked and key not in archives
                    and relative == Path("registry") / "cache" / registry / (key[0] + "-" + key[1] + ".crate")
                    and original["checksum"] == locked[key] == d.digest(raw),
                    "private archive does not match the actual current lock")
            archives.add(key)
        elif original["kind"] == "sparse-index":
            name = original["name"]
            require(name not in indices and relative.parts[:4] == ("registry", "index", registry, ".cache")
                    and relative.name == name, "private index namespace differs")
            versions = {}
            for item in raw.split(b"\0"):
                if item.startswith(b"{"):
                    entry = d.document(item)
                    require(entry["name"] == name and entry["vers"] not in versions,
                            "private sparse index contains an ambiguous package/version")
                    versions[entry["vers"]] = entry["cksum"]
            for (package, version), checksum in locked.items():
                if package == name:
                    require(versions.get(version) == checksum,
                            "private sparse index differs from the current lock")
            indices[name] = True
        else:
            require(original["kind"] == "registry-config"
                    and relative == Path("registry") / "index" / registry / "config.json"
                    and d.document(raw) == {"dl": "https://static.crates.io/crates", "api": "https://crates.io"},
                    "closed public registry configuration differs")
            configs += 1
        target = cargo_home / relative
        missing, directory = [], target.parent
        while directory != cargo_home and not directory.exists():
            missing.append(directory)
            directory = directory.parent
        require(directory.resolve(strict=True) == directory and directory.is_dir(),
                "mutable Cargo parent became an alias")
        for directory in reversed(missing):
            d.new_directory(directory)
        ref = d.new_file(target, raw, mode=0o600)
        copied_reader = d.Held()
        try:
            require(copied_reader.read(target, 64 << 20) == raw,
                    "actual independent Cargo cache copy differs")
        finally:
            copied_reader.close()
        copied.append({"source": row, "copy": ref, "copy_native9": d.native9(target.lstat())})
        d.check_time(deadline)
    require(archives == set(locked) and set(indices) == {x[0] for x in locked}
            and configs == 1, "complete selected dependency seed is incomplete")
    result = {"schema": "hepta.audit.current-cargo-seed-copy.v1",
        "source_report": reference, "actual_runtime": data["runtime_identity"],
        "actual_lock": d.pin(lock, Path(data["runtime_root"]) / "Cargo.lock"),
        "historical_witness": seed["source_witness"], "qualification_transferred": False,
        "copies": copied, "source_snapshot": snapshot,
        "original_cargo_commands_changed": False, "fetch_environment_offline": False}
    return d.new_file(output / "CARGO_SEED_INPUTS.json", d.wire(result))

def build_runtime(data, held, output, deadline):
    runtime = Path(data["runtime_root"])
    rust_state = rust_admission(data, held, deadline)
    prefix = Path(rust_state["prefix"])
    tools = {}
    for name in ("cargo", "rustc", "rustdoc"):
        path = prefix / "bin" / name
        raw = held.read(path, 512 << 20)
        require(raw.startswith(b"\x7fELF") and path.stat().st_mode & 0o111,
                "actual ordinary Rust executable required")
        tools[name] = d.pin(raw, path)
    workspace = d.canonical(data["cargo_workspace"], fresh=True)
    runner = d.canonical(data["plan_value"]["operator_root"])
    require(d.same(operator_root_binding(runner), data["operator_root_identity"]),
            "actual private Cargo workspace root changed")
    require(workspace.parent == runner and workspace.name.endswith(".cargo-private")
            and not any(workspace.is_relative_to(Path(data[k])) or Path(data[k]).is_relative_to(workspace)
                        for k in ("runtime_root", "core_root", "transport_root", "private_ssh"))
            and not output.is_relative_to(workspace) and not workspace.is_relative_to(output),
            "fresh Cargo workspace must be independent of source, evidence and SSH keys")
    workspace = d.new_directory(workspace)
    cargo_home = d.new_directory(workspace / "cargo-home")
    target = d.new_directory(workspace / "cargo-target")
    temporary = d.new_directory(workspace / "tmp")
    env = d.clean_environment(temporary)
    env.update(CARGO_HOME=str(cargo_home), CARGO_TARGET_DIR=str(target),
        CARGO_INCREMENTAL="0", CARGO_BUILD_JOBS="2", RUSTC=tools["rustc"]["path"],
        RUSTDOC=tools["rustdoc"]["path"], CARGO_NET_OFFLINE="false")
    reports, dependency_domains, result = [], {}, None
    try:
        seed_ref = copy_private_cargo_seed(data, held, cargo_home, output, deadline)
        for name, argv in (
                ("cargo-version", [tools["cargo"]["path"], "--version"]),
                ("rustc-version", [tools["rustc"]["path"], "--version", "--verbose"])):
            reports.append(retained_command(argv, runtime, env, output, name, deadline,
                                             maximum=30, reserve=180))
        cargo_version = held.pinned(reports[0]["streams"]["stdout"]).decode()
        rust_version = held.pinned(reports[1]["streams"]["stdout"]).decode()
        require(cargo_version.startswith("cargo 1.95.0 ") and "\nrelease: 1.95.0\n" in "\n" + rust_version,
                "actual admitted Rust/Cargo version is not 1.95.0")
        reports.append(retained_command([tools["cargo"]["path"], "fetch", "--locked",
            "--manifest-path", str(runtime / "Cargo.toml")], runtime, env, output,
            "cargo-fetch", deadline, reserve=180))
        for name in ("registry", "git"):
            root = cargo_home / name
            if root.is_dir():
                dependency_domains[name] = d.tree_snapshot(root, held, maximum=512 << 20)
        require("registry" in dependency_domains and dependency_domains["registry"]["files"],
                "complete fetched registry input domain is absent")
        dependency_ref = d.new_file(output / "DEPENDENCY_INPUTS.json", d.wire(dependency_domains))
        env["CARGO_NET_OFFLINE"] = "true"
        argv = [tools["cargo"]["path"], "build", "--locked", "--all-features", "--bin", "hepta-runtime"]
        reports.append(retained_command(argv, runtime, env, output, "cargo-build", deadline, reserve=180))
        original_binary = target / "debug" / "hepta-runtime"
        relation = binary_copy(original_binary, output, held, deadline)
        result = {"kind": "new_actual_all_features_debug_build",
            "source": data["runtime_identity"], "cargo_lock": d.pin(held.read(runtime / "Cargo.lock"),
                                                                 runtime / "Cargo.lock"),
            "command": argv, "environment": env, "tools": tools, "rust_transport": data["rust_report"],
            "dependency_inputs": dependency_ref, "cargo_seed_inputs": seed_ref, "commands": reports,
            "binary": d.raw_pin(relation["ordinary_copy"]), "binary_transport": relation,
            "cargo_workspace": str(workspace),
            "cargo_workspace_native9_after_build": d.native9(workspace.lstat()),
            "cargo_workspace_retained_until_runner_teardown": True,
            "cargo_cache_in_evidence_archive": False,
            "shared_runtime_deadline_ns": deadline, "historical_default_or_release_build_qualified": False}
        d.new_file(output / "BUILD.json", d.wire(result))
        return result, rust_state, dependency_domains
    finally:
        failures = []
        try:
            rust_recheck(rust_state, held, deadline)
        except BaseException as error:
            failures.append({"complete_Rust_transport": repr(error)})
        for name, reference in dependency_domains.items():
            try:
                require(d.same(d.tree_snapshot(cargo_home / name, held, maximum=512 << 20), reference),
                        "complete offline dependency input domain changed: " + name)
            except BaseException as error:
                failures.append({"dependency": name, "error": repr(error)})
        if result is not None:
            try:
                binary_recheck(result["binary_transport"], held, deadline)
            except BaseException as error:
                failures.append({"original_Cargo_binary_and_copy": repr(error)})
        try:
            d.check_snapshot(runtime, held, d.document(held.pinned(data["runtime_identity"]["snapshot"])))
        except BaseException as error:
            failures.append({"complete_Runtime_source": repr(error)})
        d.new_file(output / "CARGO_WORKSPACE_CUSTODY.json", d.wire({
            "path": str(workspace), "native9": d.native9(workspace.lstat()),
            "cargo_home": str(cargo_home), "target": str(target), "temporary": str(temporary),
            "outside_evidence": True, "retained_until_runner_teardown": True,
            "process_cleanup": "actual enclosing 2700/+3 owner receipt and ECHILD",
            "dependencies": dependency_domains, "closure": failures,
            "binary_transport": None if result is None else result["binary_transport"]}))
        require(not failures, {"complete_actual_Cargo_closure": failures})

def generic_call(transport, name, arguments, journal, deadline):
    d.check_time(deadline)
    event = {"tool": name, "arguments": copy.deepcopy(arguments)}
    journal({"phase": "owner_intent", **event})
    response = transport.rpc("tools/call", {"name": name, "arguments": arguments},
                             deadline=min(deadline / 1e9, time.monotonic() + 180))
    journal({"phase": "owner_response", **event, "response": response})
    require(response.get("isError") is not True, "actual owner MCP tool returned an error")
    value = response.get("structuredContent")
    if not isinstance(value, dict):
        values = []
        for content in response.get("content", []):
            if content.get("type") == "text":
                try:
                    candidate = d.document(content["text"].encode())
                except (ValueError, TypeError):
                    continue
                if isinstance(candidate, dict):
                    values.append(candidate)
        require(len(values) == 1, "actual owner tool lacks one complete JSON reply")
        value = values[0]
    d.check_time(deadline)
    return value

def job_ids(transport, journal, deadline):
    reply = generic_call(transport, "process_list", {"host": "r"}, journal, deadline)
    require(reply.get("inventory_complete") is True and type(reply.get("jobs")) is list,
            "complete actual same-host operation inventory is required")
    ids = [row["id"] for row in reply["jobs"]]
    require(len(ids) == len(set(ids)) and all(type(x) is str and x for x in ids),
            "operation inventory contains malformed or duplicate identities")
    return sorted(ids)

def retain_worker_output(transport, job_id, output, journal, deadline, label):
    directory = d.new_directory(output / label)
    captured = {name: bytearray() for name in ("stdout", "stderr")}
    observed = {name: None for name in captured}
    report = {"job_id": job_id, "host": "r", "status": "INCOMPLETE",
              "original_capture_limit_per_stream": MAX_STREAM_BYTES, "read_calls": []}
    try:
        for _ in range(MAX_STREAM_BYTES // 16384):
            offsets = {name: len(raw) for name, raw in captured.items()}
            reply = generic_call(transport, "process_read", {
                "host": "r", "job_id": job_id, "limit": 16384,
                "stdout_offset": offsets["stdout"], "stderr_offset": offsets["stderr"]},
                journal, deadline)
            report["read_calls"].append(reply)
            require(reply.get("job_id") == job_id, "readback changed the actual original job")
            progressed = False
            for name in captured:
                row = reply.get(name)
                require(type(row) is dict and type(row.get("bytes_hex")) is str
                        and len(row["bytes_hex"]) <= 32768, "complete binary stream bytes required")
                raw = bytes.fromhex(row["bytes_hex"])
                require(len(raw) <= 16384 and type(row.get("offset")) is int
                        and row["offset"] == offsets[name] and type(row.get("next_offset")) is int
                        and row["next_offset"] == offsets[name] + len(raw)
                        and type(row.get("size")) is int and row["size"] >= row["next_offset"]
                        and type(row.get("eof")) is bool
                        and (not row["eof"] or row["size"] == row["next_offset"]),
                        "original lossless stream cursor relation differs")
                captured[name].extend(raw)
                observed[name] = {key: row[key] for key in ("next_offset", "size", "eof")}
                progressed = progressed or bool(raw)
            if all(row["eof"] for row in observed.values()):
                report["status"] = "COMPLETE"
                break
            require(progressed, "original streams stopped before complete EOF")
        require(report["status"] == "COMPLETE", "original bounded stream reader did not reach full EOF")
    finally:
        report["streams"] = {name: {**d.new_file(directory / (name + ".bin"), bytes(raw)),
            "observation": observed[name]} for name, raw in captured.items()}
        d.new_file(directory / "REPORT.json", d.wire(report))
    return report, bytes(captured["stdout"]), bytes(captured["stderr"])

def controller_records(config):
    folder = d.canonical(Path(config["state_dir"]) / "jobs")
    result = []
    # Runtime's controller records are mutable observations, not immutable
    # installation inputs. Each full version is captured independently.
    for path in sorted(folder.glob("*.json")):
        local = d.Held()
        try:
            raw = local.read(path)
            physical = copy.deepcopy(local.records[str(path)]["native9"])
            result.append((d.document(raw), raw, d.pin(raw, path), physical))
        finally:
            local.close()
    return result

def original_request(row, config, pins):
    profile_sha = d.digest(encoded(provider_profile(config)))
    request = {"schema": "hia-agent-worker-request-v1", "tool": row["tool"],
        "arguments": row["arguments"], "profile_sha256": profile_sha,
        "catalog_sha256": pins["catalog_sha256"]}
    request_sha = d.digest(encoded(request))
    field = "observation_key" if row["tool"] == "hia_describe" else "request_key"
    key = row["arguments"].get(field)
    identity = {"tool": row["tool"], "key": key} if isinstance(key, str) else {
        "tool": row["tool"], "readonly_request_sha256": request_sha}
    return request, request_sha, "hia-agent-" + d.digest(encoded(identity))

def retain_call(transport, config, row, pins, output, journal, held, deadline, label):
    request, request_sha, owner_key = original_request(row, config, pins)
    matches = [(record, raw, reference, physical) for record, raw, reference, physical in controller_records(config)
               if record.get("idempotency_key") == owner_key]
    require(len(matches) == 1, "one original durable Runtime owner record is required")
    owner, owner_raw, owner_ref, owner_physical = matches[0]
    owner_copy = d.new_file(output / (label + ".owner-before.json"), owner_raw)
    require(owner["id"] in job_ids(transport, journal, deadline), "original job is absent from inventory")
    status = generic_call(transport, "process_status", {"host": "r", "job_id": owner["id"]},
                          journal, deadline)
    require(status.get("job_id") == owner["id"] and status.get("state") == "succeeded"
            and type(status.get("exit_code")) is int and status["exit_code"] == 0
            and status.get("terminal_publication_confirmed") is True,
            "actual original SSH job lacks a confirmed successful terminal")
    capture, stdout, stderr = retain_worker_output(transport, owner["id"], output, journal, deadline, label)
    worker = d.document(stdout)
    require(stderr == b"" and worker.get("schema") == "hia-agent-worker-report-v1"
            and worker.get("complete") is True and worker.get("tool") == row["tool"]
            and worker.get("request_sha256") == request_sha
            and worker.get("profile_sha256") == request["profile_sha256"]
            and worker.get("response") == row["response"]
            and all(worker.get(name) == value for name, value in pins.items()),
            "actual native Worker report lost its exact source/profile/request/response relation")
    after = [(record, raw, reference, physical) for record, raw, reference, physical in controller_records(config)
             if record.get("idempotency_key") == owner_key]
    require(len(after) == 1 and after[0][0]["id"] == owner["id"],
            "mutable observation replaced the original durable owner")
    after_copy = d.new_file(output / (label + ".owner-after.json"), after[0][1])
    return {"owner": owner_ref, "owner_native9": owner_physical, "owner_copy": owner_copy,
            "owner_after": after[0][2], "owner_after_native9": after[0][3], "owner_after_copy": after_copy,
            "owner_record": owner, "owner_key": owner_key,
            "request": request, "request_sha256": request_sha,
            "terminal": status, "capture": capture, "worker": worker}

def close_transport(transport, output, index, held):
    if transport is None:
        return None
    record = {"initialize": transport.initialized, "protocol": transport.protocol_records}
    transport.stderr_file.flush()
    descriptor = os.dup(transport.stderr_file.fileno())
    try:
        # Keep an independent descriptor through original close(), so terminal
        # stderr written after stdin EOF is retained as well.
        transport.close()
        require(transport.process.poll() is not None, "the original MCP server did not terminate")
        size = os.fstat(descriptor).st_size
        require(size <= 16 << 20, "complete MCP stderr exceeds the explicit observer limit")
        raw = os.pread(descriptor, size, 0)
        require(len(raw) == size, "complete MCP stderr readback differs")
        record["stderr"] = d.new_file(output / ("mcp-" + str(index) + ".stderr.bin"), raw)
    finally:
        os.close(descriptor)
    record["server_returncode"] = transport.process.returncode
    record["normal_exit"] = transport.process.returncode == 0
    return d.new_file(output / ("MCP_TRANSPORT_" + str(index) + ".json"), d.wire(record))

def admit_current_installation(data, held, deadline):
    core = Path(data["core_root"])
    core_plan = d.plan_shape(d.document(held.pinned(data["core_plan"])))
    outer = d.document(held.pinned(data["core_chain"]))
    coordination = d.document(held.pinned(data["coordination"]))
    require(outer["status"] == coordination["status"] == "PASS_PUBLIC_CURRENT_INSTALLATION_CHAIN"
            and outer["error"] is None and coordination["error"] is None
            and outer["closure"] == coordination["closure"] == []
            and d.same(outer["coordination"], data["coordination"])
            and d.same(coordination["installation"], data["installation"])
            and d.same(coordination["full37"], data["full37"])
            and d.same(coordination["selected_core"], core_plan["expected_core"]),
            "actual same-process nine-phase predecessor differs")
    actual_input = d.document(held.pinned(coordination["input"]))
    require(actual_input["core_root"] == str(core)
            and d.same(actual_input["plan"], data["core_plan"]), "original Core input differs")
    rows = d.document(held.pinned(actual_input["core"]["source_rows"]))
    modules = d.load_public(core, held, rows, core_plan)
    sv, prep, full37 = modules["sv"], modules["preparation"], modules["full37"]
    native_report = d.document(held.pinned(data["installation"]))
    binding = prep.Binding(native_report["common"])
    try:
        binding.admit()
        admitted = full37.completed_installation(binding, data["installation"], deadline)
        complete37 = d.document(held.pinned(data["full37"]))
        require(complete37["status"] == "PASS_CURRENT_WORKER_CONFIG37"
                and complete37["error"] is None and complete37["closure"] == []
                and complete37["configuration_mode2_37_qualified"] is True
                and complete37["mode1_cases"] == 24 and complete37["mode2_cases"] == 13
                and d.same(complete37["actual_installation"], admitted),
                "actual full37 was not run on this complete original installation")
        cases = Path(data["full37"]["path"]).parent / "cases"
        tree = full37.qualification_tree(binding.capture, cases, admitted, deadline)
        require(d.same(tree, sv.document(binding.capture.pinned(complete37["complete_qualification_files"]))),
                "complete original full37 qualification files differ")
        observed = native_report["actual_worker"]
        result = observed["native_result"]
        config_ref = observed["installed_files"]["runtime_config"]
        config_raw = binding.capture.pinned(config_ref)
        config = d.document(config_raw)
        installation = Path(admitted["installation"])
        require(config_ref["path"] == result["runtime_config"] == str(installation / "runtime-config.json")
                and config["hia_worker"]["python_executable"] ==
                    result["python_executable"] == admitted["files"]["hia-agent-worker"]["path"]
                and config["hia_worker"]["native_helpers_manifest"] ==
                    admitted["files"]["worker.json"]["path"]
                and config["hia_worker"]["native_helpers_sha256"] ==
                    result["native_helpers_sha256"] == admitted["files"]["worker.json"]["sha256"]
                and observed["installed_native_worker_not_python_reference"] is True,
                "actual Runtime config does not select the admitted native executable and helper")
        original_config = d.document(held.pinned(data["explicit_configuration"]))
        expected = copy.deepcopy(original_config)
        expected["hia_worker"].update({key: config["hia_worker"][key] for key in CONFIG_BIND_FIELDS})
        require(d.same(expected, config)
                and config["hosts"]["r"]["ssh_target"] == data["fixture_identity"]["target"]
                and config["hia_worker"]["artifact_roots"] == [
                    str(Path(data["core_output"]) / "coordination" / "artifact-roots" / "r")],
                "actual mode1 modified configuration outside its exact six fields")
        for name, (size, digest) in CORE_CLIENT_LEAVES.items():
            raw = binding.capture.read(core / name)
            require(len(raw) == size and d.digest(raw) == digest,
                    "original public MCP client API changed: " + name)
        pins = {name: config["hia_worker"][name] for name in PIN_FIELDS}
        require(all(d.hex_value(value, 64) for value in pins.values()),
                "actual installation omitted exact native Worker source pins")
        catalog = held.read(core / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")
        require(catalog == held.read(Path(data["runtime_root"]) / "src/mcp/hia_tool_catalog.json")
                and pins["catalog_sha256"] == d.digest(catalog),
                "current installed native Worker and built Rust catalog differ")
        return binding, modules, admitted, config_ref, config, pins
    except BaseException:
        errors = binding.close()
        if errors:
            raise RuntimeError({"installation_admission_failure_closure": errors})
        raise

def live_runtime_maps(transport, binary, relation, held, output, label, deadline):
    process = transport.process
    require(process.poll() is None, "actual Rust process exited before loader observation")
    raw = Path("/proc/" + str(process.pid) + "/maps").read_bytes()
    paths = set()
    for line in raw.decode("utf-8").splitlines():
        parts = line.split(None, 5)
        if len(parts) == 6 and parts[5].startswith("/"):
            name = parts[5]
            require(not name.endswith(" (deleted)") and "\\" not in name,
                    "actual Runtime loader path is not an ordinary retained file")
            paths.add(str(Path(name).resolve(strict=True)))
    require(binary["path"] in paths, "actual process did not map the newly built Runtime executable")
    mapped = {}
    for name in sorted(paths):
        d.check_time(deadline)
        if name == binary["path"]:
            row = binary_recheck(relation, held, deadline)
            require(d.same(d.raw_pin(row), binary), "mapped Cargo executable differs from actual build")
            mapped[name] = d.raw_pin(row)
        else:
            mapped[name] = d.pin(held.read(name, 512 << 20), name)
    return {"pid": process.pid, "maps": d.new_file(output / (label + ".maps"), raw),
            "mapped_files": mapped, "actual_binary": binary}

def runtime_observation(input_path, output, owner_request):
    held, binding, transport, client = d.Held(), None, None, None
    created, data, deadline = False, None, None
    python_state, build, rust_state, dependencies = None, None, None, None
    journal_stream = None
    report = {"schema": SCHEMA, "status": "FAIL", "error": None, "closure": [],
              "actual_pid": os.getpid(), "actual_parent_pid": os.getppid(),
              "actual_mcp12_qualified": False, "same_key_runtime_restart_qualified": False,
              "runtime_build_and_mcp_seconds": RUNTIME_SECONDS,
              "transport_records": [], "loader_observations": [], "calls": [], **SCOPE}
    transport_index = 0
    completed_jobs = {}
    def journal(event):
        journal_stream.write(encoded(event) + b"\n")
        journal_stream.flush()
        os.fsync(journal_stream.fileno())
    def check_live():
        d.check_time(deadline, 360)
        require(held.pinned(config_ref) == config_raw,
                "same actual native runtime-config bytes changed")
        require(d.same(d.raw_pin(binary_recheck(build["binary_transport"], held, deadline)),
                       build["binary"]), "actual same-source Rust executable changed")
        d.check_snapshot(Path(data["runtime_root"]), held,
            d.document(held.pinned(data["runtime_identity"]["snapshot"])))
        binding.core.recheck()
    def open_transport():
        nonlocal transport_index
        check_live()
        transport_index += 1
        obj = transport_module.MCPStdio([build["binary"]["path"], "mcp",
            "--path", data["mcp_workspace"], "--runtime-config", config_ref["path"]],
            cwd=Path(data["runtime_root"]), env=data["environment"], timeout=180)
        report["loader_observations"].append(live_runtime_maps(
            obj, build["binary"], build["binary_transport"], held, output,
            "mcp-" + str(transport_index), deadline))
        return obj
    def checked_call(tool, arguments):
        check_live()
        result = transport.call(tool, arguments)
        check_live()
        return result
    try:
        raw = held.read(input_path)
        data = d.document(raw)
        d.exact(data, RUNTIME_DATA_FIELDS, "closed actual Rust/MCP input required")
        require(data["schema"] == SCHEMA, "actual Runtime input schema differs")
        plan = plan_shape(d.document(held.pinned(data["plan"])))
        require(d.same(plan, data["plan_value"]), "prepared Runtime plan changed")
        request, request_ref = check_child_request(held, d.pin(raw, input_path), output,
            owner_request, data, "runtime", RUNTIME_SECONDS)
        deadline = request["deadline_ns"]
        report.update(input=d.pin(raw, input_path), owner_request=request_ref, deadline_ns=deadline,
                      original_fixture=data["fixture_identity"])
        output = d.new_directory(output)
        created = True
        core_plan = d.plan_shape(d.document(held.pinned(data["core_plan"])))
        check_sources(data, held)
        runtime = Path(data["runtime_root"])
        runtime_leaves(held, runtime, plan)
        report["source_pair"] = core_pair(held, runtime, Path(data["core_root"]), core_plan)
        binding, modules, admitted, config_ref, config, pins = admit_current_installation(data, held, deadline)
        config_raw = held.pinned(config_ref)
        provider_profile(config)
        qualification = binding.module("tools.hia_agent_native_qualification")
        transport_module = binding.module("tools.hia_agent_native_transport")
        sys.path.insert(0, str(runtime / "deploy"))
        require("hia_mcp_catalog" not in sys.modules, "Runtime catalog was imported before source admission")
        import hia_mcp_catalog as runtime_catalog
        require(Path(runtime_catalog.__file__).resolve(strict=True) == runtime / "deploy/hia_mcp_catalog.py",
                "Runtime catalog API came from another checkout")
        require(Path(sys.modules["mcp_tool_contract"].__file__).resolve(strict=True) ==
                runtime / "deploy/mcp_tool_contract.py", "Runtime catalog checker origin differs")
        preload_standard_extensions()
        python_state = d.python_admission(data["python_report"], core_plan, held)
        build_output = d.new_directory(output / "build")
        build, rust_state, dependencies = build_runtime(data, held, build_output, deadline)
        report["build"] = d.pin(held.read(build_output / "BUILD.json"), build_output / "BUILD.json")
        require(d.same(d.raw_pin(binary_recheck(build["binary_transport"], held, deadline)),
                       build["binary"]), "complete new Cargo executable capture differs")
        report.update(actual_installation=admitted, actual_runtime_config=config_ref,
                      native_worker_pins=pins, actual_runtime_binary=build["binary"])
        # This exact original native manifest command is an observation of the
        # actual installed ELF. It cannot construct or replace a Worker.
        query = retained_command([admitted["files"]["hia-agent-worker"]["path"],
            "-B", "-E", "-s", "-m", "hepta.hia_agent_worker", "--installation-manifest",
            "--native-helpers-manifest", admitted["files"]["worker.json"]["path"],
            "--expected-native-helpers-sha256", admitted["files"]["worker.json"]["sha256"]],
            Path(data["core_root"]), {"PATH": ""}, output, "native-installation-query",
            deadline, maximum=30, reserve=180)
        require(held.pinned(query["streams"]["stderr"]) == b""
                and d.same(d.document(held.pinned(query["streams"]["stdout"])), pins),
                "actual installed ELF query does not match native mode1's four pins")
        report["native_installation_query"] = query
        for key in ("state_dir",):
            require(not any(Path(config[key]).iterdir()),
                    "actual consumer must start from an empty task-owned controller state")
        for key in ("state_root",):
            require(not any(Path(config["hia_worker"][key]).iterdir()),
                    "actual consumer must start from an empty task-owned Worker state")
        require(not any(Path(config["hosts"]["r"]["remote_state_dir"]).iterdir()),
                "remote owner namespace is not fresh")
        journal_stream = (output / "CALLS.jsonl").open("xb")
        os.fchmod(journal_stream.fileno(), 0o600)
        transport = open_transport()
        listing = transport.list_tools()
        runtime_catalog.verify_native(listing)
        frozen = d.document(held.read(runtime / "deploy/contracts/hepta-hia-agent-native-v1.json"))
        require(d.same(runtime_catalog.freeze(), frozen), "actual Runtime's frozen catalog differs")
        catalog_path = Path(data["core_root"]) / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
        catalog = d.document(held.read(catalog_path))
        expected_tools = {entry["name"] for entry in catalog["tools"]}
        require(len(expected_tools) == 12 and expected_tools <= {entry["name"] for entry in listing},
                "actual Rust discovery omitted the complete current twelve tools")
        require(job_ids(transport, journal, deadline) == [], "fresh controller contains preexisting jobs")
        client = qualification.ToolClient(checked_call, catalog_path=catalog_path, journal=journal)
        campaign = qualification.campaign_binding("current-installed-" +
            plan["expected_runtime"]["head"][:12] + "-" + core_plan["expected_core"]["head"][:12])
        session = qualification.Session(client, prefix=campaign["request_prefix"])
        report["campaign"] = campaign
        report["tools_list"] = listing
        report["scenario"] = qualification.scripted_loop(
            session, target_slot=campaign["target_slot"], source_format="hia-asm.v2")
        require({row["tool"] for row in client.records} == expected_tools,
                "original v2 scene did not exercise every current native tool")
        imports = [row for row in client.records if row["tool"] == "hia_candidate"]
        require(len(imports) == 2 and all(row["arguments"]["change"]["format"] == "hia-asm.v2"
                                        for row in imports), "actual intake changed from original v2")
        report["calls"] = client.records
        call_evidence = d.new_directory(output / "worker-calls")
        report["worker_calls"] = []
        for index, row in enumerate(client.records):
            observed = retain_call(transport, config, row, pins, call_evidence, journal, held,
                                   deadline, str(index + 1).zfill(3))
            report["worker_calls"].append(observed)
            completed_jobs[observed["owner_record"]["id"]] = observed["owner_key"]
        ids_before = job_ids(transport, journal, deadline)
        require(set(ids_before) == set(completed_jobs),
                "complete durable job inventory differs from the actual twelve-tool scene")
        original_artifact = next(row for row in client.records
            if row["tool"] == "hia_artifact" and row["response"]["status"] == "completed")
        replay_rows = [original_artifact, imports[0], next(
            row for row in client.records if row["tool"] == "hia_slot_status")]
        report["transport_records"].append(close_transport(transport, output, transport_index, held))
        transport = None
        transport = open_transport()
        runtime_catalog.verify_native(transport.list_tools())
        require(job_ids(transport, journal, deadline) == ids_before,
                "restarting actual Rust MCP replaced the original job inventory")
        report["restart_replays"] = []
        restart_output = d.new_directory(output / "restart")
        for index, original in enumerate(replay_rows):
            response = checked_call(original["tool"], copy.deepcopy(original["arguments"]))
            require(d.same(response, original["response"])
                    and job_ids(transport, journal, deadline) == ids_before,
                    "same original key replay changed its result or created a replacement job")
            observed = retain_call(transport, config, original, pins, restart_output,
                                   journal, held, deadline, str(index + 1).zfill(3))
            require(observed["owner_record"]["id"] in completed_jobs
                    and completed_jobs[observed["owner_record"]["id"]] == observed["owner_key"],
                    "actual restart did not retain the original durable owner")
            report["restart_replays"].append({"tool": original["tool"],
                "arguments": original["arguments"], "response": response, "original": observed})
        report["jobs_before_restart"] = ids_before
        report["jobs_after_restart"] = job_ids(transport, journal, deadline)
        report.update(status="PASS_RUNTIME_NATIVE_MCP12_RESTART", actual_mcp12_qualified=True,
            same_key_runtime_restart_qualified=True, native_launcher_observed=True,
            source_format="hia-asm.v2", ordinary_slot_rollback_by_original_scene=True,
            retained_native_lease_consumer_qualified=False)
    except BaseException as error:
        report.update(status="FAIL", error=repr(error), traceback=traceback.format_exc())
    finally:
        if client is not None:
            report["calls"] = client.records
        # A failed observation may need to reconcile only this fresh namespace.
        # These actions are cleanup and never count as a passing cancellation test.
        if report["status"] != "PASS_RUNTIME_NATIVE_MCP12_RESTART" and transport is not None:
            try:
                cleanup = []
                for job_id in job_ids(transport, journal, deadline):
                    status = generic_call(transport, "process_status",
                        {"host": "r", "job_id": job_id}, journal, deadline)
                    if status.get("terminal_publication_confirmed") is not True:
                        cancelled = generic_call(transport, "process_cancel",
                            {"host": "r", "job_id": job_id}, journal, deadline)
                        observed = generic_call(transport, "process_wait",
                            {"host": "r", "job_id": job_id, "timeout_seconds": 30}, journal, deadline)
                        cleanup.append({"id": job_id, "cancel": cancelled, "wait": observed})
                        require(observed.get("terminal_publication_confirmed") is True,
                                "original failed-operation cleanup remained unconfirmed")
                report["failure_cleanup_only"] = cleanup
            except BaseException as error:
                report["closure"].append({"failed_operation_cleanup": repr(error)})
        if transport is not None:
            try:
                report["transport_records"].append(close_transport(
                    transport, output, transport_index, held))
            except BaseException as error:
                report["closure"].append({"MCP_process_close": repr(error)})
        if journal_stream is not None:
            journal_stream.close()
        if binding is not None:
            report["closure"].extend(binding.close())
        if data is not None:
            try:
                check_sources(data, held)
            except BaseException as error:
                report["closure"].append({"complete_Runtime_transport_source": repr(error)})
        if rust_state is not None:
            try:
                rust_recheck(rust_state, held, deadline)
                for name, reference in dependencies.items():
                    require(d.same(d.tree_snapshot(Path(data["cargo_workspace"]) / "cargo-home" / name,
                        held, maximum=512 << 20), reference), "offline dependency input changed")
                if build is not None:
                    binary_recheck(build["binary_transport"], held, deadline)
            except BaseException as error:
                report["closure"].append({"Rust_toolchain_dependencies": repr(error)})
        if python_state is not None:
            mapping_observation = {}
            report["python_mapping_recheck"] = mapping_observation
            try:
                d.python_recheck_observed(python_state, held, mapping_observation)
            except BaseException as error:
                report["closure"].append({"private_Python_and_mapped_libraries": repr(error)})
        try:
            held.close()
        except BaseException as error:
            report["closure"].append({"entire_input_and_installed_bytes": repr(error)})
    if created:
        return terminal_report(output, report, held, deadline, "PASS_RUNTIME_NATIVE_MCP12_RESTART")
    print(d.wire(report).decode(), end="", flush=True)
    return 1
def root_owned_mkdir():
    """Observe the fixed system mkdir, including its root-owned uutils hard links."""
    path = Path("/usr/bin/mkdir")
    target = Path("/usr/lib/cargo/bin/coreutils/mkdir")
    alias, before = d.native9(path.lstat()), d.native9(target.lstat())
    link = os.readlink(path)
    require(path.is_symlink() and path.resolve(strict=True) == target
            and target.resolve(strict=True) == target and not target.is_symlink()
            and alias["st_uid"] == alias["st_gid"] == 0
            and alias["st_nlink"] == 1
            and stat.S_ISREG(before["st_mode"])
            and before["st_uid"] == before["st_gid"] == 0
            and stat.S_IMODE(before["st_mode"]) == 0o755
            and 1 <= before["st_nlink"] <= 1024
            and 0 < before["st_size"] <= 64 << 20,
            "fixed root-owned system mkdir identity differs")
    descriptor = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        require(d.native9(os.fstat(descriptor)) == before,
                "system mkdir open identity changed")
        parts, total = [], 0
        while True:
            raw = os.read(descriptor, 1 << 20)
            if not raw:
                break
            total += len(raw)
            require(total <= before["st_size"], "system mkdir grew while reading")
            parts.append(raw)
        raw = b"".join(parts)
        require(len(raw) == before["st_size"] and raw.startswith(b"\x7fELF")
                and d.native9(os.fstat(descriptor)) == d.native9(target.lstat()) == before
                and d.native9(path.lstat()) == alias
                and path.resolve(strict=True) == target and os.readlink(path) == link,
                "complete system mkdir bytes or physical identity changed")
    finally:
        os.close(descriptor)
    return {"path": str(path), "alias_native9": alias, "link": link,
            "resolved": str(target), "native9": before, "bytes": len(raw),
            "sha256": d.digest(raw), "elf": True,
            "admission": "fixed_root_owned_system_utility_not_private_single_link"}


def fixture_program_path(path):
    """Bind a fixed system entry through a bounded root-owned alias chain."""
    require(path in (Path("/usr/bin/sudo"), Path("/usr/bin/ssh-agent")),
            "only the two explicit fixture program entries may use system aliases")
    directories, aliases, seen = {}, [], set()
    remaining, current, hops = list(path.parts[1:]), Path("/"), 0

    def directory(candidate):
        value = d.native9(candidate.lstat())
        require(stat.S_ISDIR(value["st_mode"]) and value["st_uid"] == 0
                and value["st_mode"] & 0o022 == 0,
                "fixture alias directory is not root-owned and non-writable: " + str(candidate))
        key = str(candidate)
        require(key not in directories or directories[key] == value,
                "fixture alias directory changed during resolution: " + key)
        directories[key] = value

    directory(current)
    while remaining:
        hops += 1
        require(hops <= 128, "fixture alias path resolution exceeded its component bound")
        name, remaining = remaining[0], remaining[1:]
        require(name not in ("", "."), "fixture alias path component is not normalized")
        if name == "..":
            current = current.parent
            directory(current)
            continue
        candidate = current / name
        value = d.native9(candidate.lstat())
        if stat.S_ISLNK(value["st_mode"]):
            key = str(candidate)
            require(key not in seen and len(aliases) < 8,
                    "fixture alias cycle or link limit: " + key)
            require(value["st_uid"] == value["st_gid"] == 0 and value["st_nlink"] == 1,
                    "fixture alias must be a single root-owned link: " + key)
            link = os.readlink(candidate)
            require(link and "\0" not in link
                    and (bool(remaining) or not link.endswith(("/", "/.")))
                    and d.native9(candidate.lstat()) == value,
                    "fixture alias changed or requires a terminal directory: " + key)
            aliases.append({"path": key, "native9": value, "link": link})
            seen.add(key)
            target = Path(link)
            require(not target.anchor or target.anchor == "/",
                    "fixture alias has an unsupported path anchor: " + key)
            if target.is_absolute():
                remaining = list(target.parts[1:]) + remaining
                current = Path("/")
                directory(current)
            else:
                remaining = list(target.parts) + remaining
        elif remaining:
            directory(candidate)
            current = candidate
        else:
            require(stat.S_ISREG(value["st_mode"]),
                    "fixture alias terminal is not a regular file: " + str(candidate))
            return {"path": str(path), "resolved": str(candidate), "native9": value,
                    "aliases": aliases,
                    "directories": [{"path": key, "native9": directories[key]}
                                    for key in sorted(directories)]}
    raise RuntimeError("fixture system program did not resolve to a regular file: " + str(path))


def privileged_fixture_tools():
    """Read fixed root-owned fixture programs independently of private inputs.

    System aliases bind every root-owned link and non-writable parent directory.
    Target modes, single-link ELF bytes and native identities stay explicit.
    Held and all private/Core guards are unchanged. The complete binding is
    checked before the fixture and by both enclosing finally paths.
    """
    observed = {}
    for name, modes in (("sudo", (0o755, 0o4755)), ("ssh-agent", (0o755, 0o2755))):
        path = Path("/usr/bin") / name
        binding = fixture_program_path(path)
        target, before = Path(binding["resolved"]), binding["native9"]
        require(before["st_uid"] == 0 and before["st_nlink"] == 1
                and stat.S_IMODE(before["st_mode"]) in modes
                and 0 < before["st_size"] <= 64 << 20,
                "explicit fixture program identity or mode differs: " + name)
        descriptor = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            require(d.native9(os.fstat(descriptor)) == before,
                    "fixture program open changed: " + name)
            parts, total = [], 0
            while True:
                raw = os.read(descriptor, 1 << 20)
                if not raw:
                    break
                total += len(raw)
                require(total <= before["st_size"], "fixture program grew while reading: " + name)
                parts.append(raw)
            raw = b"".join(parts)
            require(len(raw) == before["st_size"] and raw.startswith(b"\x7fELF")
                    and d.native9(os.fstat(descriptor)) == before
                    and d.native9(target.lstat()) == before
                    and d.same(fixture_program_path(path), binding),
                    "complete fixture program bytes or path identity changed: " + name)
        finally:
            os.close(descriptor)
        observed[name] = {**d.pin(raw, target), **binding, "elf": True,
                          "admission": "fixed_root_owned_system_alias_chain"}
    observed["mkdir"] = root_owned_mkdir()
    return observed

def ssh_and_build_tools(held):
    aliases, tools = {}, {}
    names = ("ssh", "ssh-keygen", "ssh-add", "loginctl",
             "systemctl", "systemd-run", "true", "cc", "gcc", "pkg-config")
    for name in names:
        path = Path("/usr/bin") / name
        target = path.resolve(strict=True)
        raw = held.read(target, 512 << 20)
        require(target.stat().st_mode & 0o111, "ordinary SSH/build tool is not executable")
        tools[name] = d.pin(raw, target)
        aliases[str(path)] = {"native9": d.native9(path.lstat()), "target": str(target),
                             "link": os.readlink(path) if path.is_symlink() else None}
    for label, path in (("sshd", Path("/usr/sbin/sshd")), ("kill", Path("/bin/kill"))):
        target = path.resolve(strict=True)
        tools[label] = d.pin(held.read(target, 512 << 20), target)
        aliases[str(path)] = {"native9": d.native9(path.lstat()), "target": str(target),
                             "link": os.readlink(path) if path.is_symlink() else None}
    return tools, aliases

def outer(args):
    started = time.monotonic_ns()
    deadline = started + OUTER_SECONDS * 1_000_000_000
    held, python_state, data, rust_state = d.Held(), None, None, None
    created = False
    report = {"schema": SCHEMA, "status": "FAIL", "error": None, "closure": [],
              "budgets": EXPECTED_BUDGETS, "actual_mcp12_qualified": False,
              "same_key_runtime_restart_qualified": False, **SCOPE}
    try:
        raw_plan = held.read(d.canonical(args.plan))
        plan = plan_shape(d.document(raw_plan))
        core_plan_raw = held.read(d.canonical(args.core_plan))
        require(d.digest(core_plan_raw) == plan["core_plan_sha256"],
                "explicit activated Core plan digest differs")
        core_plan = d.plan_shape(d.document(core_plan_raw))
        core, runtime, transport = (d.canonical(x) for x in (
            args.core_root, args.runtime_root, args.transport_root))
        roots = (core, runtime, transport)
        require(len(set(roots)) == 3 and not any(a.is_relative_to(b) for a in roots for b in roots if a != b),
                "ordinary Core, Runtime and transport must be three independent checkouts")
        require(BUNDLE.is_relative_to(transport) and d.hex_value(args.transport_head, 40),
                "actual external transport checkout identity is required")
        output = d.canonical(args.output, fresh=True)
        require(not any(output.is_relative_to(root) or root.is_relative_to(output) for root in roots),
                "outputs overlap an immutable ordinary source")
        tmp = d.canonical(args.tmpdir)
        env = operator_environment(tmp)
        require(os.environ.get("PATH") == env["PATH"] and os.environ.get("TMPDIR") == env["TMPDIR"]
                and not any(name in os.environ for name in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH")),
                "launch through the explicit clean private-Python environment")
        runner_temp = d.canonical(plan["operator_root"])
        operator_identity = operator_root_binding(runner_temp)
        require(output.parent == runner_temp and tmp.is_relative_to(runner_temp),
                "task output and private temporary root must belong to the actual operator root")
        private = d.canonical(output.with_name(output.name + ".ssh-private"), fresh=True)
        cargo_workspace = d.canonical(output.with_name(output.name + ".cargo-private"), fresh=True)
        output = d.new_directory(output)
        created = True
        admission = d.new_directory(output / "admission")
        for name, digest in (("DRIVER.py", DRIVER_SHA), ("SSH_OWNER.py", OWNER_SHA)):
            require(d.digest(held.read(BUNDLE / name)) == digest, "external implementation changed: " + name)
        held.read(BUNDLE / "SSH_WRAPPER.py")
        rust_toolchain = d.canonical(args.rust_toolchain)
        rust_report_path = d.canonical(args.rust_report)
        rust_report_ref = d.pin(held.read(rust_report_path), rust_report_path)
        runtime_identity = selected_runtime_checkout(runtime, plan,
            d.new_directory(admission / "runtime"), env, held)
        transport_identity = d.selected_checkout(transport, {"head": args.transport_head},
            d.new_directory(admission / "transport"), env, held)
        runtime_leaves(held, runtime, plan)
        # The complete Core checkout is admitted under the explicit Core plan version.
        # Its original owner source is read now only for the exact new profile.
        owner = owner_module(held, core)
        pyraw = held.read(d.canonical(args.python_report))
        pyref = d.pin(pyraw, args.python_report)
        preload_standard_extensions()
        python_state = d.python_admission(pyref, core_plan, held)
        tools, aliases = d.tool_admission(held)
        ssh_tools, ssh_aliases = ssh_and_build_tools(held)
        privilege_tools = privileged_fixture_tools()
        report["privileged_fixture_tools"] = privilege_tools
        data = {"schema": SCHEMA, "plan": d.pin(raw_plan, args.plan), "plan_value": plan,
            "core_plan": d.pin(core_plan_raw, args.core_plan), "core_root": str(core),
            "runtime_root": str(runtime), "transport_root": str(transport),
            "runtime_identity": runtime_identity, "transport_identity": transport_identity,
            "transport_head": args.transport_head, "rust_toolchain": str(rust_toolchain),
            "python_report": pyref, "tools": tools, "tool_aliases": aliases,
            "ssh_tools": ssh_tools, "ssh_aliases": ssh_aliases, "privileged_fixture_tools": privilege_tools,
            "environment": env,
            "private_ssh": str(private), "rust_report": rust_report_ref,
            "cargo_workspace": str(cargo_workspace), "operator_root_identity": operator_identity}
        rust_state = rust_admission(data, held, deadline)
        report["rust_prefix_before_any_project"] = rust_report_ref
        report["cargo_workspace"] = {"path": str(cargo_workspace), "outside_evidence": True,
            "retained_until_runner_teardown": True,
            "process_cleanup": "actual enclosing owner receipt and ECHILD"}
        input_ref = d.new_file(output / "ACTUAL_INPUT.json", d.wire(data))
        report["input"] = input_ref
        report["runtime_identity"] = runtime_identity
        report["transport_identity"] = transport_identity
        child, owner_record = scoped_owner(owner, held, input_ref, output / "scenario",
            output / "scenario-owner", data, "scenario", SECONDS, deadline)
        require(child["fixture_started"] is True and child["fixture_closed"] is True
                and child["fixture_close_errors"] == [] and child["actual_mcp12_qualified"] is True
                and child["same_key_runtime_restart_qualified"] is True,
                "same original fixture or actual installed native MCP closure is incomplete")
        report.update(status="PASS_INSTALLED_NATIVE_WORKER_SSH", original_owner=owner_record,
            actual_observation=owner_record["child_report"], actual_mcp12_qualified=True,
            same_key_runtime_restart_qualified=True)
    except BaseException as error:
        report.update(status="FAIL", error=repr(error), traceback=traceback.format_exc())
    finally:
        if data is not None:
            try:
                check_sources(data, held)
                d.tools_recheck(held, data["tool_aliases"])
                d.tools_recheck(held, data["ssh_aliases"])
                require(d.same(privileged_fixture_tools(), data["privileged_fixture_tools"]),
                        "complete original privileged fixture tools changed")
            except BaseException as error:
                report["closure"].append({"complete_source_and_tool_aliases": repr(error)})
        if rust_state is not None:
            try:
                rust_recheck(rust_state, held, deadline)
            except BaseException as error:
                report["closure"].append({"original_and_private_Rust_prefix": repr(error)})
        if python_state is not None:
            mapping_observation = {}
            report["python_mapping_recheck"] = mapping_observation
            try:
                d.python_recheck_observed(python_state, held, mapping_observation)
            except BaseException as error:
                report["closure"].append({"private_Python_public_origin_mapped_libraries": repr(error)})
        try:
            held.close()
        except BaseException as error:
            report["closure"].append({"complete_captured_inputs": repr(error)})
    if created:
        return terminal_report(output, report, held, deadline, "PASS_INSTALLED_NATIVE_WORKER_SSH")
    print(d.wire(report).decode(), end="", flush=True)
    return 1

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--scenario", action="store_true")
    modes.add_argument("--runtime", action="store_true")
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--core-plan", type=Path)
    parser.add_argument("--core-root", type=Path)
    parser.add_argument("--runtime-root", type=Path)
    parser.add_argument("--transport-root", type=Path)
    parser.add_argument("--transport-head")
    parser.add_argument("--python-report", type=Path)
    parser.add_argument("--rust-toolchain", type=Path)
    parser.add_argument("--rust-report", type=Path)
    parser.add_argument("--tmpdir", type=Path)
    parser.add_argument("--runtime-input", type=Path)
    parser.add_argument("--owner-request", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    os.umask(0o077)
    if args.scenario or args.runtime:
        require(args.runtime_input is not None and args.owner_request is not None,
                "actual complete owner input and request are required")
        fn = scenario if args.scenario else runtime_observation
        return fn(d.canonical(args.runtime_input), args.output, d.canonical(args.owner_request))
    require(all(value is not None for value in (args.plan, args.core_plan, args.core_root,
        args.runtime_root, args.transport_root, args.transport_head, args.python_report,
        args.rust_toolchain, args.rust_report, args.tmpdir)), "explicit same-runner source/tool/plan parameters required")
    return outer(args)

if __name__ == "__main__":
    raise SystemExit(main())
