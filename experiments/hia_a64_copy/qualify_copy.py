"""Replay the opt-in ARM64 copy_range extension. No device, install or signing."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
from struct import pack
import subprocess
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("seed", type=Path)
    parser.add_argument("qemu", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--linux-assembler", type=Path)
    parser.add_argument("--android-assembler", type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(HERE), str(args.root.resolve(strict=True) / "experiments/hia_a64_assembler")]
import extend
from check_inventory import PRODUCT
from qualify_arm import ANDROID, ASM, CAP, LINUX, checked, need, pin, record
from numbered import CANDIDATE

SOURCE = "cb66919d816703f95fdb8c14dc80d4daf519af626ffecf13e494f3bcdedfb307"
DRAFT = "7d50c1acbe4b32bf6caf2542dcc9e3024819ed776b80ed9edad3ac497498e43d"
DRAFT_ELF = "c980b6b11f10d9a3e202d743b21c221b0c63365d045053d62f8ebc2b0ce15100"
BRIDGE = "e9805690e281fcb7b059c25477c0552d42e0ff6cac90e773ddba6061967f53e4"
BAD_PRODUCT = "19b12d9594c525290592cf9eb84e95819e87d0fd17c64f216517bb1b6f048c39"
APPS = {
    "identity": ("eeb439c97f4028b403ce0a9b86da2376aed1279927e605c8113779c258c894b7",
                 "9ad17ef136c74cefbd9974fac6c33272ba448432e36024b6d0a58b70b3a7b713",
                 "02fc2a64e0a38d73a58f6adadf50ec377a792380917715f8e835b1d960e81dc9"),
    "window": ("1b872a0f6754d5256cdbd1b92842a4ef19fe0ea5711e56c2ff2487e3a66e77f0",
               "bbf8861df669f4e0b2594cccb1fec57536809699cb741f62cd0c7644c0703846",
               "54a48dec3357f540fae669180356705703d779eebb0e54ca0196205240b51cf7"),
}


def cases():
    pattern = bytes(range(256))
    limit = (1 << 64) - 1
    for data in (b"", b"\0", b"\xff", b"native HIA\n", pattern, pattern*4096):
        yield "identity", data, data, 0, {}
    yield "identity", bytes(CAP+1), b"", 3, {}
    payload = pattern * 4
    end = len(payload) + 24
    for dest, src, count in (
        (0, 0, 0), (CAP, end, 0), (0, 24, 1), (1, 25, 17), (100, 0, 24),
        (CAP-1, end-1, 1), (CAP-1024, 24, 1024), (7, 27, 1003),
        (CAP+1, end, 0), (CAP, end+1, 0), (CAP, 0, 1), (0, end, 1),
        (CAP-1, 24, 2), (0, end-1, 2), (limit, 24, 1), (0, limit, 1),
        (1, 1, limit), (0, 0, limit), (limit, limit, 0), (1 << 63, 24, 0),
        (0, 1 << 63, 0), (1, 2, 1 << 63)
    ):
        data = pack("<3Q", dest, src, count) + payload
        meta = dict(destination=dest, source=src, count=count)
        if dest + count <= CAP and src + count <= len(data):
            expected = bytearray(b"\xa5" * CAP)
            expected[dest:dest+count] = data[src:src+count]
            yield "window", data, bytes(expected), 0, meta
        else:
            yield "window", data, b"", 86, meta
    for size in (0, 8, 16, 23):
        yield "window", bytes(size), b"", 86, {}


def invalid(raw):
    return {
        "same_slot": raw.replace(b"v1,v0,v3", b"v1,v1,v3"),
        "source_is_mutable": raw.replace(b"v1,v0,v3", b"v1,v2,v3"),
        "destination_is_readonly": raw.replace(b"v1,v0,v3", b"v0,v0,v3"),
        "reversed_buffers": raw.replace(b"v1,v0,v3", b"v0,v1,v3"),
        "wrong_offset_type": raw.replace(b"v3:usize", b"v3:u64"),
        "wrong_count_type": raw.replace(b"v3,v3,v4)", b"v3,v3,v0)"),
        "too_few": raw.replace(b"v3,v3,v4)", b"v3,v3)"),
        "too_many": raw.replace(b"v3,v3,v4)", b"v3,v3,v3,v4)"),
        "missing_binding": raw.replace(b"v3,v3,v4)", b"v3,v3,v9)"),
        "slot_limit": raw.replace(b"v3,v3,v4)", b"v3,v3,v2240)"),
    }


def qualify(args):
    out = args.out.resolve()
    need(not out.is_relative_to(args.root.resolve()), "new external directory required")
    out.mkdir(mode=0o700, parents=True)
    qemu = args.qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())
    tools, calls = {}, []

    def install(name, raw, expected, *, arm=True):
        need(pin(raw) == expected, "tool pin " + name)
        dst = out / name
        with dst.open("xb") as f:
            f.write(raw)
        dst.chmod(0o500)
        tools[name] = dst, expected, arm
        return name

    def run(name, raw, expected=None, status=0, digest=None, meta=None):
        tool, toolpin, arm = tools[name]
        checked(tool, toolpin)
        need(expected is not None or digest is not None, "expected result")
        cmd = [qemu, tool] if arm else [tool]
        p = subprocess.run(cmd, cwd=out, input=raw, env={"PATH": ""}, capture_output=True, timeout=60)
        need(not p.stderr and p.returncode == status, "status " + name + " " + str(p.returncode))
        need(expected is None or p.stdout == expected, "byte comparison " + name)
        need(digest is None or pin(p.stdout) == digest, "output pin " + name)
        calls.append(dict(tool=name, input=record(raw), status=status, output=record(p.stdout), case=meta))
        return p.stdout

    seed = args.seed.read_bytes()
    need(pin(seed) in (ASM, CANDIDATE), "predecessor")
    prior = install("predecessor", seed, pin(seed))
    raw = checked(HERE / "copy.hepta", SOURCE)
    need(raw == extend.assembly(), "candidate authorship")
    oracle = extend.oracle(raw)
    need(pin(oracle) == PRODUCT and oracle == extend.src.oracle(raw), "independent encoding")
    tool = prior
    for generation in range(4):
        image = run(tool, raw, oracle)
        tool = install("stage" + str(generation), image, PRODUCT)
    bridges = []
    if args.linux_assembler:
        need(platform.system() == "Linux" and platform.machine() == "x86_64", "x86-64 Linux host")
        bridges.append(install("linux", args.linux_assembler.read_bytes(), LINUX, arm=False))
    if args.android_assembler:
        bridges.append(install("android", args.android_assembler.read_bytes(), ANDROID))
    cross = [run(name, raw, digest=BRIDGE) for name in bridges]
    if args.linux_assembler:
        run(install("x86-to-arm", cross[0], BRIDGE, arm=False), raw, oracle)
    programs = {}
    for name, (source, target, x86) in APPS.items():
        data = checked(HERE / (name + ".hepta"), source)
        programs[name] = data
        run(prior, data, b"", 2)
        output = run(tool, data, extend.oracle(data), digest=target)
        install(name, output, target)
        for bridge in bridges:
            run(bridge, data, digest=x86)
    # Demonstrate the former arity-only acceptance. The resulting invalid
    # program is compared by digest and discarded. It is never executed.
    controls = invalid(programs["identity"])
    draft = extend.assembly(typed=False)
    need(pin(draft) == DRAFT, "arity-only control")
    image = run(prior, draft, extend.src.oracle(draft), digest=DRAFT_ELF)
    install("draft", image, DRAFT_ELF)
    run("draft", controls["same_slot"], digest=BAD_PRODUCT, meta="same_slot")
    for key, data in controls.items():
        try:
            extend.oracle(data)
        except ValueError:
            pass
        else:
            raise ValueError("invalid case passed Core " + key)
        run(tool, data, b"", 2, meta=key)
    for name, data, expected, status, meta in cases():
        run(name, data, expected, status, meta=meta)
    checked(qemu, qpin)
    for path, expected, _ in tools.values():
        checked(path, expected)
    return dict(schema="hia.experimental.arm64-copy.v1", status="PASS", execution="QEMU ARM64 on Linux",
                device_execution=False, deployable=False, default_abi_changed=False,
                native_full_core_validation=False, executed_invalid_products=False, source=record(raw),
                fixed_point_generations=3, qemu_sha256=qpin, malformed_cases=len(controls),
                calls=calls, tools={key: value[1] for key, value in tools.items()},
                sources={p: pin((HERE / p).read_bytes()) for p in
                         ("qualify_copy.py", "extend.py", "typed.py", "reference_copy.py", "check_inventory.py")})


if __name__ == "__main__":
    raw = json.dumps(qualify(args), indent=2, sort_keys=True).encode() + b"\n"
    (args.out / "observation.json").write_bytes(raw)
    print(pin(raw))
