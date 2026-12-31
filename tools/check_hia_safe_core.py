"""Independently validate supplied Core, object and final ELF; retain every attempt.

No compiler, assembler, linker or native code is executed by this command.
Only the explicitly bounded Safe Core profile is admitted.  A passing receipt
binds immutable captured bytes and does not authorize execution or adoption.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_program import verify_program
from hepta.hia_safe_core import (validate_safe_core_artifact, SafeCoreRejected,
                                 UNPROVED_OBLIGATIONS, SCALAR_CALL_LAYOUT, WORD64_CALL_LAYOUT,
                                 HIA_SOURCE_SCALAR_CALL_LAYOUT, HIA_SOURCE_STATIC_CALL_LAYOUT,
                                 HIA_SOURCE_U32_SCALAR_CALL_LAYOUT, CHECKED_SHIFT_LAYOUT)

MAX_INPUT_BYTES = 8 * 1024 * 1024


def _snapshot(path):
    # Inspect the opened inode before reading.  On POSIX, a blocking open of a
    # FIFO waits for a writer before fstat can reject it, outside the proof's
    # solver deadline.  O_NONBLOCK makes that nonregular-input check reachable;
    # it has no effect on ordinary files.  Keep symlinks to regular files valid:
    # the captured descriptor and its before/after identity bind the bytes.
    flags = (os.O_RDONLY | getattr(os, "O_BINARY", 0)
             | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_CLOEXEC", 0))
    descriptor = os.open(path, flags)
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= MAX_INPUT_BYTES:
            raise SafeCoreRejected("input must be a nonempty regular file of at most 8 MiB")
        chunks, remaining = [], MAX_INPUT_BYTES + 1
        while remaining:
            chunk = os.read(descriptor, min(1024 * 1024, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        data = b"".join(chunks)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    identity = lambda row: (row.st_dev, row.st_ino, row.st_size, row.st_mtime_ns, row.st_ctime_ns)
    if identity(before) != identity(after) or len(data) != before.st_size:
        raise SafeCoreRejected("input changed while capturing immutable bytes")
    return data


def check(source, object_path, image_path, output, *, foreign_extent=None, timeout_ms=15000,
          expected_sha256=None, profile_version=1, artifact_layout=None, entry_symbol=None):
    destination = Path(output).absolute()
    destination.mkdir(parents=False, exist_ok=False)
    started = time.monotonic()
    report = {
        "schema": "hepta.hia.safe-core-artifact-check.v1", "ok": False, "status": "running",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "foreign_extent": foreign_extent, "timeout_ms": timeout_ms, "profile_version": profile_version,
        "artifact_layout": artifact_layout,
        "inputs": {}, "compiler_invoked": False, "linker_invoked": False,
        "native_execution_observed": False, "adopted": False,
        "unproved_obligations": [dict(row) for row in UNPROVED_OBLIGATIONS],
    }
    if entry_symbol is not None:
        report["entry_symbol"] = entry_symbol
    path = destination / "attempt.json"

    def save():
        temporary = destination / "attempt.json.tmp"
        temporary.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        os.replace(temporary, path)

    save()
    try:
        snapshots = {}
        pins = {} if expected_sha256 is None else expected_sha256
        if type(pins) is not dict or set(pins) - {"source", "object", "image"}:
            raise SafeCoreRejected("expected identities must name source, object or image")
        for kind, supplied, name in (
            ("source", source, "source.core.hepta"),
            ("object", object_path, "candidate.o"),
            ("image", image_path, "candidate.elf" if artifact_layout == HIA_SOURCE_STATIC_CALL_LAYOUT else "candidate.so"),
        ):
            data = _snapshot(supplied)
            (destination / name).write_bytes(data)
            digest = sha256(data).hexdigest()
            snapshots[kind] = data
            report["inputs"][kind] = {"sha256": digest, "bytes": len(data), "snapshot": name}
            if kind in pins and pins[kind] != digest:
                raise SafeCoreRejected("supplied " + kind + " SHA-256 does not match its pinned identity")
        checked = verify_program(snapshots["source"])
        (destination / "core.core.hepta").write_bytes(checked.canonical_bytes)
        functions = checked.as_dict()["functions"]
        entry = functions[0]["name"]
        if artifact_layout == WORD64_CALL_LAYOUT:
            if type(entry_symbol) is not str or not entry_symbol:
                raise SafeCoreRejected("borrowed-call layout requires an explicit entry symbol")
            entry = entry_symbol
        elif entry_symbol is not None:
            raise SafeCoreRejected("entry-symbol selection requires the borrowed-call layout")
        manifest = () if foreign_extent is None else ((entry, foreign_extent),)
        validation = validate_safe_core_artifact(
            checked, snapshots["object"], snapshots["image"], foreign_buffer_exports=manifest,
            timeout_ms=timeout_ms, query_directory=destination / "queries", profile_version=profile_version,
            artifact_layout=artifact_layout)
        report.update(ok=True, status="smt_validated_not_executed", validation=validation)
    except Exception as exc:
        report.update(status="rejected", error={"type": type(exc).__name__, "message": str(exc),
                                                "counterexample": getattr(exc, "counterexample", None)})
        # The checker retains exact subject/checker identities and completed
        # obligations when a later obligation is refuted or its deadline expires.
        # Preserve that diagnostic record without turning a failed attempt into
        # approval; the outer ok/status remain false/rejected.
        if isinstance(exc, SafeCoreRejected) and exc.validation is not None:
            report["validation"] = exc.validation
    finally:
        report.update(completed_utc=datetime.now(timezone.utc).isoformat(),
                      elapsed_seconds=time.monotonic() - started)
        save()
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="primitive Core JSON")
    parser.add_argument("--object", required=True, dest="object_path", help="supplied ELF64 ET_REL")
    parser.add_argument("--image", required=True, dest="image_path",
                        help="supplied ELF64 ET_DYN, or ET_EXEC with the explicit HIA static layout")
    parser.add_argument("--output", required=True, help="new evidence directory under an existing parent")
    parser.add_argument("--foreign-extent", type=int)
    parser.add_argument("--timeout-ms", type=int, default=15000)
    parser.add_argument("--profile-version", type=int, choices=(1, 2, 3), default=1,
                        help="v1 preserves the original scope; v2 adds u16/checked unsigned casts; "
                             "v3 requires primitive Core v9 and admits borrowed LE/BE u64 memory")
    parser.add_argument("--artifact-layout", choices=(SCALAR_CALL_LAYOUT, WORD64_CALL_LAYOUT, HIA_SOURCE_SCALAR_CALL_LAYOUT,
                                                     HIA_SOURCE_STATIC_CALL_LAYOUT, HIA_SOURCE_U32_SCALAR_CALL_LAYOUT,
                                                     CHECKED_SHIFT_LAYOUT),
                        help="explicit bounded ELF layout; scalar calls require profile 2, "
                             "borrowed word64 calls require profile 3, entry-symbol and foreign-extent; "
                             "HIA source layouts admit their explicit pure u8 or u32 primitive-v8 calls; "
                             "the static exit8 layout remains u8-only; checked shifts require profile 2")
    parser.add_argument("--entry-symbol", help="explicit borrowed-word64 call entry; invalid for other layouts")
    for kind in ("source", "object", "image"):
        parser.add_argument("--" + kind + "-sha256")
    args = parser.parse_args(argv)
    pins = {kind: getattr(args, kind + "_sha256") for kind in ("source", "object", "image")
            if getattr(args, kind + "_sha256") is not None}
    report = check(args.source, args.object_path, args.image_path, args.output,
                   foreign_extent=args.foreign_extent, timeout_ms=args.timeout_ms, expected_sha256=pins,
                   profile_version=args.profile_version, artifact_layout=args.artifact_layout, entry_symbol=args.entry_symbol)
    print(json.dumps({"ok": report["ok"], "status": report["status"],
                      "output": str(Path(args.output).absolute()), "inputs": report["inputs"],
                      "error": report.get("error"), "elapsed_seconds": report["elapsed_seconds"]}, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
