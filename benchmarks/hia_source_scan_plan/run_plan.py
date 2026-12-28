"""Matched x64 byte scans with two checked register plans and four controls."""
import argparse
from collections import Counter
import ctypes as ct
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = "f94386a753e5812a18f73afab68d749010ac271d"
ARMS = ("batch64", "plan64", "batch128", "plan128",
        "cpp", "rust", "cpp_native", "rust_native")
sys.path.insert(0, str(HERE))
from choices import make_plan, scan_source


def exact_commit(value):
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        raise argparse.ArgumentTypeError("commit must be one full lowercase Git commit ID")
    return value


def source_identity(root, commit):
    """Admit the explicit checkout before importing its compiler or creating output."""
    exact_commit(commit)
    if any(os.environ.get(key) for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR",
            "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES")):
        raise ValueError("ambient Git source overrides are not admitted")
    if any(key.startswith("HEPTA_HIA_") and value for key, value in os.environ.items()):
        raise ValueError("ordinary compiler environment requires no selected HIA helpers")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args],
                                       stderr=subprocess.PIPE, timeout=90)

    if Path(os.fsdecode(git("rev-parse", "--show-toplevel")).strip()).resolve() != root:
        raise ValueError("source must be the actual Git checkout root")
    if git("rev-parse", "HEAD").decode("ascii").strip() != commit:
        raise ValueError("source commit mismatch")
    if git("status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching", "-z"):
        raise ValueError("source checkout must be clean, including untracked and ignored files")
    if any(row and (row[:1].islower() or row[:1] == b"S")
           for row in git("ls-files", "-v", "-z").split(b"\0")):
        raise ValueError("source checkout has hidden index flags")
    if commit != ROOT and HERE != root / "benchmarks/hia_source_scan_plan":
        raise ValueError("an explicit current commit requires its own source scan driver")
    return {"root": str(root), "commit": commit,
            "tree": git("rev-parse", "HEAD^{tree}").decode("ascii").strip(),
            "historical_profile": commit == ROOT}


def schedule():
    # Williams square for eight treatments. Each ordered pair of distinct
    # arms occurs once per square as neighbours inside a measured round.
    order = [[ARMS[(i + shift) % 8] for i in (0, 1, 7, 2, 6, 3, 5, 4)]
             for shift in range(8)] * 14
    random.Random(20261228).shuffle(order)
    edges = Counter((a, b) for row in order for a, b in zip(row, row[1:]))
    if len(edges) != 56 or set(edges.values()) != {14}:
        raise ValueError("unbalanced order")
    return order


def inputs():
    return {k: sha256((HERE / k).read_bytes()).hexdigest() for k in ("choices.py", "run_plan.py")}


def build(base, root, work):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine
    from hepta.hia_machine_plan import MachinePlanRejected, validate_plan

    commands = {}
    records = {}
    for n in (8, 16):
        raw = scan_source(root, n)
        (work / f"scan{8*n}.hepta").write_text(raw)
        program = assemble_program(raw, source_name="scan.hepta")
        selected = make_plan(program, n)
        validate_plan(program, selected)
        broken = make_plan(program, n)
        broken["value_registers"]["count_lf"]["lane_0"] = "rbx"
        try:
            validate_plan(program, broken)
        except MachinePlanRejected:
            pass
        else:
            raise ValueError("accepted interfering registers")
        (work / f"plan{8*n}.json").write_text(json.dumps(selected, sort_keys=True) + "\n")
        for kind, plan in (("batch", None), ("plan", selected)):
            name = f"{kind}{8*n}"
            image = emit_program_machine(program, machine_plan=plan,
                                         foreign_buffer_exports=tuple((k, base.EXTENT) for k in base.KERNELS))
            (work / f"{name}.o").write_bytes(image.object_bytes)
            commands[name] = ["cc", "-shared", "-Wl,-z,noexecstack", name + ".o", "-o", name + ".so"]
            records[name] = dict(source_sha256=base.digest(raw.encode()), core_sha256=program.sha256,
                                 plan_sha256=image.machine_plan_sha256, object_sha256=image.sha256,
                                 text_bytes=len(image.text_bytes), frame_bytes=dict(image.function_frames))

    for extra in ("", "_native"):
        cpp, rust = "cpp" + extra, "rust" + extra
        commands[cpp] = ["clang++-20", "-std=c++17", "-O3", "-fPIC", "-shared",
                         *(["-march=native"] if extra else []), base.HERE / "scan.cpp", "-o", cpp + ".so"]
        commands[rust] = ["rustc", "--edition=2021", "-Copt-level=3", "--crate-type=cdylib",
                          *(["-Ctarget-cpu=native"] if extra else []), base.HERE / "scan.rs", "-o", rust + ".so"]
    functions = {}
    for name, args in commands.items():
        base.command(*args, cwd=work)
        path = work / (name + ".so")
        library = ct.CDLL(str(path))
        row = records.setdefault(name, {})
        row["command"] = [Path(str(a)).name for a in args]
        row["sha256"] = base.digest(path.read_bytes())
        for kernel in base.KERNELS:
            fn = getattr(library, kernel)
            fn.argtypes = (ct.c_void_p, ct.c_uint64)
            fn.restype = ct.c_uint64
            functions[name, kernel] = fn
    return records, functions


def extra_controls(base, functions):
    # Every byte in every possible batch lane. Every ordered byte pair.
    # Include unaligned starts, short tails and the complete ABI limit.
    def cases():
        for pos in range(128):
            for byte in range(256):
                yield b"\n" * pos + bytes([byte]) + b"\x80" * (127 - pos)
        for pair in range(65536):
            yield pair.to_bytes(2, "little") * 65
        rng = random.Random(2718)
        for size in list(range(512)) + list(range(base.EXTENT - 128, base.EXTENT + 1)):
            yield rng.randbytes(size)

    count = 0
    for i, raw in enumerate(cases()):
        pad = i % 16
        src = ct.create_string_buffer(b" " * pad + raw)
        ptr = ct.addressof(src) + pad
        answers = {"count_lf": raw.count(b"\n"), "count_starts": base.oracle(raw, "count_starts")}
        for (arm, kernel), fn in functions.items():
            base.check(fn(ptr, len(raw)) == answers[kernel], f"case {i} / {arm} / {kernel}")
        count += 1
    return count


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--commit", type=exact_commit, default=ROOT,
                        help="exact source commit; defaults to the frozen historical profile")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cpu", type=int, required=True)
    return parser.parse_args(argv)


def main(argv=None):
    args = arguments(argv)
    root, work = args.source.resolve(), args.out.resolve()
    if platform.system() != "Linux" or platform.machine() != "x86_64" or work.is_relative_to(root):
        raise ValueError("Linux x86-64 and external output directory required")
    identity = source_identity(root, args.commit)
    os.sched_setaffinity(0, {args.cpu})
    work.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    from benchmarks.hia_source_scan import run as base

    base.check(base.HERE == root / "benchmarks/hia_source_scan", "driver provenance")
    base.BACKENDS = ARMS
    manifest, tree = base.snapshot(root, args.commit)
    base.check(tree == identity["tree"], "source tree changed during admission")
    drivers = inputs()
    builds, functions = build(base, root, work)
    versions = [base.command(c, "--version", cwd=work).decode().splitlines()[0]
                for c in ("cc", "clang++-20", "rustc")]
    report = dict(schema="hepta.scan.machine-plan.v1", commit=args.commit, tree=tree,
                  source_checkout=identity,
                  files=len(manifest), sources=drivers, builds=builds, versions=versions,
                  cpu_affinity=sorted(os.sched_getaffinity(0)), python=platform.python_version(),
                  platform=platform.platform(), order=schedule(), corpora={}, warmups_per_arm=1,
                  control_calls=base.controls(functions), extra_buffers_per_arm=extra_controls(base, functions))
    print("verified", report["extra_buffers_per_arm"], "buffers per arm", flush=True)
    gc.disable()
    for name, suffixes in (("hia", [".hepta"]), ("other_text", [".py", ".md", ".json"])):
        files, raw = base.corpus(root, manifest, suffixes)
        row = dict(files=files, suffixes=suffixes, bytes=len(raw), sha256=base.digest(raw))
        report["corpora"][name] = row
        for kernel in base.KERNELS:
            row[kernel] = base.run_kernel(functions, kernel, raw, report["order"])
            print(name, kernel, {a: t["median_ns"] for a, t in row[kernel]["summary"].items()}, flush=True)
    gc.enable()
    base.check(base.snapshot(root, args.commit) == (manifest, tree), "source changed")
    base.check(source_identity(root, args.commit) == identity, "source checkout changed")
    base.check(inputs() == drivers, "benchmark code changed")
    for name, details in builds.items():
        base.check(base.digest((work / (name + ".so")).read_bytes()) == details["sha256"], "image changed")
    (work / "results.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
