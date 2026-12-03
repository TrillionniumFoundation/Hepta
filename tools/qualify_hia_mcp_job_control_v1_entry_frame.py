"""Check complete native bridge frames against the original entry authors.

This component control executes the selected flat policy and performs its
requested pread calls against held product descriptors. It stops before the
transport module. It does not launch or cancel a job and grants no public,
installed Worker, cold, or release qualification.
"""
from __future__ import annotations

import argparse
import ast
import ctypes
import gzip
import hashlib
import json
import mmap
import os
from pathlib import Path
import stat
import struct
import time

ROOT = Path(__file__).resolve().parents[1]
ROLES = {1: "hia-worker-prepare", 2: "hia-job-receipt",
         5: "hia-job-observation", 6: "hia-job-cancel"}


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def original_frame(name):
    path = ROOT / "tools" / name
    raw = path.read_bytes()
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == "frame"]
    assert len(nodes) == 1, name
    namespace = {"struct": struct, "sha256": hashlib.sha256}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), namespace)
    return namespace["frame"], pin(raw)


def capture(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    before = os.fstat(fd)
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    raw = b""
    while len(raw) < before.st_size:
        block = os.pread(fd, min(65536, before.st_size - len(raw)), len(raw))
        assert block
        raw += block
    assert not os.pread(fd, 1, len(raw))
    after = os.fstat(fd)
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size,
                              value.st_mtime_ns, value.st_ctime_ns)
    assert identity(before) == identity(after) == identity(path.stat(follow_symlinks=False))
    return fd, raw, identity(before)


def native_frame(bundle, mode, quantum, query):
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tools.generate_hia_mcp_job_bridge_common import C, SLOT

    construction_raw = (bundle / "qualification.json").read_bytes()
    construction = json.loads(construction_raw)
    assert construction["passed"] is True
    image_raw = (bundle / "mcp_jobs_v1_bridge_process.flat").read_bytes()
    row = construction["sources"]["examples/hia_bootstrap/mcp_jobs_v1_bridge_process.hepta"]
    assert pin(image_raw) == row["image"]
    image = NativeHiaJsonImage(image_raw, hashlib.sha256(image_raw).hexdigest())
    memory = mmap.mmap(-1, C["STATE_BYTES"])
    address = ctypes.addressof(ctypes.c_ubyte.from_buffer(memory))
    plan = ctypes.create_string_buffer(128)
    data = ctypes.create_string_buffer(b"x")
    held = {}
    put = lambda at, value: struct.pack_into("<Q", memory, at, value)
    get = lambda at: struct.unpack_from("<Q", memory, at)[0]
    def bind(name, at, raw):
        memory[at:at + len(raw)] = raw
        put(SLOT[name], at)
        put(SLOT[name] + 8, len(raw))
    try:
        for role, name in ROLES.items():
            path = bundle / "controller" / name
            fd, raw, identity = capture(path)
            assert pin(raw) == construction["products"][name]["executable"]
            held[fd] = (path, raw, identity)
            put(4096 + (role - 1) * 64, fd)
            put(4104 + (role - 1) * 64, len(raw))
            memory[4112 + (role - 1) * 64:4144 + (role - 1) * 64] = hashlib.sha256(raw).digest()
        at = C["CACHE"]
        for slot, key in (("job_directory", "job_dir"), ("job_id", "job_id"),
                          ("unit", "unit"), ("job_digest", "request_digest")):
            raw = query[key].encode()
            bind(slot, at, raw)
            at += len(raw) + 16
        put(0, 201)
        put(16, 3)
        put(61000, mode)
        put(1552, 1)  # Isolated component fixture: original binding was matched.
        put(C["NATIVE_JOBS_CONFIGURED"], 1)
        reads = 0
        for step in range(4096):
            result = image._entry(data, 0, plan, 128, address, len(memory))
            if result == 6:
                if get(16) == 4:
                    assert get(0) == 0 and get(528) == 11
                    assert get(512) == 3 and get(520) == (813 if mode == 2 else 203)
                    assert get(544) == 8388608 and get(552) == 8388608
                    assert get(560) == (15000000000 if mode == 2 else 10000000000)
                    assert get(568) == C["NONE"]
                    size = get(536)
                    assert 0 < size <= C["CHILD_OUT"] - C["CHILD_IN"]
                    wire = bytes(memory[C["CHILD_IN"]:C["CHILD_IN"] + size])
                    break
                assert get(16) == 3, (get(16), get(0))
            elif result == 1:
                number, fd, target, count, offset, extra, last, pointers = struct.unpack_from("<8Q", plan)
                assert number == 17 and fd in held and pointers == 12 and extra == last == 0
                assert 0 < count <= len(held[fd][1]) - offset
                assert C["CHILD_IN"] <= target and target + count <= C["CHILD_OUT"]
                raw = os.pread(fd, min(count, quantum), offset)
                assert raw == held[fd][1][offset:offset + len(raw)] and raw
                memory[target:target + len(raw)] = raw
                put(8, len(raw))
                reads += 1
            else:
                raise AssertionError(("unexpected native action", result, get(0), get(16)))
        else:
            raise AssertionError("native frame did not reach original transport boundary")
        for fd, (path, raw, expected) in held.items():
            identity = lambda value: (value.st_dev, value.st_ino, value.st_size,
                                      value.st_mtime_ns, value.st_ctime_ns)
            assert expected == identity(os.fstat(fd)) == identity(path.stat(follow_symlinks=False))
            assert hashlib.sha256(os.pread(fd, len(raw), 0)).digest() == hashlib.sha256(raw).digest()
        return wire, {"image": pin(image_raw), "construction": pin(construction_raw),
                      "reads": reads, "steps": step + 1, "read_quantum": quantum,
                      "selected_roles": {path.name: pin(raw) for path, raw, _ in held.values()}}
    finally:
        for fd in held:
            os.close(fd)
        image = None
        memory.close()


def qualify(before, after, output):
    output.mkdir(mode=0o700)
    started = time.monotonic_ns()
    entry, entry_pin = original_frame("qualify_hia_job_entry.py")
    cancel, cancel_pin = original_frame("qualify_hia_job_cancel.py")
    status, status_pin = original_frame("qualify_hia_job_observation_status.py")
    report = {"schema": "hepta.hia.job-control-native-entry-frame-controls.v1",
              "passed": False, "public_endpoint_executed": False,
              "real_job_terminated": False, "whole_release_qualified": False,
              "scope": "native bridge frames with real held-file pread; no transport execution",
              "original_authors": {"entry": entry_pin, "cancel": cancel_pin, "status": status_pin},
              "cases": []}
    try:
        query = {"job_dir": "/var/tmp/hia-job-control-frame-private-fixture",
                 "job_id": "owned-frame-fixture", "unit": "hepta-frame-fixture.service",
                 "request_digest": "a" * 64, "grace_seconds": 1}
        roles = {name: (after / "controller" / name).read_bytes() for name in ROLES.values()}
        for key, name in (("hia_cancel_authority", "hia-worker-prepare"),
                          ("hia_cancel_writer", "hia-job-receipt")):
            query[key] = {"hex": roles[name].hex(), "sha256": hashlib.sha256(roles[name]).hexdigest()}
        expected_cancel = entry(3, roles["hia-job-cancel"], cancel(query))
        expected_status = entry(2, roles["hia-job-observation"], status(query))
        frames = {}
        for label, bundle, mode, quantum in (
            ("prior_cancel_wrong_operation_retained", before, 2, 1048576),
            ("corrected_cancel_complete_frame", after, 2, 1048576),
            ("corrected_cancel_fragmented_reads", after, 2, 4093),
            ("prior_status_original_entry", before, 1, 1048576),
            ("corrected_status_original_entry", after, 1, 4093),
        ):
            wire, details = native_frame(bundle, mode, quantum, query)
            expected = expected_cancel if mode == 2 else expected_status
            if label == "prior_cancel_wrong_operation_retained":
                assert wire == entry(2, roles["hia-job-cancel"], cancel(query)) and wire != expected
                assert wire[:8] + wire[16:] == expected[:8] + expected[16:]
            else:
                assert wire == expected, label
            compressed = gzip.compress(wire, mtime=0)
            assert gzip.decompress(compressed) == wire
            (output / (label + ".wire.gz")).write_bytes(compressed)
            frames[label] = wire
            report["cases"].append({"case": label, "passed": True, "wire": pin(wire),
                                    "compressed": pin(compressed), "native": details,
                                    "original_abi_equal": wire == expected})
        assert frames["corrected_cancel_complete_frame"] == frames["corrected_cancel_fragmented_reads"]
        assert frames["prior_status_original_entry"] == frames["corrected_status_original_entry"]
        report["passed"] = True
        return report
    finally:
        report["elapsed_ns"] = time.monotonic_ns() - started
        (output / "report.json").write_text(json.dumps(report,sort_keys=True,indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.before.resolve(), args.after.resolve(), args.output.resolve())
    print(json.dumps({"passed": report["passed"], "cases": len(report["cases"]),
                      "elapsed_ns": report["elapsed_ns"]}, sort_keys=True))


if __name__ == "__main__":
    main()
