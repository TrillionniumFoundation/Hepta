"""Bounded ARM64 self-build, cross-target comparison and positive/negative trials."""
from __future__ import annotations

from collections import Counter
import argparse
from itertools import product
import json
from pathlib import Path
import platform
from struct import pack
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bulk_source import assembly, oracle, src
from bulk_inventory import PRODUCT
from check_inventory import PRODUCT as PRIOR
from qualify_arm import ASM, LINUX, ANDROID, CAP, checked, need, pin, record

PROGRAM = "ff926a3dd8b749949c55bf1d4ce30c7792ac83d7d8f1bc2c10128291743b5884"
BRIDGE = "9d6a76ba51f74646e4e3a9ec27eea03875f5c2e7d37d0bae8c2db01f7d5748ba"
TRIAL = "6c50e3b434cbaf16a13d169e34621035596155a58ead3447c8b0682f2d8d5f71"
ARM_APP = "d8ef82d6d7b1953fc5d2b233730fa670b5013e6d476680a7f11e6e20998227cb"
X86_APP = "b9f62bbcff796aed4d0338f3727d9ab2083bc74a29ea9e6da79f58436ba1c973"


def frames():
    # Enumerate every (destination, source, length) triple in 0..7.
    # The swap and big-endian output field sit outside this small window.
    for d, s, k in product(range(8), repeat=3):
        yield (d,s,k,70,79,113)
    u = (1 << 64)-1
    for d, s, k in ((0, 0, CAP), (1, 0, CAP-1), (0, 1, CAP-1), (CAP, CAP, 0),
                    (CAP-256, 0, 256), (12, 11, 173), (32, 64, 73), (255, 255, 1),
                    (CAP, 0, 1), (0, CAP, 1), (CAP+1, 0, 0), (0, CAP+1, 0),
                    (u, 1, 1), (1, u, 1), (1, 1, u), (1<<63, 0, 1)):
        yield (d, s, k, 0, CAP-1, CAP-8)
    for a, b, pos in ((0, 0, 0), (255, 1, 3), (CAP-1, 17, 255),
                      (CAP, 0, 0), (0, CAP, 0), (u, 1, 0), (0, u, 0),
                      (0, 1, CAP-7), (0, 1, CAP), (0, 1, u)):
        yield (0, 0, 0, a, b, pos)


def expected(frame):
    d, s, k, a, b, pos = frame
    data = pack(">6Q", *frame) + bytes(range(256))
    if max(d+k, s+k, a+1, b+1, pos+8) > CAP:
        return data, 86, b""
    memory = bytearray(b"\xa5"*CAP)
    memory[:256] = data[48:]
    memory[d:d+k] = memory[s:s+k]
    memory[a], memory[b] = memory[b], memory[a]
    memory[pos:pos+8] = a.to_bytes(8, "big")
    return data, 0, bytes(memory)


def malformed(raw):
    start = b"  v2239:readbuf = borrow.read(v2)\n"
    use = b"  _ = buffer.copy_range(v1,v2239,v3,v3,v24)\n"
    end = b"  _ = loan.end(v2239)\n"
    need(start+use+end in raw, "trial loan")
    return {
        "missing_end": raw.replace(end, b""),
        "unbound_end": raw.replace(start+use, b""),
        "double_end": raw.replace(end, end*2),
        "early_end": raw.replace(use+end, end+use),
        "reuse_after_end": raw.replace(end, end+use),
        "alias_owner": raw.replace(b"copy_range(v1,v2239", b"copy_range(v2,v2239"),
        "wrong_child": raw.replace(b"loan.end(v2239)", b"loan.end(v1)"),
        "wrong_source": raw.replace(b"copy_range(v1,v2239", b"copy_range(v1,v0"),
        "write_during_loan": raw.replace(start, start+b"  _ = buffer.fill(v2,v11)\n"),
        "nested": raw.replace(start, start+b"  v26:readbuf = borrow.read(v1)\n"),
        "invalid_slot": raw.replace(b"v2239", b"v2240"),
        "bad_swap_type": raw.replace(b"swap(v2,v21", b"swap(v2,v11"),
        "bad_fill_type": raw.replace(b"fill(v2,v11", b"fill(v2,v3"),
        "bad_move_arity": raw.replace(b"move_within(v2,v18,v19,v20)", b"move_within(v2,v18,v19)"),
        "bad_be_width": raw.replace(b"v12:u64", b"v12:usize"),
        "bad_be_store": raw.replace(b"store.u64.be(v2,v23,v15)", b"store.u64.be(v0,v23,v15)"),
    }


def run(args):
    out = args.out.resolve()
    need(not out.is_relative_to(src.ROOT) and not out.is_relative_to(HERE), "fresh external output")
    out.mkdir(mode=0o700, parents=True)
    qemu = args.qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())
    tools, calls, cases = {}, [], []

    def install(name, raw, digest, *, arm=True):
        need(pin(raw) == digest, "image " + name)
        path = out / name
        with path.open("xb") as f:
            f.write(raw)
        path.chmod(0o500)
        tools[name] = (path, digest, arm)
        return name

    def launch(name, data, result=None, *, status=0, digest=None, label=None):
        path, image, arm = tools[name]
        checked(path, image)
        need(result is not None or digest is not None, "output contract")
        command = [qemu, path] if arm else [path]
        p = subprocess.run(command, input=data, capture_output=True, timeout=60, cwd=out, env={"PATH": ""})
        need(p.returncode == status and not p.stderr, "unexpected status " + str((name, label, p.returncode)))
        need(result is None or p.stdout == result, "bytes " + str((name, label)))
        need(digest is None or pin(p.stdout) == digest, "digest " + name)
        row = dict(tool=name, input=record(data), output=record(p.stdout), status=status, label=label)
        (cases if name == "trial" else calls).append(row)
        return p.stdout

    raw = checked(HERE / "bulk.hepta", PROGRAM)
    app = checked(HERE / "trial.hepta", TRIAL)
    seed = args.seed.read_bytes()
    need(pin(seed) in (ASM, PRIOR), "pinned predecessor")
    base = install("previous", seed, pin(seed))
    need(raw == assembly(), "authorship")
    machine = oracle(raw)
    need(machine == src.oracle(raw) and pin(machine) == PRODUCT, "independent machine code")
    tool = base
    for i in range(4):
        image = launch(tool, raw, machine)
        tool = install("stage"+str(i), image, PRODUCT)
    bridges = []
    if args.linux_assembler:
        need(platform.system() == "Linux" and platform.machine() == "x86_64", "bridge host")
        bridges.append(install("linux", args.linux_assembler.read_bytes(), LINUX, arm=False))
    if args.android_assembler:
        bridges.append(install("android", args.android_assembler.read_bytes(), ANDROID))
    for bridge in bridges:
        cross = launch(bridge, raw, digest=BRIDGE)
        launch(bridge, app, digest=X86_APP)
        if bridge == "linux":
            install("x86-to-arm", cross, BRIDGE, arm=False)
            launch("x86-to-arm", raw, machine)
            launch("x86-to-arm", app, oracle(app), digest=ARM_APP)
    launch(base, app, b"", status=2)
    install("trial", launch(tool, app, oracle(app), digest=ARM_APP), ARM_APP)
    controls = malformed(app)
    for name, bad in controls.items():
        try:
            oracle(bad)
        except ValueError:
            pass
        else:
            raise ValueError("admitted control " + name)
        launch(tool, bad, b"", status=2, label=name)
    for frame in frames():
        data, status, output = expected(frame)
        launch("trial", data, output, status=status, label=list(frame))
    for length in (0,7,8,15,23,31,39,47,48,303):
        launch("trial", bytes(length), b"", status=86, label=["short", length])
    checked(qemu, qpin)
    for path, digest, _ in tools.values():
        checked(path, digest)
    return dict(schema="hia.experimental.arm64-bulk.v1", status="PASS", execution="Linux and QEMU ARM64",
                device_execution=False, full_native_core_verifier=False, default_abi_changed=False,
                malformed_refused=len(controls), trials=len(cases), calls=calls, self_builds=3,
                qemu_sha256=qpin, source=record(raw), trial_source=record(app),
                trial_statuses=dict(Counter(row["status"] for row in cases)),
                cases_sha256=pin(json.dumps(cases, sort_keys=True, separators=(",", ":")).encode()),
                samples=cases[:1]+cases[511:],
                tools={name: value[1] for name, value in tools.items()},
                sources={p: pin((HERE/p).read_bytes()) for p in
                         ("qualify_bulk.py", "bulk_source.py", "bulk_reference.py", "bulk_inventory.py")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed", type=Path)
    parser.add_argument("qemu", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--linux-assembler", type=Path)
    parser.add_argument("--android-assembler", type=Path)
    args = parser.parse_args()
    report = run(args)
    raw = json.dumps(report, indent=2, sort_keys=True).encode()+b"\n"
    (args.out/"observation.json").write_bytes(raw)
    print(pin(raw), report["trial_statuses"])
