"""Small equal-ABI comparison of live MCP objects and independent language controls."""
from contextlib import ExitStack
import ctypes as ct
import fcntl
import json
import os
from pathlib import Path
import random
from statistics import median
import struct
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
    return ct.CDLL(f"/proc/self/fd/{fd}", mode=os.RTLD_LOCAL | os.RTLD_NOW), fd, image


def symbol(raw, name):
    """Return the actual dynamic function's offset and its entire text section."""
    body = section(raw, b".text", 3)
    base, = struct.unpack_from("<Q", raw, 40)
    count, = struct.unpack_from("<H", raw, 60)
    sections = list(struct.iter_unpack("<IIQQQQIIQQ", raw[base:base + 64 * count]))
    dyn, = [s for s in sections if s[1] == 11]
    strings = sections[dyn[6]]
    table = raw[strings[4]:strings[4] + strings[5]]
    require(dyn[9] == 24, "unexpected symbol format")
    records = struct.iter_unpack("<IBBHQQ", raw[dyn[4]:dyn[4] + dyn[5]])
    sym, = [s for s in records if table[s[0]:].split(b"\0", 1)[0] == name.encode("ascii")]
    require(sym[1] & 15 == 2 and sym[3] and sym[5] > 0, "dynamic function")
    text = sections[sym[3]]
    require(text[2] == 6 and raw[text[4]:text[4] + text[5]] == body
            and text[3] <= sym[4] and sym[4] + sym[5] <= text[3] + text[5], "function range")
    return text[4], body, sym[4] - text[3], sym[5]


def mapped(function, name, handle):
    library, fd, raw = handle
    address = ct.cast(function, ct.c_void_p).value
    s = os.fstat(fd)
    offset, body, delta, size = symbol(raw, name)
    spans = []
    with open("/proc/self/maps", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            extent, perms, loc, dev, inode = line.split()[:5]
            lo, hi = (int(v, 16) for v in extent.split("-"))
            if lo <= address < hi:
                spans.append((lo, hi, perms, int(loc, 16), tuple(int(v, 16) for v in dev.split(":")), int(inode)))
    span, = spans
    lo, hi, perms, loc, dev, inode = span
    require(dev == (os.major(s.st_dev), os.minor(s.st_dev)) and inode == s.st_ino, "wrong mapped file")
    start = address - delta
    require(perms == "r-xp" and lo <= start and start + len(body) <= hi
            and start - lo + loc == offset and os.pread(fd, len(raw) + 1, 0) == raw, "offset or permission")
    require(ct.cast(getattr(library, name), ct.c_void_p).value == address
            and ct.string_at(start, len(body)) == body, "live symbol or text differs")
    return {"entry": offset + delta, "symbol_bytes": size, "text_sha256": digest(body)}


def verify_bindings(driver, handles, functions, controls=False):
    checked = {n: mapped(getattr(driver[0], n), n, driver) for n in ("check_all", "measure")}
    for k, fn in functions.items():
        checked[LABELS[k]] = mapped(fn, "calculate", handles[k])
        if controls:
            for j, wrong in handles.items():
                if j == k:
                    continue
                try:
                    mapped(fn, "calculate", wrong)
                except ValueError as exc:
                    require(str(exc) == "wrong mapped file", "unexpected control failure")
                else:
                    raise ValueError("cross-label substitution accepted")
    return checked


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


def bench(work, reports, seed, stack, owners):
    rng = random.Random(seed)
    x = (U32 * N)(*(rng.getrandbits(32) for _ in range(N)))
    y = (U32 * N)(*(x[i] if i % 4 == 0 else rng.getrandbits(32) for i in range(N)))
    x[:5], y[:5] = (0, 0, 0xffffffff, 0x8000002d, 45), (0, 0xffffffff, 0, 45, 0x8000002d)
    checksum = sum(x) * REPEAT
    driver_handle = sealed(work / "measure.so", stack)
    driver = driver_handle[0]
    handles = {}
    owners.append((driver_handle, handles))
    for method in ("measure", "check_all"):
        mapped(getattr(driver, method), method, driver_handle)
    params = [ct.c_void_p, ct.POINTER(U32), ct.POINTER(U32), ct.c_size_t]
    driver.measure.argtypes = params + [ct.c_size_t, ct.c_uint64]
    driver.measure.restype = ct.c_uint64
    driver.check_all.argtypes = params
    driver.check_all.restype = ct.c_int
    order = list(range(len(LABELS)))
    rng.shuffle(order)
    functions = {}
    loaded = list(order)
    for k in order:
        name = LABELS[k]
        path = work / (name + ".so")
        require(digest(path.read_bytes()) == reports[name]["shared_sha256"], "changed image")
        handles[k] = sealed(path, stack)
        fn = handles[k][0].calculate
        mapped(fn, "calculate", handles[k])
        functions[k] = fn
        require(driver.check_all(fn, x, y, N) == 1, "incorrect individual observation")
        require(driver.measure(fn, x, y, N, REPEAT, checksum) > 0, "warm-up failed")
    bindings = verify_bindings(driver_handle, handles, functions, controls=True)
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
    require(verify_bindings(driver_handle, handles, functions) == bindings, "mapping changed")
    for fn in functions.values():
        require(driver.check_all(fn, x, y, N) == 1, "post-check failed")
    return {"seed": seed, "order": orders, "ns": times, "bindings": bindings, "cross_label_refusals": 56,
            "loaded": loaded, "before_and_after": True}


def run():
    objects = build_objects()
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    with TemporaryDirectory(prefix="hia-abi-") as tmp:
        work = Path(tmp)
        tools = {x: invoke([x, "--version"], work).stdout.decode().splitlines()[0]
                 for x in ("gcc", "g++", "clang++", "rustc", "ld")}
        reports = build(work, objects)
        # Keep every path and CDLL owner live across all seeds. A loader may
        # reuse a library by textual path even when an old fd has been closed.
        with ExitStack() as stack:
            owners = []
            trials = [bench(work, reports, seed, stack, owners) for seed in SEEDS]
            fds = [h[1] for driver, batch in owners for h in [driver, *batch.values()]]
            require(len(set(fds)) == 27 and len({os.fstat(f).st_ino for f in fds}) == 27, "fd reuse")
        require(os.sched_getaffinity(0) == {cpu}, "CPU migration")
        cpu_type = next(v.split(":", 1)[1].strip() for v in Path("/proc/cpuinfo").read_text().splitlines()
                        if v.startswith("model name"))
        summary = {name: round(median(v for t in trials for v in t["ns"][name]) / (N * REPEAT), 5)
                   for name in LABELS}
        return {"schema": "hia.live-objects.timing.v3", "run_nonce": os.urandom(16).hex(),
                "distinct_fds": len(set(fds)), "distinct_files": 27, "inputs": N, "repeat": REPEAT, "rounds": ROUNDS,
                "order_labels": LABELS, "pinned_cpu": cpu, "cpu_model": cpu_type, "tools": tools, "objects": reports, "trials": trials,
                "ns_per_indirect_call": summary, "observation_sha256": RECORD,
                "driver": digest(Path(__file__).read_bytes()), "measure": digest((HERE / "measure.c").read_bytes()),
                "library": digest((work / "measure.so").read_bytes())}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, separators=(",", ":")))
