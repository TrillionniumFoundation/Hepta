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
CANDIDATE = {"hepta/hia_program_runtime.py":{"bytes":52550,"sha256":"639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca"},"hepta/hia_program_runtime_dispatch.py":{"bytes":25154,"sha256":"fa439cf4bb3c0b6970ea6a90ebe5441d21ab7c8637bddcf5df5c7b5c2e65e7c3"},"tests/hia_slot_operations_observer.py":{"bytes":20930,"sha256":"bf8c5c059b107ba8e3d32513cf4849bd433d162de5182d873dd143fbadf223d9"},"tests/hia_slot_observer_capture.py":{"bytes":5738,"sha256":"be88912db7a987f1c41b8f4ce44cb10c1d354ec0fc3e36e67571e74f01dd3bbd"}}
MEMBERS = tuple(BASELINE)
HERE = Path(__file__).resolve().parent
RELATION_PIN = {"bytes":7701,"sha256":"9547707ca7d742032e4c1caaeb2479d342bf1689fa81a07facab0f06f6cd3d03"}

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def read(path):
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
        return bytes(data)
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

def prepare(root, private, arm):
    if arm not in ("baseline", "candidate"):
        raise ValueError("unknown explicit VM arm")
    root, private = Path(root).resolve(strict=True), Path(private).resolve()
    private.mkdir(mode=0o700, parents=True, exist_ok=False)
    relation_raw = read(HERE / "candidate-edits.json")
    if pin(relation_raw) != RELATION_PIN:
        raise ValueError("explicit candidate relation pin differs")
    relation = json.loads(relation_raw)
    if set(relation["changes"]) != {"hepta/hia_program_runtime_dispatch.py",
                                   "tests/hia_slot_operations_observer.py"}:
        raise ValueError("candidate exact changed set differs")
    expected = BASELINE if arm == "baseline" else CANDIDATE
    for name in MEMBERS:
        original = read(root / name)
        if pin(original) != BASELINE[name]:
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
            stream.write(actual); stream.flush(); os.fsync(stream.fileno())
        if read(destination) != actual:
            raise ValueError("new private execution source readback differs")
    return verify(private, arm)

def verify(private, arm):
    private = Path(private).resolve(strict=True)
    expected = BASELINE if arm == "baseline" else CANDIDATE
    actual = {name: pin(read(private / name)) for name in MEMBERS}
    if actual != expected:
        raise ValueError("complete selected execution closure changed")
    return {"arm": arm, "private": str(private), "whole_files": actual,
            "unchanged_original_runtime": actual["hepta/hia_program_runtime.py"],
            "full_original_checkout_qualification": False,
            "all_private_source_bytes_bound": True}

def install(private, arm):
    private = Path(private).resolve(strict=True)
    before = verify(private, arm)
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
    if verify(private, arm) != before:
        raise ValueError("selected execution source changed while importing")
    return {**before, "module_paths": {name: module.__file__ for name, module in modules.items()},
            "independent_machine": independent.__module__ + "." + independent.__qualname__,
            "original_runtime_methods_retained": True}
