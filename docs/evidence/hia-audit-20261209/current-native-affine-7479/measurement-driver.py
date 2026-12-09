"""Measure exact native-B3 artifacts and C++/Rust on one host and two ABIs.

The input producer receipt is retained evidence from its original host. This
consumer verifies its pinned bytes; it does not requalify a cold compiler.
"""
import argparse
import csv
import fcntl
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import platform
import random
import shutil
import stat
import statistics
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
SEALED = 15
F_ADD_SEALS = getattr(fcntl, "F_ADD_SEALS", 1033)
F_GET_SEALS = getattr(fcntl, "F_GET_SEALS", 1034)
EXPECTED_LABELS = {"hia_scalar_add", "hia_scalar_mul", "hia_buffer_add", "hia_buffer_mul"}


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def identity(info):
    return tuple(getattr(info, key) for key in
                 ("st_dev", "st_ino", "st_mode", "st_uid", "st_nlink",
                  "st_size", "st_mtime_ns", "st_ctime_ns"))


def capture(path, *, maximum=64 << 20):
    path = Path(path).absolute()
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or not 0 <= before.st_size <= maximum:
        raise ValueError("benchmark input is not a bounded regular file: " + str(path))
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        if identity(os.fstat(descriptor)) != identity(before):
            raise ValueError("benchmark input changed before capture")
        pieces, size = [], 0
        while size <= before.st_size:
            raw = os.read(descriptor, min(1 << 20, before.st_size + 1 - size))
            if not raw:
                break
            pieces.append(raw)
            size += len(raw)
        if (size != before.st_size or identity(os.fstat(descriptor)) != identity(before)
                or identity(path.lstat()) != identity(before)):
            raise ValueError("benchmark input changed during capture")
        return b"".join(pieces)
    finally:
        os.close(descriptor)


def sealed(raw, label):
    descriptor = os.memfd_create(label, os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        position = 0
        while position < len(raw):
            written = os.write(descriptor, raw[position:])
            if written <= 0:
                raise OSError("short immutable artifact publication")
            position += written
        fcntl.fcntl(descriptor, F_ADD_SEALS, SEALED)
        if fcntl.fcntl(descriptor, F_GET_SEALS) & SEALED != SEALED:
            raise ValueError("benchmark artifact is not immutable")
        if os.pread(descriptor, len(raw) + 1, 0) != raw:
            raise ValueError("benchmark artifact readback differs")
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def write(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return pin(raw)


def write_json(path, value):
    return write(path, (json.dumps(value, sort_keys=True, indent=2) + "\n").encode())


def relative(root, name):
    path = Path(name)
    if (path.is_absolute() or ".." in path.parts or path.as_posix() != name
            or not name or name == "."):
        raise ValueError("noncanonical benchmark artifact path")
    return root / path


def tool(name, explicit=None):
    selected = explicit or shutil.which(name)
    if selected is None and name == "rustc":
        candidate = Path.home() / ".cargo/bin/rustc"
        if candidate.is_file():
            selected = str(candidate)
    if selected is None:
        raise ValueError("required comparison tool is unavailable: " + name)
    return str(Path(selected).absolute())


def affine_iterate(x, count):
    a, b, ra, rb = 3, 1, 1, 0
    while count:
        if count & 1:
            ra, rb = (a * ra) & 255, (a * rb + b) & 255
        a, b = (a * a) & 255, (a * b + b) & 255
        count >>= 1
    return (ra * x + rb) & 255


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-manifest", required=True, type=Path)
    parser.add_argument("--native-manifest-sha256", required=True)
    parser.add_argument("--expected-source-head", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--gxx")
    parser.add_argument("--rustc")
    parser.add_argument("--rounds", type=int, default=31)
    parser.add_argument("--calls", type=int, default=2000000)
    parser.add_argument("--warmup", type=int, default=200000)
    args = parser.parse_args()
    if not (1 <= args.rounds <= 1000 and 1 <= args.calls <= 1000000000
            and 0 <= args.warmup <= args.calls):
        raise ValueError("benchmark budget outside the declared bounds")
    manifest_raw = capture(args.native_manifest, maximum=4 << 20)
    if sha256(manifest_raw).hexdigest() != args.native_manifest_sha256:
        raise ValueError("native artifact manifest is not the requested fixed input")
    manifest = json.loads(manifest_raw)
    if (manifest.get("schema") != "hia-audit.native-affine-artifacts.v1"
            or manifest.get("passed") is not True
            or manifest.get("native_original_admission_apis_passed") is not True
            or manifest["source_before"] != manifest["source_after"]
            or manifest["source_before"]["head"] != args.expected_source_head
            or manifest["source_before"]["status"] != ""
            or len(manifest["artifacts"]) != 4
            or {row["label"] for row in manifest["artifacts"]} != EXPECTED_LABELS):
        raise ValueError("complete native benchmark artifact scope differs")
    original_root = args.native_manifest.resolve().parent
    retained = {}
    for row in manifest["artifacts"]:
        abi = "scalar" if row["label"].startswith("hia_scalar_") else "buffer"
        if (row["abi"] != abi or row["kind"] != ("elf-object" if abi == "scalar" else "flat")
                or row["symbol"] != ("affine" if abi == "scalar" else "entry0")):
            raise ValueError("native ABI or artifact kind was relabelled")
        for item in (row, row["source"], row["receipt"]):
            name = item["path"]
            raw = capture(relative(original_root, name))
            if pin(raw) != {key: item[key] for key in ("bytes", "sha256")}:
                raise ValueError("native artifact/source/receipt pin differs: " + name)
            retained[name] = raw
        receipt = json.loads(retained[row["receipt"]["path"]])
        if (receipt != row["native_compile_receipt"]
                or receipt["forbidden_compiler_modules_loaded"] != []
                or receipt["status"] != "returned" or receipt["abi_status"] != 0
                or receipt["artifact_sha256"] != manifest["compiler"]["sha256"]
                or receipt["input_sha256"] != row["source"]["sha256"]
                or receipt["produced_sha256"] != row["sha256"]
                or receipt["produced_bytes"] != row["bytes"]):
            raise ValueError("native compiler/source/output evidence is incomplete")
    output = args.output.absolute()
    output.mkdir(mode=0o700, exist_ok=False)
    write(output / "native-artifacts.original.json", manifest_raw)
    commands, variants, descriptors = [], [], []
    previous_affinity = os.sched_getaffinity(0)
    started_total = time.monotonic_ns()
    report = {
        "schema": "hia-audit.affine-two-abi-performance.v1", "passed": False,
        "native_producer_manifest": pin(manifest_raw), "native_source": manifest["source_before"],
        "native_compiler": manifest["compiler"], "native_cold_report": manifest["cold_report"],
        "native_artifact_producer_admission_reexecuted_on_timing_host": False,
        "semantic_domain": manifest["semantic_domain"], "variants": variants,
        "protocol": {"rounds": args.rounds, "calls_per_variant_round": args.calls,
                     "warmup_calls_per_variant_round": args.warmup,
                     "order": "all variants interleaved in one process with xorshift64 shuffle",
                     "order_seed": 764391, "bootstrap_seed": 729412, "bootstrap_samples": 10000,
                     "clock": "CLOCK_MONOTONIC_RAW", "outlier_removal": False,
                     "comparison": "paired ratios only within the same ABI and round"},
        "machine_plan_v2_v3_v4_executed": False,
        "language_wide_performance_claimed": False, "NDU_effect_measured": False,
        "all_costs_complete": False, "independent_actual_machine_proof_performed": False,
        "limitations": [
            "One affine u8 workload and two distinct valid-input ABI contracts; no general language ranking.",
            "The CPU is pinned but not exclusively reserved; frequency and co-tenants are uncontrolled.",
            "Buffer invalid-input trap behavior is outside this valid-buffer timing domain.",
            "Rust's C FFI boundary is unsafe; arithmetic and slice indexing use ordinary Rust semantics.",
            "Build, validation, search, model, transfer and deployment costs are not included in ns/call.",
            "A native compiler's source cold qualification is distinct from installed product qualification.",
            "10,000 paired bootstrap samples describe these rounds, not independent multi-host experiments.",
        ],
    }
    def command(label, argv, *, pass_fds=(), timeout=120):
        start = time.monotonic_ns()
        row = {"label": label, "argv": list(argv), "status": "attempted"}
        commands.append(row)
        try:
            process = subprocess.run(argv, cwd=output, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     pass_fds=pass_fds, timeout=timeout,
                                     env={**os.environ, "LC_ALL": "C", "LANG": "C", "PYTHON_COLORS": "0"})
        except subprocess.TimeoutExpired as error:
            row.update(status="timed_out", elapsed_ns=time.monotonic_ns() - start,
                       timeout_seconds=timeout, returncode=None)
            for name in ("stdout", "stderr"):
                row[name] = {"path": label + "." + name,
                             **write(output / (label + "." + name), getattr(error, name) or b"")}
            raise
        row.update(status="completed", returncode=process.returncode,
                   elapsed_ns=time.monotonic_ns() - start,
                   stdout={"path": label + ".stdout", **write(output / (label + ".stdout"), process.stdout)},
                   stderr={"path": label + ".stderr", **write(output / (label + ".stderr"), process.stderr)})
        if process.returncode:
            raise RuntimeError("benchmark command failed: " + label)
        return process
    try:
        tools = {"g++": tool("g++", args.gxx), "rustc": tool("rustc", args.rustc),
                 "cc": tool("cc"), "objdump": tool("objdump")}
        versions = {name: command("version-" + name.replace("+", "x"), [path, "--version"]).stdout.decode()
                    for name, path in tools.items()}
        for name in ("affine.cpp", "affine.rs", "affine_abi_driver.c"):
            write(output / name, capture(HERE / name, maximum=1 << 20))
        write(output / "measurement-driver.py", capture(Path(__file__), maximum=1 << 20))
        inputs_dir = output / "native-inputs"
        inputs_dir.mkdir()
        for name, raw in retained.items():
            target = relative(inputs_dir, name)
            target.parent.mkdir(parents=True, exist_ok=True)
            write(target, raw)
        link_flags = ["-nostartfiles", "-shared",
                      "-Wl,-z,defs,-z,noexecstack,-z,relro,-z,now,--build-id=none"]
        for row in manifest["artifacts"]:
            if row["kind"] == "elf-object":
                final = output / (row["label"] + ".so")
                command("link-" + row["label"], [tools["cc"], *link_flags,
                        str(relative(inputs_dir, row["path"])), "-o", str(final)])
                kind = "so"
            else:
                final = output / (row["label"] + ".flat")
                write(final, retained[row["path"]])
                kind = "flat"
            variants.append({"label": row["label"], "language": "HIA", "abi": row["abi"],
                             "kind": kind, "symbol": row["symbol"], "path": final.name,
                             "native_input": {k: row[k] for k in ("path", "bytes", "sha256")},
                             **pin(capture(final))})
        cpp = output / "cpp_gcc_o3_lto.so"
        command("build-cpp", [tools["g++"], "-std=c++20", "-O3", "-flto", "-march=x86-64",
                "-mtune=generic", "-fPIC", "-fno-exceptions", "-fno-rtti", *link_flags,
                str(output / "affine.cpp"), "-o", str(cpp)])
        rust = output / "rust_o3_lto.so"
        command("build-rust", [tools["rustc"], "--edition=2021", "--crate-type=cdylib",
                "-C", "opt-level=3", "-C", "lto=fat", "-C", "codegen-units=1",
                "-C", "target-cpu=x86-64", "-C", "panic=abort", "-C", "debuginfo=0",
                "-C", "relocation-model=pic", "-C", "link-arg=-Wl,--build-id=none",
                "-C", "link-arg=-Wl,-z,defs,-z,noexecstack,-z,relro,-z,now",
                str(output / "affine.rs"), "-o", str(rust)])
        for language, path, prefix in (("C++", cpp, "cpp"), ("Rust", rust, "rust")):
            for abi in ("scalar", "buffer"):
                variants.append({"label": prefix + "_" + abi, "language": language, "abi": abi,
                                 "kind": "so", "symbol": "affine" if abi == "scalar" else "affine_buffer",
                                 "path": path.name, **pin(capture(path))})
        for row in variants:
            if row["kind"] == "so":
                command("disassemble-" + row["label"], [tools["objdump"], "-d", str(output / row["path"])])
            else:
                command("disassemble-" + row["label"], [tools["objdump"], "-D", "-b", "binary",
                                                       "-m", "i386:x86-64", str(output / row["path"])])
        driver = output / "affine-driver"
        command("build-driver", [tools["cc"], "-O3", "-fno-lto", "-std=c11",
                                str(output / "affine_abi_driver.c"), "-ldl", "-o", str(driver)])
        selected_cpu = args.cpu if args.cpu is not None else max(previous_affinity)
        if selected_cpu not in previous_affinity:
            raise ValueError("requested CPU is outside the allowed affinity")
        os.sched_setaffinity(0, {selected_cpu})
        argv = [str(driver), str(args.rounds), str(args.calls), str(args.warmup), "764391"]
        for row in variants:
            raw = capture(output / row["path"])
            if pin(raw) != {k: row[k] for k in ("bytes", "sha256")}:
                raise ValueError("measured artifact changed after construction")
            fd = sealed(raw, row["label"])
            descriptors.append(fd)
            argv.extend([row["label"], row["abi"], row["kind"], "/proc/self/fd/" + str(fd), row["symbol"]])
        observation = command("measurement", argv, pass_fds=tuple(descriptors), timeout=180)
        semantics = json.loads(observation.stderr)
        if semantics != {"semantic_inputs_per_variant": 256, "variants": len(variants), "buffer_guard_checks": True}:
            raise ValueError("complete real-image semantic observations are missing")
        rows = list(csv.DictReader(io.StringIO(observation.stdout.decode("ascii"))))
        if len(rows) != args.rounds * len(variants):
            raise ValueError("measurement matrix is incomplete")
        matrix = {}
        for row in rows:
            rnd, index, position, calls, elapsed, result = (
                int(row[k]) for k in ("round", "variant", "position", "calls", "elapsed_ns", "result"))
            if (not 0 <= rnd < args.rounds or not 0 <= index < len(variants)
                    or not 0 <= position < len(variants) or calls != args.calls or elapsed <= 0
                    or row["abi"] != variants[index]["abi"]
                    or result != affine_iterate((rnd * 7 + 5) & 255, calls)):
                raise ValueError("invalid complete benchmark observation")
            entries = matrix.setdefault(rnd, {})
            if index in entries:
                raise ValueError("duplicate benchmark row")
            entries[index] = (elapsed / calls, position)
        for entries in matrix.values():
            if set(entries) != set(range(len(variants))) or {p for _, p in entries.values()} != set(range(len(variants))):
                raise ValueError("missing or duplicate interleaved variant")
        rng = random.Random(729412)
        for i, variant in enumerate(variants):
            values = [matrix[r][i][0] for r in range(args.rounds)]
            variant.update(median_ns_per_call=statistics.median(values),
                           minimum_ns_per_call=min(values), maximum_ns_per_call=max(values))
            for prefix in ("cpp", "rust"):
                control = next(j for j, v in enumerate(variants)
                               if v["label"] == prefix + "_" + variant["abi"])
                ratios = [matrix[r][i][0] / matrix[r][control][0] for r in range(args.rounds)]
                samples = sorted(statistics.median(rng.choices(ratios, k=len(ratios))) for _ in range(10000))
                variant["paired_ratio_to_" + prefix] = {
                    "median": statistics.median(ratios), "bootstrap_95_percent": [samples[249], samples[9749]]}
            if pin(capture(output / variant["path"])) != {k: variant[k] for k in ("bytes", "sha256")}:
                raise ValueError("published artifact differs from measured immutable bytes")
        if capture(args.native_manifest, maximum=4 << 20) != manifest_raw:
            raise ValueError("input manifest changed during the comparison")
        report.update(passed=True, semantics=semantics, actual_rows=len(rows), cpu=selected_cpu,
                      environment={"platform": platform.platform(), "python": sys.version,
                                   "initial_affinity": sorted(previous_affinity), "tool_versions": versions,
                                   "cpuinfo": Path("/proc/cpuinfo").read_text().split("\n\n")[0]},
                      observed_total_wall_ns=time.monotonic_ns() - started_total,
                      total_cost_boundary="consumer validation/build/link/load/correctness/warmup/timing/analysis only")
        write_json(output / "commands.json", commands)
        files = {p.relative_to(output).as_posix(): pin(capture(p)) for p in sorted(output.rglob("*")) if p.is_file()}
        report["evidence_manifest"] = write_json(output / "MANIFEST.json", files)
        write_json(output / "OBSERVED.json", report)
        print(json.dumps({"passed": True, "report": str(output / "OBSERVED.json"),
                          "variants": [{"label": v["label"], "median_ns_per_call": v["median_ns_per_call"],
                                        "paired_ratio_to_cpp": v["paired_ratio_to_cpp"]} for v in variants]}))
    except BaseException:
        report.update(passed=False, error=traceback.format_exc(),
                      observed_total_wall_ns=time.monotonic_ns() - started_total)
        write_json(output / "commands.failed.json", commands)
        write_json(output / "FAILED.json", report)
        raise
    finally:
        for descriptor in descriptors:
            os.close(descriptor)
        os.sched_setaffinity(0, previous_affinity)


if __name__ == "__main__":
    main()
