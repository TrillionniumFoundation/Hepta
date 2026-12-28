"""Build, install, verify in a fresh interpreter, then measure only installed SIMD code."""
import argparse
import ctypes as ct
import gc
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from benchmarks.hia_source_scan import run as base
from benchmarks.hia_source_scan_x86_simd import run as protocol
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_scan_simd import install_scan_library, verify_scan_library, require_host

OPTIONS = {"foreign_buffer_exports": tuple((k, base.EXTENT) for k in base.KERNELS)}
FILE = protocol.PLAN / "scan128.hepta"
digest, check = base.digest, base.check


def subject():
    return assemble_program(FILE.read_text(), source_name="scan.hepta")


def verify(work, isa):
    path = work / "installed" / (isa + ".so")
    receipt = json.loads((work / "installed" / (isa + ".json")).read_bytes())
    checked = verify_scan_library(subject(), library=path, receipt=receipt, scan_simd=isa, **OPTIONS)
    check(checked == receipt, "installed receipt")
    return checked["artifact_sha256"]


def installed(work, targets, functions, bodies, builds):
    program = subject()
    releases, libraries = {}, {}
    (work / "release").mkdir()
    (work / "installed").mkdir()
    for isa in targets:
        path = work / "release" / (isa + ".so")
        dest = work / "installed" / path.name
        options = dict(OPTIONS, scan_simd=isa)
        receipt = build_program_machine(program, path, linker="ld", **options)
        record = install_scan_library(program, library=path, receipt=receipt, destination=dest, **options)
        check(record == dict(receipt, output=str(dest)), "release and installation differ")
        dest.with_suffix(".json").write_text(json.dumps(record, sort_keys=True) + "\n")
        independent = subprocess.check_output([sys.executable, "-IB", str(Path(__file__).resolve()),
                                               "--recheck", work, "--isa", isa], text=True, timeout=90)
        check(independent.strip() == digest(dest.read_bytes()) == record["artifact_sha256"],
              "independent installation verification")
        require_host(isa)
        lib = libraries[isa] = ct.CDLL(str(dest))
        for name in base.KERNELS:
            fn = getattr(lib, name)
            fn.argtypes = (ct.c_void_p, ct.c_uint64)
            fn.restype = ct.c_uint64
            functions[isa, name] = fn
            raw = bodies[isa, name]
            check(ct.string_at(fn, len(raw)) == raw, "loaded text differs from benchmark reference")
        releases[isa] = {k: record[k] for k in (
            "profile", "target", "kind", "core_sha256", "implementation_sha256", "machine_text_sha256",
            "object_sha256", "artifact_sha256", "artifact_bytes", "exports", "foreign_buffer_exports",
            "flags", "claims", "scan_simd")}
        releases[isa]["linker_sha256"] = record["toolchain"]["sha256"]
        releases[isa]["independent_recheck_sha256"] = independent.strip()
        # Replace the experiment's image and its metadata, keeping the
        # original scalar and optimizing compiler controls unchanged.
        builds[isa] = dict(sha256=record["artifact_sha256"], object_sha256=record["object_sha256"],
                           core_sha256=program.sha256, profile=record["profile"])
    return releases, libraries


def execute(root, work, cpu, cpp):
    check(root != ROOT and not work.is_relative_to(root) and not work.is_relative_to(ROOT), "separate paths")
    work.mkdir(mode=0o700, exist_ok=False)
    os.sched_setaffinity(0, {cpu})
    inputs = protocol.sources()
    sources = {name: digest((ROOT / "hepta" / name).read_bytes()) for name in
               ("hia_program_native.py", "hia_scan_shape.py", "hia_scan_encoding.py", "hia_scan_simd.py")}
    files, tree = base.snapshot(root, protocol.run_plan.ROOT)
    hardware = protocol.detect(base, work, cpu)
    targets = hardware["targets"]
    arms, builds, functions, bodies = protocol.build(base, work, targets, cpp)
    base.BACKENDS = arms
    releases, libraries = installed(work, targets, functions, bodies, builds)
    protocol.loaded(functions, bodies)
    versions = [base.command(tool, "--version", cwd=work).decode().splitlines()[0]
                for tool in ("cc", cpp, "rustc")]
    report = dict(schema="hepta.scan.production-install.v1", input_commit=protocol.run_plan.ROOT,
                  tree=tree, files=len(files), sources=sources, benchmark_sources=inputs,
                  driver_sha256=digest(Path(__file__).read_bytes()), hardware=hardware,
                  releases=releases, builds=builds, versions=versions, corpora={},
                  order=protocol.schedule(arms), warmups_per_arm=1, control_calls=base.controls(functions),
                  guard=protocol.guards(functions), extra_buffers_per_arm=protocol.run_plan.extra_controls(base, functions))
    print("checked fresh installation, guarded calls and extra buffers", targets, flush=True)
    gc.disable()
    for label, suffixes in (("hia", [".hepta"]), ("other_text", [".py", ".md", ".json"])):
        count, data = base.corpus(root, files, suffixes)
        group = dict(files=count, bytes=len(data), suffixes=suffixes, sha256=digest(data))
        report["corpora"][label] = group
        for kernel in base.KERNELS:
            group[kernel] = base.run_kernel(functions, kernel, data, report["order"])
            print(label, kernel, {k: group[kernel]["summary"][k]["median_ns"] for k in
                                  ("plan128", *targets)}, flush=True)
    gc.enable()
    protocol.loaded(functions, bodies)
    for name, entry in builds.items():
        path = (work / "installed" if name in libraries else work) / (name + ".so")
        check(digest(path.read_bytes()) == entry["sha256"], "changed timed image")
        if name in libraries:
            check(verify(work, name) == entry["sha256"], "post-timing recheck")
    check(os.sched_getaffinity(0) == {cpu} and protocol.sources() == inputs, "changed inputs")
    check(all(digest((ROOT / "hepta" / f).read_bytes()) == value for f, value in sources.items()),
          "producer changed")
    check(base.snapshot(root, protocol.run_plan.ROOT) == (files, tree), "changed checkout")
    report["post_timing_reverified"] = True
    (work / "results.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--cpp")
    parser.add_argument("--recheck", type=Path)
    parser.add_argument("--isa", choices=protocol.emit.TARGETS)
    args = parser.parse_args()
    if args.recheck and args.isa:
        print(verify(args.recheck.resolve(), args.isa))
    elif args.source and args.out and args.cpu is not None and args.cpp:
        execute(args.source.resolve(), args.out.resolve(), args.cpu, args.cpp)
    else:
        parser.error("choose --recheck and --isa, or --source, --out, --cpu and --cpp")
