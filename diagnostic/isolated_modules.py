"""Explicit private execution closure; never rewrites the frozen D93 checkout."""
from __future__ import annotations
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys

BASELINE = {"hepta/hia_program_runtime.py":{"bytes":52550,"sha256":"639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca"},"hepta/hia_program_runtime_dispatch.py":{"bytes":23556,"sha256":"e81ed17349ca0e62e3a6d8d08a4ab0eab178d14d513ce93536e70fcf5db01264"},"tests/hia_slot_operations_observer.py":{"bytes":20476,"sha256":"a5dede3ad7d516dac32042effbc515ff6c89296e036c88f80ac922283788d095"},"tests/hia_slot_observer_capture.py":{"bytes":5738,"sha256":"be88912db7a987f1c41b8f4ce44cb10c1d354ec0fc3e36e67571e74f01dd3bbd"}}
CANDIDATE = {"hepta/hia_program_runtime.py":{"bytes":52550,"sha256":"639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca"},"hepta/hia_program_runtime_dispatch.py":{"bytes":31529,"sha256":"4b9f8b19c08f7030b094b150c4c8d0405cfbe4b48a184948a9e4e4da2ff2103c"},"tests/hia_slot_operations_observer.py":{"bytes":20930,"sha256":"bf8c5c059b107ba8e3d32513cf4849bd433d162de5182d873dd143fbadf223d9"},"tests/hia_slot_observer_capture.py":{"bytes":5738,"sha256":"be88912db7a987f1c41b8f4ce44cb10c1d354ec0fc3e36e67571e74f01dd3bbd"}}
MEMBERS = tuple(BASELINE)
HERE = Path(__file__).resolve().parent
RELATION_PIN = {"bytes":20743,"sha256":"46f9835391e18008d9d69788adcae13aacd40b65cf5241a6665d4b548e4bbe82"}

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def read(path, *, with_mode=False):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("execution closure requires a private regular file")
        def stamp(s):
            return s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns
        data = bytearray()
        while True:
            part = os.read(fd, 1 << 20)
            if not part:
                break
            data.extend(part)
        if len(data) != before.st_size or stamp(before) != stamp(os.fstat(fd)) or stamp(before) != stamp(path.lstat()):
            raise ValueError("execution source changed during held-FD read")
        return (bytes(data), stat.S_IMODE(before.st_mode)) if with_mode else bytes(data)
    finally:
        os.close(fd)

def derive(original, row):
    if pin(original) != row["before"]:
        raise ValueError("candidate complete source preimage differs")
    value = original.decode("utf-8")
    for edit in row["edits"]:
        if value.count(edit["before"]) != 1:
            raise ValueError("candidate forward edit is not unique")
        value = value.replace(edit["before"], edit["after"])
    actual = value.encode("utf-8")
    if pin(actual) != row["after"]:
        raise ValueError("candidate complete after pin differs")
    for edit in reversed(row["edits"]):
        if value.count(edit["after"]) != 1:
            raise ValueError("candidate inverse edit is not unique")
        value = value.replace(edit["after"], edit["before"])
    if value.encode("utf-8") != original:
        raise ValueError("candidate full inverse differs")
    return actual

def expected_sources(inventory, arm):
    if arm not in ("baseline", "candidate") or type(inventory) is not dict or len(inventory) != 677:
        raise ValueError("exact complete 677-file diagnostic source domain is required")
    for name, row in inventory.items():
        path = Path(name)
        if (type(name) is not str or path.is_absolute() or path.as_posix() != name
                or any(part in ("", ".", "..") for part in path.parts)
                or type(row) is not dict or set(row) != {"bytes", "sha256"}
                or type(row["bytes"]) is not int or row["bytes"] < 0
                or type(row["sha256"]) is not str or len(row["sha256"]) != 64):
            raise ValueError("complete declared source inventory is malformed")
    if any(inventory.get(name) != value for name,value in BASELINE.items()):
        raise ValueError("complete declared source lacks fixed execution dependencies")
    result = {name: dict(row) for name,row in inventory.items()}
    if arm == "candidate":
        result.update(CANDIDATE)
    return result

def prepare(root, private, arm, inventory):
    root, private = Path(root).resolve(strict=True), Path(private).resolve()
    expected = expected_sources(inventory, arm)
    private.mkdir(mode=0o700, parents=True, exist_ok=False)
    relation_raw = read(HERE / "candidate-edits.json")
    if pin(relation_raw) != RELATION_PIN:
        raise ValueError("explicit candidate relation pin differs")
    relation = json.loads(relation_raw)
    if set(relation["changes"]) != {"hepta/hia_program_runtime_dispatch.py",
                                   "tests/hia_slot_operations_observer.py"}:
        raise ValueError("candidate exact changed set differs")
    modes = {}
    for name in sorted(inventory):
        original, mode = read(root / name, with_mode=True)
        if pin(original) != inventory[name]:
            raise ValueError("complete D93 source preimage differs: " + name)
        actual = original
        if name in relation["changes"]:
            changed = derive(original, relation["changes"][name])
            if read(HERE / "candidate" / name) != changed:
                raise ValueError("candidate packaged file differs from exact reversible edits")
            if arm == "candidate":
                actual = changed
        if pin(actual) != expected[name]:
            raise ValueError("selected executable source pin differs")
        destination = private / name
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with destination.open("xb") as stream:
            stream.write(actual); stream.flush()
            os.fchmod(stream.fileno(), mode); os.fsync(stream.fileno())
        if read(destination) != actual:
            raise ValueError("new private execution source readback differs")
        modes[name] = mode
    result = verify(private, arm, inventory)
    if result["file_modes"] != modes:
        raise ValueError("complete private source modes differ from original capture")
    return result

def verify(private, arm, inventory):
    private = Path(private).resolve(strict=True)
    expected = expected_sources(inventory, arm)
    names = []
    for path in private.rglob("*"):
        stamp = path.lstat()
        if stat.S_ISDIR(stamp.st_mode):
            continue
        if not stat.S_ISREG(stamp.st_mode):
            raise ValueError("private source namespace contains a non-regular entry")
        names.append(path.relative_to(private).as_posix())
    if set(names) != set(expected) or len(names) != len(expected):
        raise ValueError("complete private source namespace differs")
    actual, modes = {}, {}
    for name in sorted(expected):
        raw, mode = read(private / name, with_mode=True)
        actual[name], modes[name] = pin(raw), mode
    if actual != expected:
        raise ValueError("complete selected execution closure changed")
    return {"arm": arm, "private": str(private), "whole_files": actual,
            "file_modes": modes, "complete_declared_source_count":len(actual),
            "unchanged_original_runtime": actual["hepta/hia_program_runtime.py"],
            "only_explicit_three_modules_are_rebound":True,
            "authority_readers_still_read_the_unmodified_D93_checkout":True,
            "full_original_checkout_qualification": False,
            "all_private_source_bytes_bound": True}

def install(private, arm, inventory):
    private = Path(private).resolve(strict=True)
    before = verify(private, arm, inventory)
    names = ("hepta.hia_program_runtime", "hepta.hia_program_runtime_dispatch",
             "tests.hia_slot_operations_observer", "tests.hia_independent_vm")
    if any(name in sys.modules for name in names):
        raise ValueError("explicit VM source closure must precede all relevant imports")
    modules = {}
    for name, relative in zip(names[:3], MEMBERS):
        package, attribute = name.rsplit(".", 1)
        parent = importlib.import_module(package)
        if name in sys.modules or hasattr(parent, attribute):
            raise ValueError("unexpected pre-existing executable module binding")
        path = private / relative
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        setattr(parent, attribute, module)
        spec.loader.exec_module(module)
        if Path(module.__file__).resolve(strict=True) != path:
            raise ValueError("actual imported module does not name private source")
        modules[name] = module
    runtime = modules[names[0]]
    dispatch = modules[names[1]]
    independent = importlib.import_module(names[3]).IndependentMachine
    if dispatch._runtime is not runtime or dispatch._TREES is None or independent.__bases__ != (runtime._Machine,):
        raise ValueError("actual executable module/type graph differs")
    if verify(private, arm, inventory) != before:
        raise ValueError("selected execution source changed while importing")
    return {**before, "module_paths": {name: module.__file__ for name, module in modules.items()},
            "independent_machine": independent.__module__ + "." + independent.__qualname__,
            "original_runtime_methods_retained": True}
