"""Check the three current catalog schema sources without writing or executing them."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_native_helpers import HELPERS, native_helpers_scope_active
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE
from tools.generate_hia_agent_schema import document

CATALOG = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
SOURCES = (
    ("input", "examples/hia_bootstrap/agent_schema.hepta"),
    ("response", "examples/hia_bootstrap/agent_response_schema.hepta"),
    ("verify", "examples/hia_bootstrap/agent_verify_response_schema.hepta"),
)


def _identity(value):
    return tuple(getattr(value, name) for name in (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"))


def _capture(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError("schema source must be one regular file: " + str(path))
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if _identity(opened) != _identity(before):
            raise ValueError("schema source changed before capture: " + str(path))
        raw = stream.read(opened.st_size + 1)
        if (len(raw) != opened.st_size
                or _identity(os.fstat(stream.fileno())) != _identity(opened)
                or _identity(path.lstat()) != _identity(opened)):
            raise ValueError("schema source changed during capture: " + str(path))
    return raw, _identity(opened)


def _require_source_scope():
    if (any(name in os.environ for name in HELPERS)
            or native_helpers_scope_active()
            or MODULE_CORE_JSON_INTAKE.get() is not None):
        raise ValueError("schema source replay refuses native owner selection")


def check(root=ROOT):
    _require_source_scope()
    root = Path(root)
    captures = {name: _capture(root / name) for name in (CATALOG, *(name for _, name in SOURCES))}
    catalog = captures[CATALOG][0]
    mismatches = []
    files = {}
    try:
        for profile, name in SOURCES:
            _require_source_scope()
            authored = document(raw=catalog, profile=profile)
            _require_source_scope()
            expected = render_assembly(authored).encode("utf-8")
            _require_source_scope()
            actual = captures[name][0]
            if expected != actual:
                mismatches.append(name)
            files[name] = {"profile": profile, "bytes": len(actual),
                           "sha256": sha256(actual).hexdigest()}
    finally:
        for name, original in captures.items():
            if _capture(root / name) != original:
                raise ValueError("catalog or schema source changed during replay: " + name)
    _require_source_scope()
    if mismatches:
        raise ValueError("complete current schema replay differs: " + ", ".join(mismatches))
    return {"schema": "hepta.hia.agent-schema-source-check.v1", "status": "PASS",
            "catalog_sha256": sha256(catalog).hexdigest(), "files": files,
            "native_execution": False}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
