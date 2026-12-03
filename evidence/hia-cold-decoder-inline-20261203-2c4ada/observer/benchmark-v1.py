"""Frozen four-slot private-decoder component measurement; no whole cold claim."""
from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import os
import platform
import resource
import stat
import struct
import subprocess
import sys
import time
import traceback

WORK = 4194304
GUARD = bytes.fromhex("d3a17b5e004296ffa3c0587e19d46b82")
SOURCE_COMMIT = "f053de4c188778484d1f7ca890c49f8186dab534"
SOURCE_TREE = "7d0909b46d22241972ed244d0f4aaccf1c9f3fb7"
REPORT_SHA = "bef62cc3424fd71f3530c618e84cebd273657d3aa78bd6e4bc10ca4476e2eb8c"
CORPUS_SHA = "198755cdbe8206202e35beaade0246881a926f6239ad8ca17867b8f66cb01f3c"
SLOTS = ("archive-old", "archive-new", "archive-new", "archive-old")
ROUNDS = 64


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def js(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def physical(path):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        a = os.fstat(fd)
        assert stat.S_ISREG(a.st_mode) and a.st_nlink == 1 and a.st_uid == os.getuid()
        assert a.st_mode & 0o022 == 0
        chunks = []
        while True:
            raw = os.read(fd, 1 << 20)
            if not raw:
                break
            chunks.append(raw)
        raw = b"".join(chunks)
        b = os.fstat(fd)
        n = path.lstat()
        fields = ("st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid",
                  "st_nlink", "st_mtime_ns", "st_ctime_ns")
        identity = {f: getattr(a, f) for f in fields}
        assert identity == {f: getattr(b, f) for f in fields} == {f: getattr(n, f) for f in fields}
        assert len(raw) == a.st_size
        return raw, {"path": str(path), "bytes": len(raw), "sha256": sha(raw), "stat": identity}
    finally:
        os.close(fd)


def save(path, raw):
    with path.open("xb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    path.chmod(0o400)
    return {"path": str(path), "bytes": len(raw), "sha256": sha(raw)}


def verify_source(source, inventory):
    for row in inventory["files"]:
        relative = Path(row["path"])
        assert not relative.is_absolute() and ".." not in relative.parts
        raw, seen = physical(source / relative)
        assert seen["bytes"] == row["bytes"] and seen["sha256"] == row["sha256"], str(relative)
        assert seen["stat"] == row["stat"], str(relative)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source).decode().strip()
    status = subprocess.check_output(["git", "status", "--porcelain=v1", "--untracked-files=all"],
                                     cwd=source).decode()
    assert head == inventory["head"] and status == inventory["status"]
    return len(inventory["files"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    out = args.output.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    began = time.monotonic_ns()
    result = {"schema": "hepta.hia.cold-private-decoder-abba.v1", "passed": False,
              "scope": "fixed actual-journal high-match component; two samples per arm; not whole-cold wall or qualification",
              "cold_limits_unchanged": [180, 3], "slots": [], "source_commit": SOURCE_COMMIT,
              "source_tree": SOURCE_TREE, "interrupted": False}
    watched = {}
    current_folder = None
    current_rows = []
    current_index = None
    try:
        plan_raw, plan_info = physical(args.plan)
        plan = json.loads(plan_raw)
        assert plan["schema"] == "hepta.hia.cold-private-decoder-abba-plan.v1"
        assert tuple(plan["slot_order"]) == SLOTS and plan["rounds_per_slot"] == ROUNDS
        assert plan["calls_per_slot"] == 4096 and plan["warmup_calls"] == 0
        assert plan["source_commit"] == SOURCE_COMMIT and plan["source_tree"] == SOURCE_TREE
        script_raw, script_info = physical(Path(__file__))
        assert script_info["sha256"] == plan["observer_sha256"]
        watched[str(args.plan)] = plan_info
        watched[str(Path(__file__))] = script_info
        source = Path(plan["source"])
        controls = Path(plan["native_controls"])
        corpus = Path(plan["corpus"])
        original_raw, original_info = physical(controls / "REPORT.json")
        assert original_info["sha256"] == REPORT_SHA
        original = json.loads(original_raw)
        assert original["passed"] is True and original["source_inputs_unchanged"] is True
        assert original["construction_calls"] == 32 and original["controls"]["cases"] == 2225
        watched[str(controls / "REPORT.json")] = original_info
        inventory_raw, inventory_info = physical(controls / "SOURCE-AFTER.json")
        assert inventory_info["sha256"] == plan["source_inventory_sha256"]
        inventory = json.loads(inventory_raw)
        result["source_files"] = verify_source(source, inventory)
        watched[str(controls / "SOURCE-AFTER.json")] = inventory_info
        corpus_raw, corpus_info = physical(corpus / "INPUTS.json")
        assert corpus_info["sha256"] == CORPUS_SHA == plan["corpus_sha256"]
        input_manifest = json.loads(corpus_raw)
        assert input_manifest["source_unchanged"] is True
        assert tuple(input_manifest["benchmark"]["slot_order"]) == SLOTS
        assert input_manifest["benchmark"]["rounds_per_slot"] == ROUNDS
        assert len(input_manifest["inputs"]) == 64
        watched[str(corpus / "INPUTS.json")] = corpus_info
        sys.path.insert(0, str(source))
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        from tools.qualify_hia_cold_qualification_codec_lz import decode
        inputs = []
        for ordinal, row in enumerate(input_manifest["inputs"]):
            assert row["ordinal"] == ordinal
            encoded, encoded_info = physical(corpus / row["encoded_path"])
            wanted, wanted_info = physical(corpus / row["expected_path"])
            assert len(encoded) == row["encoded_bytes"] and sha(encoded) == row["encoded_sha256"]
            assert len(wanted) == row["raw_bytes"] and sha(wanted) == row["expected_sha256"]
            assert decode(encoded) == wanted
            watched[str(corpus / row["encoded_path"])] = encoded_info
            watched[str(corpus / row["expected_path"])] = wanted_info
            inputs.append((row, encoded, wanted))
        image_bytes = {}
        for label in ("archive-old", "archive-new"):
            item = original["products"][label]["probe_flat"]
            raw, info = physical(item["path"])
            assert info["bytes"] == item["bytes"] and info["sha256"] == item["sha256"] == plan["images"][label]["sha256"]
            image_bytes[label] = raw
            watched[item["path"]] = info
        result["plan"] = plan_info
        result["host"] = {"uname": list(os.uname()), "python": sys.version,
                          "affinity": sorted(os.sched_getaffinity(0)),
                          "cpu_count": os.cpu_count(), "clock_ticks": os.sysconf("SC_CLK_TCK")}
        cpuinfo = Path("/proc/cpuinfo").read_bytes()
        save(out / "cpuinfo.txt", cpuinfo)
        initial = (bytes(range(256)) * ((WORK + 1 + 255) // 256))[:WORK + 1]
        save(out / "workspace-initial.bin", initial)
        save(out / "PRECHECK.json", js({"passed": True, "watched": watched,
                                        "source_files": result["source_files"], "host": result["host"],
                                        "preparation_ns": time.monotonic_ns() - began}))
        compare = ctypes.CDLL(None).memcmp
        compare.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
        compare.restype = ctypes.c_int
        prepared_inputs = []
        for row, encoded, wanted in inputs:
            encoded_buffer = ctypes.create_string_buffer(encoded, len(encoded))
            wanted_buffer = ctypes.create_string_buffer(wanted, len(wanted))
            wire = struct.pack("<Q", len(encoded))
            input_buffer = ctypes.create_string_buffer(GUARD + wire + GUARD, 40)
            prepared_inputs.append((row, encoded, wanted, encoded_buffer, wanted_buffer, wire, input_buffer))
        for slot, label in enumerate(SLOTS):
            current_index = slot
            current_folder = out / f"slot-{slot}-{label}"
            current_folder.mkdir(mode=0o700)
            current_rows = []
            image = NativeHiaJsonImage(image_bytes[label], sha(image_bytes[label]))
            buffer = ctypes.create_string_buffer(GUARD + initial + GUARD, WORK + 33)
            address = ctypes.addressof(buffer) + 16
            expected = ctypes.create_string_buffer(initial, WORK + 1)
            expected_address = ctypes.addressof(expected)
            output = ctypes.create_string_buffer(GUARD + b"preserve" + GUARD, 40)
            started = time.monotonic_ns()
            usage_before = resource.getrusage(resource.RUSAGE_SELF)
            save(current_folder / "START.json", js({"slot": slot, "image": label,
                "sha256": sha(image_bytes[label]), "start_monotonic_ns": started,
                "rounds": ROUNDS, "inputs": 64, "calls": 4096}))
            for round_number in range(ROUNDS):
                for row, encoded, wanted, encoded_buffer, wanted_buffer, wire, input_buffer in prepared_inputs:
                    ctypes.memmove(address + 800000, encoded_buffer, len(encoded))
                    ctypes.memmove(expected_address + 800000, encoded_buffer, len(encoded))
                    ctypes.memmove(expected_address + 940000, wanted_buffer, len(wanted))
                    cpu0 = time.process_time_ns()
                    wall0 = time.monotonic_ns()
                    rc = int(image._entry(ctypes.byref(input_buffer, 16), 8,
                                           ctypes.byref(output, 16), 8, address, WORK))
                    wall1 = time.monotonic_ns()
                    cpu1 = time.process_time_ns()
                    assert rc == len(wanted), (slot, round_number, row["ordinal"], rc)
                    assert compare(address, expected_address, WORK + 1) == 0, (slot, round_number, row["ordinal"])
                    assert input_buffer.raw == GUARD + wire + GUARD
                    assert output.raw == GUARD + b"preserve" + GUARD
                    assert ctypes.string_at(address - 16, 16) == GUARD
                    assert ctypes.string_at(address + WORK + 1, 16) == GUARD
                    current_rows.append({"ordinal": len(current_rows), "round": round_number,
                        "input": row["ordinal"], "input_sha256": row["encoded_sha256"],
                        "output_sha256": row["expected_sha256"], "result": rc,
                        "monotonic_start_ns": wall0, "monotonic_end_ns": wall1,
                        "native_observed_wall_ns": wall1-wall0,
                        "native_observed_process_cpu_ns": cpu1-cpu0,
                        "full_workspace_equal": True, "canaries_unchanged": True})
            ended = time.monotonic_ns()
            usage_after = resource.getrusage(resource.RUSAGE_SELF)
            assert len(current_rows) == 4096
            final = ctypes.string_at(address, WORK + 1)
            assert final == expected.raw
            final_info = save(current_folder / "workspace-final.bin", final)
            rows_info = save(current_folder / "calls.jsonl", b"".join(
                (json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n").encode() for r in current_rows))
            summary = {"slot": slot, "image": label, "passed": True, "calls": len(current_rows),
                "native_observed_wall_ns": sum(r["native_observed_wall_ns"] for r in current_rows),
                "native_observed_process_cpu_ns": sum(r["native_observed_process_cpu_ns"] for r in current_rows),
                "complete_slot_wall_ns": ended-started,
                "complete_slot_user_seconds": usage_after.ru_utime-usage_before.ru_utime,
                "complete_slot_system_seconds": usage_after.ru_stime-usage_before.ru_stime,
                "final_workspace": final_info, "call_records": rows_info,
                "measurement_overhead_subtracted": False}
            save(current_folder / "REPORT.json", js(summary))
            result["slots"].append(summary)
            current_rows = []
            current_folder = None
            print(json.dumps({"slot": slot, "image": label, "passed": True,
                  "native_seconds": summary["native_observed_wall_ns"]/1e9,
                  "slot_seconds": summary["complete_slot_wall_ns"]/1e9}), flush=True)
        assert len(result["slots"]) == 4
        for path, before in watched.items():
            _, after = physical(path)
            assert before == after, path
        verify_source(source, inventory)
        result["inputs_unchanged"] = True
        old = [s for s in result["slots"] if s["image"] == "archive-old"]
        new = [s for s in result["slots"] if s["image"] == "archive-new"]
        result["comparison"] = {}
        for metric in ("native_observed_wall_ns", "native_observed_process_cpu_ns", "complete_slot_wall_ns"):
            a = sum(s[metric] for s in old) / 2
            b = sum(s[metric] for s in new) / 2
            result["comparison"][metric] = {"old_mean": a, "new_mean": b,
                "new_over_old": b/a, "reduction_percent": 100*(1-b/a), "samples_per_arm": 2}
        result["passed"] = True
    except BaseException:
        result["interrupted"] = True
        result["error"] = traceback.format_exc()
        if current_folder is not None:
            save(current_folder / "PARTIAL-calls.jsonl", b"".join(
                (json.dumps(r, sort_keys=True, separators=(",", ":"))+"\n").encode() for r in current_rows))
            result["partial_slot"] = {"slot": current_index, "complete_calls": len(current_rows)}
        raise
    finally:
        result["complete_observer_wall_ns"] = time.monotonic_ns() - began
        item = save(out / "REPORT.json", js(result))
        print(json.dumps({"report": item, "passed": result["passed"],
                          "comparison": result.get("comparison"),
                          "seconds": result["complete_observer_wall_ns"]/1e9}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
