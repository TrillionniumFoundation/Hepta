"""Qualify installed SIMD scans from one explicitly pinned, clean current checkout."""
import argparse
import ctypes as ct
import gc
import json
import os
from pathlib import Path
import platform
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from benchmarks.hia_source_scan_plan import run_plan


def admit(root, work, commit):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("Linux x86-64 required")
    if root != ROOT or work.is_relative_to(root):
        raise ValueError("the producer's own checkout and an external output are required")
    return run_plan.source_identity(root, commit)


def installed_entries(work, targets, functions, libraries, kernels):
    """Bind every timed SIMD pointer to the actual installed library handle."""
    if set(libraries) != set(targets):
        raise ValueError("incomplete installed ISA set")
    entries = {}
    for isa in targets:
        library = libraries[isa]
        path = work / "installed" / (isa + ".so")
        if library._name != str(path):
            raise ValueError("SIMD handle is not the installed library")
        for kernel in kernels:
            actual = ct.cast(functions[isa, kernel], ct.c_void_p).value
            expected = ct.cast(getattr(library, kernel), ct.c_void_p).value
            if actual is None or actual != expected:
                raise ValueError("timed SIMD entry is not the installed function")
            entries[isa + "/" + kernel] = {"path": str(path), "address": actual}
    return entries


def execute(root, work, commit, cpu, cpp):
    # Admit the full current checkout before importing its producer, selecting
    # a CPU, creating outputs, or executing any native child.
    identity = admit(root, work, commit)
    from benchmarks.hia_source_scan import run as base
    files, tree = base.snapshot(root, commit)
    base.check(tree == identity["tree"], "source tree changed during admission")
    from experiments.hia_scan_release import qualify
    protocol = qualify.protocol
    base.check(qualify.ROOT == root and base.HERE == root / "benchmarks/hia_source_scan",
               "producer and corpus checkout differ")
    inputs = protocol.sources()
    driver = base.digest(Path(__file__).read_bytes())
    installer = base.digest(Path(qualify.__file__).read_bytes())
    sources = {name: base.digest((root / "hepta" / name).read_bytes()) for name in
               ("hia_program_native.py", "hia_scan_shape.py", "hia_scan_encoding.py", "hia_scan_simd.py")}
    work.mkdir(mode=0o700, exist_ok=False)
    os.sched_setaffinity(0, {cpu})
    hardware = protocol.detect(base, work, cpu)
    targets = hardware["targets"]
    arms, builds, functions, bodies = protocol.build(base, work, targets, cpp)
    base.BACKENDS = arms
    releases, libraries = qualify.installed(work, targets, functions, bodies, builds)
    entries = installed_entries(work, targets, functions, libraries, base.KERNELS)
    protocol.loaded(functions, bodies)
    versions = [base.command(tool, "--version", cwd=work).decode().splitlines()[0]
                for tool in ("cc", cpp, "rustc")]
    report = dict(schema="hepta.scan.production-install.current.v1", input_commit=commit,
                  source_checkout=identity, tree=tree, files=len(files), sources=sources,
                  benchmark_sources=inputs, driver_sha256=driver, installer_driver_sha256=installer,
                  hardware=hardware, python=platform.python_version(), platform=platform.platform(),
                  releases=releases, builds=builds, versions=versions, corpora={},
                  installed_entries=entries, order=protocol.schedule(arms), warmups_per_arm=1,
                  control_calls=base.controls(functions), guard=protocol.guards(functions),
                  extra_buffers_per_arm=run_plan.extra_controls(base, functions))
    print("checked current installation, guarded calls and extra buffers", targets, flush=True)
    gc.disable()
    try:
        for label, suffixes in (("hia", [".hepta"]), ("other_text", [".py", ".md", ".json"])):
            count, data = base.corpus(root, files, suffixes)
            group = dict(files=count, bytes=len(data), suffixes=suffixes, sha256=base.digest(data))
            report["corpora"][label] = group
            for kernel in base.KERNELS:
                group[kernel] = base.run_kernel(functions, kernel, data, report["order"])
                print(label, kernel, {arm: row["median_ns"] for arm, row in
                                      group[kernel]["summary"].items()}, flush=True)
    finally:
        gc.enable()
    protocol.loaded(functions, bodies)
    base.check(installed_entries(work, targets, functions, libraries, base.KERNELS) == entries,
               "installed entries changed")
    for name, entry in builds.items():
        path = (work / "installed" if name in libraries else work) / (name + ".so")
        base.check(base.digest(path.read_bytes()) == entry["sha256"], "changed timed image")
        if name in libraries:
            base.check(qualify.verify(work, name) == entry["sha256"], "post-timing recheck")
    base.check(os.sched_getaffinity(0) == {cpu} and protocol.sources() == inputs, "changed inputs")
    base.check(base.digest(Path(__file__).read_bytes()) == driver and
               base.digest(Path(qualify.__file__).read_bytes()) == installer, "changed driver")
    base.check(all(base.digest((root / "hepta" / name).read_bytes()) == value
                   for name, value in sources.items()), "producer changed")
    base.check(base.snapshot(root, commit) == (files, tree), "changed checkout bytes")
    base.check(admit(root, work, commit) == identity, "changed checkout identity")
    report.update(status="PASS", post_timing_reverified=True, installed_entries_unchanged=True,
                  source_unchanged=True)
    (work / "results.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--commit", type=run_plan.exact_commit, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cpu", type=int, required=True)
    parser.add_argument("--cpp", required=True)
    return parser.parse_args(argv)


def main(argv=None):
    args = arguments(argv)
    execute(args.source.resolve(), args.out.resolve(), args.commit, args.cpu, args.cpp)


if __name__ == "__main__":
    main()
