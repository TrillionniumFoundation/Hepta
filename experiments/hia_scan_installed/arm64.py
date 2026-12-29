"""Measure HIA's published arm64 Mach-O scan object on a clean Apple silicon tree."""
import argparse
import ctypes as ct
import gc
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

HEAD = "d3d94b3341bc342575154e42235e939b37a4210c"
TREE = "164d5bb4ea00f549f47ed8ca2e45bd202f2173c7"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root, work = args.source.resolve(strict=True), args.out.resolve()
    script = Path(__file__).resolve()
    pin = sha256(script.read_bytes()).hexdigest()
    if (platform.system(), platform.machine()) != ("Darwin", "arm64") or work.is_relative_to(root):
        raise ValueError("requires Apple silicon and external output")
    if subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"]).strip().decode() != HEAD:
        raise ValueError("wrong source")
    sys.path.insert(0, str(root))
    from benchmarks.hia_source_scan_arm64 import measure as m
    from benchmarks.hia_source_scan import run as base
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_scan_aarch64 import MACOS, emit_scan_object, publish_scan_object
    require, digest = m.require, m.digest
    identity = m.run_plan.source_identity(root, HEAD)
    require(m.HERE == root / "benchmarks/hia_source_scan_arm64" and identity["tree"] == TREE
            and base.HERE == root / "benchmarks/hia_source_scan" and base.EXTENT == m.a64.LIMIT, "driver")
    work.mkdir(mode=0o700, exist_ok=False)
    base.BACKENDS = m.ARMS
    manifest, tree = base.snapshot(root, HEAD)
    require(len(manifest) == 6719 and tree == TREE, "snapshot")
    drivers = m.sources()
    require(base.command("sysctl", "-n", "hw.optional.neon", cwd=work).strip() == b"1", "NEON unavailable")
    builds, functions, texts = m.build(base, root, work)
    m.loaded(functions, texts)
    source = (m.PLAN / "scan128.hepta").read_text()
    core = assemble_program(source, source_name="scan.hepta")
    require(core.sha256 == m.a64.CORE[128], "reviewed Core")
    options = dict(target=MACOS, foreign_buffer_exports=tuple((k, base.EXTENT) for k in base.KERNELS))
    image = emit_scan_object(core, **options)
    obj, library = work / "published.o", work / "published.dylib"
    receipt = publish_scan_object(image, program=core, output=obj, **options)
    require(receipt == json.loads(image.manifest) and obj.read_bytes() == image.data, "publication")
    command = ["clang", "-dynamiclib", obj.name, "-o", library.name]
    base.command(*command, cwd=work)
    libpin = digest(library.read_bytes())
    lib = ct.CDLL(str(library))
    expected = {"count_lf": (300, "b1c3a94c5f78615e365b4b3e69f55fa135d9796311e9f1fc534588c0a870232a"),
                "count_starts": (308, "0180de31d8f72f790067cfb2a24c8d18c66dce2637cbf2ecbeb9ba51ec3e184d")}
    require(dict((k, (len(b), digest(b))) for k, b in image.functions) == expected, "published template")
    reference = functions.copy()
    reference_text = texts.copy()
    for key, body in image.functions:
        fn = getattr(lib, key)
        fn.argtypes = (ct.c_void_p, ct.c_uint64)
        fn.restype = ct.c_uint64
        ref = ("neon128", key)
        require(ct.cast(fn, ct.c_void_p).value !=
                ct.cast(functions[ref], ct.c_void_p).value, "independent link")
        texts[ref] = body
        functions[ref] = fn
    m.loaded(functions, texts)
    versions = [base.command(c, "--version", cwd=work).decode().splitlines()[0]
                for c in ("clang", "clang++", "rustc")]
    cpu = base.command("sysctl", "-n", "machdep.cpu.brand_string", cwd=work).decode().strip()
    report = dict(schema="hepta.scan.published-arm64.v1", commit=HEAD, tree=tree, driver_sha256=pin,
                  files=len(manifest), sources=drivers, builds=builds, versions=versions, asimd=True,
                  published=dict(receipt=receipt, command=command, library_sha256=libpin),
                  cpu=cpu, cpu_affinity=None, python=platform.python_version(), os=platform.mac_ver()[0],
                  order=m.schedule(), corpora={}, warmups_per_arm=1,
                  control_calls=base.controls(functions), guard=m.guarded(base, functions),
                  extra_buffers_per_arm=m.run_plan.extra_controls(base, functions))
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
    m.loaded(reference, reference_text)
    m.loaded(functions, texts)
    require(obj.read_bytes() == image.data and emit_scan_object(core, **options) == image
            and digest(library.read_bytes()) == libpin, "published files changed")
    require(m.run_plan.source_identity(root, HEAD) == identity and base.snapshot(root, HEAD) == (manifest, tree)
            and m.sources() == drivers and digest(script.read_bytes()) == pin, "source changed")
    for name, details in builds.items():
        require(digest((work / (name + ".dylib")).read_bytes()) == details["sha256"], "changed library")
    report["loaded_text_checked_before_and_after"] = True
    (work / "results.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
