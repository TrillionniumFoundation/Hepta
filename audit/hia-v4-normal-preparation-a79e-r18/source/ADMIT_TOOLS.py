#!/usr/bin/env python3
"""Readmit original V4 Python/Rust/seed through the published original helpers.

This follows normal Git import and all three original TRANSPORT_GIT invocations.
It creates only its evidence root, a private metadata seed copy and the selected
empty operator root. It never launches a product, a Worker or a security probe.
"""
from __future__ import annotations
import argparse
import array
import base64
import bz2
import ctypes
import fcntl
import grp
import hashlib
import importlib.util
import json
import lzma
import math
import mmap
import multiprocessing
import os
from pathlib import Path
import pwd
import resource
import select
import selectors
import shutil
import signal
import socket
import sqlite3
import ssl
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import traceback
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
import zlib

SCHEMA = "hepta.audit.v4-original-tool-readmission.v1"
BASE_SCHEMA = "hepta.audit.v4-normal-input-preparation.v1"


def closed(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw.decode(), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def first_source(reference):
    if type(reference) is not dict or set(reference) != {"path", "bytes", "sha256"}:
        raise ValueError("complete original metadata helper reference required")
    path = Path(reference["path"])
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("canonical original metadata helper required")
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_mode & 0o7022:
        raise ValueError("ordinary metadata helper required")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        opened = os.fstat(fd)
        raw = b""
        while len(raw) <= 1 << 20:
            part = os.read(fd, 65536)
            if not part:
                break
            raw += part
        if len(raw) > 1 << 20:
            raise ValueError("bounded complete metadata helper required")
        if any(tuple(getattr(s,k) for k in fields) != tuple(getattr(before,k) for k in fields)
               for s in (opened, os.fstat(fd), path.lstat())):
            raise ValueError("metadata helper changed")
    finally:
        os.close(fd)
    if len(raw) != reference["bytes"] or hashlib.sha256(raw).hexdigest() != reference["sha256"]:
        raise ValueError("original metadata helper full pin differs")
    return path, raw, {k:getattr(before,k) for k in fields}


def module(path, raw, name):
    if name in sys.modules:
        raise ValueError("metadata module name already present")
    result = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, path))
    sys.modules[name] = result
    try:
        exec(compile(raw, str(path), "exec", dont_inherit=True), result.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return result


def expected_from_identity(identity):
    return {"head":identity["commit"], "tree":identity["tree"], "parents":identity["parents"],
            "files":identity["files"], "bytes":identity["bytes"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.parse_args()
    raw_input = sys.stdin.buffer.read((1 << 20)+1)
    if len(raw_input) > 1 << 20:
        raise ValueError("bounded explicit input required")
    value = closed(raw_input)
    if type(value) is not dict or set(value) != {"schema", "ready", "root", "execution", "implementation",
            "prepare_source", "final", "repositories", "import_report", "git_reports", "python_report",
            "rust_report", "rust_toolchain", "cargo_seed", "operator_root", "minimum_available_bytes"}:
        raise ValueError("closed original V4 tools input required")
    if value["schema"] != SCHEMA or value["ready"] is not True:
        raise ValueError("unbound original V4 tool preparation is not executable")
    prepare_path, prepare_raw, prepare_native = first_source(value["prepare_source"])
    p = module(prepare_path, prepare_raw, "_v4_normal_preparation")
    p.exact(value["final"], p.ROLES, "all actual final ordinary identities required")
    p.exact(value["repositories"], p.ROLES, "three normal repository paths required")
    p.exact(value["git_reports"], p.ROLES, "all three original Git transport reports required")
    for role in p.ROLES:
        p.identity_shape(value["final"][role])
        p.ref_shape(value["git_reports"][role])
        p.canonical(value["repositories"][role])
    for key in ("implementation", "import_report", "python_report", "rust_report", "cargo_seed"):
        p.ref_shape(value[key])
    operator_root = p.canonical(value["operator_root"], existing=False, fresh=True)
    p.need(value["execution"]["host"] == "pocket4"
           and value["execution"]["dependencies"] == {"setuptools":"78.1.1", "wheel":"0.46.3",
               "z3-solver":"4.15.4.0", "jsonschema":"4.26.0"}, "actual original private tool profile required")
    normal_input = {"schema":BASE_SCHEMA, "phase":"tools", "root":value["root"],
                    "execution":value["execution"], "implementation":value["implementation"], "final":value["final"],
                    "minimum_available_bytes":value["minimum_available_bytes"]}
    session = p.Session(normal_input, raw_input)
    session.report["subprofile"] = SCHEMA
    loaded = []
    held = None
    driver = wrapper = git_transport = None
    python_state = rust_state = None
    modules_before = dict(sys.modules)
    try:
        # Session checks its own implementation __file__; the helper is the exact
        # implementation it verifies, and this entry is separately captured below.
        normal_input["implementation"] = value["prepare_source"]
        session.admit_execution()
        actual_prepare, reread, after_native = first_source(value["prepare_source"])
        p.need(actual_prepare == prepare_path and reread == prepare_raw and after_native == prepare_native,
               "original metadata helper capture changed")
        entry = session.read_ref("TOOLS_ENTRY", value["implementation"], 1 << 20)
        p.need(Path(__file__).resolve(strict=True) == Path(value["implementation"]["path"]), "actual tools entry differs")
        previous = p.document(session.read_ref("ORDINARY_IMPORT_REPORT", value["import_report"]))
        p.need(previous["schema"] == BASE_SCHEMA and previous["phase"] == "import"
               and previous["status"] == "PASS_METADATA_ONLY" and previous["error"] is None
               and previous["closure"] == [] and previous["actual_final_identities"] == value["final"]
               and previous["started_ns"] < previous["finished_ns"] < previous["deadline_ns"],
               "successful exact normal import report required")
        session.report["ordinary"] = {}
        for role in p.ROLES:
            root = Path(value["repositories"][role])
            p.need(previous["ordinary"][role]["path"] == str(root), "normal checkout is not the imported source")
            boundary = base64.b64decode(previous["ordinary"][role]["shallow_base64"], validate=True)
            actual = session.admit_repository(role, root, value["final"][role], preserve_boundary=boundary)
            session.report["ordinary"][role] = {"path": str(root), "identity": actual["identity"]}
        carrier = Path(value["repositories"]["Carrier"])
        bundle = carrier/"ci/hia_current_installation_public"
        rows = {r["path"]:r for r in p.document(Path(value["final"]["Carrier"]["rows"]["path"]).read_bytes())}
        for name, label in (("SSH_WRAPPER.py", "_v4_readmission_ssh"), ("TRANSPORT_GIT.py", "_v4_readmission_git")):
            path = bundle/name
            expected = rows["ci/hia_current_installation_public/"+name]
            payload = session.read_ref("PUBLIC."+name, {"path":str(path), **{k:expected[k] for k in ("bytes","sha256")}}, 1 << 20)
            current = module(path, payload, label)
            loaded.append((label, current))
            if name == "SSH_WRAPPER.py":
                wrapper, driver = current, current.d
            else:
                git_transport = current
        p.need(wrapper.SECONDS == 13860 and wrapper.OUTER_SECONDS == 13920 and wrapper.RUNTIME_SECONDS == 2700
               and driver.SECONDS == 10800 and driver.CLEANUP == 3
               and (git_transport.SECONDS,git_transport.CLEANUP,git_transport.WHOLE) == (180,3,240),
               "original product and metadata budgets differ")
        held = driver.Held()
        core_plan_raw = held.read(bundle/"PLAN.json")
        core_plan = driver.plan_shape(driver.document(core_plan_raw))
        ssh_plan = wrapper.plan_shape(driver.document(held.read(bundle/"SSH_PLAN.json")))
        p.need(core_plan["expected_core"] == expected_from_identity(value["final"]["Core"])
               and ssh_plan["expected_runtime"] == expected_from_identity(value["final"]["Runtime"])
               and ssh_plan["core_plan_sha256"] == hashlib.sha256(core_plan_raw).hexdigest()
               and ssh_plan["operator_root"] == str(operator_root)
               and ssh_plan["cargo_seed"] == value["cargo_seed"], "published plans do not bind actual ordinary selection")
        for role in p.ROLES:
            root = Path(value["repositories"][role])
            out = session.root/("original-strict-"+role)
            out.mkdir(mode=0o700)
            expected = expected_from_identity(value["final"][role])
            identity = driver.selected_checkout(root, expected, out, session.env, held,
                                               plan_schema=driver.PLAN_SCHEMA_V3)
            session.read_ref("GIT_REPORT."+role, value["git_reports"][role])
            relation = git_transport.admit(Path(value["git_reports"][role]["path"]), root,
                {key:expected[key] for key in ("head","tree","parents")}, identity, held,
                schema=git_transport.SCHEMA_V2)
            session.report.setdefault("original_git_admissions", {})[role] = relation
        runtime = Path(value["repositories"]["Runtime"])
        core = Path(value["repositories"]["Core"])
        for name, expected in core_plan["required_core_files"].items():
            payload = held.read(core/name)
            p.need(p.pin(payload) == expected, "selected Core helper differs: "+name)
        wrapper.runtime_leaves(held, runtime, ssh_plan)
        for name, (size, sha) in wrapper.CORE_CLIENT_LEAVES.items():
            p.need(p.pin(held.read(core/name)) == {"bytes":size,"sha256":sha}, "selected Core client differs")
        for path in (core, runtime, carrier, Path(value["execution"]["python_prefix"]), Path(value["rust_toolchain"])):
            p.need(not operator_root.is_relative_to(path) and not path.is_relative_to(operator_root),
                   "new private operator root overlaps immutable input")
        operator_root.mkdir(mode=0o700)
        (operator_root/"t").mkdir(mode=0o700)
        session.capture("EMPTY_OPERATOR_ROOT", operator_root)
        python_state = driver.python_admission(value["python_report"], core_plan, held)
        data = {"rust_report":value["rust_report"], "rust_toolchain":value["rust_toolchain"],
                "runtime_root":str(runtime), "core_root":str(core), "transport_root":str(carrier),
                "plan_value":ssh_plan, "runtime_identity":expected_from_identity(value["final"]["Runtime"])}
        rust_state = wrapper.rust_admission(data, held, session.deadline)
        cargo_home = session.root/"metadata-cargo-home"
        cargo_home.mkdir(mode=0o700)
        seed_copy = wrapper.copy_private_cargo_seed(data, held, cargo_home, session.root, session.deadline)
        session.report.update(status="PASS_METADATA_ONLY", original_python_admission=python_state,
            original_rust_admission=rust_state, original_seed_copy=seed_copy,
            operator_root_identity=wrapper.operator_root_binding(operator_root),
            foundation_command=[value["execution"]["python"], "-I", "-B", str(bundle/"V4_FOUNDATION.py"),
                "--bundle", str(bundle), "--template", str(bundle/"SELECTED_BINDING_TEMPLATE.operator.json"), "--",
                "--plan", str(bundle/"SSH_PLAN.json"), "--core-plan", str(bundle/"PLAN.json"),
                "--core-root",str(core),"--runtime-root",str(runtime),"--transport-root",str(carrier),
                "--transport-head",value["final"]["Carrier"]["commit"],
                "--python-report",value["python_report"]["path"],"--rust-toolchain",value["rust_toolchain"],
                "--rust-report",value["rust_report"]["path"],"--tmpdir",str(operator_root/"t"),
                "--output",str(operator_root/"foundation-r1")],
            foundation_executed=False, business_distinct_hosts_qualified=False)
    except BaseException as error:
        session.report.update(status="FAIL", error={"type":type(error).__name__, "message":str(error),
                                                  "traceback":traceback.format_exc()})
    finally:
        # Preserve every partial source/held domain even if a prior admission refused.
        actions = []
        if python_state is not None:
            actions.append(("original_python", lambda:driver.python_recheck(python_state, held)))
        if rust_state is not None:
            actions.append(("original_rust", lambda:wrapper.rust_recheck(rust_state, held, session.deadline)))
        if held is not None:
            actions.append(("all_original_held", held.close))
        for name, action in actions:
            try:
                action()
            except BaseException as error:
                session.report["closure"].append({"domain":name,"error":repr(error)})
        for name, current in list(sys.modules.items()):
            if name not in modules_before:
                file = getattr(current,"__file__",None)
                if file and "bundle" in locals() and Path(file).is_absolute() and Path(file).is_relative_to(bundle):
                    if sys.modules.get(name) is current:
                        sys.modules.pop(name)
                    else:
                        session.report["closure"].append({"module":name,"error":"loaded identity changed"})
        sys.modules.pop("_v4_normal_preparation", None)
    return session.finish()


if __name__ == "__main__":
    raise SystemExit(main())
