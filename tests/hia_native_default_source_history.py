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
FIXTURE_SHA256 = "25111c5e0ba35e51851b93b124579921a38744df1003daf9c1805bd5571bf311"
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
    from hepta.hia_current_checker_sources import read_source_record
    captured = {}
    physical = {}
    def capture(relative):
        raw = take(root / relative)
        pin(raw)
        pair = read_source_record(root / relative)
        if raw != pair[0] or (relative in physical and physical[relative] != pair):
            raise ValueError("default source history input is not its unchanged physical source")
        physical[relative] = pair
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
            if name in ('tests/test_hia_agent_installed_resources.py',
                        'tests/test_hia_execution_budget_native.py'):
                from tests import hia_native_distribution_source_fixture as current
                return current.reviewed_reference_successor(root, name, data,
                    take=lambda path: capture(path.relative_to(root).as_posix()))
            return data
        record = records["files"][name]
        if pin(data) == record["original"]:
            return data
        if pin(data) != record["current"]:
            from tests import hia_native_distribution_source_fixture as current
            reader = current.SOURCE.relative_to(current.ROOT).as_posix()
            if capture(reader) != current.EXECUTED_SOURCE[0]:
                raise ValueError("current distribution source reader changed")
            data = current.reviewed_current_source(name, data)
        return history.restore(data, record)
    finally:
        for relative, expected in tuple(captured.items()):
            if capture(relative) != expected:
                raise ValueError("default source history input changed at terminal readback")
        # All callbacks have returned; finish with ordinary physical reads.
        for relative, expected in tuple(physical.items()):
            if read_source_record(root / relative) != expected:
                raise ValueError("default source history input changed after its final callback")
