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
FIXTURE_SHA256 = "2056fba68a1dec35fa2e58b83f692c60b47c129e7e9339c20bcdaa672d90c6df"
BASE_COMMIT = "4db6007fd56edd8645c5b6b0de01dedf7b7b5920"
HELPER = "tests/hia_reference_profile_history.py"
HELPER_PIN = {"bytes": 2472, "sha256": "afd75b65a9ebaacc2c2cef918d43445b42829b66cdbce11b2c5a16e8e982d9e3"}
PREVIOUS_FIXTURE_SHA256 = "ff8981475efd85f0863a032a491831de689dc1c31237ad241fd4f4051b5c0184"
CONTINUATION_PATH = "tools/hia_wheel_backend.py"
PACKAGING_HELPER = "tools/hia_current_source_generation.py"
PACKAGING_HELPER_PIN = {'bytes': 202854, 'sha256': '2a162a5b9bfe1cc2b0a4a31bbf98c01cd4ca8f61496167a0a922a3d3d6f1bd4b'}
CALLER_PREDECESSORS = {
    "tests/test_hia_agent_installed_resources.py": {
        "bytes": 74769, "sha256": "03ef282856ab2f587a120a4b7e38e55c78c5f74d29dcd3a37716cdf54f8b09da"},
    "tests/test_hia_execution_budget_native.py": {
        "bytes": 56700, "sha256": "0e78c223a6b905a13497db0090405e81b42d99f75ec321f92c491e4e362b6d36"},
}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("default source history needs immutable bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _continuation(records):
    """Retain the original whole authority and the actual host-binding edge."""
    record = records["files"][CONTINUATION_PATH]
    step = record.get("continuation")
    if (type(step) is not dict
            or set(step) != {"schema", "predecessor_commit", "successor_commit",
                             "previous_record", "transition"}
            or step["schema"] != "hepta.hia.native-default-source-continuation.v1"
            or step["predecessor_commit"] != "507e8e30e7842fd71f93a18fa8eefe8c082564f0"
            or step["successor_commit"] != "c01c5d583bf596c110c0d53e2de5d38fe729105a"):
        raise ValueError("default source continuation has another historical domain")
    previous, transition = step["previous_record"], step["transition"]
    if (type(previous) is not dict or type(transition) is not dict
            or set(previous) != {"original", "current", "splices"}
            or set(transition) != {"original", "current", "splices"}
            or previous.get("original") != record["original"]
            or transition.get("original") != previous.get("current")
            or transition.get("current") != record["current"]):
        raise ValueError("default source continuation does not join its complete predecessors")
    original_authority = {**records, "files": {**records["files"],
                                               CONTINUATION_PATH: previous}}
    original_raw = (json.dumps(original_authority, indent=2, sort_keys=True) + "\n").encode()
    if sha256(original_raw).hexdigest() != PREVIOUS_FIXTURE_SHA256:
        raise ValueError("the complete original default source authority differs")
    return previous, transition


def _caller_predecessor(root, name, data, capture):
    """Compose the retained caller histories before the unchanged reference edge."""
    expected = CALLER_PREDECESSORS.get(name)
    if expected is None or pin(data) == expected:
        return data
    def take(path):
        return capture(str(path.relative_to(root)))
    if name == "tests/test_hia_agent_installed_resources.py":
        from tests import hia_installed_resource_history as history
        helper = capture("tests/hia_installed_resource_history.py")
        if (pin(helper) != {"bytes": 20746, "sha256": "3b2b829b58f206a74ba1aa010c5349c3d7610a3d63a8b8473a277a91a652be3e"}
                or Path(history.__file__).read_bytes() != helper):
            raise ValueError("default source imported another installed-resource reader")
        from types import SimpleNamespace
        from tools import hia_current_source_generation as packaging
        packaging_raw = capture(PACKAGING_HELPER)
        if (pin(packaging_raw) != PACKAGING_HELPER_PIN
                or Path(packaging.__file__).read_bytes() != packaging_raw):
            raise ValueError("default source imported another packaging-history reader")
        current, _ = packaging._resource_packaging_source_predecessor(
            SimpleNamespace(root=root, capture=take), data)
        def current_take(path):
            physical = take(path)
            if path.relative_to(root).as_posix() == name:
                if physical != data:
                    raise ValueError("default source physical packaging caller changed")
                return current
            return physical
        projected = history.current_predecessor(name, current, root=root, take=current_take)
    else:
        from tools import hia_caller_view_source_history as history
        helper = capture("tools/hia_caller_view_source_history.py")
        if (pin(helper) != {"bytes": 12966, "sha256": "b3d3046167f13d7a5a61e07c64b7159f2c670beabf4ef5141e1997f087da59e5"}
                or Path(history.__file__).read_bytes() != helper):
            raise ValueError("default source imported another caller-view reader")
        state = None
        try:
            values, state = history.prepare(root, {name: data}, take=take)
            if state is None:
                raise ValueError("default source caller-view relation is absent")
            projected = values[name]
        finally:
            history.verify_unchanged(state)
    if pin(projected) != expected:
        raise ValueError("default source caller did not reach its complete reference predecessor")
    return projected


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
        previous, transition = _continuation(records)
        if name not in records["files"]:
            return _caller_predecessor(root, name, data, capture)
        record = records["files"][name]
        if pin(data) == record["original"]:
            return data
        restored = history.restore(data, record)
        if name == CONTINUATION_PATH:
            intermediate = history.restore(data, transition)
            if history.restore(intermediate, previous) != restored:
                raise ValueError("default source direct and continued predecessors differ")
        return restored
    finally:
        for relative, expected in tuple(captured.items()):
            if capture(relative) != expected:
                raise ValueError("default source history input changed at terminal readback")
