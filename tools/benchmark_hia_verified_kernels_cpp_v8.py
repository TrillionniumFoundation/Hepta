"""Fresh original v7 plus one complete shuffled current C++ comparison.

No case selection, resume, or timing import is supported. The external owner
must retain this process's original terminal state and all cleanup costs.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import shutil
import statistics
import subprocess
import sys
import time

OVERLAY = Path(__file__).resolve().parents[1]
PROTOCOL = "benchmarks/hia_verified_kernels/PROTOCOL_CPP_V8.json"
PROTOCOL_SHA = "97dbb4eec7b48f205a907915ea9d8c0474e59a4bc2e52a39874518d84b3f3c68"
CURRENT_READER = "tools/read_hia_verified_kernel_campaign_v6_current_linker_v8.py"
CURRENT_READER_SHA = "ad7379f01cd718b21143e9a8ec7159a0ec9b37709dd135356e0e798b6f9b44c7"
COMMIT = "7cefea36b70420a8e9d69b0c36a6f013335c6f12"
TREE = "262cb104d3fb16da4b7d6f5072371429cb018eff"
MASK = (1 << 64) - 1
SIMD_FEATURES = {
    "sse2": "__SSE2__", "sse3": "__SSE3__", "ssse3": "__SSSE3__",
    "sse4.1": "__SSE4_1__", "sse4.2": "__SSE4_2__", "avx": "__AVX__",
    "avx2": "__AVX2__", "fma": "__FMA__", "avx512f": "__AVX512F__",
    "avx512dq": "__AVX512DQ__", "avx512cd": "__AVX512CD__",
    "avx512bw": "__AVX512BW__", "avx512vl": "__AVX512VL__",
    "avx512ifma": "__AVX512IFMA__", "avx512vbmi": "__AVX512VBMI__",
    "avx512vbmi2": "__AVX512VBMI2__", "avx512vnni": "__AVX512VNNI__",
    "avx512bitalg": "__AVX512BITALG__", "avx512vpopcntdq": "__AVX512VPOPCNTDQ__",
    "avx512vp2intersect": "__AVX512VP2INTERSECT__", "avx512bf16": "__AVX512BF16__",
}

def require(value, message):
    if not value:
        raise ValueError(message)

def strict_json(raw):
    def pairs(rows):
        answer = {}
        for key, value in rows:
            require(key not in answer, "duplicate JSON key: " + key)
            answer[key] = value
        return answer
    def reject(value):
        raise ValueError("nonfinite JSON: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

def pin(path):
    path = Path(path).absolute()
    resolved = path.resolve(strict=True)
    before = resolved.stat()
    require(resolved.is_file(), "regular file required")
    raw = resolved.read_bytes()
    after = resolved.stat()
    fields = lambda item: (item.st_dev, item.st_ino, item.st_size, item.st_mode,
                           item.st_mtime_ns, item.st_ctime_ns)
    require(fields(before) == fields(after) and len(raw) == before.st_size, "file changed during read")
    return {"path": str(path), "resolved_path": str(resolved), "bytes": len(raw),
            "sha256": sha256(raw).hexdigest(), "mode": before.st_mode & 0o777,
            "device": before.st_dev, "inode": before.st_ino}

def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value

def input_snapshot(root):
    protocol_path = OVERLAY / PROTOCOL
    raw = protocol_path.read_bytes()
    require(sha256(raw).hexdigest() == PROTOCOL_SHA, "frozen v8 protocol bytes differ")
    protocol = strict_json(raw)
    identities = {}
    for row in protocol["original_source_pins"]:
        observed = pin(root / row["path"])
        require((observed["bytes"], observed["sha256"]) == (row["bytes"], row["sha256"]),
                "original source bytes differ: " + row["path"])
        identities["base/" + row["path"]] = observed
    for row in [protocol["cpp_source"], protocol["current_linker_profile"]]:
        observed = pin(OVERLAY / row["path"])
        require((observed["bytes"], observed["sha256"]) == (row["bytes"], row["sha256"]),
                "v8 declared input differs: " + row["path"])
        identities["overlay/" + row["path"]] = observed
    require(pin(OVERLAY / CURRENT_READER)["sha256"] == CURRENT_READER_SHA,
            "explicit current-linker reader differs")
    for relative in [PROTOCOL, CURRENT_READER, "tools/benchmark_hia_verified_kernels_cpp_v8.py",
                     "tools/read_hia_verified_kernel_cpp_campaign_v8.py"]:
        identities["overlay/" + relative] = pin(OVERLAY / relative)
    original = module(root / "tools/benchmark_hia_verified_kernels_layout.py", "v8_original_v7")
    original.read_protocol(root)
    return protocol, identities, original

def comparison_inventory(original):
    cases = [dict(row, phase="current-comparison") for row in original.controlled_inventory()]
    for mode in ("sum", "zero", "copy"):
        for length in original.LENGTHS:
            layouts = [(131072, "src-low")] if mode != "copy" else [
                (gap, order) for gap in (131072, 131136) for order in ("src-low", "src-high")]
            for gap, order in layouts:
                cases.append({"mode": mode, "arm": "cpp", "length": length,
                              "layout": "phase0-reduction" if mode != "copy" else f"phase0-gap{gap}-{order}",
                              "gap": gap, "address_order": order, "phase": "current-comparison"})
    cases += [{"mode": "scalar", "arm": arm, "length": 0, "layout": None, "phase": "current-comparison"}
              for arm in ("scalar-direct", "scalar-verified", "c", "rust", "cpp")]
    require(len(cases) == len({canonical(row) for row in cases}) == 1661, "complete comparison differs")
    require(sum(row["arm"] == "cpp" for row in cases) == 139, "C++ inventory differs")
    cases.sort(key=canonical)
    random.Random(20261205).shuffle(cases)
    return cases

def feature_mapping(macros, cfg):
    declared_cpp = {line.split()[1] for line in macros.splitlines() if line.startswith("#define ")}
    declared_rust = set(re.findall(r'^target_feature="([^"]+)"$', cfg, flags=re.M))
    mapping = {name: {"cpp": macro in declared_cpp, "rust": name in declared_rust}
               for name, macro in SIMD_FEATURES.items()}
    require(all(row["cpp"] == row["rust"] for row in mapping.values()),
            "declared native SIMD availability differs between C++ and Rust")
    require(mapping["avx2"]["cpp"] and mapping["avx512f"]["cpp"], "full original wide inventory unavailable")
    return mapping

def scalar_samples(samples, calls, checksum):
    require(len(samples) == 21 and [s["batch"] for s in samples] == list(range(21)),
            "scalar sample inventory differs")
    for s in samples:
        require(type(s["calls"]) is int and s["calls"] == calls and
                type(s["checksum"]) is int and s["checksum"] == checksum and
                type(s["elapsed_ns"]) is int and s["elapsed_ns"] > 0 and
                type(s["ns_per_call"]) in (int, float) and math.isfinite(s["ns_per_call"]) and
                abs(s["ns_per_call"] - s["elapsed_ns"] / calls) <= 5.1e-10, "invalid scalar sample")

def benchmark(root, destination, *, cpu, cc, cxx, rustc, solver_library=None):
    root = Path(root).resolve(strict=True)
    destination = Path(destination).absolute()
    destination.mkdir(parents=False, exist_ok=False)
    logs = destination / "logs"
    logs.mkdir()
    began = time.monotonic_ns()
    report = {"schema": "hepta.hia.verified-kernel-microbench.v8.cpp-campaign",
              "ok": False, "status": "running", "commands": [], "rows": [],
              "started_utc": datetime.now(timezone.utc).isoformat(),
              "cost_complete": False, "whole_process_owner_required": True,
              "experimental_model_calls": 0, "development_model_cost": "unknown; not recorded as zero",
              "service_deployment": "not applicable",
              "historical_timing_reused": False, "whole_source_qualified": False}
    command_labels = set()

    def save():
        raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
        pending = destination / ".RESULT.pending"
        with pending.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, destination / "RESULT.json")

    def run(argv, label, timeout=120, allow_nonzero=False):
        require(label not in command_labels and re.fullmatch("[A-Za-z0-9_.-]+", label), "duplicate/invalid command label")
        command_labels.add(label)
        argv = [str(x) for x in argv]
        tick = time.monotonic_ns()
        out = logs / (label + ".stdout")
        err = logs / (label + ".stderr")
        error = None
        code = None
        timed_out = False
        child = None
        with out.open("xb") as stdout, err.open("xb") as stderr:
            try:
                child = subprocess.Popen(argv, cwd=root, stdin=subprocess.DEVNULL,
                                         stdout=stdout, stderr=stderr)
                code = child.wait(timeout=timeout)
            except subprocess.TimeoutExpired as exc:
                timed_out = True
                error = {"type": type(exc).__name__, "message": str(exc)}
                child.kill()
                child.wait()
            except BaseException as exc:
                error = {"type": type(exc).__name__, "message": str(exc)}
                if child is not None and child.poll() is None:
                    child.kill()
                    child.wait()
            stdout.flush()
            stderr.flush()
            os.fsync(stdout.fileno())
            os.fsync(stderr.fileno())
        row = {"argv": argv, "label": label, "returncode": code, "timed_out": timed_out,
               "error": error, "wall_ns": time.monotonic_ns() - tick,
               "stdout": pin(out), "stderr": pin(err),
               "descendant_custody": "external owned process receipt required"}
        report["commands"].append(row)
        require(row["stdout"]["bytes"] <= 64 << 20 and row["stderr"]["bytes"] <= 64 << 20,
                "command output exceeded retained bound")
        if error is not None or (code != 0 and not allow_nonzero):
            save()
            raise RuntimeError("command failed: " + label)
        return out.read_bytes(), err.read_bytes(), row

    try:
        require(platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"},
                "current full native x86-64 host required")
        forbidden = [name for name in os.environ if name.startswith(("LD_", "DYLD_")) or name in
                     {"GLIBC_TUNABLES", "PYTHONPATH", "PYTHONHOME", "RUSTC_WRAPPER",
                      "RUSTC_WORKSPACE_WRAPPER", "RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS"}]
        require(not forbidden, "unreviewed execution environment keys: " + ",".join(sorted(forbidden)))
        protocol, snapshot, original = input_snapshot(root)
        report.update(protocol=protocol, protocol_sha256=PROTOCOL_SHA, source_inputs=snapshot,
                      base_source=str(root), overlay=str(OVERLAY),
                      current_linker_profile=strict_json((OVERLAY / protocol["current_linker_profile"]["path"]).read_bytes()))
        require(cpu in os.sched_getaffinity(0), "CPU outside allowed affinity")
        report["host"] = {"node": platform.node(), "platform": platform.platform(), "cpu": cpu,
                          "initial_affinity": sorted(os.sched_getaffinity(0)),
                          "cpuinfo": Path("/proc/cpuinfo").read_text(),
                          "loadavg_before": Path("/proc/loadavg").read_text().strip()}
        os.sched_setaffinity(0, {cpu})
        report["host"]["actual_affinity"] = sorted(os.sched_getaffinity(0))
        raw, _, _ = run(["git", "--no-replace-objects", "rev-parse", "HEAD", "HEAD^{tree}"], "source-before")
        require(raw.decode().splitlines() == [COMMIT, TREE], "exact public D source required")
        raw, _, _ = run(["git", "--no-replace-objects", "status", "--porcelain=v1", "--untracked-files=no"], "source-status-before")
        require(raw == b"", "tracked source is dirty")
        report["source_commit"], report["source_tree"] = COMMIT, TREE
        report["toolchain"] = {}
        for name, value in [("cc", cc), ("cxx", cxx), ("rustc", rustc)]:
            found = shutil.which(value)
            require(found is not None, "missing compiler: " + name)
            identity = pin(found)
            version, _, _ = run([identity["path"], "--version"], name + "-version")
            identity["version"] = version.decode().strip()
            report["toolchain"][name] = identity
        cc, cxx, rustc = [report["toolchain"][name]["path"] for name in ("cc", "cxx", "rustc")]
        cfg, _, _ = run([rustc, "--print", "cfg", "-C", "target-cpu=native"], "rust-native-cfg")
        empty = destination / "empty.cpp"
        empty.write_bytes(b"")
        macros, _, _ = run([cxx, "-march=native", "-dM", "-E", "-x", "c++", empty], "cpp-native-macros")
        report["declared_native_simd_mapping"] = feature_mapping(macros.decode(), cfg.decode())
        sysroot, _, _ = run([rustc, "--print", "sysroot"], "rust-actual-sysroot")
        report["actual_rustc"] = pin(Path(sysroot.decode().strip()) / "bin/rustc")
        save()
        legacy_root = destination / "original-v7"
        run([sys.executable, "-I", "-B", root / "tools/benchmark_hia_verified_kernels_layout.py",
             "--output", legacy_root, "--cpu", cpu, "--cc", cc, "--rustc", rustc], "full-original-v7", 7200)
        old_result = legacy_root / "RESULT.json"
        old = strict_json(old_result.read_bytes())
        require(old["ok"] is True and old["status"] == "completed" and len(old["rows"]) == 2281 and
                sum(len(row["samples"]) for row in old["rows"]) == 47901, "original full v7 is incomplete")
        report["legacy_campaign"] = {"result": pin(old_result), "cases": 2281, "samples": 47901,
                                      "fresh_execution": True}
        common = ["--root", root, "--result", old_result, "--expected-commit", COMMIT]
        if solver_library:
            common += ["--solver-library", solver_library]
        _, old_error, old_command = run([sys.executable, "-I", "-B",
             root / "tools/read_hia_verified_kernel_layout_campaign_v7.py", *common],
             "unchanged-historical-v7-reader", 180, allow_nonzero=True)
        require(old_command["returncode"] == 1 and b"old linker identity changed" in old_error,
                "historical reader differs beyond the declared current linker identity")
        report["historical_readback"] = {"passed": False, "label": old_command["label"],
                                        "expected_current_difference": "GNU ld executable identity",
                                        "historical_qualification_reused": False}
        current_args = [sys.executable, "-I", "-B", OVERLAY / "tools/read_hia_verified_kernel_cpp_campaign_v8.py",
                        "--root", root, "--original-v7", old_result]
        if solver_library:
            current_args += ["--solver-library", solver_library]
        checked, _, _ = run(current_args, "current-v8-original-inventory-reader", 180)
        report["current_original_readback"] = strict_json(checked)
        require(report["current_original_readback"]["ok"] is True, "new explicit-profile readback failed")
        v6root = legacy_root / "original-v6"
        v6 = strict_json((v6root / "RESULT.json").read_bytes())
        cpp = destination / "reference-cpp.so"
        run([cxx, *protocol["cpp_flags"], OVERLAY / protocol["cpp_source"]["path"], "-o", cpp], "build-cpp")
        image = cpp.read_bytes()
        require(image[:6] == b"\x7fELF\x02\x01" and int.from_bytes(image[16:18], "little") == 3 and
                int.from_bytes(image[18:20], "little") == 62, "C++ output must be ELF64 x86-64 ET_DYN")
        run(["objdump", "-d", cpp], "cpp-complete-disassembly")
        symbols, _, _ = run(["nm", "-D", "--defined-only", cpp], "cpp-exported-symbols")
        exports = {line.split()[-1] for line in symbols.decode().splitlines() if line.split()}
        require({"reference_madd", "reference_sum", "reference_zero", "reference_copy"} <= exports,
                "C++ C ABI exports missing")
        dynamic, _, _ = run(["readelf", "-d", cpp], "cpp-dynamic-dependencies")
        needed = re.findall(r"Shared library: \[([^\]]+)\]", dynamic.decode())
        require(needed == ["libc.so.6"], "C++ introduced an unbound runtime dependency")
        report["cpp_image"] = pin(cpp)
        report["cpp_needed"] = needed
        original_rows = {(row["mode"], row["arm"], row["length"]): row for row in v6["rows"]}
        scalar_checksum = original_rows["scalar", "rust", 0]["samples"][0]["checksum"]
        binaries = [v6root / name for name in v6["binaries"]] + [legacy_root / "driver-layout", cpp]
        report["binaries_before"] = {str(p): pin(p) for p in binaries}
        runtime, _, _ = run([v6root / "runtime-identity"], "runtime-before-comparison")
        require(runtime == (v6root / "runtime-identity-after.stdout").read_bytes(), "libc/IFUNC changed")
        report["runtime_dependency"] = v6["runtime_dependency"]
        report["runtime_file_before"] = pin(v6["runtime_dependency"]["libc_path"])
        order = comparison_inventory(original)
        report["case_order"] = order
        cpp_spans = [row for row in order if row["arm"] == "cpp" and row["mode"] != "scalar"]
        report["cpp_validation_labels"] = []
        for i, case in enumerate(cpp_spans):
            calls = protocol["span_iterations"][str(case["length"])]
            label = f"validate-cpp-{i:03d}"
            output, _, _ = run([legacy_root / "driver-layout", case["mode"], cpp, "reference_" + case["mode"],
                               21, calls, case["length"], case["gap"], case["address_order"], "--validate-only"], label)
            records = [strict_json(line) for line in output.splitlines()]
            require(len(records) == 2 and records[0]["validation_only"] is True and
                    records[1]["record"] == "validation" and records[1]["ok"] is True and
                    records[1]["timed_samples"] == 0 and records[1]["offsets_checked"] == 16,
                    "C++ full untimed layout validation failed")
            report["cpp_validation_labels"].append(label)
        require(len(report["cpp_validation_labels"]) == 138, "incomplete C++ functional inventory")
        save()
        with (destination / "comparison-rows.jsonl").open("xb") as retained:
            for i, case in enumerate(order):
                mode, arm, length = case["mode"], case["arm"], case["length"]
                if arm == "cpp":
                    library, symbol = cpp, "reference_madd" if mode == "scalar" else "reference_" + mode
                else:
                    old_row = original_rows[mode, arm, length]
                    library, symbol = v6root / old_row["library"], old_row["symbol"]
                calls = protocol["scalar_iterations"] if mode == "scalar" else protocol["span_iterations"][str(length)]
                label = f"comparison-{i:04d}"
                argv = [v6root / "driver", mode, library, symbol, 21, calls, length] if mode == "scalar" else [
                    legacy_root / "driver-layout", mode, library, symbol, 21, calls, length,
                    case["gap"], case["address_order"]]
                output, _, _ = run(argv, label)
                records = [strict_json(line) for line in output.splitlines()]
                if mode == "scalar":
                    samples = records
                    scalar_samples(samples, calls, scalar_checksum)
                    observation = None
                else:
                    require(len(records) == 22, "layout or sample rows missing")
                    observation, samples = records[0], records[1:]
                    require(observation["cpu"] == cpu, "actual comparison CPU changed")
                    original.validate_samples(case, observation, samples, calls)
                row = dict(case, library=str(library), symbol=symbol, command_label=label,
                           layout_observation=observation, samples=samples,
                           median_ns_per_call=statistics.median(s["ns_per_call"] for s in samples),
                           max_ns_per_call=max(s["ns_per_call"] for s in samples))
                report["rows"].append(row)
                retained.write((canonical(row) + "\n").encode())
                retained.flush()
                os.fsync(retained.fileno())
                if (i + 1) % 128 == 0:
                    save()
                    print(canonical({"phase": "comparison", "completed_cases": i + 1, "required_cases": 1661}), flush=True)
        require(len(report["rows"]) == 1661 and sum(len(r["samples"]) for r in report["rows"]) == 34881,
                "comparison complete inventory failed")
        after_runtime, _, _ = run([v6root / "runtime-identity"], "runtime-after-comparison")
        require(after_runtime == runtime, "runtime IFUNC changed during comparison")
        report["binaries_after"] = {str(p): pin(p) for p in binaries}
        require(report["binaries_after"] == report["binaries_before"], "same-build binaries changed")
        require(pin(v6["runtime_dependency"]["libc_path"]) == report["runtime_file_before"], "libc file changed")
        for name, identity in report["toolchain"].items():
            require(pin(identity["path"]) == {k: v for k, v in identity.items() if k != "version"}, "compiler changed: " + name)
        require(pin(report["actual_rustc"]["path"]) == report["actual_rustc"], "actual Rust compiler changed")
        require(input_snapshot(root)[1] == snapshot, "source/profile/reader bytes changed")
        require(pin(old_result) == report["legacy_campaign"]["result"], "original v7 result changed")
        report["affinity_after"] = sorted(os.sched_getaffinity(0))
        require(report["affinity_after"] == [cpu], "affinity changed")
        raw, _, _ = run(["git", "--no-replace-objects", "rev-parse", "HEAD", "HEAD^{tree}"], "source-after")
        require(raw.decode().splitlines() == [COMMIT, TREE], "source identity changed")
        raw, _, _ = run(["git", "--no-replace-objects", "status", "--porcelain=v1", "--untracked-files=no"], "source-status-after")
        require(raw == b"", "tracked source changed")
        report.update(ok=True, status="completed", total_cases=3942, total_samples=82782)
    except BaseException as exc:
        report.update(ok=False, status="failed", error={"type": type(exc).__name__, "message": str(exc)})
    finally:
        report["elapsed_ns_before_final_persistence"] = time.monotonic_ns() - began
        report["completed_utc"] = datetime.now(timezone.utc).isoformat()
        report["known_subprocess_wall_ns"] = sum(row["wall_ns"] for row in report["commands"])
        report["cost_boundary"] = "external owner must include this final write, process exit, cleanup and later readback"
        save()
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--cpu", type=int, default=15)
    parser.add_argument("--cc", default="/usr/bin/gcc")
    parser.add_argument("--cxx", default="/usr/bin/g++")
    parser.add_argument("--rustc", default="/home/qq/.cargo/bin/rustc")
    parser.add_argument("--solver-library")
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    if args.plan_only:
        protocol, _, original = input_snapshot(args.source)
        order = comparison_inventory(original)
        print(canonical({"ok": True, "scope": "inventory only; no native build, proof or timing",
                         "original_cases": 2281, "comparison_cases": len(order), "total_cases": 3942,
                         "total_samples": 82782, "protocol_sha256": PROTOCOL_SHA}))
        return 0
    require(args.output is not None, "fresh output required")
    result = benchmark(args.source, args.output, cpu=args.cpu, cc=args.cc, cxx=args.cxx,
                       rustc=args.rustc, solver_library=args.solver_library)
    print(canonical({"ok": result["ok"], "status": result["status"], "comparison_cases": len(result["rows"]),
                     "output": str(args.output), "error": result.get("error")}), flush=True)
    return 0 if result["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
