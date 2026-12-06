"""Independent readback of the explicit v8 current-linker C++ campaign.

The unchanged historical readers remain in the base checkout. This reader uses
a separately named v6 derivative for the one predeclared current ld identity.
It retains every original workload, sample, proof, binary and source check.
It does not run a benchmark, import historical timings, or grant installation.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import importlib.util
import json
import math
from pathlib import Path
import random
import re
import statistics
import sys

OVERLAY = Path(__file__).resolve().parents[1]
PROTOCOL = "benchmarks/hia_verified_kernels/PROTOCOL_CPP_V8.json"
PROTOCOL_SHA = "97dbb4eec7b48f205a907915ea9d8c0474e59a4bc2e52a39874518d84b3f3c68"
CURRENT_READER = "tools/read_hia_verified_kernel_campaign_v6_current_linker_v8.py"
CURRENT_READER_SHA = "ad7379f01cd718b21143e9a8ec7159a0ec9b37709dd135356e0e798b6f9b44c7"
COMMIT = "7cefea36b70420a8e9d69b0c36a6f013335c6f12"
TREE = "262cb104d3fb16da4b7d6f5072371429cb018eff"
MASK = (1 << 64) - 1

def require(value, message):
    if not value:
        raise ValueError(message)

def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON field")
            result[key] = value
        return result
    def reject(value):
        raise ValueError("nonfinite JSON: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)

def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()

def identity(path):
    path = Path(path).absolute()
    resolved = path.resolve(strict=True)
    before = resolved.stat()
    raw = resolved.read_bytes()
    after = resolved.stat()
    fields = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mode, s.st_mtime_ns, s.st_ctime_ns)
    require(resolved.is_file() and fields(before) == fields(after), "input changed during read")
    return {"path": str(path), "resolved_path": str(resolved), "bytes": len(raw),
            "sha256": sha256(raw).hexdigest(), "mode": before.st_mode & 0o777,
            "device": before.st_dev, "inode": before.st_ino}

def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value

def inputs(root):
    raw = (OVERLAY / PROTOCOL).read_bytes()
    require(sha256(raw).hexdigest() == PROTOCOL_SHA, "complete frozen v8 protocol differs")
    protocol = strict_json(raw)
    for pin in protocol["original_source_pins"]:
        actual = (root / pin["path"]).read_bytes()
        require(len(actual) == pin["bytes"] and sha256(actual).hexdigest() == pin["sha256"],
                "original fixed source differs: " + pin["path"])
    for pin in [protocol["cpp_source"], protocol["current_linker_profile"]]:
        actual = (OVERLAY / pin["path"]).read_bytes()
        require(len(actual) == pin["bytes"] and sha256(actual).hexdigest() == pin["sha256"],
                "predeclared v8 input differs: " + pin["path"])
    require(digest(OVERLAY / CURRENT_READER) == CURRENT_READER_SHA, "new explicit-profile reader differs")
    current = strict_json((OVERLAY / protocol["current_linker_profile"]["path"]).read_bytes())
    v6 = load_module(OVERLAY / CURRENT_READER, "cpp_v8_current_v6_reader")
    v7 = load_module(root / "tools/read_hia_verified_kernel_layout_campaign_v7.py", "cpp_v8_original_v7_reader")
    previous_path = root / v6.PREVIOUS_RELATIVE
    previous, previous_bytes = v6.read_json(previous_path)
    require(sha256(previous_bytes).hexdigest() == v6.PREVIOUS_JSON_SHA256 and
            digest(previous_path) == v6.PREVIOUS_GZIP_SHA256,
            "historical authority changed")
    old_protocol, profiles, audited = v6.audit_protocol(root, previous)
    return protocol, current, v6, v7, previous, old_protocol, profiles, audited

class CurrentV6:
    def __init__(self, module, profile):
        self.module = module
        self.profile = profile
    def __getattr__(self, name):
        return getattr(self.module, name)
    def readback(self, *args, **kwargs):
        return self.module.readback(*args, **kwargs, current_linker_profile=self.profile)

def original_readback(root, path, prepared, solver_library=None):
    protocol, current, v6, v7, previous, old_protocol, profiles, audit = prepared
    checked = v7.readback(root, path, CurrentV6(v6, current), previous, old_protocol, profiles,
                          expected_commit=COMMIT, solver_library=solver_library)
    require(checked["ok"] is True, "current-profile original v7 readback failed")
    return checked

def expected_comparison(v6, old_protocol):
    cases = []
    # This construction uses the original independent reader, never the writer.
    for mode, arm, length in v6.expected_cases(old_protocol):
        if mode == "scalar":
            cases.append(dict(mode=mode, arm=arm, length=length, layout=None, phase="current-comparison"))
            continue
        layouts = [(131072, "src-low")] if mode != "copy" else [
            (131072, "src-low"), (131072, "src-high"), (131136, "src-low"), (131136, "src-high")]
        for gap, order in layouts:
            cases.append(dict(mode=mode, arm=arm, length=length, gap=gap, address_order=order,
                              layout="phase0-reduction" if mode != "copy" else "phase0-gap" + str(gap) + "-" + order,
                              phase="current-comparison"))
    for mode in ("sum", "zero", "copy"):
        for length in old_protocol["lengths"]:
            layouts = [(131072, "src-low")] if mode != "copy" else [
                (131072, "src-low"), (131072, "src-high"), (131136, "src-low"), (131136, "src-high")]
            for gap, order in layouts:
                cases.append(dict(mode=mode, arm="cpp", length=length, gap=gap, address_order=order,
                                  layout="phase0-reduction" if mode != "copy" else "phase0-gap" + str(gap) + "-" + order,
                                  phase="current-comparison"))
    cases.append(dict(mode="scalar", arm="cpp", length=0, layout=None, phase="current-comparison"))
    require(len(cases) == len({wire(row) for row in cases}) == 1661 and
            sum(row["arm"] == "cpp" for row in cases) == 139, "independent full comparison inventory differs")
    cases.sort(key=wire)
    random.Random(20261205).shuffle(cases)
    return cases

def sample_check(sample, batch, calls, expected):
    require(type(sample["batch"]) is int and sample["batch"] == batch and
            type(sample["calls"]) is int and sample["calls"] == calls and
            type(sample["checksum"]) is int and sample["checksum"] == expected and
            type(sample["elapsed_ns"]) is int and sample["elapsed_ns"] > 0,
            "batch, iteration, checksum or elapsed nanoseconds differ")
    value = sample["ns_per_call"]
    require(type(value) in (float, int) and math.isfinite(value) and value > 0 and
            abs(value - sample["elapsed_ns"] / calls) <= 5.1e-10, "per-call time differs from raw nanoseconds")

def readback(root, path, prepared, solver_library=None):
    protocol, current, v6, v7, previous, old_protocol, profiles, audit = prepared
    evidence = path.parent.resolve()
    result = strict_json(path.read_bytes())
    require(result["schema"] == "hepta.hia.verified-kernel-microbench.v8.cpp-campaign" and
            result["ok"] is True and result["status"] == "completed", "v8 campaign did not complete")
    require(wire(result["protocol"]) == wire(protocol) and result["protocol_sha256"] == PROTOCOL_SHA,
            "result changed the frozen protocol")
    require(result["source_commit"] == COMMIT and result["source_tree"] == TREE and
            Path(result["base_source"]).resolve() == root and Path(result["overlay"]).resolve() == OVERLAY,
            "base source or overlay identity differs")
    require(result["cost_complete"] is False and result["whole_process_owner_required"] is True and
            type(result["experimental_model_calls"]) is int and result["experimental_model_calls"] == 0 and
            result["development_model_cost"] == "unknown; not recorded as zero",
            "unknown external or development-model costs were hidden")
    require(result["historical_timing_reused"] is False and result["whole_source_qualified"] is False,
            "scope overclaim")
    require(wire(result["current_linker_profile"]) == wire(current), "current linker profile changed")
    expected_source_keys = {"base/" + row["path"] for row in protocol["original_source_pins"]}
    expected_source_keys |= {"overlay/" + row["path"] for row in [protocol["cpp_source"], protocol["current_linker_profile"]]}
    expected_source_keys |= {"overlay/" + name for name in [PROTOCOL, CURRENT_READER,
        "tools/benchmark_hia_verified_kernels_cpp_v8.py", "tools/read_hia_verified_kernel_cpp_campaign_v8.py"]}
    require(set(result["source_inputs"]) == expected_source_keys, "source input inventory differs")
    for name, pin in result["source_inputs"].items():
        base, relative = name.split("/", 1)
        actual = identity((root if base == "base" else OVERLAY) / relative)
        require(pin == actual, "actual source input differs: " + name)
    old_path = evidence / "original-v7/RESULT.json"
    require(result["legacy_campaign"] == {"result": identity(old_path), "cases": 2281,
            "samples": 47901, "fresh_execution": True}, "fresh original-v7 result binding differs")
    checked_original = original_readback(root, old_path, prepared, solver_library)
    v6root = evidence / "original-v7/original-v6"
    original = strict_json((v6root / "RESULT.json").read_bytes())
    require(result["host"]["actual_affinity"] == result["affinity_after"] ==
            original["host"]["actual_affinity"] == [15], "same admitted CPU 15 required")
    order = expected_comparison(v6, old_protocol)
    require(wire(result["case_order"]) == wire(order) and len(result["rows"]) == 1661,
            "missing, duplicated, reordered or hidden comparison cases")
    labels = ["source-before", "source-status-before", "cc-version", "cxx-version", "rustc-version",
              "rust-native-cfg", "cpp-native-macros", "rust-actual-sysroot", "full-original-v7",
              "unchanged-historical-v7-reader", "current-v8-original-inventory-reader", "build-cpp",
              "cpp-complete-disassembly", "cpp-exported-symbols", "cpp-dynamic-dependencies",
              "runtime-before-comparison"]
    labels += [f"validate-cpp-{i:03d}" for i in range(138)]
    labels += [f"comparison-{i:04d}" for i in range(1661)]
    labels += ["runtime-after-comparison", "source-after", "source-status-after"]
    commands = result["commands"]
    require([c["label"] for c in commands] == labels and len(labels) == 1818,
            "complete fixed command inventory differs")
    by_label = {c["label"]: c for c in commands}
    for command in commands:
        allowed_failure = command["label"] == "unchanged-historical-v7-reader"
        require(command["returncode"] == (1 if allowed_failure else 0) and command["timed_out"] is False and
                command["error"] is None and type(command["wall_ns"]) is int and command["wall_ns"] >= 0,
                "a command failed, timed out, or lost its cost")
        for stream in ("stdout", "stderr"):
            actual = evidence / "logs" / (command["label"] + "." + stream)
            require(command[stream] == identity(actual), "original raw command output changed")
    def output(label, stream="stdout"):
        return (evidence / "logs" / (label + "." + stream)).read_bytes()
    historical = strict_json(output("unchanged-historical-v7-reader", "stderr"))
    require(historical["ok"] is False and historical["error"]["message"] == "old linker identity changed" and
            result["historical_readback"] == {"passed": False, "label": "unchanged-historical-v7-reader",
              "expected_current_difference": "GNU ld executable identity", "historical_qualification_reused": False},
            "original historical reader failure was not retained")
    current_original = strict_json(output("current-v8-original-inventory-reader"))
    require(current_original == result["current_original_readback"] and current_original["ok"] is True and
            current_original["original_v7_readback"] == checked_original,
            "recorded explicit-profile readback differs")
    require(result["known_subprocess_wall_ns"] == sum(c["wall_ns"] for c in commands) and
            type(result["elapsed_ns_before_final_persistence"]) is int and
            result["elapsed_ns_before_final_persistence"] >= result["known_subprocess_wall_ns"],
            "known command or complete inner elapsed costs differ")
    for name, tool in result["toolchain"].items():
        require(name in {"cc", "cxx", "rustc"} and
                identity(tool["path"]) == {k: v for k, v in tool.items() if k != "version"} and
                output(name + "-version").decode().strip() == tool["version"], "compiler identity changed")
    require(set(result["toolchain"]) == {"cc", "cxx", "rustc"}, "compiler inventory incomplete")
    require(result["toolchain"]["cxx"]["sha256"] ==
            "e6718f7e0c7d057c3ff77b550c603da9bc4030e3ede3c053705acce1293dbe4d",
            "predeclared current C++ compiler bytes differ")
    python = str(OVERLAY.parent / "python/bin/python")
    compiler_paths = {name: result["toolchain"][name]["path"] for name in ("cc", "cxx", "rustc")}
    expected_commands = {
        "source-before": ["git", "--no-replace-objects", "rev-parse", "HEAD", "HEAD^{tree}"],
        "source-after": ["git", "--no-replace-objects", "rev-parse", "HEAD", "HEAD^{tree}"],
        "source-status-before": ["git", "--no-replace-objects", "status", "--porcelain=v1", "--untracked-files=no"],
        "source-status-after": ["git", "--no-replace-objects", "status", "--porcelain=v1", "--untracked-files=no"],
        **{name + "-version": [compiler_paths[name], "--version"] for name in compiler_paths},
        "rust-native-cfg": [compiler_paths["rustc"], "--print", "cfg", "-C", "target-cpu=native"],
        "cpp-native-macros": [compiler_paths["cxx"], "-march=native", "-dM", "-E", "-x", "c++",
                              str(evidence / "empty.cpp")],
        "rust-actual-sysroot": [compiler_paths["rustc"], "--print", "sysroot"],
        "full-original-v7": [python, "-I", "-B", str(root / "tools/benchmark_hia_verified_kernels_layout.py"),
                            "--output", str(evidence / "original-v7"), "--cpu", "15",
                            "--cc", compiler_paths["cc"], "--rustc", compiler_paths["rustc"]],
        "unchanged-historical-v7-reader": [python, "-I", "-B",
            str(root / "tools/read_hia_verified_kernel_layout_campaign_v7.py"),
            "--root", str(root), "--result", str(old_path), "--expected-commit", COMMIT],
        "current-v8-original-inventory-reader": [python, "-I", "-B",
            str(OVERLAY / "tools/read_hia_verified_kernel_cpp_campaign_v8.py"),
            "--root", str(root), "--original-v7", str(old_path)],
        "runtime-before-comparison": [str(v6root / "runtime-identity")],
        "runtime-after-comparison": [str(v6root / "runtime-identity")],
    }
    if solver_library is not None:
        for label in ("unchanged-historical-v7-reader", "current-v8-original-inventory-reader"):
            expected_commands[label] += ["--solver-library", str(solver_library)]
    for label, argv in expected_commands.items():
        require(by_label[label]["argv"] == argv, "fixed observed command differs: " + label)
    require((evidence / "empty.cpp").read_bytes() == b"", "native macro probe input changed")
    for stage in ("before", "after"):
        require(output("source-" + stage).decode().splitlines() == [COMMIT, TREE] and
                output("source-status-" + stage) == b"", "original source identity or clean status differs")
    require(Path(output("rust-actual-sysroot").decode().strip()) / "bin/rustc" ==
            Path(result["actual_rustc"]["path"]), "Rust actual sysroot binding differs")
    for name in ("cc", "rustc"):
        require(result["toolchain"][name]["sha256"] == original["toolchain"][name]["sha256"],
                "C or Rust compiler differs between simultaneous arms")
    require(identity(result["actual_rustc"]["path"]) == result["actual_rustc"] and
            result["actual_rustc"]["sha256"] == previous["toolchain"]["rustc"]["compiler_sha256"],
            "actual Rust compiler differs")
    cpp = evidence / "reference-cpp.so"
    require(result["cpp_image"] == identity(cpp), "C++ shared library changed")
    image = cpp.read_bytes()
    require(image[:6] == b"\x7fELF\x02\x01" and int.from_bytes(image[16:18], "little") == 3 and
            int.from_bytes(image[18:20], "little") == 62, "C++ output is not x86-64 ELF64 ET_DYN")
    require(by_label["build-cpp"]["argv"] == [result["toolchain"]["cxx"]["path"],
            *protocol["cpp_flags"], str(OVERLAY / protocol["cpp_source"]["path"]), "-o", str(cpp)],
            "actual C++ build flags or source differs")
    require(by_label["cpp-complete-disassembly"]["argv"] == ["objdump", "-d", str(cpp)] and
            by_label["cpp-exported-symbols"]["argv"] == ["nm", "-D", "--defined-only", str(cpp)] and
            by_label["cpp-dynamic-dependencies"]["argv"] == ["readelf", "-d", str(cpp)],
            "C++ artifact observation command differs")
    exports = {line.split()[-1] for line in output("cpp-exported-symbols").decode().splitlines() if line.split()}
    require({"reference_madd", "reference_sum", "reference_zero", "reference_copy"} <= exports,
            "actual C++ ABI symbols missing")
    require(result["cpp_needed"] == re.findall(r"Shared library: \[([^\]]+)\]",
            output("cpp-dynamic-dependencies").decode()) == ["libc.so.6"], "unbound C++ dynamic dependency")
    expected_binaries = {str(v6root / name) for name in original["binaries"]}
    expected_binaries |= {str(evidence / "original-v7/driver-layout"), str(cpp)}
    require(set(result["binaries_before"]) == expected_binaries and
            result["binaries_after"] == result["binaries_before"], "same-build binary inventory changed")
    for name, pin in result["binaries_before"].items():
        require(identity(name) == pin, "retained binary bytes differ")
    require(result["runtime_dependency"] == original["runtime_dependency"] and
            result["runtime_file_before"] == identity(original["runtime_dependency"]["libc_path"]),
            "libc byte binding differs")
    require(output("runtime-before-comparison") == output("runtime-after-comparison") ==
            (v6root / "runtime-identity-after.stdout").read_bytes(), "runtime IFUNC changed")
    feature_macros = {
        "sse2":"__SSE2__", "sse3":"__SSE3__", "ssse3":"__SSSE3__", "sse4.1":"__SSE4_1__",
        "sse4.2":"__SSE4_2__", "avx":"__AVX__", "avx2":"__AVX2__", "fma":"__FMA__",
        "avx512f":"__AVX512F__", "avx512dq":"__AVX512DQ__", "avx512cd":"__AVX512CD__",
        "avx512bw":"__AVX512BW__", "avx512vl":"__AVX512VL__", "avx512ifma":"__AVX512IFMA__",
        "avx512vbmi":"__AVX512VBMI__", "avx512vbmi2":"__AVX512VBMI2__", "avx512vnni":"__AVX512VNNI__",
        "avx512bitalg":"__AVX512BITALG__", "avx512vpopcntdq":"__AVX512VPOPCNTDQ__",
        "avx512vp2intersect":"__AVX512VP2INTERSECT__", "avx512bf16":"__AVX512BF16__"}
    macros = {line.split()[1] for line in output("cpp-native-macros").decode().splitlines() if line.startswith("#define ")}
    cfg = set(re.findall(r'^target_feature="([^"]+)"$', output("rust-native-cfg").decode(), re.M))
    mapped = {k: {"cpp": v in macros, "rust": k in cfg} for k, v in feature_macros.items()}
    require(wire(mapped) == wire(result["declared_native_simd_mapping"]) and
            all(v["cpp"] == v["rust"] for v in mapped.values()) and
            mapped["avx512f"]["cpp"] and mapped["avx2"]["cpp"], "native SIMD capability mapping differs")
    checksums = v7.independent_checksums(old_protocol)
    scalar = 0x123456789abcdef
    for iteration in range(10000000):
        scalar = (scalar * 0x9e3779b97f4a7c15 + iteration) & MASK
    cpp_spans = [c for c in order if c["arm"] == "cpp" and c["mode"] != "scalar"]
    require(result["cpp_validation_labels"] == [f"validate-cpp-{i:03d}" for i in range(138)],
            "C++ untimed validation inventory incomplete")
    for i, case in enumerate(cpp_spans):
        label = f"validate-cpp-{i:03d}"
        calls = old_protocol["span_iterations"][str(case["length"])]
        argv = [str(evidence / "original-v7/driver-layout"), case["mode"], str(cpp), "reference_" + case["mode"],
                "21", str(calls), str(case["length"]), str(case["gap"]), case["address_order"], "--validate-only"]
        require(by_label[label]["argv"] == argv, "untimed C++ validation command changed")
        records = [strict_json(line) for line in output(label).splitlines()]
        require(len(records) == 2 and records[0]["validation_only"] is True, "untimed validation receipt missing")
        v7.validate_observation(dict(records[0], validation_only=False), case, [15])
        require(wire(records[1]) == wire({"record":"validation", "ok":True, "timed_samples":0,
            "length":case["length"], "offsets_checked":16, "checksum":checksums[case["mode"], case["length"]]}),
            "C++ validation failed or timed samples were substituted")
    retained_rows = [strict_json(line) for line in (evidence / "comparison-rows.jsonl").read_bytes().splitlines()]
    require(wire(retained_rows) == wire(result["rows"]), "retained row journal differs")
    samples_checked = 0
    for i, (case, row) in enumerate(zip(order, result["rows"])):
        require(all(type(row[k]) is type(value) and row[k] == value for k, value in case.items()),
                "comparison row identity differs")
        mode, arm, length = case["mode"], case["arm"], case["length"]
        if arm == "cpp":
            library, symbol = cpp, "reference_madd" if mode == "scalar" else "reference_" + mode
        else:
            name, symbol = v6.expected_binding((mode, arm, length))
            library = v6root / name
        label = f"comparison-{i:04d}"
        require(row["library"] == str(library) and row["symbol"] == symbol and row["command_label"] == label,
                "actual library/symbol/command binding differs")
        calls = 10000000 if mode == "scalar" else old_protocol["span_iterations"][str(length)]
        argv = [str(v6root / "driver"), mode, str(library), symbol, "21", str(calls), str(length)] if mode == "scalar" else [
            str(evidence / "original-v7/driver-layout"), mode, str(library), symbol, "21", str(calls), str(length),
            str(case["gap"]), case["address_order"]]
        require(by_label[label]["argv"] == argv, "actual comparison command differs")
        records = [strict_json(line) for line in output(label).splitlines()]
        if mode == "scalar":
            require(row["layout_observation"] is None, "scalar observation changed")
            samples, expected = records, scalar
        else:
            require(len(records) == 22 and records[0] == row["layout_observation"], "actual layout receipt differs")
            source, destination = v7.validate_observation(records[0], case, [15])
            samples, expected = records[1:], checksums[mode, length]
            require(all(type(s["source_base"]) is int and type(s["destination_base"]) is int and
                        s["source_base"] == source and s["destination_base"] == destination for s in samples),
                    "sample pointers changed after the observed allocation")
        require(wire(samples) == wire(row["samples"]) and len(samples) == 21, "original sample output differs")
        for batch, sample in enumerate(samples):
            sample_check(sample, batch, calls, expected)
            samples_checked += 1
        require(row["median_ns_per_call"] == statistics.median(s["ns_per_call"] for s in samples) and
                row["max_ns_per_call"] == max(s["ns_per_call"] for s in samples), "summary statistic differs")
    require(samples_checked == 34881 and result["total_cases"] == 3942 and result["total_samples"] == 82782,
            "complete original-plus-current inventory differs")
    return {"ok": True, "scope": "fresh v8 current-profile raw-file readback; no installation or economic claim",
            "original_cases": 2281, "original_samples": 47901, "comparison_cases": 1661,
            "comparison_samples": samples_checked, "total_cases": 3942, "total_samples": 82782,
            "original_v7_readback": checked_original, "current_linker_profile": current,
            "commands_checked": len(commands), "cost_complete": False,
            "external_owner_and_development_costs_required": True, "historical_qualification_reused": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--original-v7", type=Path)
    group.add_argument("--result", type=Path)
    parser.add_argument("--solver-library", type=Path)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    prepared = inputs(root)
    if args.original_v7:
        result = {"ok": True, "scope": "explicit v8 current-linker original-inventory readback",
                  "historical_qualification_reused": False,
                  "original_v7_readback": original_readback(root, args.original_v7, prepared, args.solver_library)}
    else:
        result = readback(root, args.result, prepared, args.solver_library)
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))

if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError, StopIteration) as exc:
        print(json.dumps({"ok":False,"error":{"type":type(exc).__name__,"message":str(exc)}}), file=sys.stderr)
        raise SystemExit(1)
