"""Measure the verified installed SIMD libraries on a clean current-source snapshot."""
import argparse
import ctypes as ct
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

HEAD = "d3d94b3341bc342575154e42235e939b37a4210c"
TREE = "164d5bb4ea00f549f47ed8ca2e45bd202f2173c7"


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--cpu", type=int, required=True)
    parser.add_argument("--cpp", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root, work = args.source.resolve(strict=True), args.out.resolve()
    script = Path(__file__).resolve()
    script_pin = pin(script)
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    require(not work.is_relative_to(root), "external output required")
    require(subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"]).strip().decode() == HEAD,
            "wrong revision")
    old = root / "benchmarks/hia_source_scan_x86_simd"
    sys.path[:0] = [str(root), str(old)]
    from benchmarks.hia_source_scan_x86_simd import run as original
    from benchmarks.hia_source_scan import run as base
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import build_program_machine
    from hepta.hia_scan_simd import install_scan_library, verify_scan_library
    plan = original.run_plan
    identity = plan.source_identity(root, HEAD)
    require(identity["tree"] == TREE and original.HERE == old and base.EXTENT == original.emit.LIMIT,
            "mismatched sources")
    os.sched_setaffinity(0, {args.cpu})
    work.mkdir(mode=0o700, exist_ok=False)
    manifest, tree = base.snapshot(root, HEAD)
    require(tree == TREE and len(manifest) == 6719, "input inventory")
    inputs = original.sources()
    cpu = original.detect(base, work, args.cpu)
    print("features", cpu, flush=True)
    arms, builds, functions, bodies = original.build(base, work, cpu["targets"], args.cpp)
    base.BACKENDS = arms
    original.loaded(functions, bodies)
    kernel = (original.PLAN / "scan128.hepta").read_text()
    core = assemble_program(kernel, source_name="scan.hepta")
    require(core.sha256 == original.emit.CORE, "Core")
    exports = tuple((k, base.EXTENT) for k in base.KERNELS)
    installed = {}
    receipts = {}
    for target in cpu["targets"]:
        output, dest = work / (target + "-release.so"), work / (target + "-installed.so")
        options = dict(scan_simd=target, foreign_buffer_exports=exports)
        receipt = build_program_machine(core, output, kind="shared", linker="ld", **options)
        selected = install_scan_library(core, library=output, receipt=receipt, destination=dest, **options)
        verified = verify_scan_library(core, library=dest, receipt=selected, **options)
        require(verified == selected and pin(output) == pin(dest) == verified["artifact_sha256"],
                "installed receipt or image changed")
        receipts[target] = verified
        lib = ct.CDLL(str(dest))
        for name in base.KERNELS:
            fn = getattr(lib, name)
            fn.argtypes = (ct.c_void_p, ct.c_uint64)
            fn.restype = ct.c_uint64
            require(ct.cast(fn, ct.c_void_p).value != ct.cast(functions[target, name], ct.c_void_p).value,
                    "expected a distinct installation")
            functions[target, name] = fn
        installed[target] = {"artifact_sha256": pin(dest), "core_sha256": core.sha256,
                             "text": builds[target]["text"], "linker": "ld"}
    original.loaded(functions, bodies)
    versions = [base.command(c, "--version", cwd=work).decode().splitlines()[0]
                for c in ("cc", args.cpp, "rustc", "ld")]
    report = dict(schema="hepta.scan.installed-x86.v1", commit=HEAD, tree=tree, files=len(manifest),
                  sources=inputs, builds=builds, installed=installed, versions=versions, hardware=cpu,
                  driver_sha256=script_pin, python=platform.python_version(), platform=platform.platform(),
                  order=original.schedule(arms), corpora={}, warmups_per_arm=1,
                  control_calls=base.controls(functions), guard=original.guards(functions),
                  extra_buffers_per_arm=plan.extra_controls(base, functions))
    print("controls", report["control_calls"], report["guard"]["calls"], report["extra_buffers_per_arm"],
          flush=True)
    gc.disable()
    for name, suffixes in (("hia", [".hepta"]), ("other_text", [".py", ".md", ".json"])):
        files, data = base.corpus(root, manifest, suffixes)
        row = dict(files=files, suffixes=suffixes, bytes=len(data), sha256=original.digest(data))
        report["corpora"][name] = row
        for name_kernel in base.KERNELS:
            row[name_kernel] = base.run_kernel(functions, name_kernel, data, report["order"])
            print(name, name_kernel, {a: t["median_ns"] for a, t in row[name_kernel]["summary"].items()},
                  flush=True)
    gc.enable()
    original.loaded(functions, bodies)
    require(os.sched_getaffinity(0) == {args.cpu}, "changed affinity")
    for target, receipt in receipts.items():
        dest = work / (target + "-installed.so")
        current = verify_scan_library(core, library=dest, receipt=receipt, scan_simd=target,
                                      foreign_buffer_exports=exports)
        require(receipt == current and pin(dest) == installed[target]["artifact_sha256"], "changed installation")
    for name, details in builds.items():
        require(pin(work / (name + ".so")) == details["sha256"], "changed original library")
    require(plan.source_identity(root, HEAD) == identity and base.snapshot(root, HEAD) == (manifest, tree)
            and inputs == original.sources() and pin(script) == script_pin, "changed source")
    report["installed_verified_before_and_after"] = True
    (work / "results.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
