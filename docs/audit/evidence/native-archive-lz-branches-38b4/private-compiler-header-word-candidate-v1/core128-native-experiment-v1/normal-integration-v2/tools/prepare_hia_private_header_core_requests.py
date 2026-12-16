"""Prepare the explicit source-bound complete 128-function private-header compiler object requests.

This is a data interface. It does not invoke a compiler, object, linker,
machine-code adapter, or installed entry. Existing profiles are unchanged.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hepta.hia_private_header_core_contract import (
    MAX_BYTES, prepare_private_header_core_object_requests,
)


def bounded_file(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("input is outside the existing 8 MiB transport bound")
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--predecessor-source", required=True, type=Path)
    parser.add_argument("--projection", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    raw = prepare_private_header_core_object_requests(
        bounded_file(args.source), bounded_file(args.predecessor_source), bounded_file(args.projection))
    if args.check:
        if bounded_file(args.output) != raw:
            raise ValueError("output differs from the complete source-bound requests")
    else:
        # An existing result is never silently replaced by this interface.
        with args.output.open("xb") as stream:
            stream.write(raw)
    print(json.dumps({"status": "SOURCE_COMPLETE_CORE_REQUESTS_UNEXECUTED",
        "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
        "native_frontend_run": False, "object_emitted": False,
        "linked": False, "target_executed": False, "native_abi_qualified": False}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
