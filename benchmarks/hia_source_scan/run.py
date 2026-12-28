"""Measure two native source scanners on a clean Linux x64 Hepta checkout."""
import argparse
import ctypes as ct
import gc
from hashlib import sha256
import itertools
import json
from math import ceil
import os
from pathlib import Path
import platform
import random
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
EXTENT = 1 << 20
KERNELS = ("count_lf", "count_starts")
BACKENDS = ("hia", "rust", "cpp")
SOURCES = ("scan.hepta", "scan.cpp", "scan.rs", "run.py")


def digest(raw):
    return sha256(raw).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def command(*args, cwd):
    return subprocess.check_output(args, cwd=cwd, timeout=90)


def snapshot(root, commit):
    from tools.hia_platform_evidence import checked_files

    head = command("git", "rev-parse", "HEAD", cwd=root).decode().strip()
    check(head == commit, "source commit mismatch")
    records = command("git", "ls-tree", "-rz", head, cwd=root)
    manifest = checked_files(root, records)
    tree = command("git", "rev-parse", "HEAD^{tree}", cwd=root).decode().strip()
    return manifest, tree


def build(work, cpp, rust):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine

    program = assemble_program((HERE / "scan.hepta").read_text(), source_name="scan.hepta")
    image = emit_program_machine(program, foreign_buffer_exports=tuple((k, EXTENT) for k in KERNELS))
    (work / "hia.o").write_bytes(image.object_bytes)
    commands = [
        ["cc", "-shared", "-Wl,-z,noexecstack", "hia.o", "-o", "hia.so"],
        [cpp, "-std=c++17", "-O3", "-fPIC", "-shared", HERE / "scan.cpp", "-o", "cpp.so"],
        [rust, "--edition=2021", "-Copt-level=3", "--crate-type=cdylib",
         HERE / "scan.rs", "-o", "rust.so"],
    ]
    for argv in commands:
        command(*argv, cwd=work)
    report = {
        "hia_core": program.sha256, "hia_object": digest(image.object_bytes),
        "images": {b: digest((work / (b + ".so")).read_bytes()) for b in BACKENDS},
        "commands": [[Path(str(v)).name for v in argv] for argv in commands],
        "versions": [command(v[0], "--version", cwd=work).decode().splitlines()[0] for v in commands],
    }
    functions = {}
    for name in BACKENDS:
        lib = ct.CDLL(str(work / (name + ".so")))
        for kernel in KERNELS:
            fn = getattr(lib, kernel)
            fn.argtypes = (ct.c_void_p, ct.c_uint64)
            fn.restype = ct.c_uint64
            functions[name, kernel] = fn
    return report, functions


def oracle(raw, kernel):
    if kernel == "count_lf":
        return raw.count(b"\n")
    return len(raw) - sum(raw.count(bytes([k])) for k in range(128, 192))


def controls(functions):
    calls = 0
    for (name, kernel), fn in functions.items():
        for raw in (b"", b"\0\r\n", bytes(range(256)), b"\n" * EXTENT, "汉字🌐".encode()):
            check(fn(raw, len(raw)) == oracle(raw, kernel), f"control {name}/{kernel}")
            calls += 1
        for n, expected in ((0, 0), (1, 2 << 32), (EXTENT + 1, 1 << 32)):
            check(fn(None, n) == expected, f"ABI check {name}/{kernel}")
            calls += 1
    return calls


def corpus(root, manifest, suffixes):
    blocks = []
    for path, expected in sorted(manifest.items()):
        if Path(path).suffix in suffixes:
            raw = (root / path).read_bytes()
            check(digest(raw) == expected, "corpus changed " + path)
            raw.decode("utf-8")
            blocks.append(raw)
    stream = b"".join(blocks)
    check(stream, "empty corpus")
    return len(blocks), stream


def stats(times):
    ordered = sorted(times)
    return {"median_ns": median(times), "p95_ns": ordered[ceil(.95 * len(times)) - 1],
            "p99_ns": ordered[ceil(.99 * len(times)) - 1]}


def run_kernel(functions, kernel, raw, order):
    pieces = [raw[i:i + EXTENT] for i in range(0, len(raw), EXTENT)]
    answers = [oracle(piece, kernel) for piece in pieces]
    total = raw.count(b"\n") if kernel == "count_lf" else len(raw.decode("utf-8"))
    check(sum(answers) == total, "independent oracle mismatch")
    buffers = [(ct.c_char_p(piece), len(piece)) for piece in pieces]
    times = {b: [] for b in BACKENDS}
    for i, sequence in enumerate([BACKENDS, *order]):
        for name in sequence:
            fn = functions[name, kernel]
            start = perf_counter_ns()
            values = [fn(data, length) for data, length in buffers]
            ns = perf_counter_ns() - start
            check(values == answers, f"wrong result {kernel}/{name}/{i}")
            if i:
                times[name].append(ns)
    check(digest(b"".join(pieces)) == digest(raw), "input mutated")
    return {"result": total, "chunks": len(pieces), "samples_ns": times,
            "summary": {b: stats(times[b]) for b in BACKENDS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--cpp", default="c++")
    parser.add_argument("--rust", default="rustc")
    parser.add_argument("--cpu", type=int)
    args = parser.parse_args()
    root, work = args.source.resolve(), args.out.resolve()
    check(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x64 required")
    check(not work.is_relative_to(root), "output must be outside checkout")
    if args.cpu is not None:
        os.sched_setaffinity(0, {args.cpu})
    work.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    manifest, tree = snapshot(root, args.commit)
    inputs = {k: digest((HERE / k).read_bytes()) for k in SOURCES}
    build_info, functions = build(work, args.cpp, args.rust)
    order = list(itertools.permutations(BACKENDS)) * 17
    random.Random(20261228).shuffle(order)
    result = {"schema": "hepta.source-scan.v1", "commit": args.commit, "tree": tree,
              "sources": inputs, "tracked_files": len(manifest), "build": build_info,
              "platform": platform.platform(), "python": platform.python_version(),
              "cpu_affinity": sorted(os.sched_getaffinity(0)), "control_calls": controls(functions),
              "chunk_bytes": EXTENT, "warmups_per_backend": 1, "order": order, "corpora": {}}
    gc.disable()
    for name, suffixes in (("hia", [".hepta"]), ("other_text", [".py", ".md", ".json"])):
        file_count, raw = corpus(root, manifest, suffixes)
        row = {"suffixes": suffixes, "files": file_count, "bytes": len(raw), "sha256": digest(raw)}
        result["corpora"][name] = row
        for kernel in KERNELS:
            row[kernel] = run_kernel(functions, kernel, raw, order)
            print(name, file_count, len(raw), kernel, row[kernel]["summary"], flush=True)
    gc.enable()
    check(snapshot(root, args.commit) == (manifest, tree), "source changed during run")
    check({k: digest((HERE / k).read_bytes()) for k in SOURCES} == inputs, "driver changed")
    for name, expected in build_info["images"].items():
        check(digest((work / (name + ".so")).read_bytes()) == expected, "image changed")
    (work / "result.json").write_text(json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
