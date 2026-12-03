"""Exact source predecessors across the public native default switch.

The reference tests retain their historical bodies and budgets. This reader
restores complete 4db6007 source bytes, checks forward replay, and rereads every
physical input. It grants no installed native product qualification.
"""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "tests/hia_native_default_source_history.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
FIXTURE = "tests/fixtures/hia_native_default_source_predecessors.json"
FIXTURE_SHA256 = "ff8981475efd85f0863a032a491831de689dc1c31237ad241fd4f4051b5c0184"
BASE_COMMIT = "4db6007fd56edd8645c5b6b0de01dedf7b7b5920"
HELPER = "tests/hia_reference_profile_history.py"
HELPER_PIN = {"bytes": 2472, "sha256": "afd75b65a9ebaacc2c2cef918d43445b42829b66cdbce11b2c5a16e8e982d9e3"}
HOST_LAYER = "tests/hia_native_default_host_binding_history.py"
HOST_LAYER_PIN = {'bytes': 4147, 'sha256': 'ffb9fbab06d33f90235972315bc162e846f8c1b2603ceb3a1a80cb9d60278421'}
REFERENCE_LAYER = "tests/hia_reference_profile_current_bindings.py"
REFERENCE_LAYER_PIN = {'bytes': 10336, 'sha256': 'ce3c78e48e7c6f1d4dab1b9f7373c2685fc659c264c0bc3902da7b58c7ff7a83'}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("default source history needs immutable bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def default_layer(root, name, data, *, take=Path.read_bytes):
    """Select an explicit history value without replacing a physical read."""
    if name == "tests/test_hia_reference_profile_history.py":
        root = Path(root)
        helper = take(root / REFERENCE_LAYER)
        if pin(helper) != REFERENCE_LAYER_PIN:
            raise ValueError("default source reference-binding helper differs")
        from tests import hia_reference_profile_current_bindings as reference
        if (helper != reference.EXECUTED_SOURCE
                or Path(reference.__file__).absolute() != (root / REFERENCE_LAYER).absolute()):
            raise ValueError("default source imported another reference-binding helper")
        try:
            return reference.original_test_source(root, data, take=take)
        finally:
            if take(root / REFERENCE_LAYER) != helper:
                raise ValueError("default source reference-binding helper changed at terminal readback")
    if name != "tools/hia_wheel_backend.py":
        return data
    root = Path(root)
    helper = take(root / HOST_LAYER)
    if pin(helper) != HOST_LAYER_PIN:
        raise ValueError("default source host-binding helper differs")
    from tests import hia_native_default_host_binding_history as layer
    if (helper != layer.EXECUTED_SOURCE
            or Path(layer.__file__).absolute() != (root / HOST_LAYER).absolute()):
        raise ValueError("default source host-binding helper differs")
    try:
        if pin(data) == layer.PRIOR:
            if take(root / name) != data:
                raise ValueError("default source history is not its physical predecessor")
            return data
        return layer.default_source(root, data, take=take)
    finally:
        if take(root / HOST_LAYER) != helper:
            raise ValueError("default source host-binding helper changed at terminal readback")


def predecessor(root, name, data, *, take=Path.read_bytes):
    from tests import hia_reference_profile_history as history
    root = Path(root)
    if (type(name) is not str or not name or str(PurePosixPath(name)) != name
            or PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts):
        raise ValueError("default source history path escaped")
    pin(data)
    captured = {}
    def capture(relative):
        raw = take(root / relative)
        pin(raw)
        if relative in captured and captured[relative] != raw:
            raise ValueError("default source history input changed between captures")
        captured[relative] = raw
        return raw
    if capture(name) != data:
        raise ValueError("default source history data is not its physical capture")
    try:
        if capture(SOURCE) != EXECUTED_SOURCE:
            raise ValueError("default source history reader is not its executed bytes")
        helper, authority = capture(HELPER), capture(FIXTURE)
        if (pin(helper) != HELPER_PIN or Path(history.__file__).read_bytes() != helper
                or sha256(authority).hexdigest() != FIXTURE_SHA256):
            raise ValueError("default source history authority changed")
        records = json.loads(authority)
        if (records.get("schema") != "hepta.hia.native-default-source-predecessors.v1"
                or records.get("base_commit") != BASE_COMMIT
                or type(records.get("files")) is not dict):
            raise ValueError("default source history complete domain differs")
        if name not in records["files"]:
            return data
        record = records["files"][name]
        if pin(data) == record["original"]:
            return data
        current = default_layer(root, name, data,
                                take=lambda path: capture(path.relative_to(root).as_posix()))
        return history.restore(current, record)
    finally:
        for relative, expected in tuple(captured.items()):
            if capture(relative) != expected:
                raise ValueError("default source history input changed at terminal readback")
