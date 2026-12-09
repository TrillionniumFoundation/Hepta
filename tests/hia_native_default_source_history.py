"""Exact source predecessors across the public native default switch.

The reference tests retain their historical bodies and budgets. This reader
restores complete 4db6007 source bytes, checks forward replay, and rereads every
physical input. It grants no installed native product qualification.
"""
from hashlib import sha256
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "tests/hia_native_default_source_history.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
FIXTURE = "tests/fixtures/hia_distribution_fixture_mode_successor.json"
FIXTURE_SHA256 = "ad7d20c16f629527a78209b48551368f84d701427dc4b055af7615584c826699"
BASE_COMMIT = "4db6007fd56edd8645c5b6b0de01dedf7b7b5920"
HELPER = "tests/hia_reference_profile_history.py"
HELPER_PIN = {"bytes": 2472, "sha256": "afd75b65a9ebaacc2c2cef918d43445b42829b66cdbce11b2c5a16e8e982d9e3"}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("default source history needs immutable bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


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
        from tests import hia_distribution_fixture_mode_history as modes
        records = modes.records(root, take=lambda path: capture(path.relative_to(root).as_posix()))
        from tools.hia_cli_assembly_source_history import predecessor as assembly_predecessor
        projected = assembly_predecessor(root, name, data,
            take=lambda path: capture(path.relative_to(root).as_posix()))
        if name not in records:
            return projected
        record = records[name]
        if pin(projected) == record["original"]:
            return projected
        return history.restore(projected, record)
    finally:
        for relative, expected in tuple(captured.items()):
            if capture(relative) != expected:
                raise ValueError("default source history input changed at terminal readback")
