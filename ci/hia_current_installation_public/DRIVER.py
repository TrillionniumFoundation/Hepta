"""External coordination with an explicit official-archive Python 3.14.10 origin.

This separate tool profile retains the original setup-python driver unchanged.

A separate 10800/+3 owner coordinates the unchanged cold, producer, preparation,
native installation and full37 gates using one explicit caller-supplied Worker
configuration. Its complete bytes are retained through the native configuration
owner. This is not a Core author or a Runtime, device, SSH, service-recovery or
release qualification. The shipped plan is ready:false and cannot dispatch a child.
"""
from __future__ import annotations
import argparse
import bz2
import contextlib
import ctypes
import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import lzma
import math
import os
from pathlib import Path
import signal
import sqlite3
import ssl
import stat
import struct
import subprocess
import sys
import time
import traceback
import zipfile
import zlib

BUNDLE = Path(__file__).resolve().parent
SCHEMA = "hepta.audit.current-installation-coordination.v2"
# The coordination report/owner envelope is unchanged. Ordered parents are
# admitted only by the explicitly selected v3 plan and v2 public common input.
PLAN_SCHEMA_V3 = "hepta.audit.current-installation-plan.v3"
OWNER_SCHEMA = "hepta.audit.current-installation-coordination-owner.v1"
SECONDS, CLEANUP = 10800, 3
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")
FILES_LIMIT, TOTAL_LIMIT = 65536, 16 << 30
PRIVATE_PYTHON_SHA256 = "f4fc2d64391d5060983e9552b1f7e3df375017bd8eddab38fefb14590b3e21cd"
PLANNER_SHA256 = "48d768643c19e972d3a923eaa16be6c71dedd2b9c501280fe132fc719fc556b6"
CARGO_CAPTURE_SHA256 = "7bcaee9f9483c018c3711306c04e8c4d8c3c6b0f8440269d44083f4eb1c84f47"
OWNER_SHA256 = "2b78912ef1f2f76a6176fbbcadbbfde965c03933f7cfa379dfe8702c09cf63b8"
SCOPE = {"new_external_coordinator": True, "historical_private_runner_replayed": False,
         "runtime_qualified": False, "ssh_worker_qualified": False, "device_qualified": False,
         "ordinary_service_recovery_qualified": False, "release_qualified": False,
         "final_runtime_tuple": None}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def exact(value, fields, message):
    require(type(value) is dict and set(value) == set(fields), message)

def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()

def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def document(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))

def same(left, right):
    return wire(left) == wire(right)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def native9(info):
    return {name: getattr(info, name) for name in FIELDS}

def pin(raw, path):
    return {"path": str(path), "bytes": len(raw), "sha256": digest(raw)}

def hex_value(value, length):
    return type(value) is str and len(value) == length and all(c in "0123456789abcdef" for c in value)

def relative(name):
    require(type(name) is str and name and name.isascii() and "\0" not in name
            and not name.startswith("/") and all(p not in ("", ".", "..") for p in name.split("/")),
            "ordinary relative ASCII path required")
    return name

def canonical(path, fresh=False):
    path = Path(path)
    require(path.is_absolute(), "explicit absolute path required")
    if fresh:
        require(not path.exists() and not path.is_symlink()
                and path.parent.resolve(strict=True) == path.parent, "new canonical path required")
    else:
        require(path.resolve(strict=True) == path and not path.is_symlink(), "canonical path required")
    return path

def check_time(deadline_ns, reserve_seconds=0):
    require(time.monotonic_ns() + int(reserve_seconds * 1e9) < deadline_ns,
            "complete original child budget does not fit the shared coordination deadline")


# This explicit AI395 profile reads only the listed root-owned system files.
# All private/source inputs retain the original single-link rule.
SYSTEM_TOOL_PROFILE = 'hepta.audit.ai395-root-owned-system-tool-pins.v1'
SYSTEM_TOOL_PINS = {'/usr/lib/x86_64-linux-gnu/libcrypto.so.3': {'bytes': 6390624, 'sha256': 'd4e13113857c082b6b514a32e32e88eb160a4cfb654478f3fcb2078db8cc2622', 'mode': 420, 'uid': 0, 'gid': 0, 'nlink': 2}, '/usr/bin/git': {'bytes': 4551864, 'sha256': 'd568b97d259381d6dc350a67339e62f1043b8136a08783e1a956e0b80907aac7', 'mode': 493, 'uid': 0, 'gid': 0, 'nlink': 2}}
SYSTEM_CAPTURES = {}

def system_tool_pin(path, before):
    expected = SYSTEM_TOOL_PINS.get(str(path))
    if expected is None:
        return None
    require(stat.S_ISREG(before['st_mode'])
         and before['st_uid'] == expected['uid'] == 0
         and before['st_gid'] == expected['gid'] == 0
         and stat.S_IMODE(before['st_mode']) == expected['mode']
         and before['st_nlink'] == expected['nlink'] == 2
         and before['st_size'] == expected['bytes'],
         'explicit AI395 system-tool native identity differs: ' + str(path))
    return expected

def system_tool_bytes(reference):
    expected = system_tool_pin(reference['path'], reference['native9'])
    require(expected is not None
         and reference['bytes'] == expected['bytes']
         and reference['sha256'] == expected['sha256'],
         'explicit AI395 complete system-tool bytes differ: ' + reference['path'])
    return expected

# This independent execution-tool source is selected only by tool_admission.
# It does not extend the Python-origin map or ordinary private-input admission.
EXECUTION_SYSTEM_TOOL_PROFILE = 'hepta.audit.ai395-root-owned-execution-tool-pins.v1'
EXECUTION_SYSTEM_TOOL_PINS = {
    '/usr/bin/strace': {'bytes': 2370264,
        'sha256': 'f47342683309e807bca57d6d89b82f94a9b39aa614e9c28c2b67cefbc35eee58',
        'mode': 0o755, 'uid': 0, 'gid': 0, 'nlink': 2}}
EXECUTION_SYSTEM_TOOL_PARENTS = ('/', '/usr', '/usr/bin')

def execution_system_tool_pin(path, before):
    expected = EXECUTION_SYSTEM_TOOL_PINS.get(str(path))
    if expected is None:
        return None
    require(stat.S_ISREG(before['st_mode'])
            and before['st_uid'] == expected['uid'] == 0
            and before['st_gid'] == expected['gid'] == 0
            and stat.S_IMODE(before['st_mode']) == expected['mode'] == 0o755
            and before['st_nlink'] == expected['nlink'] == 2
            and before['st_size'] == expected['bytes'],
            'explicit execution-tool identity differs: ' + str(path))
    return expected

def execution_system_tool_binding(path):
    path = Path(path)
    before = native9(path.lstat())
    expected = execution_system_tool_pin(path, before)
    require(expected is not None, 'explicit execution-tool path required')
    parents, descriptors = {}, []
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    with contextlib.ExitStack() as stack:
        parent_fd = None
        for name in EXECUTION_SYSTEM_TOOL_PARENTS:
            parent = Path(name)
            original = native9(parent.lstat())
            require(stat.S_ISDIR(original['st_mode'])
                    and original['st_uid'] == original['st_gid'] == 0
                    and stat.S_IMODE(original['st_mode']) == 0o755,
                    'root-owned execution-tool parent differs: ' + name)
            fd = (os.open(name, flags) if parent_fd is None
                  else os.open(parent.name, flags, dir_fd=parent_fd))
            stack.callback(os.close, fd)
            require(native9(os.fstat(fd)) == original,
                    'opened execution-tool parent identity differs: ' + name)
            descriptors.append((fd, parent, original))
            parents[name] = original
            parent_fd = fd
        require(native9(os.stat(path.name, dir_fd=parent_fd, follow_symlinks=False))
                == native9(path.lstat()) == before,
                'execution-tool descriptor-relative identity differs')
        for fd, parent, original in descriptors:
            require(native9(os.fstat(fd)) == native9(parent.lstat()) == original,
                    'execution-tool parent changed during admission: ' + str(parent))
    return {'profile': EXECUTION_SYSTEM_TOOL_PROFILE, 'path': str(path),
            'native9': before, 'parents': parents}

class Held:
    """Complete no-follow reads; native identity is never rebased."""
    def __init__(self):
        self.records, self.limits = {}, {}
        self.execution_system_tools = {}
    def read(self, value, maximum=64 << 20, expected=None, *, execution_tool_profile=None):
        path = canonical(value)
        before = native9(path.lstat())
        system_tool = system_tool_pin(path, before)
        execution_binding = None
        if execution_tool_profile is not None:
            require(execution_tool_profile == EXECUTION_SYSTEM_TOOL_PROFILE,
                    "unknown execution-tool source profile")
            execution_binding = execution_system_tool_binding(path)
            require(execution_binding["native9"] == before,
                    "execution-tool initial identity differs")
            require(self.execution_system_tools.setdefault(str(path), execution_binding)
                    == execution_binding, "execution-tool binding changed")
        require(stat.S_ISREG(before["st_mode"])
                and (before["st_nlink"] == 1 or system_tool is not None or execution_binding is not None)
                and before["st_uid"] in (0, os.geteuid())
                and not stat.S_IMODE(before["st_mode"]) & 0o7022
                and 0 <= before["st_size"] <= maximum, "ordinary bounded input required: " + str(path))
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            require(native9(os.fstat(fd)) == before, "opened input identity differs")
            parts, total = [], 0
            while True:
                part = os.read(fd, min(1 << 20, maximum + 1 - total))
                if not part:
                    break
                parts.append(part)
                total += len(part)
                require(total <= maximum, "bounded input grew")
            raw = b"".join(parts)
            require(native9(os.fstat(fd)) == native9(path.lstat()) == before
                    and len(raw) == before["st_size"], "input changed during complete read")
        finally:
            os.close(fd)
        reference = pin(raw, path)
        if system_tool is not None:
            system_tool_bytes({**reference, "native9": before})
        if execution_binding is not None:
            tool_pin = EXECUTION_SYSTEM_TOOL_PINS[str(path)]
            require(reference["bytes"] == tool_pin["bytes"]
                    and reference["sha256"] == tool_pin["sha256"],
                    "complete execution-tool bytes differ")
            require(execution_system_tool_binding(path) == execution_binding,
                    "execution-tool binding changed during complete read")
        if expected is not None:
            require(reference == expected, "complete input pin differs")
        row = {**reference, "native9": before}
        if execution_binding is not None:
            row["execution_system_tool"] = execution_binding
        require(self.records.setdefault(str(path), row) == row, "held input changed")
        self.limits[str(path)] = min(maximum, self.limits.get(str(path), maximum))
        return raw
    def execution_tool(self, value, maximum=64 << 20):
        return self.read(value, maximum, execution_tool_profile=EXECUTION_SYSTEM_TOOL_PROFILE)
    def pinned(self, reference, maximum=64 << 20):
        exact(reference, ("path", "bytes", "sha256"), "closed input pin required")
        require(type(reference["path"]) is str and Path(reference["path"]).is_absolute()
                and type(reference["bytes"]) is int and 0 <= reference["bytes"] <= maximum
                and hex_value(reference["sha256"], 64), "invalid complete input pin")
        return self.read(reference["path"], maximum, reference)
    def close(self):
        failures = []
        for path, binding in tuple(self.execution_system_tools.items()):
            try:
                require(execution_system_tool_binding(path) == binding,
                        "execution-tool final parent or file identity differs")
            except BaseException as error:
                failures.append({"execution_system_tool": path, "error": repr(error)})
        for path, row in tuple(self.records.items()):
            try:
                profile = EXECUTION_SYSTEM_TOOL_PROFILE if path in self.execution_system_tools else None
                self.read(path, self.limits[path], {k: row[k] for k in ("path", "bytes", "sha256")},
                          execution_tool_profile=profile)
            except BaseException as error:
                failures.append({"path": path, "error": repr(error)})
        require(not failures, {"held_input_closure": failures})

def new_file(path, raw, mode=0o600):
    path = canonical(path, fresh=True)
    require(type(raw) is bytes, "complete output bytes required")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            require(stream.write(raw) == len(raw), "incomplete output write")
            stream.flush()
            os.fsync(fd)
        require(native9(os.fstat(fd)) == native9(path.lstat()) and os.fstat(fd).st_nlink == 1,
                "new output physical identity differs")
    finally:
        os.close(fd)
    return pin(raw, path)

def new_directory(path):
    path = canonical(path, fresh=True)
    path.mkdir(mode=0o700)
    return path

def tree_snapshot(root, held, *, skip_git=False, maximum=64 << 20):
    root = canonical(root)
    files, directories, total = {}, {}, 0
    for directory, names, leaves in os.walk(root, followlinks=False):
        here = Path(directory)
        before = native9(here.lstat())
        require(stat.S_ISDIR(before["st_mode"]) and before["st_uid"] in (0, os.geteuid())
                and not stat.S_IMODE(before["st_mode"]) & 0o7022, "ordinary tree directory required")
        names.sort()
        leaves.sort()
        if skip_git and here == root and ".git" in names:
            names.remove(".git")
        directories[here.relative_to(root).as_posix()] = before
        for name in names:
            child = here / name
            require(not child.is_symlink() and child.is_dir(), "tree directory alias refused")
        for name in leaves:
            require(not (skip_git and here == root and name == ".git"), "ordinary Git directory required")
            path = here / name
            raw = held.read(path, maximum)
            total += len(raw)
            require(len(files) < FILES_LIMIT and total <= TOTAL_LIMIT, "complete tree bound exceeded")
            files[path.relative_to(root).as_posix()] = {**held.records[str(path)], "blob": git_blob(raw)}
        require(native9(here.lstat()) == before, "tree membership changed during read")
    return {"root": str(root), "files": files, "directories": directories, "total_bytes": total}

def checkout_snapshot(root, held):
    root = canonical(root)
    require((root / ".git").is_dir() and not (root / ".git").is_symlink(),
            "independent ordinary Git checkout required")
    return {"source": tree_snapshot(root, held, skip_git=True),
            "git": tree_snapshot(root / ".git", held)}

def check_snapshot(root, held, reference):
    require(same(checkout_snapshot(root, held), reference), "whole source/Git checkout changed")

def git_read(root, arguments, evidence, environment, held):
    executable = Path("/usr/bin/git").resolve(strict=True)
    held.read(executable)
    argv = [str(executable), "-c", "gc.auto=0", "-C", str(root), *arguments]
    began = time.monotonic_ns()
    result = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                            env=environment, timeout=30, check=False)
    out = new_file(evidence.with_suffix(".stdout"), result.stdout)
    err = new_file(evidence.with_suffix(".stderr"), result.stderr)
    new_file(evidence.with_suffix(".json"), wire({"argv": argv, "env": environment,
        "returncode": result.returncode, "elapsed_ns": time.monotonic_ns() - began,
        "metadata_seconds": 30, "stdout": out, "stderr": err}))
    require(result.returncode == 0 and result.stderr == b"", "read-only Git command failed")
    return result.stdout

def core_identity_fields(schema):
    if schema == SCHEMA:
        return ("head", "tree", "parent")
    require(schema == PLAN_SCHEMA_V3, "explicit supported coordination plan version required")
    return ("head", "tree", "parents")

def checked_core_identity(identity, schema):
    fields = core_identity_fields(schema)
    exact(identity, (*fields, "files", "bytes"),
          "complete published ordinary Core identity required")
    require(all(hex_value(identity[k], 40) for k in ("head", "tree"))
            and type(identity["files"]) is int and 1 <= identity["files"] <= 16384
            and type(identity["bytes"]) is int and 0 < identity["bytes"] <= TOTAL_LIMIT,
            "unbound or malformed ordinary Core publication")
    if schema == SCHEMA:
        require(hex_value(identity["parent"], 40) and identity["head"] != identity["parent"],
                "unbound or malformed ordinary Core publication")
    else:
        parents = identity["parents"]
        require(type(parents) is list and parents
                and all(hex_value(parent, 40) for parent in parents)
                and len(set(parents)) == len(parents) and identity["head"] not in parents,
                "explicit complete ordered Core parents are absent or malformed")
    return identity

def capture_selection(plan, capture, preparation):
    identity = checked_core_identity(plan["expected_core"], plan["schema"])
    if plan["schema"] == SCHEMA:
        capture_schema = capture.SCHEMA
        common_schema = preparation.COMMON_SCHEMA
        require(capture_schema == "hepta.hia.public-current-input-capture.v1"
                and common_schema == "hepta.hia.public-current-installation-common.v1",
                "original explicit capture/common profile differs")
    else:
        capture_schema = getattr(capture, "SCHEMA_V2", None)
        common_schema = getattr(preparation, "COMMON_SCHEMA_V2", None)
        require(capture_schema == "hepta.hia.public-current-input-capture.v2"
                and common_schema == "hepta.hia.public-current-installation-common.v2",
                "selected Core lacks the explicit ordered-parent capture/common profile")
    return capture_schema, common_schema, {
        key: list(identity[key]) if key == "parents" else identity[key]
        for key in core_identity_fields(plan["schema"])}

def selected_checkout(root, expected, output, environment, held, *, plan_schema=None):
    if plan_schema is None:
        exact(expected, {"head"}, "transport checkout requires its complete commit identity")
        require(hex_value(expected["head"], 40), "explicit transport commit required")
    else:
        checked_core_identity(expected, plan_schema)
    before = checkout_snapshot(root, held)
    require(held.read(root / ".git" / "HEAD") == (expected["head"] + "\n").encode(),
            "checkout must be detached at the explicit full commit")
    commit = git_read(root, ["cat-file", "commit", "HEAD"], output / "git-commit", environment, held)
    require(hashlib.sha1(b"commit " + str(len(commit)).encode() + b"\0" + commit).hexdigest()
            == expected["head"], "actual complete raw commit differs")
    header = commit.split(b"\n\n", 1)[0].splitlines()
    tree = header[0][5:].decode("ascii") if header and header[0].startswith(b"tree ") else ""
    parents = [line[7:].decode("ascii") for line in header if line.startswith(b"parent ")]
    if plan_schema is not None:
        declared = [expected["parent"]] if plan_schema == SCHEMA else expected["parents"]
        require(tree == expected["tree"] and parents == declared,
                "selected ordinary tree or complete declared parents differ")
    listing = git_read(root, ["ls-tree", "-r", "-z", "--full-tree", "HEAD"],
                       output / "git-tree", environment, held)
    rows = {}
    for record in listing.split(b"\0"):
        if not record:
            continue
        metadata, raw_name = record.split(b"\t", 1)
        mode, kind, blob = metadata.decode("ascii").split(" ")
        name = relative(raw_name.decode("ascii"))
        require(name not in rows and mode in ("100644", "100755") and kind == "blob",
                "complete ordinary Git blob domain required")
        observed = before["source"]["files"].get(name)
        require(observed is not None and observed["blob"] == blob
                and observed["native9"]["st_uid"] == os.geteuid()
                and stat.S_IMODE(observed["native9"]["st_mode"]) == (int(mode, 8) & 0o777),
                "selected source row bytes or canonical 644/755 mode differs: " + name)
        rows[name] = {"mode": mode, "blob": blob, "bytes": observed["bytes"],
                      "sha256": observed["sha256"]}
    require(set(rows) == set(before["source"]["files"]), "complete checkout has missing or extra files")
    if expected.get("files") is not None:
        require(len(rows) == expected["files"] and sum(row["bytes"] for row in rows.values())
                == expected["bytes"], "published source count or complete bytes differ")
    check_snapshot(root, held, before)
    return {"head": expected["head"], "tree": tree, "parents": parents,
            "raw_commit": new_file(output / "RAW_COMMIT.bin", commit),
            "source_rows": new_file(output / "SOURCE_ROWS.json", wire(rows)),
            "snapshot": new_file(output / "CHECKOUT.json", wire(before))}

def plan_shape(plan):
    exact(plan, {"schema", "ready", "expected_core", "parallel_tasks", "release_name",
                 "source_profile", "execution_protocols", "required_core_files",
                 "dependency_versions", "coordination_seconds", "cleanup_seconds", "final_runtime_tuple"},
          "closed explicit coordination plan required")
    require(plan["schema"] in (SCHEMA, PLAN_SCHEMA_V3) and plan["ready"] is True,
            "ready:false template cannot start a qualification or owner")
    checked_core_identity(plan["expected_core"], plan["schema"])
    require(type(plan["parallel_tasks"]) is int and 1 <= plan["parallel_tasks"] <= 4
            and plan["coordination_seconds"] == SECONDS and plan["cleanup_seconds"] == CLEANUP
            and plan["final_runtime_tuple"] is None, "explicit original coordination scope required")
    require(plan["source_profile"] == "current-native-manifest-v1"
            and plan["execution_protocols"] == {"release": "HIAOWN01", "worker": "HIAWIN01",
                "worker_options": "HIAWOP03", "configuration": "HIAWCF01"},
            "current source and native frame protocols required")
    require(plan["dependency_versions"] == {"jsonschema": "4.26.0", "z3-solver": "4.15.4.0",
                "setuptools": "78.1.1", "wheel": "0.46.3"}, "fixed private dependencies differ")
    require(type(plan["required_core_files"]) is dict and plan["required_core_files"],
            "explicit public component pins required")
    for name, row in plan["required_core_files"].items():
        relative(name)
        exact(row, ("bytes", "sha256"), "closed required source pin")
        require(type(row["bytes"]) is int and row["bytes"] > 0 and hex_value(row["sha256"], 64),
                "malformed required source pin")
    return plan

def admit_configuration(raw, artifact_root):
    """Check the original Worker selection without rewriting its JSON bytes.

    Host connection fields remain the explicit caller's input. Their Runtime
    and SSH behavior is established only by the subsequent real consumer.
    """
    value = document(raw)
    require(type(value) is dict and type(value.get("hosts")) is dict
            and "r" in value["hosts"] and type(value["hosts"]["r"]) is dict,
            "explicit Worker host r must be present in the complete configuration")
    worker = value.get("hia_worker")
    require(type(worker) is dict and worker.get("host") == "r"
            and type(worker.get("artifact_roots")) is list
            and worker["artifact_roots"] == [str(artifact_root)],
            "explicit Worker selection and the original single artifact root must agree")
    return value


def clean_environment(tmp):
    require(os.environ.get("HOME"), "actual HOME required")
    return {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin", "TMPDIR": str(tmp),
            "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
            "GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1"}

def external_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, "explicit transport module missing")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    require(Path(module.__file__).resolve(strict=True) == path, "transport module path changed")
    return module

def raw_pin(row):
    return {k: row[k] for k in ("path", "bytes", "sha256")}

def public_prefix_recheck(source, original):
    """Read transport inputs exactly, without qualifying their public permissions."""
    source = canonical(source)
    seen = set()
    def visit(path, ancestry):
        name = path.relative_to(source).as_posix()
        require(name in original and name not in seen, "public prefix membership changed")
        seen.add(name)
        row = original[name]
        info = path.lstat()
        target = path.resolve(strict=True)
        require(target.is_relative_to(source) and str(path) == row["source_path"]
                and str(target) == row["resolved"] and native9(info) == row["lstat"]
                and native9(target.stat()) == row["target"]
                and (os.readlink(path) if stat.S_ISLNK(info.st_mode) else None) == row["link"],
                "public prefix native identity changed")
        if row["kind"] == "directory":
            identity = (target.stat().st_dev, target.stat().st_ino)
            require(stat.S_ISDIR(target.stat().st_mode) and identity not in ancestry,
                    "public prefix directory cycle")
            for child in sorted(path.iterdir(), key=lambda item: item.name):
                visit(child, (*ancestry, identity))
        else:
            expected = row["reference"]
            fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
            try:
                before = native9(os.fstat(fd))
                require(before == expected["native9"] and stat.S_ISREG(before["st_mode"])
                        and before["st_uid"] in (0, os.geteuid())
                        and 0 <= before["st_size"] <= 512 << 20, "public transport input differs")
                h, total = hashlib.sha256(), 0
                while True:
                    part = os.read(fd, 1 << 20)
                    if not part:
                        break
                    total += len(part)
                    require(total <= before["st_size"], "public transport input grew")
                    h.update(part)
                require(total == expected["bytes"] and h.hexdigest() == expected["sha256"]
                        and native9(os.fstat(fd)) == native9(target.lstat()) == before,
                        "public transport bytes changed")
            finally:
                os.close(fd)
    visit(source, ())
    require(seen == set(original), "complete public prefix changed")

def mapped_files(held, private_prefix, public_prefix):
    names = set()
    for line in Path("/proc/self/maps").read_text().splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) == 6 and fields[5].startswith("/"):
            require(not fields[5].endswith(" (deleted)"), "deleted mapped input refused")
            names.add(fields[5])
    result = {}
    for name in sorted(names):
        path = canonical(name)
        require(not path.is_relative_to(public_prefix), "private process loaded the public Python prefix")
        raw = held.read(path, 512 << 20)
        result[name] = dict(held.records[name])
    require(any("libpython3.14" in Path(name).name and Path(name).is_relative_to(private_prefix)
                for name in result), "actual private libpython is absent")
    require(any("libz3" in Path(name).name and Path(name).is_relative_to(private_prefix)
                for name in result), "actual private Z3 library is absent")
    return result

def transported_record(held, reference, maximum=64 << 20):
    """Read the original transport's complete pin and unchanged native identity."""
    exact(reference, ("path", "bytes", "sha256", "native9"),
          "complete transport file record required")
    exact(reference["native9"], FIELDS, "complete transport native9 required")
    require(all(type(reference["native9"][key]) is int for key in FIELDS),
            "integer transport native9 fields required")
    raw = held.pinned(raw_pin(reference), maximum)
    require(same(held.records[reference["path"]], reference),
            "transport file physical identity differs")
    return raw

def python_admission(reference, plan, held):
    report = document(held.pinned(reference))
    require(report["schema"] == "hepta.audit.ai395-official-python-private-transport.v1"
            and report["source_origin_profile"] == "actions-python-versions-3.14.10-40336797752-linux-26.04-x64"
            and report["status"] == "PASS_PRIVATE_PYTHON_RELOCATION" and report["closure"] == []
            and report["project_executions"] == 0 and report["source_mutations"] == 0,
            "complete original private Python transport required")
    prefix = canonical(report["destination"])
    public = canonical(report["source"])
    origin = document(transported_record(held, report["origin_report"]))
    extraction = document(transported_record(held, report["origin_extraction_report"]))
    require(origin["schema"] == "hepta.audit.ai395-official-python31410-fixed-dependencies.v1"
            and origin["status"] == "PASS_FIXED_PYTHON31410_DEPENDENCIES"
            and origin["closure"] == [] and origin["project_executions"] == 0
            and origin["shared_mutations"] == 0 and origin["original_source_mutations"] == 0
            and origin["source_prefix"] == str(public)
            and origin["observed"]["version"] == [3, 14, 10]
            and origin["observed"]["prefix"] == str(public)
            and origin["observed"]["base_prefix"] == str(public)
            and same(origin["dependency_versions"], plan["dependency_versions"])
            and same(origin["source_after"], report["origin_source_manifest"])
            and same(origin["origin_report"], report["origin_extraction_report"]),
            "complete explicit official dependency origin differs")
    require(extraction["schema"] == "hepta.audit.ai395-official-python31410-source-extraction.v1"
            and extraction["status"] == "PASS_OFFICIAL_PYTHON31410_SOURCE"
            and extraction["closure"] == [] and extraction["project_executions"] == 0
            and extraction["official_installer_executions"] == 0
            and extraction["probe"]["observed"]["version"] == [3, 14, 10]
            and extraction["archive_before"]["bytes"] == 111103265
            and extraction["archive_before"]["sha256"] == "a4b03a22c609f6dd69228aee1b40d245d8b904724d7311d1c4d84c9cc38247cd"
            and same(extraction["archive_before"], extraction["archive_after"]),
            "actual official Python archive origin differs")
    for original in (report, origin, extraction):
        require(original["system_tool_profile"] == SYSTEM_TOOL_PROFILE
                and set(original["system_tools_before"]) == {"/usr/lib/x86_64-linux-gnu/libcrypto.so.3"}
                and same(original["system_tools_before"], original["system_tools_after"]),
                "complete explicit AI395 system-library origin required")
        for system_path, system_reference in original["system_tools_before"].items():
            require(system_reference["path"] == system_path, "system-library path relation differs")
            system_tool_bytes(system_reference)
            transported_record(held, system_reference, 512 << 20)
    origin_manifest = document(transported_record(held, report["origin_source_manifest"], 16 << 20))
    require(type(origin_manifest) is dict and 1 <= len(origin_manifest) <= 50000,
            "bounded complete official origin manifest required")
    relation = report["official_origin_after"]
    exact(relation, {"report", "source_manifest", "source_prefix", "profile", "complete_equal"},
          "complete official source origin tail required")
    require(same(relation["report"], report["origin_report"])
            and same(relation["source_manifest"], report["origin_source_manifest"])
            and relation["source_prefix"] == str(public)
            and relation["profile"] == report["source_origin_profile"]
            and relation["complete_equal"] is True,
            "actual complete official source origin tail differs")
    require(Path(sys.base_prefix).resolve(strict=True) == prefix
            and Path(sys.executable).resolve(strict=True) == prefix / "bin/python3.14"
            and sys.version_info[:3] == (3, 14, 10), "actual private Python identity differs")
    copied = document(transported_record(held, report["copied_files"]))
    actual = tree_snapshot(prefix, held, maximum=512 << 20)
    require(set(actual["files"]) == set(copied), "complete private prefix file domain differs")
    for name, row in copied.items():
        raw = transported_record(held, row, 512 << 20)
        require(str(prefix / name) == row["path"], "private copied file changed")
    require(transported_record(held, report["executable"]) == held.read(Path(sys.executable).resolve(strict=True)),
            "private executable is not the transported derivative")
    for row in report["actual_loader_files"].values():
        transported_record(held, row, 512 << 20)
    original = document(transported_record(held, report["source_before"]))
    require(same(original, document(transported_record(held, report["source_after"]))),
            "original public prefix before/after differ")
    public_prefix_recheck(public, original)
    for name, version in plan["dependency_versions"].items():
        distribution = importlib.metadata.distribution(name)
        require(distribution.version == version
                and Path(distribution.locate_file("")).resolve(strict=True).is_relative_to(prefix),
                "fixed dependency is not installed in the private prefix: " + name)
    import jsonschema
    import z3
    require(Path(jsonschema.__file__).resolve(strict=True).is_relative_to(prefix)
            and Path(z3.__file__).resolve(strict=True).is_relative_to(prefix)
            and z3.get_version_string() == "4.15.4", "actual private dependency imports differ")
    return {"report": reference, "private_prefix": str(prefix), "public_prefix": str(public),
            "private_before": actual, "public_before": original,
            "mapped_before": mapped_files(held, prefix, public),
            "dependency_versions": plan["dependency_versions"]}

def python_recheck(state, held, *, observation=None):
    prefix, public = Path(state["private_prefix"]), Path(state["public_prefix"])
    require(same(tree_snapshot(prefix, held, maximum=512 << 20), state["private_before"]),
            "complete private Python prefix changed")
    public_prefix_recheck(public, state["public_before"])
    mapped_after = mapped_files(held, prefix, public)
    if observation is not None:
        observation["after"] = mapped_after
        observation["after_source"] = "original_check_complete_mapping"
    require(same(mapped_after, state["mapped_before"]),
            "actual mapped-library domain or complete bytes changed")


def python_recheck_observed(state, held, observation):
    """Retain mapping evidence even when the unchanged equality checks refuse."""
    exact(observation, (), "new Python recheck observation required")
    observation.update(schema="hepta.audit.python-mapping-recheck.v1",
        started_ns=time.monotonic_ns(), before=document(wire(state["mapped_before"])),
        original_check_passed=False, original_error=None, observation_errors=[],
        after=None, after_source=None, after_complete=False, status="FAIL")
    failure = failure_traceback = None
    try:
        python_recheck(state, held, observation=observation)
        observation["original_check_passed"] = True
    except BaseException as error:
        failure, failure_traceback = error, error.__traceback__
        observation["original_error"] = repr(error)
        observation["original_error_type"] = type(error).__name__
    observation["original_check_finished_ns"] = time.monotonic_ns()
    try:
        raw_maps = Path("/proc/self/maps").read_bytes()
        observation["raw_maps_after"] = {
            "bytes": len(raw_maps), "sha256": digest(raw_maps), "hex": raw_maps.hex(),
            "observed_ns": time.monotonic_ns(),
        }
    except BaseException as error:
        observation["observation_errors"].append({"raw_maps": repr(error)})
    if observation["after_source"] == "original_check_complete_mapping":
        observation["after_complete"] = True
    else:
        # An earlier physical refusal can precede the original map comparison.
        # This independent, strict read is diagnostic only and never replaces
        # the failing original Held checks or their captured native identities.
        observer = Held()
        try:
            observation["after"] = mapped_files(observer,
                Path(state["private_prefix"]), Path(state["public_prefix"]))
            observation["after_source"] = "independent_post_refusal_mapping"
            observation["after_complete"] = True
        except BaseException as error:
            observation["after_partial"] = document(wire(observer.records))
            observation["observation_errors"].append({"mapping": repr(error)})
        finally:
            try:
                observer.close()
            except BaseException as error:
                observation["observation_errors"].append({"mapping_closure": repr(error)})
                observation["after_complete"] = False
    observation["finished_ns"] = time.monotonic_ns()
    if observation["original_check_passed"] and not observation["observation_errors"]:
        observation["status"] = "PASS"
    if failure is not None:
        raise failure.with_traceback(failure_traceback)
    require(observation["status"] == "PASS" and observation["after_complete"],
            "complete Python mapping observation failed")


def tool_admission(held):
    result = {"python": pin(held.read(Path(sys.executable).resolve(strict=True)),
                            Path(sys.executable).resolve(strict=True))}
    aliases = {}
    for name in ("git", "as", "objcopy", "nm", "objdump", "readelf", "ld", "strace"):
        path = Path("/usr/bin") / name
        info = native9(path.lstat())
        target = path.resolve(strict=True)
        raw = (held.execution_tool(target, 512 << 20)
               if name == "strace" and info["st_nlink"] != 1
               else held.read(target, 512 << 20))
        require(target.stat().st_mode & 0o111, "native tool is not executable")
        result[name] = pin(raw, target)
        aliases[str(path)] = {"native9": info, "target": str(target),
                              "link": os.readlink(path) if path.is_symlink() else None}
    require(result["strace"]["path"] == "/usr/bin/strace", "original absolute strace path differs")
    return result, aliases

def tools_recheck(held, aliases):
    for name, row in aliases.items():
        path = Path(name)
        require(native9(path.lstat()) == row["native9"]
                and str(path.resolve(strict=True)) == row["target"]
                and (os.readlink(path) if path.is_symlink() else None) == row["link"],
                "native tool alias changed")
    held.close()

@contextlib.contextmanager
def phase_streams(stdout_path, stderr_path):
    sys.stdout.flush()
    sys.stderr.flush()
    saved = (os.dup(1), os.dup(2))
    descriptors = []
    try:
        for name in (stdout_path, stderr_path):
            descriptors.append(os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600))
        os.dup2(descriptors[0], 1)
        os.dup2(descriptors[1], 2)
        yield
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        os.dup2(saved[0], 1)
        os.dup2(saved[1], 2)
        for fd in (*saved, *descriptors):
            os.close(fd)

def validate_completed_owner(returned, request_raw, receipt_raw, *, schema, seconds,
                             command, cwd, environment, paths, implementation, parent_pid):
    request, receipt = document(request_raw), document(receipt_raw)
    exact(request, {"schema", "command", "cwd", "env", "stdout_path", "stderr_path", "receipt_path",
        "parent_pid", "started_ns", "deadline_ns", "qualification_seconds", "cleanup_seconds",
        "implementation_sha256"}, "entire owner request required")
    require(request["schema"] == schema and request["command"] == command
            and request["cwd"] == str(cwd) and same(request["env"], environment)
            and request["parent_pid"] == parent_pid
            and request["qualification_seconds"] == seconds and request["cleanup_seconds"] == 3
            and request["deadline_ns"] == request["started_ns"] + int(seconds * 1e9)
            and request["implementation_sha256"] == implementation
            and all(request[k] == paths[k] for k in paths), "complete owner request relation differs")
    require(type(receipt) is dict and type(returned) is dict
            and set(returned) == set(receipt) | {"supervisor_returncode", "receipt_sha256"}
            and all(same(returned[k], v) for k, v in receipt.items())
            and returned["receipt_sha256"] == digest(receipt_raw),
            "complete raw receipt differs from returned object")
    require(receipt["schema"] == schema and receipt["request_sha256"] == digest(request_raw)
            and receipt["implementation_sha256"] == implementation
            and receipt["parent_pid"] == parent_pid and receipt["qualification_seconds"] == seconds
            and receipt["cleanup_seconds"] == 3, "persisted owner identity differs")
    require(returned["supervisor_returncode"] == 0 and receipt["status"] == "OWNED_PROCESS_COMPLETED"
            and receipt["returncode"] == 0 and receipt["timed_out"] is False
            and receipt["exit_observed_before_deadline"] is True and receipt["qualification_started"] is True
            and receipt["subreaper_enabled"] is True and receipt["event_overflow"] is False
            and receipt["interrupted_signals"] == [] and "owner_error" not in receipt,
            {"original_owner_failed": receipt, "returned": returned})
    cleanup = receipt["cleanup"]
    require(cleanup["attempted"] is True and cleanup["complete"] is True
            and cleanup["observed_echild"] is True and cleanup["leader_reaped"] is True
            and cleanup["deadline_exceeded"] is False and cleanup["errors"] == []
            and cleanup["remaining_direct_children"] == []
            and type(cleanup["elapsed_ns"]) is int and 0 <= cleanup["elapsed_ns"] < 3_000_000_000,
            "actual owner cleanup/ECHILD differs")
    return request, receipt

def owner_originals(directory, receipt_name, stdout_name, stderr_name, held):
    receipt = directory / receipt_name
    paths = {"stdout_path": str(directory / stdout_name), "stderr_path": str(directory / stderr_name),
             "receipt_path": str(receipt)}
    names = {**paths, "request": str(receipt) + ".request.json",
             "owner_stdout": str(receipt) + ".stdout.log",
             "owner_stderr": str(receipt) + ".stderr.log"}
    return paths, {key: pin(held.read(path), path) for key, path in names.items()}

def original_cold(core, modules, runtime, output, held, rows):
    value = modules["cold"].cold_replay(output, runtime_directory=runtime)
    actual = document(held.read(output))
    require(same(value, actual) and actual["status"] == "COLD_SELFHOST_REPLAY_PASS"
            and len(actual["checks"]) == 11 and all(v is True for v in actual["checks"].values())
            and actual["qualification_wall_limit_seconds"] == 180
            and actual["cleanup_wall_limit_seconds"] == 3, "original complete cold replay failed")
    directory = output.with_suffix(".cold")
    paths, originals = owner_originals(directory, "process-owner.json", "stdout.log", "stderr.log", held)
    command = [str(Path(sys.executable).resolve(strict=True)), "-I", "-S", "-B",
        str(directory / "source/tools/qualify_hia_selfhost.py"),
        "--output", str(runtime / "qualification.json")]
    environment = {"PATH": "/usr/bin:/bin", "HOME": str(runtime / "home"),
        "TMPDIR": str(runtime / "tmp"), "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC"}
    request, receipt = validate_completed_owner(actual["process_owner"],
        held.pinned(originals["request"]), held.pinned(originals["receipt_path"]),
        schema="hepta.hia.selfhost-process-owner.v1", seconds=180, command=command,
        cwd=runtime / "home", environment=environment, paths=paths,
        implementation=digest(held.read(core / "tools/hia_selfhost_process_owner.py")), parent_pid=os.getpid())
    nested_raw = held.read(runtime / "qualification.json")
    nested = document(nested_raw)
    require(actual["nested_report"] == str(runtime / "qualification.json")
            and actual["nested_report_sha256"] == digest(nested_raw)
            and nested["status"] == "SELF_HOSTED_FIXED_CORE_PASS"
            and same(nested["source_manifest"], actual["source_manifest"])
            and all(name in rows and rows[name]["sha256"] == value
                    for name, value in actual["source_manifest"].items()),
            "cold complete nested/current source relation differs")
    compiler = runtime / "qualification.evidence/B3.image.bin"
    compiler_raw = held.read(compiler)
    reader = importlib.import_module("tools.build_hia_json_preflight")
    require(Path(reader.__file__).resolve(strict=True) == core / "tools/build_hia_json_preflight.py",
            "original cold byte reader belongs to another Core")
    require(same(reader.admit_cold_build(compiler_raw, held.read(output)), actual["source_manifest"]),
            "original cold byte reader disagrees with actual whole source manifest")
    relation = {"report": pin(held.read(output), output), "compiler": pin(compiler_raw, compiler),
                "nested_report": pin(nested_raw, runtime / "qualification.json"),
                "owner_files": originals, "owner_returned": actual["process_owner"],
                "source_manifest": actual["source_manifest"], "checks": 11,
                "qualification_seconds": 180, "cleanup_seconds": 3,
                "runtime": str(runtime), "actual_parent_pid": request["parent_pid"],
                "actual_qualification_pid": receipt["qualification_pid"],
                "normal_source19_replayed": False}
    new_file(output.parent / "COLD_RELATION.json", wire(relation))
    return value

def run_planner(core, modules, common, spec_path, output, held, coordination_deadline):
    output.mkdir(mode=0o700)
    paths = {k: str(output / n) for k, n in (
        ("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"), ("receipt_path", "owner.json"))}
    command = [common["tools"]["python"]["path"], "-I", "-B", str(BUNDLE / "PLANNER.py"),
               "--core-root", str(core), "--input", str(spec_path), "--output", str(output / "planned")]
    check_time(coordination_deadline, 185)
    returned = modules["owner"].run_owned(command, cwd=core, env=common["environment"], **paths,
                                         qualification_seconds=180, cleanup_seconds=3)
    new_file(output / "RETURNED.json", wire(returned))
    actual_paths, originals = owner_originals(output, "owner.json", "stdout.bin", "stderr.bin", held)
    validate_completed_owner(returned, held.pinned(originals["request"]),
        held.pinned(originals["receipt_path"]), schema="hepta.hia.selfhost-process-owner.v1",
        seconds=180, command=command, cwd=core, environment=common["environment"], paths=actual_paths,
        implementation=digest(held.read(core / "tools/hia_selfhost_process_owner.py")), parent_pid=os.getpid())
    raw = held.read(output / "planned/REPORT.json")
    value = document(raw)
    require(value["status"] == "PLANNED_CURRENT_PRODUCT_INPUTS" and value["error"] is None
            and value["closure"] == [] and same(value["common"], common),
            "actual original-owner planner failed")
    new_file(output / "OWNER_RELATION.json", wire({"owner_files": originals, "returned": returned,
        "report": pin(raw, output / "planned/REPORT.json"), "qualification_seconds": 180, "cleanup_seconds": 3}))
    return 0

def compare_previews(binding, planner, dynamic, held, output):
    source_view = binding.observe("all twenty-one actual source-view stages",
        binding.module("tools.hia_current_release_source_view").admit_source_view(
            dynamic["result"]["source_view"], binding.context))
    order = planner["dynamic_input"]["stage_order"]
    require(len(order) == len(set(order)) == 21
            and set(order) == set(planner["recipe_previews"])
            and [row["stage"] for row in source_view.report["relations"]["producer_graph"]["stages"]] == order,
            "actual complete stage order differs from the explicit planner")
    comparisons = []
    for name in order:
        preview = planner["recipe_previews"][name]
        row = source_view.report["source_view_files"][name]
        actual = raw_pin(row)
        require(held.pinned(preview) == held.pinned(actual),
                "actual authored stage differs from its complete planner preview: " + name)
        comparisons.append({"logical": name, "preview": preview, "actual": actual,
                            "byte_equal": True, "physical": row["physical"]})
    source_view.recheck()
    return new_file(output, wire({"schema": SCHEMA, "count": 21,
        "source_view": dynamic["result"]["source_view"], "comparisons": comparisons,
        "all_actual_bytes_equal": True, **SCOPE}))

def load_public(core, held, rows, plan):
    for name, expected in plan["required_core_files"].items():
        require(name in rows and {k: rows[name][k] for k in ("bytes", "sha256")} == expected,
                "published ordinary Core lacks the reviewed public component: " + name)
        raw = held.read(core / name)
        require(len(raw) == expected["bytes"] and digest(raw) == expected["sha256"],
                "required ordinary component changed")
    require(not any(name == "tools" or name.startswith("tools.") for name in sys.modules),
            "ordinary public modules were imported before selected-source admission")
    sys.path.insert(0, str(core))
    names = {"sv": "hia_current_release_source_view", "preparation": "hia_current_installation_inputs",
        "capture": "hia_current_input_capture", "production": "hia_current_worker_production_graph",
        "native": "hia_current_native_installation", "full37": "hia_current_worker_config_qualification",
        "cold": "replay_hia_selfhost_cold", "owner": "hia_selfhost_process_owner",
        # Product construction imports its concurrency dependencies lazily.
        # Admit that ordinary module before Python mappings are frozen.
        "products": "hia_current_worker_products"}
    modules = {}
    for key, name in names.items():
        module = importlib.import_module("tools." + name)
        require(Path(module.__file__).resolve(strict=True) == core / ("tools/" + name + ".py"),
                "public API came from another checkout")
        if hasattr(module, "ROOT"):
            require(module.ROOT == core, "public API ROOT differs")
        modules[key] = module
    require(modules["owner"].QUALIFICATION_SECONDS == 180 and modules["owner"].CLEANUP_SECONDS == 3,
            "original public owner limits changed")
    require(modules["sv"].tree_hash(rows) == plan["expected_core"]["tree"],
            "complete selected ordinary source Merkle tree differs")
    return modules

def coordinate(runtime_path, output, owner_request):
    started = time.monotonic_ns()
    held, binding, modules = Held(), None, None
    created = False
    data = None
    python_state = None
    completed_trees = []
    report = {"schema": SCHEMA, "status": "FAIL", "error": None, "closure": [],
              "actual_pid": os.getpid(), "actual_parent_pid": os.getppid(),
              "phases": [], "complete_201_member_release_executed": False,
              "complete_17_stage_worker_installation_executed": False,
              "configuration_mode2_37_qualified": False, **SCOPE}
    deadline = None
    try:
        runtime_raw = held.read(runtime_path)
        data = document(runtime_raw)
        exact(data, {"schema", "plan", "core_root", "transport_root", "core", "transport",
                     "python_report", "tools", "tool_aliases", "environment", "configuration"},
              "closed actual coordination input required")
        require(data["schema"] == SCHEMA, "actual coordination schema differs")
        plan = plan_shape(document(held.pinned(data["plan"])))
        core, transport = canonical(data["core_root"]), canonical(data["transport_root"])
        core_snapshot = document(held.pinned(data["core"]["snapshot"]))
        transport_snapshot = document(held.pinned(data["transport"]["snapshot"]))
        check_snapshot(core, held, core_snapshot)
        check_snapshot(transport, held, transport_snapshot)
        require(BUNDLE.is_relative_to(transport), "external driver is outside the transport checkout")
        rows = document(held.pinned(data["core"]["source_rows"]))
        modules = load_public(core, held, rows, plan)
        capture_schema, common_schema, selected_core = capture_selection(
            plan, modules["capture"], modules["preparation"])
        require(modules["sv"].tree_hash(document(held.pinned(data["transport"]["source_rows"])))
                == data["transport"]["tree"], "complete transport checkout Merkle tree differs")
        request_raw = held.read(owner_request)
        request = document(request_raw)
        command = [str(Path(sys.executable).resolve(strict=True)), "-I", "-B", str(BUNDLE / "DRIVER.py"),
            "--coordinate", "--runtime-input", str(runtime_path), "--output", str(output),
            "--owner-request", str(owner_request)]
        require(request["schema"] == OWNER_SCHEMA and request["command"] == command
                and request["cwd"] == str(core) and same(request["env"], data["environment"])
                and request["qualification_seconds"] == SECONDS and request["cleanup_seconds"] == 3
                and request["implementation_sha256"] == OWNER_SHA256
                and request["deadline_ns"] == request["started_ns"] + SECONDS * 1_000_000_000
                and type(request["parent_pid"]) is int and request["parent_pid"] > 0,
                "actual external coordination request differs")
        deadline = request["deadline_ns"]
        check_time(deadline)
        require(os.environ.get("PATH") == data["environment"]["PATH"] == "/usr/bin:/bin"
                and os.environ.get("HOME") == data["environment"]["HOME"]
                and not any(k in os.environ for k in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH")),
                "actual isolated coordinator environment differs")
        python_state = python_admission(data["python_report"], plan, held)
        require(same(tool_admission(held), (data["tools"], data["tool_aliases"])),
                "explicit native tools differ between outer admission and actual coordinator")
        output = new_directory(output)
        created = True
        gates, records = new_directory(output / "gates"), new_directory(output / "phase-records")
        configuration_raw = held.pinned(data["configuration"])
        admit_configuration(configuration_raw, output / "artifact-roots" / "r")
        report.update(input=pin(runtime_raw, runtime_path), owner_request=pin(request_raw, owner_request),
            deadline_ns=deadline, source_profile=plan["source_profile"],
            execution_protocols=plan["execution_protocols"], selected_core=plan["expected_core"],
            configuration_input=data["configuration"])
        def phase(label, seconds, action, report_path, expected_status, immutable=()):
            check_time(deadline, seconds + 5)
            folder = new_directory(records / label)
            began = time.monotonic_ns()
            record = {"phase": label, "outer_seconds": seconds, "started_ns": began,
                      "status": "FAIL", "report": None, "error": None}
            try:
                with phase_streams(folder / "stdout.bin", folder / "stderr.bin"):
                    returned = action()
                    require(type(returned) is not int or returned == 0, "public phase returned nonzero")
                raw = held.read(report_path)
                result = document(raw)
                record["report"] = pin(raw, report_path)
                require(result["status"] == expected_status, "original public phase did not pass")
                for path in immutable:
                    if path.is_dir():
                        snapshot = tree_snapshot(path, held, maximum=512 << 20)
                        completed_trees.append((path, snapshot))
                        new_file(folder / ("IMMUTABLE_" + str(len(completed_trees)) + ".json"), wire(snapshot))
                check_time(deadline)
                require(time.monotonic_ns() - began < seconds * 1_000_000_000,
                        "original phase outer observation expired")
                record["status"] = "PASS"
                return result, record["report"]
            except BaseException as error:
                record["error"] = repr(error)
                raise
            finally:
                record["finished_ns"] = time.monotonic_ns()
                for name in ("stdout.bin", "stderr.bin"):
                    if (folder / name).is_file():
                        record[name] = pin(held.read(folder / name), folder / name)
                new_file(folder / "PHASE.json", wire(record))
                report["phases"].append(record)
        cold_path, cold_runtime = gates / "01-cold.json", gates / "01-cold-runtime"
        cold, cold_ref = phase("01-cold", 570,
            lambda: original_cold(core, modules, cold_runtime, cold_path, held, rows),
            cold_path, "COLD_SELFHOST_REPLAY_PASS",
            (cold_path.with_suffix(".cold"), cold_runtime))
        compiler_path = cold_runtime / "qualification.evidence/B3.image.bin"
        common_request = {"schema": capture_schema,
            "expected_core": selected_core,
            "raw_commit": data["core"]["raw_commit"], "source_rows": data["core"]["source_rows"],
            "compiler": pin(held.read(compiler_path), compiler_path), "cold_report": cold_ref,
            "tools": data["tools"], "environment": data["environment"]}
        common_request_path = output / "COMMON_INPUT.json"
        new_file(common_request_path, wire(common_request))
        common_output = gates / "02-common"
        common_report, common_ref = phase("02-common", 180,
            lambda: modules["capture"].capture_current(common_request, common_output,
                deadline_ns=min(deadline, time.monotonic_ns() + 180_000_000_000)),
            common_output / "REPORT.json", "CAPTURED_CURRENT_INPUTS", (common_output,))
        common = document(held.pinned(common_report["common"]))
        preparation, sv = modules["preparation"], modules["sv"]
        preparation.same_common(common, {"schema": common_schema,
            "context": common["context"], **{k: common_request[k] for k in
            ("expected_core", "compiler", "cold_report", "tools", "environment")}})
        require("strace" in common["tools"], "full37 strace must belong to the first common input")
        binding = preparation.Binding(common)
        binding.admit()
        native_tools = modules["native"].admit_native_tools(binding)
        report["common"] = common_report["common"]
        report["cold"] = cold_ref
        graph_input = {"schema": modules["production"].SCHEMA, "common": common,
                       "parallel_tasks": plan["parallel_tasks"]}
        graph_ref = new_file(output / "PRODUCER_GRAPH_INPUT.json", wire(graph_input))
        graph_output = gates / "03-producers"
        graph, graph_report_ref = phase("03-producers", 3660,
            lambda: modules["production"].run_graph(Path(graph_ref["path"]), graph_output),
            graph_output / "REPORT.json", "PASS_CURRENT_NATIVE_PRODUCER_GRAPH", (graph_output,))
        actual_eight = document(held.pinned(graph["prepared8_input"]))
        preparation.validate_phase_shape(actual_eight)
        preparation.same_common(actual_eight["common"], common)
        prepared_output = gates / "04-prepared8"
        eight, eight_ref = phase("04-prepared8", 570,
            lambda: preparation.run_phase(Path(graph["prepared8_input"]["path"]), prepared_output),
            prepared_output / "REPORT.json", "PASS_PUBLIC_INPUT_PREPARATION", (prepared_output,))
        require(eight["phase"] == "prepared8" and eight["result"]["prepared_groups"] == 8
                and eight["result"]["prepared_stages"] == 16, "actual complete prepared8 differs")
        source_input = {"schema": preparation.SCHEMA, "phase": "source27", "common": common}
        source_ref = new_file(output / "SOURCE27_INPUT.json", wire(source_input))
        source_output = gates / "05-source27"
        source27, source27_ref = phase("05-source27", 570,
            lambda: preparation.run_phase(Path(source_ref["path"]), source_output),
            source_output / "REPORT.json", "PASS_PUBLIC_INPUT_PREPARATION", (source_output,))
        require(source27["phase"] == "source27", "actual source27 phase differs")
        planner_input = {"schema": "hepta.audit.current-product-input-plan.v1", "common": common,
                         "prepared8_report": eight_ref, "source27_report": source27_ref}
        planner_ref = new_file(output / "PLANNER_INPUT.json", wire(planner_input))
        planner_output = gates / "06-planner"
        planner, planner_report_ref = phase("06-planner", 570,
            lambda: run_planner(core, modules, common, Path(planner_ref["path"]),
                                planner_output, held, deadline),
            planner_output / "planned/REPORT.json", "PLANNED_CURRENT_PRODUCT_INPUTS", (planner_output,))
        dynamic_input = document(held.pinned(planner["dynamic_input_reference"]))
        require(same(dynamic_input, planner["dynamic_input"]), "actual planning input publication changed")
        preparation.same_common(dynamic_input["common"], common)
        dynamic_output = gates / "07-dynamic21"
        dynamic, dynamic_ref = phase("07-dynamic21", 570,
            lambda: preparation.run_phase(Path(planner["dynamic_input_reference"]["path"]), dynamic_output),
            dynamic_output / "REPORT.json", "PASS_PUBLIC_INPUT_PREPARATION", (dynamic_output,))
        require(dynamic["phase"] == "dynamic21" and dynamic["result"]["initial_member_count"] == 201
                and dynamic["result"]["prelude_stage_count"] == 21
                and dynamic["result"]["worker_stage_count"] == 17,
                "actual current 201/21/17 preparation differs")
        report["preview_comparison"] = compare_previews(binding, planner, dynamic, held,
                                                        output / "ACTUAL_21_PREVIEW_RELATION.json")
        roots_parent = new_directory(output / "artifact-roots")
        artifact_root = new_directory(roots_parent / "r")
        admit_configuration(configuration_raw, artifact_root)
        require(held.pinned(data["configuration"]) == configuration_raw,
                "complete explicit Worker configuration changed before native installation")
        config_ref = new_file(output / "WORKER_CONFIGURATION.json", configuration_raw)
        require(held.pinned(config_ref) == configuration_raw,
                "complete native configuration input differs from the explicit original")
        report["configuration_relation"] = {"input": data["configuration"], "native_input": config_ref,
            "bytes_equal": True, "host": "r", "artifact_roots": [str(artifact_root)]}
        native_input = {"schema": modules["native"].SCHEMA, "common": common,
            "dynamic_preparation": dynamic_ref, "source_view": dynamic["result"]["source_view"],
            "artifact_roots": [str(artifact_root)], "configuration": config_ref,
            "release_name": plan["release_name"], "source_profile": plan["source_profile"],
            "execution_protocols": plan["execution_protocols"]}
        modules["native"].checked_spec(native_input)
        native_ref = new_file(output / "NATIVE_INSTALLATION_INPUT.json", wire(native_input))
        native_output = gates / "08-installation"
        installed, installed_ref = phase("08-installation", 3660,
            lambda: modules["native"].installation_outer(Path(native_ref["path"]), native_output),
            native_output / "REPORT.json", "PASS_CURRENT_NATIVE_INSTALLATION", (native_output,))
        require(installed["complete_201_member_release_executed"] is True
                and installed["complete_17_stage_worker_installation_executed"] is True,
                "actual complete release and Worker owners did not both pass")
        qualifier_path = core / "tools/qualify_hia_worker_config_bind.py"
        full_input = {"schema": modules["full37"].SCHEMA, "common": common,
            "installation_report": installed_ref,
            "qualifier": pin(held.read(qualifier_path), qualifier_path),
            "source_profile": plan["source_profile"], "execution_protocols": plan["execution_protocols"]}
        full_ref = new_file(output / "FULL37_INPUT.json", wire(full_input))
        full_output = gates / "09-full37"
        full37, full37_ref = phase("09-full37", 570,
            lambda: modules["full37"].qualify(Path(full_ref["path"]), full_output),
            full_output / "REPORT.json", "PASS_CURRENT_WORKER_CONFIG37")
        require(full37["configuration_mode2_37_qualified"] is True
                and full37["mode1_cases"] == 24 and full37["mode2_cases"] == 13,
                "original complete mode1/mode2 qualification differs")
        # Its own original tree reader retains the single negative-fixture symlink.
        full_admitted = modules["full37"].completed_installation(binding, installed_ref, deadline)
        full_tree = modules["full37"].qualification_tree(binding.capture, full_output / "cases",
                                                        full_admitted, deadline)
        require(same(full_tree, sv.document(binding.capture.pinned(full37["complete_qualification_files"]))),
                "whole original full37 evidence tree changed")
        report.update(status="PASS_PUBLIC_CURRENT_INSTALLATION_CHAIN",
            production_graph=graph_report_ref, prepared8=eight_ref, source27=source27_ref,
            planner=planner_report_ref, dynamic21=dynamic_ref, installation=installed_ref,
            full37=full37_ref, complete_201_member_release_executed=True,
            complete_17_stage_worker_installation_executed=True, configuration_mode2_37_qualified=True,
            original_full37_cases=37, product_and_installation_deadlines_shared=False,
            actual_common_used_by_all_phases=True)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc(), status="FAIL")
    finally:
        if binding is not None:
            if "native_tools" in locals():
                try:
                    modules["native"].recheck_native_tools(binding, native_tools)
                except BaseException as error:
                    report["closure"].append({"native_tool_aliases": repr(error)})
            report["closure"].extend(binding.close())
        for path, snapshot in completed_trees:
            try:
                require(same(tree_snapshot(path, held, maximum=512 << 20), snapshot),
                        "completed phase originals changed")
            except BaseException as error:
                report["closure"].append({"phase_originals": str(path), "error": repr(error)})
        if data is not None:
            for key in ("core", "transport"):
                try:
                    check_snapshot(Path(data[key + "_root"]), held,
                                   document(held.pinned(data[key]["snapshot"])))
                except BaseException as error:
                    report["closure"].append({key + "_source_git": repr(error)})
            try:
                tools_recheck(held, data["tool_aliases"])
            except BaseException as error:
                report["closure"].append({"explicit_tools": repr(error)})
        if python_state is not None:
            mapping_observation = {}
            report["python_mapping_recheck"] = mapping_observation
            try:
                python_recheck_observed(python_state, held, mapping_observation)
            except BaseException as error:
                report["closure"].append({"complete_private_python_and_mapped_libraries": repr(error)})
        try:
            held.close()
        except BaseException as error:
            report["closure"].append({"all_complete_captured_inputs": repr(error)})
        report["finished_ns"] = time.monotonic_ns()
        if deadline is None or report["finished_ns"] >= deadline:
            report["closure"].append({"coordination10800": "actual deadline absent or exceeded"})
        if report["closure"]:
            report["status"] = "FAIL"
        report["elapsed_ns"] = report["finished_ns"] - started
        if created:
            report["captured_inputs"] = new_file(output / "CAPTURED_INPUTS.json", wire(held.records))
            if python_state is not None:
                report["python_custody"] = new_file(output / "PYTHON_CUSTODY.json", wire(python_state))
            if deadline is None or time.monotonic_ns() >= deadline:
                report["status"] = "FAIL"
                report["closure"].append({"coordination10800": "final publication reached deadline"})
            reference = new_file(output / "REPORT.json", wire(report))
            print(wire({"schema": SCHEMA, "status": report["status"], "report": reference, **SCOPE}).decode(),
                  end="", flush=True)
        else:
            print(wire(report).decode(), end="", flush=True)
    return 0 if report["status"] == "PASS_PUBLIC_CURRENT_INSTALLATION_CHAIN" and time.monotonic_ns() < deadline else 1

def outer(args):
    began = time.monotonic_ns()
    # 10800 is the new coordination owner. The 60-second outer allowance is
    # metadata admission/receipt transport, never extra child execution time.
    outer_deadline = began + 10860_000_000_000
    held, python_state, data = Held(), None, None
    created = False
    report = {"schema": SCHEMA, "status": "FAIL", "error": None, "closure": [],
        "coordination_seconds": SECONDS, "cleanup_seconds": 3, "outer_seconds": 10860,
        "owner_returned": None, "owner_files": {}, **SCOPE}
    try:
        plan_path = canonical(args.plan)
        plan_raw = held.read(plan_path)
        plan = plan_shape(document(plan_raw))
        core, transport = canonical(args.core_root), canonical(args.transport_root)
        require(core != transport and not core.is_relative_to(transport)
                and not transport.is_relative_to(core) and BUNDLE.is_relative_to(transport),
                "two independent source checkouts required")
        output = canonical(args.output, fresh=True)
        require(not any(output.is_relative_to(root) or root.is_relative_to(output)
                        for root in (core, transport)), "output overlaps an immutable checkout")
        require(hex_value(args.transport_head, 40), "actual transport workflow commit required")
        output = new_directory(output)
        created = True
        meta = new_directory(output / "admission")
        env = clean_environment(canonical(args.tmpdir))
        require(os.environ.get("PATH") == env["PATH"] and os.environ.get("TMPDIR") == env["TMPDIR"]
                and not any(name in os.environ for name in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH")),
                "launch through the explicit clean private-Python environment")
        for name, sha in (("COORDINATION_OWNER.py", OWNER_SHA256),
                          ("PLANNER.py", PLANNER_SHA256), ("TRANSPORT_PYTHON.py", PRIVATE_PYTHON_SHA256)):
            require(digest(held.read(BUNDLE / name)) == sha, "transport helper differs: " + name)
        identity_dir = new_directory(meta / "ordinary-core")
        core_identity = selected_checkout(core, plan["expected_core"], identity_dir, env, held,
                                          plan_schema=plan["schema"])
        transport_dir = new_directory(meta / "transport")
        transport_identity = selected_checkout(transport, {"head": args.transport_head},
                                                transport_dir, env, held)
        original = held.read(core / "tools/hia_selfhost_process_owner.py").decode("utf-8")
        derived = original
        replacements = (
            ('"""Linux-only owner for one cold qualification and its ordinary descendants.\n',
             '"""External CI owner for one explicit 10800-second installation coordination.\n'),
            ('SCHEMA = "hepta.hia.selfhost-process-owner.v1"',
             'SCHEMA = "hepta.audit.current-installation-coordination-owner.v1"'),
            ('QUALIFICATION_SECONDS = 180\n', 'QUALIFICATION_SECONDS = 10800\n'))
        for before, after in replacements:
            require(derived.count(before) == 1, "external owner exact basis differs")
            derived = derived.replace(before, after)
        require(derived.encode() == held.read(BUNDLE / "COORDINATION_OWNER.py"),
                "external owner is not the exact three-edit current original relation")
        inverse = derived
        for before, after in reversed(replacements):
            require(inverse.count(after) == 1, "external owner inverse cardinality differs")
            inverse = inverse.replace(after, before)
        require(inverse == original, "complete external owner inverse differs")
        python_raw = held.read(canonical(args.python_report))
        python_reference = pin(python_raw, canonical(args.python_report))
        python_state = python_admission(python_reference, plan, held)
        tools, aliases = tool_admission(held)
        configuration_path = canonical(args.configuration)
        configuration_raw = held.read(configuration_path)
        admit_configuration(configuration_raw, output / "coordination" / "artifact-roots" / "r")
        configuration_ref = pin(configuration_raw, configuration_path)
        data = {"schema": SCHEMA, "plan": pin(plan_raw, plan_path),
            "core_root": str(core), "transport_root": str(transport),
            "core": core_identity, "transport": transport_identity, "python_report": python_reference,
            "tools": tools, "tool_aliases": aliases, "environment": env, "configuration": configuration_ref}
        runtime_ref = new_file(output / "ACTUAL_INPUT.json", wire(data))
        report["input"] = runtime_ref
        report["ordinary_core"] = core_identity
        report["transport_checkout"] = transport_identity
        owner = external_module(BUNDLE / "COORDINATION_OWNER.py", "_current_coordination_owner")
        require(owner.SCHEMA == OWNER_SCHEMA and owner.QUALIFICATION_SECONDS == SECONDS
                and owner.CLEANUP_SECONDS == 3, "external coordination owner profile differs")
        paths = {k: str(output / n) for k, n in (
            ("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"), ("receipt_path", "owner.json"))}
        child_output = output / "coordination"
        command = [tools["python"]["path"], "-I", "-B", str(BUNDLE / "DRIVER.py"), "--coordinate",
            "--runtime-input", runtime_ref["path"], "--output", str(child_output),
            "--owner-request", paths["receipt_path"] + ".request.json"]
        check_time(outer_deadline, SECONDS + 5)
        returned = owner.run_owned(command, cwd=core, env=env, **paths,
                                  qualification_seconds=SECONDS, cleanup_seconds=3)
        report["owner_returned"] = returned
        report["returned_file"] = new_file(output / "RETURNED.json", wire(returned))
        actual_paths, originals = owner_originals(output, "owner.json", "stdout.bin", "stderr.bin", held)
        report["owner_files"] = originals
        child = None
        if (child_output / "REPORT.json").is_file():
            child_raw = held.read(child_output / "REPORT.json")
            child = document(child_raw)
            report["coordination"] = pin(child_raw, child_output / "REPORT.json")
            report["observed_coordination_status"] = child.get("status")
            report["observed_coordination_error"] = child.get("error")
        request, receipt = validate_completed_owner(returned,
            held.pinned(originals["request"]), held.pinned(originals["receipt_path"]),
            schema=OWNER_SCHEMA, seconds=SECONDS, command=command, cwd=core, environment=env,
            paths=actual_paths, implementation=OWNER_SHA256, parent_pid=os.getpid())
        require(request["started_ns"] >= began
                and request["deadline_ns"] + 3_000_000_000 <= outer_deadline,
                "coordination owner deadline falls outside its outer transport")
        require(type(child) is dict and child["schema"] == SCHEMA
                and child["status"] == "PASS_PUBLIC_CURRENT_INSTALLATION_CHAIN"
                and child["error"] is None and child["closure"] == []
                and child["actual_pid"] == receipt["qualification_pid"]
                and child["actual_parent_pid"] == receipt["supervisor_pid"]
                and child["deadline_ns"] == request["deadline_ns"]
                and request["started_ns"] < child["finished_ns"] < request["deadline_ns"]
                and same(child["input"], runtime_ref)
                and same(child["owner_request"], originals["request"])
                and all(same(child[k], v) for k, v in SCOPE.items())
                and len(child["phases"]) == 9 and all(row["status"] == "PASS" for row in child["phases"]),
                "complete actual coordinator/owner/phase relation differs")
        relation = child["configuration_relation"]
        exact(relation, {"input", "native_input", "bytes_equal", "host", "artifact_roots"},
              "complete explicit/native configuration relation required")
        require(same(child["configuration_input"], configuration_ref)
                and same(relation["input"], configuration_ref)
                and relation["native_input"]["path"] == str(child_output / "WORKER_CONFIGURATION.json")
                and relation["bytes_equal"] is True and relation["host"] == "r"
                and relation["artifact_roots"] == [str(child_output / "artifact-roots" / "r")]
                and held.pinned(relation["input"]) == held.pinned(relation["native_input"]) == configuration_raw,
                "actual native input did not retain the complete explicit configuration bytes")
        report["configuration_relation"] = relation
        require(held.pinned(originals["stderr_path"]) == b""
                and held.pinned(originals["stdout_path"]) == wire({"schema": SCHEMA,
                    "status": child["status"], "report": report["coordination"], **SCOPE}),
                "actual coordinator stdout/stderr do not match its complete report")
        report.update(status="PASS_PUBLIC_CURRENT_INSTALLATION_CHAIN",
            complete_201_member_release_executed=child["complete_201_member_release_executed"],
            complete_17_stage_worker_installation_executed=child["complete_17_stage_worker_installation_executed"],
            configuration_mode2_37_qualified=child["configuration_mode2_37_qualified"])
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc(), status="FAIL")
    finally:
        if created:
            for name, path in (("request", output / "owner.json.request.json"),
                ("receipt_path", output / "owner.json"), ("stdout_path", output / "stdout.bin"),
                ("stderr_path", output / "stderr.bin"), ("owner_stdout", output / "owner.json.stdout.log"),
                ("owner_stderr", output / "owner.json.stderr.log")):
                try:
                    if path.is_file():
                        report["owner_files"][name] = pin(held.read(path), path)
                except BaseException as error:
                    report["closure"].append({"original_owner_file": str(path), "error": repr(error)})
        if data is not None:
            for name in ("core", "transport"):
                try:
                    check_snapshot(Path(data[name + "_root"]), held,
                        document(held.pinned(data[name]["snapshot"])))
                except BaseException as error:
                    report["closure"].append({name + "_source_git": repr(error)})
            try:
                tools_recheck(held, data["tool_aliases"])
            except BaseException as error:
                report["closure"].append({"tools": repr(error)})
        if python_state is not None:
            mapping_observation = {}
            report["python_mapping_recheck"] = mapping_observation
            try:
                python_recheck_observed(python_state, held, mapping_observation)
            except BaseException as error:
                report["closure"].append({"private_python_public_origin_and_mapped_libraries": repr(error)})
        try:
            held.close()
        except BaseException as error:
            report["closure"].append({"complete_inputs": repr(error)})
        report["finished_ns"] = time.monotonic_ns()
        report["elapsed_seconds"] = (report["finished_ns"] - began) / 1e9
        if report["finished_ns"] >= outer_deadline:
            report["closure"].append({"outer10860": "coordination transport exceeded"})
        if report["closure"]:
            report["status"] = "FAIL"
        if created:
            report["captured_inputs"] = new_file(output / "CAPTURED_INPUTS.json", wire(held.records))
            if python_state is not None:
                report["python_custody"] = new_file(output / "PYTHON_CUSTODY.json", wire(python_state))
            reference = new_file(output / "REPORT.json", wire(report))
            print(wire({"schema": SCHEMA, "status": report["status"], "report": reference, **SCOPE}).decode(),
                  end="", flush=True)
        else:
            print(wire(report).decode(), end="", flush=True)
    return 0 if report["status"] == "PASS_PUBLIC_CURRENT_INSTALLATION_CHAIN" and time.monotonic_ns() < outer_deadline else 1

def archive_cargo_relation(args, run_root, held, deadline):
    """Select a large Cargo member only through its completed actual owner."""
    supplied = (getattr(args, "cargo_build", None), getattr(args, "cargo_owner_profile", None))
    require(all(value is None for value in supplied) or all(value is not None for value in supplied),
            "Cargo archive selection requires both the actual BUILD and completed owner profile")
    if supplied[0] is None:
        return None
    check_time(deadline)
    runtime_output = run_root / "scenario" / "runtime"
    evidence = run_root / "scenario" / "runtime-owner"
    profile_path = canonical(args.cargo_owner_profile)
    require(profile_path == evidence / "PROFILE.json",
            "exact retained Runtime owner profile path required")
    profile_raw = held.read(profile_path)
    profile = document(profile_raw)
    exact(profile, {"schema", "mode", "seconds", "cleanup_seconds", "command",
        "owner_returned", "owner_files", "status", "child_report", "returned_file",
        "observed_status", "observed_error"}, "complete actual Runtime owner profile required")
    require(profile["schema"] == "hepta.audit.current-installed-rust-mcp.v1"
            and profile["mode"] == "runtime" and profile["seconds"] == 2700
            and profile["cleanup_seconds"] == 3 and profile["status"] == "PASS"
            and profile["observed_status"] == "PASS_RUNTIME_NATIVE_MCP12_RESTART"
            and profile["observed_error"] is None,
            "Cargo archive selection lacks a successful actual Runtime owner")
    names = {"request": "owner.json.request.json", "receipt_path": "owner.json",
             "stdout_path": "stdout.bin", "stderr_path": "stderr.bin",
             "owner_stdout": "owner.json.stdout.log", "owner_stderr": "owner.json.stderr.log"}
    exact(profile["owner_files"], set(names), "all six original owner files required")
    original = {}
    for name, filename in names.items():
        reference = profile["owner_files"][name]
        require(reference["path"] == str(evidence / filename),
                "actual Runtime owner original path differs: " + name)
        original[name] = held.pinned(reference, 64 << 20)
        check_time(deadline)
    require(profile["returned_file"]["path"] == str(evidence / "RETURNED.json")
            and same(document(held.pinned(profile["returned_file"])), profile["owner_returned"])
            and profile["child_report"]["path"] == str(runtime_output / "REPORT.json"),
            "complete actual owner returned/report relation differs")
    child = document(held.pinned(profile["child_report"]))
    require(child["input"]["path"] == str(run_root / "scenario" / "RUNTIME_INPUT.json"),
            "actual Runtime child input path differs")
    data = document(held.pinned(child["input"]))
    require(data["schema"] == profile["schema"], "actual Runtime child input schema differs")
    transport_root = canonical(data["transport_root"])
    snapshot = document(held.pinned(data["transport_identity"]["snapshot"]))
    require(snapshot["source"]["root"] == str(transport_root)
            and BUNDLE.is_relative_to(transport_root),
            "actual Runtime transport source identity differs")
    implementations = {}
    for filename in ("SSH_WRAPPER.py", "SSH_OWNER.py", "CARGO_EXECUTABLE.py"):
        path = BUNDLE / filename
        raw = held.read(path)
        relative = path.relative_to(transport_root).as_posix()
        require(relative in snapshot["source"]["files"],
                "actual owner source is absent from the captured transport tree")
        expected = snapshot["source"]["files"][relative]
        actual = held.records[str(path)]
        require(all(same(expected[key], actual[key])
                    for key in ("path", "bytes", "sha256", "native9"))
                and expected["blob"] == git_blob(raw),
                "complete actual owner source bytes/native identity changed")
        implementations[filename] = pin(raw, path)
    owner_sha = "8e8e363935e31bdfcb405da71902d94902f745121e35f053e753daed13d91d40"
    require(implementations["SSH_OWNER.py"]["sha256"] == owner_sha
            and implementations["CARGO_EXECUTABLE.py"]["sha256"] == CARGO_CAPTURE_SHA256,
            "actual owner or Cargo-only capture implementation differs")
    paths = {key: str(evidence / names[key])
             for key in ("stdout_path", "stderr_path", "receipt_path")}
    argv = [str(Path(sys.executable).resolve(strict=True)), "-I", "-B",
        str(BUNDLE / "SSH_WRAPPER.py"), "--runtime", "--runtime-input", child["input"]["path"],
        "--output", str(runtime_output), "--owner-request", str(evidence / names["request"])]
    historical_request = document(original["request"])
    require(type(historical_request["parent_pid"]) is int and historical_request["parent_pid"] > 0,
            "original Runtime owner parent identity required")
    request, receipt = validate_completed_owner(profile["owner_returned"],
        original["request"], original["receipt_path"],
        schema="hepta.audit.current-installed-rust-mcp-owner.v1", seconds=2700,
        command=argv, cwd=Path(data["core_root"]), environment=data["environment"],
        paths=paths, implementation=owner_sha, parent_pid=historical_request["parent_pid"])
    require(profile["command"] == argv
            and child["schema"] == profile["schema"]
            and child["status"] == "PASS_RUNTIME_NATIVE_MCP12_RESTART"
            and child["error"] is None and child["closure"] == []
            and child["actual_pid"] == receipt["qualification_pid"]
            and child["actual_parent_pid"] == receipt["supervisor_pid"]
            and child["deadline_ns"] == request["deadline_ns"]
            and request["started_ns"] < child["finished_ns"] < request["deadline_ns"]
            and same(child["owner_request"], profile["owner_files"]["request"])
            and original["stderr_path"] == b""
            and original["stdout_path"] == wire({
                "schema": child["schema"], "status": child["status"], "report": profile["child_report"]}),
            "complete original Runtime child/owner/streams relation differs")
    build_path = canonical(args.cargo_build)
    require(build_path == runtime_output / "build" / "BUILD.json"
            and child["build"]["path"] == str(build_path),
            "Cargo archive must use the actual child REPORT's complete BUILD pin")
    build = document(held.pinned(child["build"]))
    require(build["kind"] == "new_actual_all_features_debug_build"
            and same(build["source"], data["runtime_identity"])
            and build["shared_runtime_deadline_ns"] == request["deadline_ns"]
            and type(build["commands"]) is list and len(build["commands"]) == 4,
            "actual completed Cargo source/deadline/command domain differs")
    cargo, rustc = build["tools"]["cargo"]["path"], build["tools"]["rustc"]["path"]
    expected = (
        ("cargo-version", [cargo, "--version"]),
        ("rustc-version", [rustc, "--version", "--verbose"]),
        ("cargo-fetch", [cargo, "fetch", "--locked", "--manifest-path",
                         str(Path(data["runtime_root"]) / "Cargo.toml")]),
        ("cargo-build", [cargo, "build", "--locked", "--all-features", "--bin", "hepta-runtime"]))
    require(build["command"] == expected[-1][1], "actual debug build command differs")
    for index, ((label, command), record) in enumerate(zip(expected, build["commands"], strict=True)):
        directory = build_path.parent / label
        require(same(document(held.read(directory / "REPORT.json")), record)
                and record["argv"] == command and record["cwd"] == data["runtime_root"]
                and record["returncode"] == 0 and record["timed_out"] is False
                and request["started_ns"] <= record["started_ns"] <= record["finished_ns"]
                < request["deadline_ns"],
                "actual Cargo command REPORT/BUILD relation differs: " + label)
        environment = dict(build["environment"])
        environment["CARGO_NET_OFFLINE"] = "true" if index == 3 else "false"
        require(same(record["environment"], environment),
                "actual original fetch/offline build environment differs")
        exact(record["streams"], {"stdout", "stderr"}, "complete original Cargo streams required")
        for name in ("stdout", "stderr"):
            reference = record["streams"][name]
            require(reference["path"] == str(directory / (name + ".bin")),
                    "original Cargo command stream path differs")
            held.pinned(reference, 512 << 20)
            check_time(deadline)
    return {"build": build, "build_reference": child["build"],
        "completed_owner_profile": pin(profile_raw, profile_path),
        "actual_child_report": profile["child_report"], "owner_files": profile["owner_files"],
        "returned_file": profile["returned_file"], "implementations": implementations}


def archive_originals(args):
    """Read-only artifact transport; never changes or upgrades a gate result."""
    began = time.monotonic_ns()
    deadline = began + 180_000_000_000
    held, observed = Held(), {}
    report = {"schema": "hepta.audit.current-installation-originals-archive.v1",
              "status": "FAIL", "metadata_seconds": 180, "project_executions": 0,
              "qualification_inherited": False, "error": None, "closure": [], **SCOPE}
    destination = new_directory(canonical(args.output, fresh=True))
    roots = {"run": canonical(args.archive_run), "python-transport": canonical(args.python_metadata),
             "bootstrap": canonical(args.bootstrap)}
    archive = destination / "FULL_CHAIN_ORIGINALS.zip"
    cargo_capture, cargo_relation, cargo_path = None, None, None
    try:
        root_values = list(roots.values())
        require(not any(left.is_relative_to(right) or right.is_relative_to(left)
                        for index, left in enumerate(root_values)
                        for right in root_values[index + 1:]),
                "complete original archive roots must be pairwise disjoint")
        cargo_authority = archive_cargo_relation(args, roots["run"], held, deadline)
        cargo_member_count = 0
        if cargo_authority is not None:
            build = cargo_authority["build"]
            build_path = Path(cargo_authority["build_reference"]["path"])
            module_path = BUNDLE / "CARGO_EXECUTABLE.py"
            raw = held.read(module_path)
            require(digest(raw) == CARGO_CAPTURE_SHA256, "Cargo-only archive capture implementation differs")
            cargo_capture = external_module(module_path, "_archive_cargo_executable_capture")
            cargo_relation = build["binary_transport"]
            original, copied = cargo_capture.relation_rows(cargo_relation)
            cargo_path = canonical(copied["path"])
            require(cargo_path == build_path.parent / "hepta-runtime"
                    and same(build["binary"], raw_pin(copied)),
                    "one exact completed Cargo build/copy archive domain required")
            cargo_capture.recheck(cargo_relation, deadline)
            report["cargo_executable_capture"] = {
                "actual_owner_authority": {key: value for key, value in cargo_authority.items()
                                           if key != "build"},
                "build": cargo_authority["build_reference"], "relation": cargo_relation,
                "specific_member_maximum_bytes": cargo_capture.FILE_LIMIT,
                "other_member_maximum_bytes": 512 << 20, "total_maximum_bytes": TOTAL_LIMIT}
        for root in roots.values():
            require(not destination.is_relative_to(root) and not root.is_relative_to(destination),
                    "archive output overlaps an original")
        total = 0
        directory_before = {}
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1,
                             allowZip64=True) as writer:
            for prefix, root in roots.items():
                for directory, names, leaves in os.walk(root, followlinks=False):
                    check_time(deadline)
                    here = Path(directory)
                    before = native9(here.lstat())
                    require(stat.S_ISDIR(before["st_mode"]) and before["st_uid"] == os.geteuid(),
                            "original evidence directory is not owned")
                    directory_before[str(here)] = before
                    names.sort()
                    leaves.sort()
                    for name in list(names):
                        if (here / name).is_symlink():
                            names.remove(name)
                            leaves.append(name)
                    for name in sorted(leaves):
                        check_time(deadline)
                        path = here / name
                        arcname = prefix + "/" + path.relative_to(root).as_posix()
                        require(arcname not in observed and len(observed) < FILES_LIMIT,
                                "archive member domain exceeded")
                        info = path.lstat()
                        meta = zipfile.ZipInfo(arcname)
                        meta.create_system = 3
                        meta.compress_type = zipfile.ZIP_DEFLATED
                        meta.external_attr = info.st_mode << 16
                        if cargo_path is not None and path == cargo_path:
                            cargo_member_count += 1
                            require(cargo_member_count == 1 and stat.S_ISREG(info.st_mode),
                                    "declared Cargo copy must occur exactly once as a regular member")
                            row = cargo_capture.archive_member(writer, meta, cargo_relation, deadline)
                            total += row["bytes"]
                            require(total <= TOTAL_LIMIT, "complete evidence archive exceeded its bound")
                            observed[arcname] = row
                            continue
                        if stat.S_ISLNK(info.st_mode):
                            require(info.st_uid == os.geteuid() and info.st_nlink == 1,
                                    "original refusal-link identity differs")
                            raw = os.readlink(path).encode("utf-8")
                            require(native9(path.lstat()) == native9(info), "original link changed")
                            row = {"path": str(path), "kind": "symlink", "target": raw.decode("utf-8"),
                                   "bytes": len(raw), "sha256": digest(raw), "native9": native9(info)}
                        else:
                            raw = held.read(path, 512 << 20)
                            row = {**held.records[str(path)], "kind": "regular"}
                        total += len(raw)
                        require(total <= TOTAL_LIMIT, "complete evidence archive exceeded its bound")
                        writer.writestr(meta, raw)
                        observed[arcname] = row
                    require(native9(here.lstat()) == before, "original directory changed while archiving")
            require(cargo_member_count == (1 if cargo_path is not None else 0),
                    "declared Cargo-only archive member is absent or duplicated")
            if cargo_path is not None:
                report["cargo_executable_capture"]["archive_member_count"] = cargo_member_count
            manifest = wire({"schema": report["schema"], "members": observed,
                "directories": directory_before, "total_original_bytes": total,
                "symlinks_are_literal_link_bytes_not_followed": True,
                "tool_binaries_not_duplicated": True,
                "complete_tool_prefix_and_mapped_file_metadata_retained": True})
            writer.writestr("ARCHIVE_MANIFEST.json", manifest)
        # Complete CRC/decompression and SHA readback, not an entry-list-only check.
        with zipfile.ZipFile(archive, "r") as reader:
            require(len(reader.infolist()) == len(observed) + 1
                    and len({info.filename for info in reader.infolist()}) == len(reader.infolist()),
                    "duplicate or missing archive member")
            for name, row in observed.items():
                check_time(deadline)
                h, size = hashlib.sha256(), 0
                with reader.open(name) as stream:
                    while True:
                        check_time(deadline)
                        part = stream.read(1 << 20)
                        if not part:
                            break
                        h.update(part)
                        size += len(part)
                require(size == row["bytes"] and h.hexdigest() == row["sha256"],
                        "complete archive member readback differs")
            require(reader.read("ARCHIVE_MANIFEST.json") == manifest, "archive manifest readback differs")
        for name, row in observed.items():
            if row["kind"] == "symlink":
                path = Path(row["path"])
                require(native9(path.lstat()) == row["native9"] and os.readlink(path) == row["target"],
                        "original refusal link changed after archive")
        for path, before in directory_before.items():
            require(native9(Path(path).lstat()) == before, "original evidence tree membership changed")
        held.close()
        h, size = hashlib.sha256(), 0
        before = native9(archive.lstat())
        with archive.open("rb") as stream:
            while True:
                check_time(deadline)
                part = stream.read(1 << 20)
                if not part:
                    break
                h.update(part)
                size += len(part)
        require(native9(archive.lstat()) == before and size == before["st_size"], "whole archive changed")
        report.update(status="PASS_READ_ONLY_ORIGINALS_ARCHIVE",
            archive={"path": str(archive), "bytes": size, "sha256": h.hexdigest(), "native9": before},
            original_members=len(observed), archive_members=len(observed) + 1,
            original_bytes=total, full_crc_sha_readback=True)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc(), status="FAIL")
    finally:
        if cargo_relation is not None:
            try:
                cargo_capture.recheck(cargo_relation, deadline)
            except BaseException as error:
                report["closure"].append({"specific_Cargo_original_and_copy": repr(error)})
        try:
            held.close()
        except BaseException as error:
            report["closure"].append({"original_files": repr(error)})
        report["finished_ns"] = time.monotonic_ns()
        report["elapsed_seconds"] = (report["finished_ns"] - began) / 1e9
        if report["finished_ns"] >= deadline:
            report["closure"].append({"metadata180": "archive observation expired"})
        if report["closure"]:
            report["status"] = "FAIL"
        reference = new_file(destination / "ARCHIVE_REPORT.json", wire(report))
        print(wire({"schema": report["schema"], "status": report["status"], "report": reference}).decode(),
              end="", flush=True)
    return 0 if report["status"] == "PASS_READ_ONLY_ORIGINALS_ARCHIVE" and time.monotonic_ns() < deadline else 1

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coordinate", action="store_true")
    parser.add_argument("--archive", action="store_true")
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--core-root", type=Path)
    parser.add_argument("--transport-root", type=Path)
    parser.add_argument("--transport-head")
    parser.add_argument("--python-report", type=Path)
    parser.add_argument("--configuration", type=Path)
    parser.add_argument("--tmpdir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--runtime-input", type=Path)
    parser.add_argument("--owner-request", type=Path)
    parser.add_argument("--archive-run", type=Path)
    parser.add_argument("--cargo-build", type=Path)
    parser.add_argument("--cargo-owner-profile", type=Path)
    parser.add_argument("--python-metadata", type=Path)
    parser.add_argument("--bootstrap", type=Path)
    args = parser.parse_args(argv)
    require(not (args.coordinate and args.archive), "one explicit coordinator mode required")
    os.umask(0o077)
    if args.archive:
        require(all(x is not None for x in (args.archive_run, args.python_metadata, args.bootstrap)),
                "three exact original archive roots required")
        return archive_originals(args)
    if args.coordinate:
        require(args.runtime_input is not None and args.owner_request is not None,
                "actual coordination owner request required")
        return coordinate(canonical(args.runtime_input), args.output, canonical(args.owner_request))
    require(all(x is not None for x in (args.plan, args.core_root, args.transport_root,
            args.transport_head, args.python_report, args.tmpdir, args.configuration)),
            "explicit whole-chain identity and complete Worker configuration input required")
    return outer(args)

if __name__ == "__main__":
    raise SystemExit(main())
