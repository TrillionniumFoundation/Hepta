"""Self-build the native name reader, test raw author syntax and exercise its limits."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from checked_named import PRODUCT
from named_source import assembly, need, oracle, src
from bulk_inventory import PRODUCT as PRIOR
from qualify_arm import ANDROID, ARM_APP, LINUX, checked, pin, record

SOURCE = "710965b929861b3667cb5c2c8b28283bedb2da12c51c8ae2cfd679aee7177c39"
CROSS = "7629ef52b46bb5ed24967b2ebbfcd8654cf1c08d80e25604ee5d84575bf9fbc8"
TOGGLE = "daa4cf0c07f46494b261710d72495e65a8a4d3abfdc531ebea8a9e1b8d3b4d8e"
LIMITS = dict(identifier=128, functions=192, blocks=256, values=2240)


def capacity(base, kind, total):
    if kind == "identifier":
        return base.replace(b"fn toggle(", b"fn " + b"A"*total + b"(")
    head = "hia-asm.v2 hepta.hia.program.v9 selfhost_exec\n"
    entry = "fn main(src:readbuf,dst:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(start)\nblock start(*)\n"
    if kind == "values":
        text = head + entry + "".join(f"  lane_{i}:u32 = const 0\n" for i in range(3,total))
        return (text + f"  ret(lane_{total-1})\nend\n").encode()
    if kind == "blocks":
        text = head + entry + "".join(f"  jump stage_{i}()\nblock stage_{i}()\n" for i in range(1,total))
        return (text + "  zero:u32 = const 0\n  ret(zero)\nend\n").encode()
    need(kind == "functions", "known dimension")
    return (head + "".join(entry.replace("main(", f"proc_{i}(") + "  result:u32 = const 0\n  ret(result)\nend\n"
                           for i in range(total))).encode()


def positive(base):
    # agX and baa share the same initial name-table bucket. Distinct
    # definitions and references test literal comparison after probing.
    return {
        "same_bucket": base.replace(b"src", b"agX").replace(b"dst", b"baa"),
        "case_sensitive": base.replace(b"src", b"Buffer").replace(b"dst", b"buffer"),
        "sparse_block": base.replace(b"loop", b"b50000"),
        "sparse_value": base.replace(b"mask", b"v50000"),
        "reused_spelling": base.replace(b"fn toggle", b"fn start").replace(b"src", b"start"),
    }


def negative(base):
    return {
        "duplicate_value": base.replace(b"cap:usize", b"n:usize"),
        "duplicate_parameter": base.replace(b"dst:mutbuf", b"src:mutbuf"),
        "unknown_source": base.replace(b"ret(bytes)", b"ret(unknown)"),
        "unknown_block": base.replace(b" fail()", b" missing()", 1),
        "entry_mismatch": base.replace(b"entry(start)", b"entry(done)"),
        "duplicate_block": base.replace(b"block fail()", b"block done()"),
        "invalid_first_character": base.replace(b"fn toggle", b"fn 9toggle"),
        "invalid_character": base.replace(b"fn toggle", b"fn bad-name"),
        "duplicate_function": base + base[base.index(b"fn toggle"):],
    }


def run(args):
    out = args.out.resolve()
    need(not out.is_relative_to(src.ROOT) and not out.is_relative_to(HERE), "fresh external directory")
    out.mkdir(mode=0o700, parents=True)
    emulator = args.qemu.resolve(strict=True)
    qpin = pin(emulator.read_bytes())
    tools, calls = {}, []

    def install(name, raw, digest, *, arm=True):
        need(pin(raw) == digest, "tool " + name)
        dst = out/name
        with dst.open("xb") as file:
            file.write(raw)
        dst.chmod(0o500)
        tools[name] = dst, digest, arm
        return name

    def launch(name, raw, expected=None, *, digest=None, status=0, label=None):
        dst, binary, arm = tools[name]
        checked(dst, binary)
        command = [emulator, dst] if arm else [dst]
        p = subprocess.run(command, cwd=out, input=raw, capture_output=True, env={"PATH":""}, timeout=60)
        need(expected is not None or digest is not None, "missing output contract")
        need(not p.stderr and p.returncode == status, "process " + str((name, label, p.returncode)))
        need(expected is None or p.stdout == expected, "different ELF " + str((name, label)))
        need(digest is None or pin(p.stdout) == digest, "output pin " + name)
        calls.append(dict(tool=name, label=label, status=status, input=record(raw), output=record(p.stdout)))
        return p.stdout

    raw = checked(HERE/"named.hepta", SOURCE)
    toggle = checked(src.ROOT/"experiments/hia_assembler_android/toggle.hepta", TOGGLE)
    need(raw == assembly(), "authorship")
    reference = oracle(raw)
    need(reference == src.oracle(raw) and pin(reference) == PRODUCT, "original encoder")
    seed = install("prior", args.seed.read_bytes(), PRIOR)
    current = seed
    for i in range(4):
        image = launch(current, raw, reference)
        current = install("stage" + str(i), image, PRODUCT)
    bridges = []
    if args.linux_assembler:
        need(platform.system() == "Linux" and platform.machine() == "x86_64", "x86-64 Linux bridge")
        bridges.append(install("linux", args.linux_assembler.read_bytes(), LINUX, arm=False))
    if args.android_assembler:
        bridges.append(install("android", args.android_assembler.read_bytes(), ANDROID))
    for name in bridges:
        builder = launch(name, raw, digest=CROSS)
        if name == "linux":
            cross = install("x86-to-arm", builder, CROSS, arm=False)
            launch(cross, raw, reference)
            launch(cross, toggle, oracle(toggle), digest=ARM_APP)
    launch(seed, toggle, b"", status=2, label="previous_refusal")
    app = launch(current, toggle, oracle(toggle), digest=ARM_APP, label="original_names")
    install("toggle", app, ARM_APP)
    for sample in (b"", b"\x00", b"HIA native names", bytes(range(256)), bytes(range(256))*4096):
        first = launch("toggle", sample, bytes(b ^ 32 for b in sample))
        launch("toggle", first, sample)
    for label, sample in positive(toggle).items():
        launch(current, sample, oracle(sample), label=label, digest=ARM_APP)
    invalid = negative(toggle)
    for key, value in LIMITS.items():
        sample = capacity(toggle, key, value)
        launch(current, sample, oracle(sample), label=key)
        invalid[key+"_overflow"] = capacity(toggle, key, value+1)
    for key, data in invalid.items():
        try:
            oracle(data)
        except ValueError:
            pass
        else:
            raise ValueError("invalid case passed host " + key)
        launch(current, data, b"", status=2, label=key)
    for dst, digest, _ in tools.values():
        checked(dst, digest)
    checked(emulator, qpin)
    return dict(schema="hia.experimental.arm64-named-assembler.v1", status="PASS",
                execution="Linux and QEMU ARM64", device_execution=False, native_core_verifier=False,
                default_abi_changed=False, source=record(raw), prior_assembler=PRIOR,
                qemu_sha256=qpin, native_generations=3, host_rewritten_inputs=0, limits=LIMITS,
                negative_controls=len(invalid), toggle_calls=10, calls=calls,
                tools={key:val[1] for key,val in tools.items()},
                sources={k:pin((HERE/k).read_bytes()) for k in
                         ("qualify_named.py", "named_source.py", "checked_named.py", "named_inventory.py")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed", type=Path)
    parser.add_argument("qemu", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--linux-assembler", type=Path)
    parser.add_argument("--android-assembler", type=Path)
    args = parser.parse_args()
    report = run(args)
    data = json.dumps(report, sort_keys=True, indent=2).encode() + b"\n"
    (args.out/"observation.json").write_bytes(data)
    print(pin(data), len(report["calls"]))
