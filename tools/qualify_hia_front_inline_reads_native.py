"""Run both native read-call forms through 2,378 frozen boundary/alias cases.

The case inventory retains the original pure-read suite's three layouts,
shortening of all three views, wrap indices, and deterministic random cases.
All 512 allocation bytes, returns and SIGILL bounds traps must agree with an
independent expected result. Complete native mappings stay RX. This finite
component gate grants no performance, full cold, installation or release claim.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import random
import resource
import signal
import struct
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.build_hia_front_inline_reads_native import EXPECTED, helper_harness, pin, save

WORK_SECONDS, CLEANUP_SECONDS = 240, 3
LIMITS = {resource.RLIMIT_CPU: (10, 10), resource.RLIMIT_AS: (256 << 20, 256 << 20),
          resource.RLIMIT_STACK: (8 << 20, 8 << 20), resource.RLIMIT_CORE: (0, 0)}
RETURN_CANARY = 0x89ABCDEF76543210
LIBC = ctypes.CDLL(None, use_errno=True)


def cases():
    rng = random.Random(0x574F524452454144)
    rows = []
    for kind in ("readbuf", "mutbuf"):
        controls = []
        for layout in ((64, 192, 320), (64, 64, 64), (64, 68, 67)):
            for index in (0, 1, 7, 17, (1 << 64) - 1):
                for short_view in range(3):
                    for extent in range(25):
                        sizes = [24, 24, 24]; sizes[short_view] = extent
                        controls.append((index, (*layout, *sizes)))
        for _ in range(64):
            controls.append((rng.choice((rng.randrange(25), (1 << 64) - 8)),
                             (*[rng.randrange(32, 400) for _ in range(3)],
                              *[rng.randrange(25) for _ in range(3)])))
        for index, views in controls:
            before = bytearray(rng.randbytes(504) + struct.pack("<Q", RETURN_CANARY))
            struct.pack_into("<Q", before, views[0], index)
            rows.append({"kind": kind, "index": index, "views": views, "before": bytes(before)})
    assert len(rows) == 2378
    return rows


def expected(row):
    sa, oa, wa, sl, ol, wl = row["views"]
    index = row["index"]
    at, extent = (sa, sl) if row["kind"] == "readbuf" else (wa, wl)
    trap = sl < 8 or index > extent or extent - index < 8 or ol < 8
    after = bytearray(row["before"])
    if not trap:
        after[oa:oa + 8] = row["before"][at + index:at + index + 8]
        struct.pack_into("<Q", after, 504, 0)
    return bytes(after), trap


def mapping(image, raw):
    assert image._image_size == len(raw)
    assert ctypes.string_at(image._image_address, len(raw)) == raw
    start, end = image._image_address, image._image_address + len(raw)
    found = []
    for line in Path("/proc/self/maps").read_text().splitlines():
        parts = line.split(); left, right = (int(x, 16) for x in parts[0].split("-"))
        if left <= start and end <= right:
            assert parts[1][:3] == "r-x", parts[1]
            found.append(parts[1])
    assert len(found) == 1
    return {"bytes": pin(raw), "permissions": found[0], "complete_loaded_bytes_equal": True}


def memory_call(image, raw, row):
    shared = mmap.mmap(-1, 512, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ | mmap.PROT_WRITE)
    shared[:] = row["before"]
    address = ctypes.addressof(ctypes.c_char.from_buffer(shared))
    read_fd, write_fd = os.pipe()
    child = None; reaped = False
    try:
        child = os.fork()
        if child == 0:
            try:
                os.close(read_fd)
                for kind, value in LIMITS.items():
                    resource.setrlimit(kind, value)
                signal.alarm(5)
                assert LIBC.prctl(4, 0, 0, 0, 0) == 0 and LIBC.prctl(3, 0, 0, 0, 0) == 0
                assert ctypes.string_at(image._image_address, len(raw)) == raw
                actual = [resource.getrlimit(kind)[0] for kind in LIMITS]
                assert os.write(write_fd, struct.pack("<5Q", *actual, 0)) == 40
                sa, oa, wa, sl, ol, wl = row["views"]
                value = image._entry(address + sa, sl, address + oa, ol, address + wa, wl)
                struct.pack_into("<Q", shared, 504, value)
                assert ctypes.string_at(image._image_address, len(raw)) == raw
                assert os.write(write_fd, b"R") == 1
                os._exit(0)
            except BaseException:
                os._exit(125)
        os.close(write_fd); write_fd = None
        observed, status = os.waitpid(child, 0); reaped = True
        assert observed == child
        actual = os.read(read_fd, 42)
        assert actual[:40] == struct.pack("<5Q", 10, 256 << 20, 8 << 20, 0, 0)
        if status == 0:
            assert actual[40:] == b"R"
        else:
            assert actual[40:] == b"" and os.WIFSIGNALED(status)
            assert os.WTERMSIG(status) == signal.SIGILL, status
        assert ctypes.string_at(image._image_address, len(raw)) == raw
        return status, shared[:], child
    finally:
        if child and not reaped:
            cleanup_start = time.monotonic()
            try:
                os.kill(child, signal.SIGKILL)
            except ProcessLookupError:
                pass
            while time.monotonic() - cleanup_start < CLEANUP_SECONDS:
                try:
                    got, _ = os.waitpid(child, os.WNOHANG)
                except ChildProcessError:
                    reaped = True; break
                if got:
                    reaped = True; break
                time.sleep(0.001)
            if not reaped:
                raise RuntimeError("native boundary child not reaped within original cleanup bound")
        for fd in (read_fd, write_fd):
            if fd is not None:
                os.close(fd)
        shared.close()


def qualify(construction, output, expected_head):
    construction = Path(construction).resolve(); output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    report = {"schema": "hepta.hia.frontend-inline-reads.native-boundaries.v1", "passed": False,
              "whole_cold_qualified": False, "whole_delivery_qualified": False,
              "performance_claimed": False, "cases": 0, "native_calls": 0,
              "counts": {v: {"return": 0, "bounds": 0} for v in ("original", "current")}}
    previous_alarm, previous_term = signal.getsignal(signal.SIGALRM), signal.getsignal(signal.SIGTERM)
    def deadline(signum, frame):
        raise TimeoutError("fixed 240-second frontend boundary work budget or external termination")
    signal.signal(signal.SIGALRM, deadline); signal.signal(signal.SIGTERM, deadline)
    signal.setitimer(signal.ITIMER_REAL, WORK_SECONDS)
    began = time.monotonic_ns(); records = allocations = None
    try:
        def git(*args):
            return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args]).decode().strip()
        assert git("rev-parse", "HEAD") == expected_head
        assert git("status", "--porcelain=v1", "--untracked-files=all") == ""
        source = {"head": expected_head, "tree": git("rev-parse", "HEAD^{tree}")}
        built = json.loads((construction / "CONSTRUCTION.json").read_bytes())
        build_plan_raw = (construction / "FROZEN-PLAN.json").read_bytes(); build_plan = json.loads(build_plan_raw)
        assert built["passed"] is True and built["native_calls"] == 92 and built["echild"] is True
        assert built["source"] == build_plan["source"] == source and built["plan"] == pin(build_plan_raw)
        for name, wanted in build_plan["source_files"].items():
            assert pin((ROOT / name).read_bytes()) == wanted
        products = construction / "products"
        for name, wanted in EXPECTED.items():
            assert pin((products / ("original-" + name + ".elf")).read_bytes()) == wanted
        images = {}; raw_images = {}
        for variant in ("original", "current"):
            for kind in ("readbuf", "mutbuf"):
                stem = "harness-" + variant + "-" + kind
                assert (products / (stem + ".hepta")).read_bytes() == helper_harness(kind, variant == "current")
                raw = (products / (stem + ".flat")).read_bytes()
                assert pin(raw) == built["products"][stem + ".flat"]
                raw_images[stem] = raw; images[stem] = NativeHiaJsonImage(raw, sha256(raw).hexdigest())
        rows = cases()
        case_bytes = b"".join(struct.pack("<8Q", i, 0 if row["kind"] == "readbuf" else 1,
                                        row["index"], *row["views"][:5])
                              + struct.pack("<Q", row["views"][5]) + row["before"] for i, row in enumerate(rows))
        with (output / "case-inventory.bin").open("xb") as stream:
            stream.write(case_bytes)
        plan = {"schema": "hepta.hia.frontend-inline-reads.native-boundary-plan.v1", "source": source,
                "construction": pin((construction / "CONSTRUCTION.json").read_bytes()),
                "case_inventory": pin(case_bytes), "cases": len(rows), "native_calls": len(rows) * 2,
                "work_seconds": WORK_SECONDS, "cleanup_seconds": CLEANUP_SECONDS,
                "child_limits": {str(k): list(v) for k, v in LIMITS.items()}, "child_alarm_seconds": 5,
                "allocation_bytes": 512, "all_alias_bytes_and_returns_compared": True,
                "image_mapping_before": {name: mapping(images[name], raw) for name, raw in raw_images.items()},
                "observer": pin(Path(__file__).read_bytes()), "whole_cold_qualified": False}
        save(output / "FROZEN-PLAN.json", plan)
        report["source"] = source; report["plan"] = pin((output / "FROZEN-PLAN.json").read_bytes())
        records = (output / "observations.jsonl").open("x", buffering=1)
        allocations = (output / "allocations.bin").open("xb")
        children = set()
        for index, row in enumerate(rows):
            wanted, trap = expected(row); observations = []
            for variant in ("original", "current"):
                stem = "harness-" + variant + "-" + row["kind"]
                status, after, child = memory_call(images[stem], raw_images[stem], row)
                assert child not in children; children.add(child)
                assert after == wanted, (index, variant, "all allocation bytes differ")
                assert (os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGILL) if trap else status == 0
                offset = allocations.tell()
                allocations.write(struct.pack("<10Q", index, 0 if variant == "original" else 1,
                                              *row["views"], row["index"], status) + row["before"] + after)
                record = {"case": index, "variant": variant, "kind": row["kind"], "views": row["views"],
                          "index": row["index"], "wait_status": status, "bounds_trap": trap,
                          "before": pin(row["before"]), "after": pin(after), "child_pid": child,
                          "raw_offset": offset, "raw_bytes": 1104, "child_reaped": True,
                          "all_allocation_bytes_and_expected_equal": True}
                records.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")
                report["native_calls"] += 1
                report["counts"][variant]["bounds" if trap else "return"] += 1
                observations.append((status, after))
            assert observations[0] == observations[1]
            report["cases"] += 1
            if (index + 1) % 250 == 0:
                save(output / "QUALIFICATION.json", report)
                print("FRONTEND_NATIVE_BOUNDARY", index + 1, report["native_calls"], flush=True)
        assert report["cases"] == 2378 and report["native_calls"] == 4756 and len(children) == 4756
        report["image_mapping_after"] = {name: mapping(images[name], raw) for name, raw in raw_images.items()}
        assert report["image_mapping_after"] == plan["image_mapping_before"]
        assert all(pin((ROOT / name).read_bytes()) == wanted for name, wanted in build_plan["source_files"].items())
        assert git("rev-parse", "HEAD") == expected_head and git("status", "--porcelain=v1", "--untracked-files=all") == ""
        try:
            os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            report["echild"] = True
        else:
            raise AssertionError("unreaped boundary child")
        report["passed"] = True
        return report
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_alarm); signal.signal(signal.SIGTERM, previous_term)
        for stream in (records, allocations):
            if stream is not None:
                stream.close()
        report["elapsed_ns"] = time.monotonic_ns() - began
        for name in ("observations.jsonl", "allocations.bin"):
            if (output / name).exists():
                report[name] = pin((output / name).read_bytes())
        save(output / "QUALIFICATION.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--construction", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    print("FRONTEND_NATIVE_BOUNDARIES_PASS", json.dumps(qualify(args.construction, args.output, args.expected_head), sort_keys=True), flush=True)
