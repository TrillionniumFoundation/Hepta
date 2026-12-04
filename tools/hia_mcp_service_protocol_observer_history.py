"""Preserve the complete frozen protocol observers and correct one proven BOM expectation.

The fixed reference executable emits both init and ping for this exact request.
The original observer remains unchanged. Its contradictory verdict is retained;
the explicit successor still compares every original input and full response.
"""
from hashlib import sha256
from pathlib import Path
import os
import stat
import types

ORIGINALS = {
    "qualifier": ("tools/qualify_hia_mcp_service_protocol.py", 14462, "058266f4e6bde42896febc93bdb6aeccd232f3927e0821985f80437007425564"),
    "reader": ("tools/read_hia_mcp_service_protocol.py", 4003, "8313f775e0ed010561a4ed815dd6ee852c6709b7a5584ce8dabc6be2a1a1c706"),
}
REFERENCE_SHA256 = "beb253af13ab729bd8c25c96f2d4b80a2c931c905ad33559ef8997f4cabf43c7"
BOM_NAME = "initial-utf8-bom-negotiation-refused"
BOM_EVIDENCE = "tests/fixtures/hia_mcp_bom_observer_reference_v1.json"
BOM_EVIDENCE_PIN = {'bytes': 4722, 'sha256': '7b25310cd2fb3e36113516b6d9ef69a6a209584d8a38a0daa95e0a287cb01c93'}
BOM_BEFORE = rb"    yield 'initial-utf8-bom-negotiation-refused', b'\xef\xbb\xbf' + prefix + ping, ['init']"
BOM_AFTER = BOM_BEFORE.replace(b"['init']", b"['init', 'ping']")
QUALIFIER_EDITS = (
    (BOM_BEFORE, BOM_AFTER),
    (b"report = {'schema': 'HIA_MCP_SERVICE_PROTOCOL_V1', 'phase': 'running',",
     b"report = {'schema': 'HIA_MCP_SERVICE_PROTOCOL_V2', 'observer_profile': _OBSERVER_PROFILE, 'phase': 'running',"),
    (b"        report.update(phase='completed', passed=all(row['passed'] for row in rows),",
     b"        _HISTORY_VERIFY()\n        report.update(phase='completed', observer_source_unchanged=True, passed=all(row['passed'] for row in rows),"),
)
READER_EDITS = (
    (b"from tools.qualify_hia_mcp_service_protocol import (",
     b"from tools.qualify_hia_mcp_service_protocol_current import ("),
    (b"    assert status['phase'] == 'completed'",
     b"    assert status['phase'] == 'completed'\n    assert status['observer_profile'] == _EXPECTED_EXECUTION_PROFILE\n    assert status['observer_source_unchanged'] is True"),
    (b"report = {'schema': 'hepta.hia.mcp-protocol-independent-readback.v1',",
     b"report = {'schema': 'hepta.hia.mcp-protocol-independent-readback.v2', 'observer_profile': _OBSERVER_PROFILE,"),
    (b"    with args.output.open('x') as output:",
     b"    _HISTORY_VERIFY()\n    with args.output.open('x') as output:"),
)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def checked_original(kind, raw):
    if kind not in ORIGINALS or type(raw) is not bytes:
        raise ValueError("unknown protocol observer source domain")
    _, size, digest = ORIGINALS[kind]
    if pin(raw) != {"bytes": size, "sha256": digest}:
        raise ValueError("complete frozen protocol observer source differs")
    return raw

def edits(kind):
    if kind == "qualifier":
        return QUALIFIER_EDITS
    if kind == "reader":
        return READER_EDITS
    raise ValueError("unknown protocol observer source domain")

def successor_source(kind, raw):
    checked_original(kind, raw)
    current = raw
    for before, after in edits(kind):
        if current.count(before) != 1 or after in current:
            raise ValueError("protocol observer successor anchor differs")
        current = current.replace(before, after, 1)
    if original_source(kind, current) != raw:
        raise ValueError("complete protocol observer inverse differs")
    return current

def original_source(kind, raw):
    if type(raw) is not bytes:
        raise ValueError("protocol observer source is not bytes")
    original = raw
    for before, after in reversed(edits(kind)):
        if original.count(after) != 1:
            raise ValueError("protocol observer inverse anchor differs")
        original = original.replace(after, before, 1)
    return checked_original(kind, original)

def stamp(value):
    return tuple(getattr(value, key) for key in (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
        "st_size", "st_mtime_ns", "st_ctime_ns"))

def capture(path):
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError("observer source must be a single regular file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        opened = os.fstat(fd)
        with os.fdopen(os.dup(fd), "rb") as stream:
            raw = stream.read()
        if not stamp(before) == stamp(opened) == stamp(os.fstat(fd)) == stamp(path.lstat()):
            raise ValueError("observer source changed during capture")
    finally:
        os.close(fd)
    return raw, stamp(before)

def verify_capture(captures):
    for path, observed in captures.items():
        if capture(path) != observed:
            raise ValueError("observer source changed after capture")

def load_current(kind, wrapper, *, expected_execution=None):
    wrapper = Path(wrapper).resolve(strict=True)
    root = wrapper.parents[1]
    original_path = root / ORIGINALS[kind][0]
    paths = (original_path, wrapper, Path(__file__).resolve(), root / BOM_EVIDENCE)
    captures = {path: capture(path) for path in paths}
    original = captures[original_path][0]
    evidence = captures[root / BOM_EVIDENCE][0]
    if pin(evidence) != BOM_EVIDENCE_PIN:
        raise ValueError("complete fixed-reference BOM evidence differs")
    executed = successor_source(kind, original)
    profile = {
        "schema": "hepta.hia.mcp-bom-observer-successor.v2",
        "kind": kind, "original": pin(original), "executed_source": pin(executed),
        "wrapper": pin(captures[wrapper][0]),
        "source_history": pin(captures[Path(__file__).resolve()][0]),
        "reference_sha256": REFERENCE_SHA256, "bom_reference_evidence": pin(evidence),
        "case": BOM_NAME, "original_expected_ids": ["init"],
        "current_expected_ids": ["init", "ping"],
        "all_original_request_bytes_and_comparisons_retained": True,
        "original_observer_result_reclassified": False,
    }
    module = types.ModuleType("_hia_mcp_protocol_current_" + kind)
    module.__file__ = str(wrapper)
    module._OBSERVER_PROFILE = profile
    module._HISTORY_VERIFY = lambda: verify_capture(captures)
    module._EXPECTED_EXECUTION_PROFILE = expected_execution
    exec(compile(executed, str(wrapper) + ".source-successor", "exec"), module.__dict__)
    verify_capture(captures)
    module.OBSERVER_PROFILE = profile
    return module
