"""Execute every finite word-access case through original and current native code.

The entire shared page is compared after returns and SIGABRT traps, including
every partial write and all surrounding bytes. Six independently constructed
harness images remain RX and are authenticated in each child before execution.
This is component semantic evidence, never a complete cold or speed claim.
"""
from __future__ import annotations

import argparse
import ctypes
import gzip
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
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
from tools.build_hia_reference_words_native import EXPECTED, helper_harness, pin
from tools.hia_reference_word_controls import cases, oracle

CURRENT = {
    "owned": {"bytes": 721640, "sha256": "28462635b84b92bcb18a20e801c0f867603bb0c26a44841b1aff7358f5841a03"},
    "export-30m": {"bytes": 721640, "sha256": "2e3e2e2c525ec3a4f01cb357403be46917476d86ee7cb8d327ecd6fee45ac24e"},
}
HARNESSES = {
    "original-uint": {"bytes": 6942, "sha256": "e1589d128bbf8fc4d9373aeb47fdcb80aa45f657e85e08f7af410896718eb59a"},
    "original-get": {"bytes": 4959, "sha256": "d08fca70a229be9d907f791f0fbd8c12536ba403a5724fa6b7cc0932df4ffd16"},
    "original-write": {"bytes": 5015, "sha256": "e7f25e1cf0af537218f21352eaeec2f2ec00deec15e9ec58877759736aa075c6"},
    "current-uint": {"bytes": 14288, "sha256": "c225087de0a2f14eec53cc4c672582e9ea05563eafa6b273165ffaf596ec9261"},
    "current-get": {"bytes": 9649, "sha256": "2e4d2e7f86b2ec445ae660852cf7a0524cf2e2fef60a2c76465b10ab5eed8595"},
    "current-write": {"bytes": 9705, "sha256": "b959cc9590b9859bd35b5c99337ed9659aecff3394b5a2a9d6063730cb9885b8"},
}
TRAP_PRIMITIVE = {"bytes":1099,"sha256":"cf2ae9a5c424acc1ec69ac58f493889627cd59895ead401fef996aa1ea13288f"}
METHOD_SECONDS = 240
CPU_SECONDS = 10
ADDRESS_BYTES = 256 << 20
STACK_BYTES = 8 << 20
RESULT_CANARY = 0x813479A2C56DEF01
ENTRY_CANARY = 0xF1E2D3C4B5A69788
PAGE_BYTES = 4096
SOURCE_AT, OUTPUT_AT, WORK_AT = 64, 256, 512
RECORD = struct.Struct("<6Q")
LIBC = ctypes.CDLL(None, use_errno=True)
LIBC.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
LIBC.prctl.restype = ctypes.c_int


def dumpable():
    result = LIBC.prctl(3, 0, 0, 0, 0)
    if result < 0:
        raise OSError(ctypes.get_errno(), "PR_GET_DUMPABLE")
    return result


def save(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def check_mapping(image, raw):
    assert image._image_size == len(raw)
    assert ctypes.string_at(image._image_address, len(raw)) == raw
    start, end = image._image_address, image._image_address + len(raw)
    covered = []
    for line in Path("/proc/self/maps").read_text().splitlines():
        fields = line.split()
        left, right = (int(value, 16) for value in fields[0].split("-"))
        if left <= start and end <= right:
            assert fields[1][0] == "r" and fields[1][1] == "-" and fields[1][2] == "x", fields[1]
            covered.append(fields[1])
    assert len(covered) == 1
    return {"complete_bytes": pin(raw), "permissions": covered[0], "complete_image_equal": True}


def initial_page(case, sequence, variant):
    raw = bytearray((i * 17 + 29) & 255 for i in range(PAGE_BYTES))
    struct.pack_into("<8Q", raw, 0, sequence, variant, 0, 0, 0, 0, ENTRY_CANARY, 0)
    raw[SOURCE_AT:SOURCE_AT + len(case.data)] = case.data
    raw[OUTPUT_AT:OUTPUT_AT + len(case.data)] = case.data
    struct.pack_into("<4Q", raw, WORK_AT, case.at, case.size, case.value, RESULT_CANARY)
    return bytes(raw)


def expected_page(before, case, expected, observed_dumpable=0):
    raw = bytearray(before)
    struct.pack_into("<4Q", raw, 16, CPU_SECONDS, ADDRESS_BYTES, STACK_BYTES, 0)
    struct.pack_into("<Q", raw, 56, 1 + 2 * int(observed_dumpable == 0))
    if case.name == "write":
        raw[OUTPUT_AT:OUTPUT_AT + len(case.data)] = expected[2]
    if expected[0] == "return":
        struct.pack_into("<Q", raw, WORK_AT + 24, expected[1])
        struct.pack_into("<Q", raw, 48, 0)
    return bytes(raw)


def native_once(shared, address, image, image_bytes, case, *, make_nondumpable=True):
    child = os.fork()
    if child == 0:
        try:
            resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
            resource.setrlimit(resource.RLIMIT_AS, (ADDRESS_BYTES, ADDRESS_BYTES))
            resource.setrlimit(resource.RLIMIT_STACK, (STACK_BYTES, STACK_BYTES))
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            signal.alarm(5)
            if make_nondumpable:
                assert LIBC.prctl(4, 0, 0, 0, 0) == 0, "PR_SET_DUMPABLE(0)"
                assert dumpable() == 0
            actual = tuple(resource.getrlimit(kind)[0] for kind in (
                resource.RLIMIT_CPU, resource.RLIMIT_AS, resource.RLIMIT_STACK, resource.RLIMIT_CORE))
            struct.pack_into("<4Q", shared, 16, *actual)
            struct.pack_into("<Q", shared, 56, 1 + 2 * int(dumpable() == 0))
            assert ctypes.string_at(image._image_address, len(image_bytes)) == image_bytes
            result = image._entry(
                ctypes.c_void_p(address + SOURCE_AT), len(case.data),
                ctypes.c_void_p(address + OUTPUT_AT), len(case.data),
                ctypes.c_void_p(address + WORK_AT), 64,
            )
            struct.pack_into("<Q", shared, 48, result)
            assert ctypes.string_at(image._image_address, len(image_bytes)) == image_bytes
            os._exit(0)
        except BaseException:
            os._exit(112)
    try:
        observed, status = os.waitpid(child, 0)
        assert observed == child
        return status
    except BaseException:
        try:
            os.kill(child, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            os.waitpid(child, 0)
        except ChildProcessError:
            pass
        raise


def qualify(construction, output, expected_head):
    output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    construction = Path(construction).resolve()
    report = {
        "schema": "hepta.hia.reference-word-native-boundaries.v1",
        "passed": False, "case_count": 0, "native_calls": 0,
        "counts": {name: {"return": 0, "trap": 0, "shift": 0} for name in ("original", "current")},
        "whole_cold_qualified": False, "whole_delivery_qualified": False,
        "performance_claimed": False, "mapping_before": {}, "mapping_after": {},
    }
    start = time.monotonic()
    previous = signal.getsignal(signal.SIGALRM)
    previous_term = signal.getsignal(signal.SIGTERM)
    def deadline(signum, frame):
        reason = "fixed 240-second native boundary budget expired" if signum == signal.SIGALRM else "external native boundary termination"
        raise TimeoutError(reason)
    signal.signal(signal.SIGALRM, deadline)
    signal.signal(signal.SIGTERM, deadline)
    signal.setitimer(signal.ITIMER_REAL, METHOD_SECONDS)
    shared = journal = records = None
    try:
        def git(*args):
            return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args]).decode().strip()
        assert git("rev-parse", "HEAD") == expected_head
        assert git("status", "--porcelain=v1", "--untracked-files=all") == ""
        source = {"head": expected_head, "tree": git("rev-parse", "HEAD^{tree}")}
        built = json.loads((construction / "CONSTRUCTION.json").read_bytes())
        construction_plan = json.loads((construction / "FROZEN-PLAN.json").read_bytes())
        assert built["passed"] is True and built["source"] == source
        assert construction_plan["source"] == source
        assert built["plan"] == pin((construction / "FROZEN-PLAN.json").read_bytes())
        assert built["native_calls"] == 72
        captured = {}
        for path, expected in construction_plan["source_files"].items():
            raw = (ROOT / path).read_bytes()
            assert pin(raw) == expected
            captured[path] = raw
        for path in (
            "tools/qualify_hia_reference_word_boundaries.py",
            "tools/hia_reference_word_controls.py",
            "hepta/hia_json_preflight_native.py",
            "tools/hia_cold_reference_primitives.S",
            "hepta/hia_program_runtime.py",
        ):
            captured[path] = (ROOT / path).read_bytes()
        assert pin(captured["tools/hia_cold_reference_primitives.S"]) == TRAP_PRIMITIVE
        assert pin(captured["hepta/hia_program_runtime.py"]) == {
            "bytes": 52550, "sha256": "639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca"}
        products = construction / "products"
        for variant, expected in (("original", EXPECTED), ("current", CURRENT)):
            for profile, expected_pin in expected.items():
                key = variant + "-" + profile
                path = products / (key + ".elf")
                assert path.is_file() and not path.is_symlink()
                assert pin(path.read_bytes()) == expected_pin == built["products"][key]
        images = {}
        for key, expected in HARNESSES.items():
            path = products / ("harness-" + key + ".flat")
            assert path.is_file() and not path.is_symlink()
            raw = path.read_bytes()
            assert pin(raw) == expected == built["products"]["harness-" + key]
            variant, name = key.split("-", 1)
            assert (products / ("harness-" + key + ".hepta")).read_bytes() == helper_harness(name, variant == "current")
            image = NativeHiaJsonImage(raw, expected["sha256"])
            report["mapping_before"][key] = check_mapping(image, raw)
            images[key] = image, raw
        values = list(cases())
        assert len(values) == 10192
        fixture = json.dumps(
            [{"identity": case.identity(), "input_hex": case.data.hex()} for case in values],
            sort_keys=True, separators=(",", ":"),
        ).encode()
        assert pin(fixture) == {"bytes": 984285, "sha256": "d8cdbeb4eec17894b02f110c429f1226c83587e118747cfa6aa0b21aa8ca4d42"}
        (output / "CASES.json").write_bytes(fixture)
        plan = {
            "schema": "hepta.hia.reference-word-native-boundary-plan.v1",
            "source": source, "source_files": {path: pin(raw) for path, raw in captured.items()},
            "construction": pin((construction / "CONSTRUCTION.json").read_bytes()),
            "cases": pin(fixture), "case_count": 10192, "native_calls": 20384,
            "harnesses": HARNESSES, "complete_elf_profiles": {"original": EXPECTED, "current": CURRENT},
            "component_seconds": METHOD_SECONDS, "cleanup_seconds": 3,
            "per_child": {"cpu_seconds": CPU_SECONDS, "address_bytes": ADDRESS_BYTES,
                          "stack_bytes": STACK_BYTES, "core_bytes": 0, "alarm_seconds": 5,
                          "dumpable": 0},
            "comparison": "complete 4096-byte shared page after return or expected SIGABRT",
            "oracle_kind": {"return": 0, "bounds_trap": 1, "checked_shift_trap": 2},
            "expected_counts_each_variant": {"return": 2242, "trap": 6780, "shift": 1170},
            "journal": {"magic": "HIAVMW02", "record_u64": ["case", "variant", "data_bytes", "wait_status", "oracle_kind", "oracle_value"],
                        "following_bytes": ["4096-byte-before-page", "4096-byte-actual-after-page"]},
            "performance_claimed": False, "whole_cold_qualified": False,
            "exact_trap_signal": int(signal.SIGABRT), "fixed_trap_primitive": TRAP_PRIMITIVE,
            "observer_preflight_native_calls": 2,
            "observer_preflight": ["inherited dumpability", "process-local dumpable zero"],
        }
        save(output / "FROZEN-PLAN.json", plan)
        report.update(source=source, plan=pin((output / "FROZEN-PLAN.json").read_bytes()))
        shared = mmap.mmap(-1, PAGE_BYTES, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ | mmap.PROT_WRITE)
        exported = (ctypes.c_ubyte * PAGE_BYTES).from_buffer(shared)
        address = ctypes.addressof(exported)
        del exported  # No exported buffer can be retained by an exception frame.
        report["host_core_pattern"] = Path("/proc/sys/kernel/core_pattern").read_text().strip()
        report["observer_preflight"] = []
        pre_case = values[0]
        pre_expected = oracle(pre_case)
        assert pre_case.identity() == ("get", 0, 0, 8, 0) and pre_expected[0] == "trap"
        image, image_bytes = images["original-get"]
        for name, suppress in (("inherited", False), ("nondumpable", True)):
            inherited = dumpable()
            assert inherited in (0, 1)
            before = initial_page(pre_case, 0, 1)
            shared[:] = before
            began = time.monotonic()
            status = native_once(shared, address, image, image_bytes, pre_case,
                                 make_nondumpable=suppress)
            elapsed = time.monotonic() - began
            actual = shared[:]
            expected_bytes = expected_page(before, pre_case, pre_expected, 0 if suppress else inherited)
            (output / ("preflight-" + name + ".before")).write_bytes(before)
            (output / ("preflight-" + name + ".after")).write_bytes(actual)
            row = {"name": name, "wait_status": status, "elapsed_seconds": elapsed,
                   "dumpable": 0 if suppress else inherited,
                   "complete_page_equal": actual == expected_bytes,
                   "actual_page": pin(actual), "expected_page": pin(expected_bytes)}
            report["observer_preflight"].append(row)
            save(output / "QUALIFICATION.json", report)
            assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGABRT, row
            assert actual == expected_bytes, row
        report["observer_preflight_native_calls"] = 2
        journal = gzip.open(output / "actual-pages.bin.gz", "xb", compresslevel=1)
        journal.write(b"HIAVMW02" + struct.pack("<Q", 20384))
        records = (output / "observations.jsonl").open("x", buffering=1)
        for index, case in enumerate(values):
            expected = oracle(case)
            for variant_id, variant in enumerate(("original", "current"), 1):
                key = variant + "-" + case.name
                image, image_bytes = images[key]
                before = initial_page(case, index, variant_id)
                shared[:] = before
                report["last_started"] = {"case": index, "variant": variant, "identity": case.identity()}
                status = native_once(shared, address, image, image_bytes, case)
                actual = shared[:]
                expected_bytes = expected_page(before, case, expected)
                kind = {"return": 0, "trap": 1, "shift": 2}[expected[0]]
                journal.write(RECORD.pack(index, variant_id, len(case.data), status, kind, expected[1]))
                journal.write(before)
                journal.write(actual)
                row = {
                    "case": index, "variant": variant, "identity": case.identity(),
                    "input": pin(case.data), "expected_kind": expected[0],
                    "oracle_value_or_trap_index": expected[1], "wait_status": status,
                    "complete_page_equal": actual == expected_bytes,
                    "actual_page": pin(actual), "expected_page": pin(expected_bytes),
                }
                records.write(json.dumps(row, sort_keys=True) + "\n")
                report["native_calls"] += 1
                if expected[0] == "return":
                    assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0, row
                else:
                    assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGABRT, row
                assert actual == expected_bytes, row
                report["counts"][variant][expected[0]] += 1
            report["case_count"] += 1
            if (index + 1) % 1000 == 0:
                save(output / "QUALIFICATION.json", report)
                print("VM_NATIVE_BOUNDARY_PROGRESS", index + 1, report["native_calls"],
                      time.monotonic() - start, flush=True)
        for key, (image, raw) in images.items():
            report["mapping_after"][key] = check_mapping(image, raw)
        assert report["native_calls"] == 20384 and report["case_count"] == 10192
        assert report["counts"] == {
            "original": {"return": 2242, "trap": 6780, "shift": 1170},
            "current": {"return": 2242, "trap": 6780, "shift": 1170},
        }
        assert all((ROOT / path).read_bytes() == raw for path, raw in captured.items())
        assert git("rev-parse", "HEAD") == expected_head
        assert git("status", "--porcelain=v1", "--untracked-files=all") == ""
        report["passed"] = True
        return report
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        signal.signal(signal.SIGTERM, previous_term)
        if records is not None:
            records.close()
        if journal is not None:
            journal.close()
        if shared is not None:
            try:
                shared.close()
            except BaseException:
                report["passed"] = False
                report["cleanup_error"] = traceback.format_exc()
        report["observer_elapsed_seconds"] = time.monotonic() - start
        for name in ("actual-pages.bin.gz", "observations.jsonl", "CASES.json"):
            path = output / name
            if path.is_file():
                report[name] = pin(path.read_bytes())
        save(output / "QUALIFICATION.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--construction", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    result = qualify(args.construction, args.output, args.expected_head)
    assert result["passed"] is True, result
    print("VM_NATIVE_BOUNDARIES_PASS", json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
