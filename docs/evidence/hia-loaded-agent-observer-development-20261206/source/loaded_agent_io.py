"""Bounded file custody for the independent loaded-Agent observer."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import types

from loaded_agent_artifacts import canonical, pin, require, same, strict

RUNTIME = "a6d0d40b9d43f5c36d51ee63245531f6aa5ef41e"
HEPTA = "e108c77b530e675364b7f11319d86b83ade7bfec"
OBSERVER_SHA256 = "52ae562dc91197d2a7444c220b6a3c067afe88bbc116257927a47d5e9e38c01d"
HELPERS = {"HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST": "safe-core-x64-decode",
           "HEPTA_HIA_CNF_MANIFEST": "cnf"}
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")


def absolute(value):
    require(type(value) is str and value.startswith("/") and "\0" not in value,
            "an explicit absolute path is required")
    parts = value.split("/")[1:]
    require(parts and all(part not in ("", ".", "..") for part in parts),
            "ambiguous absolute path")
    return Path(value)


def metadata(info):
    return {key: getattr(info, key) for key in FIELDS}


def read_file(value, maximum=8 << 20, *, mode=None, empty=False):
    path = absolute(str(value))
    require(type(maximum) is int and maximum > 0, "invalid file bound")
    directory_flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_DIRECTORY
    parent = os.open("/", directory_flags)
    descriptor = None
    try:
        for component in path.parts[1:-1]:
            child = os.open(component, directory_flags, dir_fd=parent)
            os.close(parent)
            parent = child
        descriptor = os.open(path.name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=parent)
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and (0 if empty else 1) <= before.st_size <= maximum,
                "file is not an ordinary single-link bounded input: " + str(path))
        if mode is not None:
            require(stat.S_IMODE(before.st_mode) == mode, "input mode changed")
        chunks, count = [], 0
        while count <= maximum:
            block = os.read(descriptor, min(65536, maximum + 1 - count))
            if not block:
                break
            chunks.append(block)
            count += len(block)
        raw = b"".join(chunks)
        after = os.fstat(descriptor)
        current = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        current_path = os.stat(path, follow_symlinks=False)
        require(len(raw) == before.st_size and metadata(before) == metadata(after)
                == metadata(current) == metadata(current_path),
                "input changed during descriptor capture: " + str(path))
        require(path.resolve(strict=True) == path, "input path gained an alias")
        return raw, metadata(before)
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(parent)


class Capture:
    def __init__(self):
        self.rows = {}

    def keep(self, path, maximum=8 << 20, *, expected=None, mode=None, empty=False):
        path = absolute(str(path))
        raw, identity = read_file(path, maximum, mode=mode, empty=empty)
        if expected is not None:
            require(same(pin(raw), expected), "input bytes differ from their explicit pin: " + str(path))
        row = {"identity": identity, "pin": pin(raw), "maximum": maximum,
               "mode": mode, "empty": empty}
        key = str(path)
        require(key not in self.rows or same(self.rows[key], row), "captured input changed: " + key)
        self.rows[key] = row
        return raw

    def unchanged(self):
        for path, row in tuple(self.rows.items()):
            self.keep(path, row["maximum"], expected=row["pin"], mode=row["mode"], empty=row["empty"])


def write_bytes(path, raw):
    path = absolute(str(path))
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    require(read_file(path, max(1, len(raw)), empty=not raw)[0] == raw, "published bytes changed")
    return {"path": str(path), **pin(raw)}


def write_json(path, value):
    return write_bytes(path, canonical(value) + b"\n")


def pinned_module(path, digest, name, capture):
    raw = capture.keep(path, 4 << 20)
    require(sha256(raw).hexdigest() == digest, "executing observer module pin changed")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    return module


def source_modules(config, output, capture):
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode is True,
            "independent execution requires Python -I -B")
    source, runtime = absolute(config["source"]), absolute(config["runtime"])
    require(source.resolve(strict=True) == source and runtime.resolve(strict=True) == runtime,
            "source root is aliased")
    observer = pinned_module(absolute(config["observer"]), OBSERVER_SHA256,
                             "loaded_original_platform_observer", capture)
    common = observer.load_runtime(runtime, "hia_native_helper_mcp_integration.py", RUNTIME)
    actual = {"runtime": common.source_identity(runtime, RUNTIME),
              "hepta": common.source_identity(source, HEPTA)}
    require(same(actual, config["sources"]), "current complete source identities changed")
    imports = common.prepare_source_imports([source, runtime], output / "import-cache")
    sys.path.insert(0, str(source))
    return observer, common, source, runtime, imports


def require_owned_success(result):
    require(type(result) is dict and result.get("status") == "exited"
            and type(result.get("returncode")) is int and result["returncode"] == 0
            and result.get("cleanup_confirmed") is True and result.get("leader_reaped") is True
            and result.get("streams_complete") is True and result.get("ownership_uncertain") is False,
            "original child did not finish with a confirmed zero-exit owner")
