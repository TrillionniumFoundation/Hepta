"""Fixed Linux operator helper for a pinned original-owner release journal.

Invoke with Python -I -S -B. The caller pins this entry before execution; this
entry also compares its executing top-level code with the captured entry bytes.
All seven dependent modules are captured before any of them are executed.
Neither tool parameters nor inherited Python search paths select implementation.
"""
from __future__ import annotations
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import stat
import struct
import sys
import time
import types

_ENTRY_CODE = sys._getframe().f_code
CONFIG_SCHEMA = "hepta.hia.installed-release-ledger-helper-config.v1"
CONFIG_FIELDS = {"schema", "subject", "policy_image", "policy_source", "helper",
                 "authority_sha256", "journal_root", "modules"}
MODULES = (
    "hepta.hia_loaded_source",
    "hepta.hia_native_admission_io",
    "hepta.hia_json_preflight_native",
    "hepta.hia_installed_release_ledger_protocol",
    "hepta.hia_installed_release_ledger_native",
    "hepta.hia_installed_release_journal",
    "hepta.hia_installed_release_helper_ops",
)
MAX_INPUT_BYTES = 4096
DEADLINE_SECONDS = 15


def _wire(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def _json(raw):
    def pairs(items):
        value = {}
        for name, item in items:
            if name in value:
                raise ValueError("duplicate private helper field")
            value[name] = item
        return value
    def invalid(_):
        raise ValueError("non-finite private helper number")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def _pin(value):
    if (type(value) is not str or len(value) != 64
            or any(c not in "0123456789abcdef" for c in value)):
        raise ValueError("complete lowercase SHA256 pin required")


def _path(value):
    if (type(value) is not str or not value.startswith("/") or value == "/"
            or len(os.fsencode(value)) > 4095 or "\0" in value
            or any(part in ("", ".", "..") for part in value.split("/")[1:])):
        raise ValueError("canonical absolute operator locator required")
    return value


def _stamp(value):
    return (value.st_dev, value.st_ino, value.st_uid, value.st_gid, value.st_mode,
            value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def _open(path):
    parts = _path(path).split("/")[1:]
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                            | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = child
        return os.open(parts[-1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
                       | os.O_CLOEXEC, dir_fd=fd)
    finally:
        os.close(fd)


class Capture:
    def __init__(self, row, bound, deadline):
        if type(row) is not dict or set(row) != {"path", "sha256"}:
            raise ValueError("closed pinned file row required")
        self.path = _path(row["path"])
        _pin(row["sha256"])
        self.expected = row["sha256"]
        self.bound, self.deadline = bound, deadline
        self.fd = _open(self.path)
        try:
            self.stat = os.fstat(self.fd)
            self.raw = self._read(self.fd)
            if sha256(self.raw).hexdigest() != self.expected:
                raise ValueError("captured private helper input differs from its fixed pin")
        except BaseException:
            os.close(self.fd)
            self.fd = None
            raise

    def _read(self, fd):
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid not in (0, os.geteuid())
                or before.st_nlink != 1 or before.st_mode & 0o022
                or not 0 < before.st_size <= self.bound):
            raise ValueError("owned bounded ordinary input required")
        chunks, at = [], 0
        while at < before.st_size:
            if time.monotonic() >= self.deadline:
                raise TimeoutError("original private helper capture deadline")
            raw = os.pread(fd, min(65536, before.st_size - at), at)
            if not raw:
                raise ValueError("truncated private helper input")
            chunks.append(raw)
            at += len(raw)
        if os.pread(fd, 1, at) or _stamp(os.fstat(fd)) != _stamp(before):
            raise ValueError("private helper input changed during capture")
        return b"".join(chunks)

    def check(self):
        if _stamp(os.fstat(self.fd)) != _stamp(self.stat) or self._read(self.fd) != self.raw:
            raise ValueError("held private input descriptor changed")
        current = _open(self.path)
        try:
            if _stamp(os.fstat(current)) != _stamp(self.stat) or self._read(current) != self.raw:
                raise ValueError("original private input locator changed")
        finally:
            os.close(current)

    def __enter__(self):
        return self

    def __exit__(self, *error):
        fd, self.fd = self.fd, None
        if fd is not None:
            os.close(fd)


def _code(code):
    fields = ("co_argcount", "co_posonlyargcount", "co_kwonlyargcount", "co_nlocals",
              "co_stacksize", "co_flags", "co_code", "co_names", "co_varnames",
              "co_freevars", "co_cellvars", "co_name", "co_qualname", "co_filename",
              "co_firstlineno", "co_linetable", "co_exceptiontable")
    def item(value):
        if type(value) is types.CodeType:
            return ("code", _code(value))
        if type(value) in (tuple, frozenset):
            values = tuple(item(x) for x in value)
            return (type(value).__name__, tuple(sorted(values, key=repr))
                    if type(value) is frozenset else values)
        if type(value) is float:
            return ("float", struct.pack("!d", value))
        if type(value) is complex:
            return ("complex", struct.pack("!dd", value.real, value.imag))
        return (type(value).__name__, value)
    return tuple(getattr(code, field) for field in fields), tuple(item(x) for x in code.co_consts)


def _subject(raw):
    value = _json(raw)
    fields = {"schema", "profile", "selection_kind", "collection", "worker", "identity",
              "artifact_roots", "profile_overrides", "installation_receipt",
              "native_read_only_observations"}
    if (type(value) is not dict or set(value) != fields or _wire(value) != raw
            or value["schema"] != "hepta.hia.worker-release-subject.v1"
            or value["profile"] != "linux-x86_64-native-worker-operator-snapshot-v1"
            or value["selection_kind"] != "operator-pinned-manifest-v1"):
        raise ValueError("original canonical installed Worker subject required")
    # The operator preparation owns installation/collection validation. This
    # helper consumes that exact whole subject, never an uploaded approximation.
    for identity in (value["collection"]["sha256"], value["worker"]["inventory_sha256"]):
        _pin(identity)
        if identity == "0" * 64:
            raise ValueError("nonzero installed subject authority required")
    if sha256(_wire(value["worker"]["inventory"])).hexdigest() != value["worker"]["inventory_sha256"]:
        raise ValueError("complete Worker inventory binding differs")
    return value


def run(config_path, config_sha256, request_raw, *, initialize_offline=False):
    if (sys.platform != "linux" or platform.machine() != "x86_64"
            or not sys.flags.isolated or not sys.flags.no_site
            or not sys.dont_write_bytecode):
        raise ValueError("fixed Linux x86-64 Python -I -S -B helper required")
    _pin(config_sha256)
    deadline = time.monotonic() + DEADLINE_SECONDS
    with ExitStack() as stack:
        captures = []
        def capture(row, limit):
            value = stack.enter_context(Capture(row, limit, deadline))
            captures.append(value)
            return value
        config_input = capture({"path": config_path, "sha256": config_sha256}, 65536)
        config = _json(config_input.raw)
        if (type(config) is not dict or set(config) != CONFIG_FIELDS
                or config["schema"] != CONFIG_SCHEMA or _wire(config) != config_input.raw
                or type(config["modules"]) is not dict or set(config["modules"]) != set(MODULES)):
            raise ValueError("closed canonical fixed helper configuration required")
        _path(config["journal_root"])
        _pin(config["authority_sha256"])
        if config["authority_sha256"] == "0" * 64:
            raise ValueError("nonzero private operator authority required")
        entry = capture(config["helper"], 1 << 20)
        expected_code = compile(entry.raw, _ENTRY_CODE.co_filename, "exec",
                                dont_inherit=True, optimize=sys.flags.optimize)
        if _code(_ENTRY_CODE) != _code(expected_code):
            raise ValueError("executing helper entry differs from captured pinned source")
        subject = capture(config["subject"], 1 << 20)
        _subject(subject.raw)
        image = capture(config["policy_image"], 1 << 20)
        capture(config["policy_source"], 1 << 20)
        modules = {name: capture(config["modules"][name], 1 << 20) for name in MODULES}
        for name, value in modules.items():
            if Path(value.path).name != name.rsplit(".", 1)[1] + ".py":
                raise ValueError("fixed module filename differs")
        if "hepta" in sys.modules or any(name.startswith("hepta.") for name in sys.modules):
            raise ValueError("private helper requires a fresh unloaded package")
        package = types.ModuleType("hepta")
        package.__path__ = []
        package.__package__ = "hepta"
        sys.modules["hepta"] = package
        loaded = {}
        def guard():
            if time.monotonic() >= deadline:
                raise TimeoutError("original private helper deadline")
            for value in captures:
                value.check()
            if sys.modules.get("hepta") is not package or package.__path__ != []:
                raise ValueError("private captured package changed")
            for name, module in loaded.items():
                if sys.modules.get(name) is not module or module.__file__ != modules[name].path:
                    raise ValueError("captured module identity changed")
        for name in MODULES:
            guard()
            module = types.ModuleType(name)
            module.__file__ = modules[name].path
            module.__package__ = "hepta"
            sys.modules[name] = module
            setattr(package, name.rsplit(".", 1)[1], module)
            loaded[name] = module
            exec(compile(modules[name].raw, modules[name].path, "exec",
                         dont_inherit=True, optimize=sys.flags.optimize), module.__dict__)
        guard()
        operations = loaded[MODULES[-1]]
        if initialize_offline:
            if request_raw:
                raise ValueError("offline initialization accepts no request body")
            owner = None
        else:
            if type(request_raw) is not bytes or not 0 < len(request_raw) <= MAX_INPUT_BYTES:
                raise ValueError("bounded original-owner request required")
            owner = operations.request(_json(request_raw), config["subject"]["sha256"])
        result = operations.operate(config, subject.raw, image.raw, owner, guard,
                                    initialize_offline=initialize_offline)
        guard()
        result.update(config_sha256=config_sha256, helper_sha256=entry.expected,
                      policy_image_sha256=image.expected,
                      policy_source_sha256=config["policy_source"]["sha256"],
                      module_sha256={name: value.expected for name, value in modules.items()},
                      captured_sources_rechecked=True, native_policy=True,
                      private_helper_deadline_seconds=DEADLINE_SECONDS)
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--config", required=True)
    parser.add_argument("--config-sha256", required=True)
    parser.add_argument("--initialize-offline", action="store_true")
    args = parser.parse_args(argv)
    raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
    try:
        result = run(args.config, args.config_sha256, raw,
                     initialize_offline=args.initialize_offline)
    except Exception as error:
        refusal = {"schema": "hepta.hia.installed-release-ledger-helper-error.v1",
                   "error_type": type(error).__name__, "message": str(error)[:512],
                   "process_launch_authorized": False,
                   "installed_release_deletion_authorized": False,
                   "automatic_recovery": False}
        sys.stderr.buffer.write(_wire(refusal))
        return 2
    sys.stdout.buffer.write(_wire(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
