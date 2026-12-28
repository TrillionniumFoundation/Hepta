"""Repeat the frozen x86-64 source scans with host-checked SIMD targets."""
import argparse
from collections import Counter
import ctypes as ct
import gc
import json
import mmap
import os
from pathlib import Path
import platform
import random
import sys


HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / "hia_source_scan_plan"
sys.path[:0] = [str(HERE), str(PLAN)]
import emit
from emit import require, digest
import run_plan

FEATURES = ("sse2", "avx2", "avx512f", "avx512bw", "popcnt")
FLAGS = {
    "sse2": (["-msse2"], "+sse2"),
    "avx2": (["-mavx2"], "+avx2"),
    "avx512": (["-mavx512f", "-mavx512bw", "-mpopcnt"], "+avx512f,+avx512bw,+popcnt"),
}
BASE = ("plan128", "rust", "cpp", "rust_native", "cpp_native")


def sources():
    files = [HERE / name for name in ("run.py", "emit.py", "features.c", "simd.cpp", "simd.rs")]
    return {p.name: digest(p.read_bytes()) for p in [*files, PLAN / "run_plan.py", PLAN / "choices.py",
                                                    PLAN / "scan128.hepta"]}


def choose(enabled):
    require(enabled["sse2"], "x86-64 with SSE2 required")
    targets = ["sse2"]
    if enabled["avx2"]:
        targets.append("avx2")
        if enabled["avx512f"] and enabled["avx512bw"] and enabled["popcnt"]:
            targets.append("avx512")
    return targets


def detect(base, work, cpu):
    base.command("cc", "-O2", "-march=x86-64", HERE / "features.c", "-o", "features", cwd=work)
    fields = base.command("./features", cwd=work).decode().split()
    require(len(fields) == 5 and set(fields) <= {"0", "1"}, "compiler CPU probe")
    info = [dict(line.split(":", 1) for line in part.splitlines() if ":" in line)
            for part in Path("/proc/cpuinfo").read_text().split("\n\n")]
    records = [{k.strip(): v.strip() for k, v in record.items()} for record in info]
    item, = [r for r in records if r.get("processor") == str(cpu)]
    os_features = set(item["flags"].split())
    enabled = {k: k in os_features and v == "1" for k, v in zip(FEATURES, fields)}
    return dict(cpu=item["model name"], affinity=cpu, enabled=enabled, targets=choose(enabled))


def schedule(arms):
    size = len(arms)
    sequence = [0] + [(i+1)//2 if i % 2 else size-i//2 for i in range(1, size)]
    square = [[arms[(v+shift) % size] for v in sequence] for shift in range(size)]
    if size % 2:
        square += [row[::-1] for row in square]
    order = square * max(1, 112 // len(square))
    random.Random(20261228).shuffle(order)
    pairs = Counter((a, b) for row in order for a, b in zip(row, row[1:]))
    require(pairs == {(a, b): len(order)//size for a in arms for b in arms if a != b}, "order")
    return order


def build(base, work, targets, cpp):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine

    raw = (PLAN / "scan128.hepta").read_bytes()
    checked = assemble_program(raw.decode(), source_name="scan.hepta")
    require(checked.sha256 == emit.CORE, "fixed Core")
    selected = run_plan.make_plan(checked, 16)
    scalar = emit_program_machine(checked, machine_plan=selected,
                                  foreign_buffer_exports=tuple((k, base.EXTENT) for k in base.KERNELS))
    (work / "plan128.o").write_bytes(scalar.object_bytes)
    builds = dict(plan128=dict(source_sha256=digest(raw), core_sha256=checked.sha256,
                               plan_sha256=scalar.machine_plan_sha256, object_sha256=scalar.sha256))
    functions, bodies = {}, {}
    for key in targets:
        obj, texts, record = emit.build(raw, key)
        builds[key] = record
        (work / (key + ".o")).write_bytes(obj)
        bodies.update({(key, kernel): code for kernel, code in texts.items()})
    arms = (*BASE, *(a for target in targets for a in (target, "cpp_" + target, "rust_" + target)))
    for arm in arms:
        name = arm + ".so"
        if arm in builds:
            command = ["cc", "-shared", "-Wl,-z,noexecstack", arm + ".o", "-o", name]
        else:
            language, _, variant = arm.partition("_")
            controls = variant in FLAGS
            if language == "cpp":
                flags = FLAGS[variant][0] if controls else (["-march=native"] if variant else [])
                path = HERE / "simd.cpp" if controls else base.HERE / "scan.cpp"
                command = [cpp, "-std=c++17", "-O3", "-fPIC", "-shared", *flags, path, "-o", name]
            else:
                flags = (["-Ctarget-feature=" + FLAGS[variant][1]] if controls else
                         (["-Ctarget-cpu=native"] if variant else []))
                path = HERE / "simd.rs" if controls else base.HERE / "scan.rs"
                command = ["rustc", "--edition=2021", "-Copt-level=3", "--crate-type=cdylib",
                           *flags, path, "-o", name]
        base.command(*command, cwd=work)
        library = ct.CDLL(str(work / name))
        builds.setdefault(arm, {}).update(command=[Path(str(x)).name for x in command],
                                           sha256=digest((work / name).read_bytes()))
        for kernel in emit.KERNELS:
            fn = getattr(library, ("hia_" + arm + "_" if arm in targets else "") + kernel)
            fn.argtypes = (ct.c_void_p, ct.c_uint64)
            fn.restype = ct.c_uint64
            functions[arm, kernel] = fn
    return arms, builds, functions, bodies


def loaded(functions, bodies):
    for key, code in bodies.items():
        require(ct.string_at(functions[key], len(code)) == code, "changed loaded text")


def guards(functions):
    page = mmap.PAGESIZE
    size = emit.LIMIT + 2*page
    protect = ct.CDLL(None).mprotect
    protect.argtypes = (ct.c_void_p, ct.c_size_t, ct.c_int)
    protect.restype = ct.c_int
    require(emit.LIMIT % page == 0, "page layout")
    lengths = sorted(set(range(260)) | {128*b + d for b in (127, 128, 254, 255, 256, 510)
                                        for d in range(-3, 4)} | {emit.LIMIT - d for d in range(4)})
    count = 0
    with mmap.mmap(-1, size, flags=mmap.MAP_PRIVATE | mmap.MAP_ANON,
                   prot=mmap.PROT_READ | mmap.PROT_WRITE) as window:
        ptr = ct.addressof(ct.c_char.from_buffer(window))
        window[page:page+emit.LIMIT] = b"\n" * emit.LIMIT
        require(protect(ptr, size, 0) == 0 and
                protect(ptr+page, emit.LIMIT, mmap.PROT_READ) == 0, "guard pages")
        for arm, fn in functions.items():
            require(fn(ct.c_void_p(-1), 1) == 3 << 32, "pointer overflow")
            count += 1
            for n in lengths:
                for start in (ptr+page, ptr+page+emit.LIMIT-n):
                    require(fn(start, n) == n, f"guard {arm}/{n}")
                    count += 1
    return dict(page_bytes=page, lengths=lengths, calls=count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--cpu", type=int, required=True)
    parser.add_argument("--cpp", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root, work = args.source.resolve(), args.out.resolve()
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    require(not work.is_relative_to(root), "external outputs")
    os.sched_setaffinity(0, {args.cpu})
    work.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    from benchmarks.hia_source_scan import run as base
    require(base.HERE == root / "benchmarks/hia_source_scan" and emit.LIMIT == base.EXTENT, "driver")
    manifest, tree = base.snapshot(root, run_plan.ROOT)
    inputs = sources()
    cpu = detect(base, work, args.cpu)
    print("detected", cpu, flush=True)
    arms, builds, functions, bodies = build(base, work, cpu["targets"], args.cpp)
    base.BACKENDS = arms
    loaded(functions, bodies)
    versions = [base.command(c, "--version", cwd=work).decode().splitlines()[0]
                for c in ("cc", args.cpp, "rustc")]
    report = dict(schema="hepta.scan.x86-simd.v1", commit=run_plan.ROOT, tree=tree, files=len(manifest),
                  sources=inputs, builds=builds, versions=versions, hardware=cpu,
                  python=platform.python_version(), platform=platform.platform(), order=schedule(arms),
                  corpora={}, warmups_per_arm=1, control_calls=base.controls(functions), guard=guards(functions),
                  extra_buffers_per_arm=run_plan.extra_controls(base, functions))
    print("controls", report["control_calls"], report["guard"]["calls"], report["extra_buffers_per_arm"],
          flush=True)
    gc.disable()
    for name, suffixes in (("hia", [".hepta"]), ("other_text", [".py", ".md", ".json"])):
        files, data = base.corpus(root, manifest, suffixes)
        row = dict(files=files, suffixes=suffixes, bytes=len(data), sha256=digest(data))
        report["corpora"][name] = row
        for kernel in base.KERNELS:
            row[kernel] = base.run_kernel(functions, kernel, data, report["order"])
            print(name, kernel, {a: t["median_ns"] for a, t in row[kernel]["summary"].items()}, flush=True)
    gc.enable()
    loaded(functions, bodies)
    report["loaded_simd_text_checked_before_and_after"] = True
    require(os.sched_getaffinity(0) == {args.cpu}, "changed affinity")
    require(base.snapshot(root, run_plan.ROOT) == (manifest, tree) and inputs == sources(), "input changed")
    for name, details in builds.items():
        require(digest((work / (name + ".so")).read_bytes()) == details["sha256"], "library changed")
    (work / "results.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
