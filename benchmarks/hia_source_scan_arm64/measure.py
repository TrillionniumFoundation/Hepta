"""Measure direct HIA AArch64 against matched Rust and C++ on Apple silicon."""
import argparse
import ctypes as ct
import gc
import json
import mmap
from pathlib import Path
import platform
import random
from collections import Counter
import sys


HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / "hia_source_scan_plan"
sys.path[:0] = [str(HERE), str(PLAN)]
import a64
import run_plan
from a64 import digest, require

ARMS = (*a64.PROFILES, "cpp", "rust", "cpp_native", "rust_native", "cpp_neon", "rust_neon")


def schedule():
    # A ten-treatment Williams design repeated twelve times.
    order = [[ARMS[(j + shift) % 10] for j in (0, 1, 9, 2, 8, 3, 7, 4, 6, 5)]
             for shift in range(10)] * 12
    random.Random(20261228).shuffle(order)
    pairs = Counter((a, b) for row in order for a, b in zip(row, row[1:]))
    require(pairs == {(a, b): 12 for a in ARMS for b in ARMS if a != b}, "unbalanced order")
    return order


def sources():
    return {p.name: digest(p.read_bytes()) for p in
            [HERE / "simd.cpp", HERE / "simd.rs", HERE / "measure.py", HERE / "a64.py", PLAN / "scan128.hepta",
             PLAN / "run_plan.py", PLAN / "choices.py"]}


def program(root, name):
    width = a64.PROFILES[name]
    if width == 128:
        return (PLAN / "scan128.hepta").read_bytes()
    return (root / "benchmarks/hia_source_scan" /
            ("scan_word.hepta" if width == 8 else "scan_batch.hepta")).read_bytes()


def loaded(functions, texts):
    for key, expected in texts.items():
        require(ct.string_at(functions[key], len(expected)) == expected, "loaded text " + str(key))


def build(base, root, work):
    builds, functions, texts = {}, {}, {}
    for name in ARMS:
        library = name + ".dylib"
        if name in a64.PROFILES:
            obj, bodies, row = a64.build(program(root, name), name, "macos")
            (work / (name + ".o")).write_bytes(obj)
            command = ["clang", "-dynamiclib", name + ".o", "-o", library]
            texts.update({(name, k): v for k, v in bodies.items()})
        elif name.startswith("cpp"):
            row = {}
            command = ["clang++", "-std=c++17", "-O3", "-fPIC", "-dynamiclib",
                       *(["-mcpu=native"] if name.endswith(("_native", "_neon")) else []),
                       HERE / "simd.cpp" if name.endswith("_neon") else base.HERE / "scan.cpp", "-o", library]
        else:
            row = {}
            command = ["rustc", "--edition=2021", "-Copt-level=3", "--crate-type=cdylib",
                       *(["-Ctarget-cpu=native"] if name.endswith(("_native", "_neon")) else []),
                       HERE / "simd.rs" if name.endswith("_neon") else base.HERE / "scan.rs", "-o", library]
        base.command(*command, cwd=work)
        path = work / library
        row.update(command=[Path(str(x)).name for x in command], sha256=digest(path.read_bytes()))
        builds[name] = row
        lib = ct.CDLL(str(path))
        for kernel in a64.KERNELS:
            fn = getattr(lib, ("hia_" + name + "_" if name in a64.PROFILES else "") + kernel)
            fn.argtypes = (ct.c_void_p, ct.c_uint64)
            fn.restype = ct.c_uint64
            functions[name, kernel] = fn
    return builds, functions, texts


def guarded(base, functions):
    # A non-writable readable window bounded by inaccessible pages catches
    # full-width reads crossing the end, including immediately after a flush.
    page = mmap.PAGESIZE
    total = a64.LIMIT + 2 * page
    protect = ct.CDLL(None).mprotect
    protect.argtypes = (ct.c_void_p, ct.c_size_t, ct.c_int)
    protect.restype = ct.c_int
    require(a64.LIMIT % page == 0, "page layout")
    lengths = sorted(set(range(260)) | {i + d for i in (255*128, 256*128, 2*255*128)
                                        for d in range(-2, 3)} | {a64.LIMIT - d for d in range(3)})
    count = 0
    with mmap.mmap(-1, total, flags=mmap.MAP_PRIVATE | mmap.MAP_ANON,
                   prot=mmap.PROT_READ | mmap.PROT_WRITE) as window:
        ptr = ct.addressof(ct.c_char.from_buffer(window))
        raw = b"\n" * a64.LIMIT
        window[page:page + a64.LIMIT] = raw
        require(protect(ptr, total, 0) == 0 and
                protect(ptr + page, a64.LIMIT, mmap.PROT_READ) == 0, "read-only guarded window")
        for (name, kernel), fn in functions.items():
            require(fn(ct.c_void_p(-1), 1) == 3 << 32, "pointer overflow")
            count += 1
            for n in lengths:
                for start in (ptr + page, ptr + page + a64.LIMIT - n):
                    require(fn(start, n) == n, f"guard {name}/{kernel}/{n}")
                    count += 1
    return dict(page_bytes=page, lengths=lengths, calls=count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root, work = args.source.resolve(), args.out.resolve()
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple silicon")
    require(not work.is_relative_to(root), "external outputs")
    work.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    from benchmarks.hia_source_scan import run as base
    require(base.HERE == root / "benchmarks/hia_source_scan" and base.EXTENT == a64.LIMIT, "driver")
    base.BACKENDS = ARMS
    manifest, tree = base.snapshot(root, a64.ROOT)
    drivers = sources()
    builds, functions, texts = build(base, root, work)
    loaded(functions, texts)
    versions = [base.command(c, "--version", cwd=work).decode().splitlines()[0]
                for c in ("clang", "clang++", "rustc")]
    cpu = base.command("sysctl", "-n", "machdep.cpu.brand_string", cwd=work).decode().strip()
    report = dict(schema="hepta.scan.arm64.macos.v1", commit=a64.ROOT, tree=tree,
                  files=len(manifest), sources=drivers, builds=builds, versions=versions,
                  cpu=cpu, cpu_affinity=None, python=platform.python_version(), os=platform.mac_ver()[0],
                  order=schedule(), corpora={}, warmups_per_arm=1,
                  control_calls=base.controls(functions), guard=guarded(base, functions),
                  extra_buffers_per_arm=run_plan.extra_controls(base, functions))
    print("verified", report["guard"]["calls"], report["extra_buffers_per_arm"], flush=True)
    gc.disable()
    for name, suffixes in (("hia", [".hepta"]), ("other_text", [".py", ".md", ".json"])):
        files, raw = base.corpus(root, manifest, suffixes)
        row = dict(files=files, suffixes=suffixes, bytes=len(raw), sha256=digest(raw))
        report["corpora"][name] = row
        for kernel in base.KERNELS:
            row[kernel] = base.run_kernel(functions, kernel, raw, report["order"])
            print(name, kernel, {a: t["median_ns"] for a, t in row[kernel]["summary"].items()}, flush=True)
    gc.enable()
    loaded(functions, texts)
    report["loaded_text_checked_before_and_after"] = True
    require(base.snapshot(root, a64.ROOT) == (manifest, tree), "source changed")
    require(sources() == drivers, "benchmark changed")
    for name, details in builds.items():
        require(digest((work / (name + ".dylib")).read_bytes()) == details["sha256"], "changed library")
    (work / "results.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
