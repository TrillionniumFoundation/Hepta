"""Small equal-ABI comparison of live MCP objects and independent language controls."""
from contextlib import ExitStack
import ctypes as ct
import fcntl
import json
import os
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_observation import RECORD, digest, require, section
from leaves import objects as build_objects

CPP = """extern "C" unsigned calculate(unsigned x, unsigned y) {
    static_assert(sizeof(unsigned) == 4);
    return x != y ? x : y;
}
"""
RUST = """#![no_std]
#[unsafe(no_mangle)]
pub extern "C" fn calculate(x: u32, y: u32) -> u32 {
    if x != y { x } else { y }
}
"""
LABELS = ("source", "alternative", "same", "leaf8", "leaf3", "gcc", "clang", "rust")
N, REPEAT, ROUNDS = 65536, 16, 24
SEEDS = (40507, 40519, 40529)
U32 = ct.c_uint32


def invoke(args, temp):
    return subprocess.run(args, check=True, capture_output=True, timeout=35, cwd=temp)


def sealed(path, stack):
    image = path.read_bytes()
    fd = os.memfd_create("pair-bench", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    stack.callback(os.close, fd)
    require(os.write(fd, image) == len(image), "short write")
    seals = fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_SEAL
    fcntl.fcntl(fd, fcntl.F_ADD_SEALS, seals)
    require(fcntl.fcntl(fd, fcntl.F_GET_SEALS) & seals == seals
            and os.pread(fd, len(image) + 1, 0) == image, "sealing")
    return ct.CDLL(f"/proc/self/fd/{fd}", mode=os.RTLD_LOCAL | os.RTLD_NOW)


def build(work, objects):
    source = (HERE / "measure.c").read_bytes()
    (work / "measure.c").write_bytes(source)
    invoke(["gcc", "-std=c11", "-Wall", "-Werror", "-O3", "-fPIC", "-shared", "measure.c",
            "-Wl,--build-id=none", "-o", "measure.so"], work)
    (work / "control.cpp").write_text(CPP)
    (work / "control.rs").write_text(RUST)
    for name, obj in objects.items():
        (work / (name + ".o")).write_bytes(obj)
    for cc, out in (("g++", "gcc"), ("clang++", "clang")):
        invoke([cc, "-std=c++17", "-O3", "-fPIC", "-march=x86-64", "-c",
                "control.cpp", "-o", out + ".o"], work)
    invoke(["rustc", "--edition=2024", "--emit=obj", "--crate-type=lib", "-C", "opt-level=3",
            "-C", "target-cpu=x86-64", "-C", "panic=abort", "-C", "relocation-model=pic",
            "control.rs", "-o", "rust.o"], work)
    reports = {}
    for name in LABELS:
        obj = (work / (name + ".o")).read_bytes()
        if name in objects:
            require(obj == objects[name], "changed retained object")
        invoke(["ld", "-shared", "-z", "noexecstack", "-z", "now", "--build-id=none",
                name + ".o", "-o", name + ".so"], work)
        linked = (work / (name + ".so")).read_bytes()
        body = section(linked, b".text", 3)
        if name not in objects:
            require(body in (bytes.fromhex("89f8c3"), bytes.fromhex("f30f1efa89f8c3")), "unexpected control text")
        reports[name] = {"object_sha256": digest(obj), "object_bytes": len(obj), "shared_sha256": digest(linked),
                         "shared_bytes": len(linked), "text_sha256": digest(body), "text_bytes": len(body)}
    return reports


def bench(work, reports, seed):
    rng = random.Random(seed)
    x = (U32 * N)(*(rng.getrandbits(32) for _ in range(N)))
    y = (U32 * N)(*(x[i] if i % 4 == 0 else rng.getrandbits(32) for i in range(N)))
    x[:5], y[:5] = (0, 0, 0xffffffff, 0x8000002d, 45), (0, 0xffffffff, 0, 45, 0x8000002d)
    checksum = sum(x) * REPEAT
    with ExitStack() as stack:
        driver = sealed(work / "measure.so", stack)
        params = [ct.c_void_p, ct.POINTER(U32), ct.POINTER(U32), ct.c_size_t]
        driver.measure.argtypes = params + [ct.c_size_t, ct.c_uint64]
        driver.measure.restype = ct.c_uint64
        driver.check_all.argtypes = params
        driver.check_all.restype = ct.c_int
        order = list(range(len(LABELS)))
        rng.shuffle(order)
        functions = {}
        for k in order:
            name = LABELS[k]
            path = work / (name + ".so")
            require(digest(path.read_bytes()) == reports[name]["shared_sha256"], "changed image")
            fn = sealed(path, stack).calculate
            functions[k] = fn
            require(driver.check_all(fn, x, y, N) == 1, "incorrect individual observation")
            require(driver.measure(fn, x, y, N, REPEAT, checksum) > 0, "warm-up failed")
        times = {name: [] for name in LABELS}
        orders = []
        for i in range(ROUNDS):
            shift = i % len(order)
            if not shift:
                rng.shuffle(order)
            position = order[shift:] + order[:shift]
            orders.append(position)
            for k in position:
                t = driver.measure(functions[k], x, y, N, REPEAT, checksum)
                require(t > 0, "clock or checksum")
                times[LABELS[k]].append(t)
        for fn in functions.values():
            require(driver.check_all(fn, x, y, N) == 1, "post-check failed")
    return {"seed": seed, "order": orders, "ns": times}


def run():
    objects = build_objects()
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    with TemporaryDirectory(prefix="hia-abi-") as tmp:
        work = Path(tmp)
        tools = {x: invoke([x, "--version"], work).stdout.decode().splitlines()[0]
                 for x in ("gcc", "g++", "clang++", "rustc", "ld")}
        reports = build(work, objects)
        trials = [bench(work, reports, seed) for seed in SEEDS]
        require(os.sched_getaffinity(0) == {cpu}, "CPU migration")
        summary = {name: round(median(v for t in trials for v in t["ns"][name]) / (N * REPEAT), 5)
                   for name in LABELS}
        return {"schema": "hia.live-objects.timing.v1", "inputs": N, "repeat": REPEAT, "rounds": ROUNDS,
                "order_labels": LABELS, "pinned_cpu": cpu, "tools": tools, "objects": reports, "trials": trials,
                "ns_per_indirect_call": summary, "observation_sha256": RECORD,
                "driver": digest(Path(__file__).read_bytes()), "measure": digest((HERE / "measure.c").read_bytes()),
                "library": digest((work / "measure.so").read_bytes())}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, separators=(",", ":")))
