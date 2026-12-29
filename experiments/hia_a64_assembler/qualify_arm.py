"""Reproduce an ARM-to-ARM HIA assembler fixed point. No devices, compiler, or linker needed."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from arm_source import ROOT, asm, assembly, compact, driver, need, oracle

CAP = 1 << 20
AS_V2 = "5220c261f45463e78d2a96dfbffd39fe9fc8da5c139ee077efb0bf679b3991b4"
AS_V1 = "e579878239b92111662bfcb21a117f97e3af1a9df9013bf45105a6135337775b"
TEST = "a66f142b730da5782579d886aa26b3fdce46d5c77beff4bf18c0b117fd080198"
CORE = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
ASM = "8356f88cd3de729e090564c24e406d8831cd4f73a46eeb3451258f606a8a1376"
CROSS = "6b0621d599d2afb6d949976ed8859983db7d43544a4637c5fd204a155bc37275"
BACK = "f980728c96d185bc41fe470976af50e37c40d70b277fef7e2c7db612c678b01f"
B3 = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
ARM_APP = "36fd3085f05287ce724f645ac62d9ddc387a087b29d7600776485620e78375cb"
X86_APP = "c7dc325905cd16c907a5a6ce34eac955b7aa7e603f0d6031d47f01b8f219ac6b"
LINUX = "6fad199ad6e0f7b7c0e1bc3cc893d4c6b04146bf83995b8cea0f0fa2feec9cd4"
ANDROID = "463470676334f6d15ab87ee3d1ff43b8df4cd690b61ba385589c1eba64cc0f90"


def pin(raw):
    return sha256(raw).hexdigest()


def checked(path, digest):
    data = path.read_bytes()
    need(pin(data) == digest, "identity " + path.name)
    return data


def record(data):
    return {"bytes": len(data), "sha256": pin(data)}


def exercise(qemu, out, native=None, android=None):
    if native is not None:
        import platform
        need(platform.system() == "Linux" and platform.machine() == "x86_64", "native x86-64 Linux")
    qemu = qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())
    out = out.resolve()
    need(not out.is_relative_to(ROOT), "fresh output outside checkout required")
    out.mkdir(mode=0o700, parents=True)
    paths = {HERE / "assembler.hepta": AS_V2, HERE / "toggle.hepta": TEST,
             ROOT / "examples/hia_bootstrap/selfhost.hepta": CORE}
    v2, toggle, core = [checked(p, h) for p, h in paths.items()]
    v1 = assembly()
    need(pin(v1) == AS_V1 and compact(v1) == v2, "HIA source and compact v2")
    unit = driver.wide.admit(v2)
    # The interpreter actually executes HIA with its original v2 bytes as
    # data. Independently encoded instructions are never run as products.
    initial, steps = driver.interpreter.evaluate(unit, v2)
    reference = oracle(v2)
    need(initial == reference and pin(initial) == ASM, "interpreted cold boot")
    rows = []
    tools = {}

    def install(name, data, digest, arm=True):
        need(pin(data) == digest, "unexpected binary " + name)
        path = out / name
        with path.open("xb") as stream:
            stream.write(data)
        path.chmod(0o500)
        tools[name] = path, digest, arm
        return name

    def run(name, data, expected=None, *, code=0, digest=None, extra=()):
        need(expected is not None or digest, "missing output check")
        path, image, arm = tools[name]
        checked(path, image)
        if arm:
            checked(qemu, qpin)
        args = [qemu, path] if arm else [path]
        p = subprocess.run([*args, *extra], input=data, cwd=out, capture_output=True, timeout=60, env={"PATH": ""})
        need(p.returncode == code and not p.stderr, "process " + name + " " + str(p.returncode))
        if expected is not None:
            need(p.stdout == expected, "bytes " + name)
        if digest:
            need(pin(p.stdout) == digest, "output identity " + name)
        checked(path, image)
        rows.append(dict(tool=name, input=record(data), output=record(p.stdout), status=code, argv=list(extra)))
        return p.stdout

    original = install("stage0", initial, ASM)
    current = original
    generations = []
    for i, raw in enumerate((v2, v1, v2), 1):
        product = run(current, raw, reference)
        generations.append(record(product))
        current = install("stage" + str(i), product, ASM)
    need(tools[current][0].read_bytes() == initial, "fixed point")

    # A one-line edit changes lowering of call-result moves. The first
    # edited image still has the unedited caller sequences in its body.
    edited = assembly(edited=True)
    need(sum(a != b for a, b in zip(v1.splitlines(), edited.splitlines(), strict=True)) == 1,
         "single edit")
    changed1 = run(current, edited, oracle(edited))
    edit1 = install("edit1", changed1, pin(changed1))
    changed2 = run(edit1, edited, oracle(edited, edited=True))
    edit2 = install("edit2", changed2, pin(changed2))
    run(edit2, edited, changed2)
    reverted = run(edit2, v2, oracle(v2, edited=True))
    restore = install("restore", reverted, pin(reverted))
    run(restore, v2, initial)
    need(len({pin(changed1), pin(changed2), pin(reverted), ASM}) == 4, "source sensitivity")

    # Run only the exact known images, after independent full-byte checks.
    compiled = run(current, core, oracle(core), digest=BACK)
    reverse = install("arm-to-x86", compiled, BACK)
    b3 = run(reverse, core, digest=B3)
    cross = run(reverse, v1, digest=CROSS)
    arm_app = run(current, toggle, oracle(toggle), digest=ARM_APP)
    run(current, asm.render_assembly(asm.assemble_program(toggle)).encode(), arm_app)
    toggle_arm = install("toggle-arm", arm_app, ARM_APP)
    apps = [toggle_arm]
    if native:
        native = native.resolve(strict=True)
        checked(native, LINUX)
        tools["linux-assembler"] = native, LINUX, False
        for data in (v2, v1):
            run("linux-assembler", data, cross)
        forward = install("x86-to-arm", cross, CROSS, arm=False)
        for data in (v2, v1):
            run(forward, data, initial)
        run(forward, core, compiled)
        run(forward, toggle, arm_app)
        x86_app = run("linux-assembler", toggle, digest=X86_APP)
        apps.append(install("toggle-x86", x86_app, X86_APP, arm=False))
    if android:
        android = android.resolve(strict=True)
        checked(android, ANDROID)
        tools["android-assembler"] = android, ANDROID, True
        for data in (v2, v1):
            run("android-assembler", data, cross)

    data = bytes(range(256))
    samples = [b"", b"\x00", b"Hepta HIA\n", data, data * 4096]
    for app in apps:
        for sample in samples:
            first = run(app, sample, bytes(v ^ 32 for v in sample))
            run(app, first, sample)
    bad = [b"", b"hia-asm.v2\n", toggle[:-5],
           toggle.replace(b"const 32", b"const 032"),
           toggle.replace(b" = bit.xor", b" = unknown"),
           toggle.replace(b"fn f0", b"fn f1"),
           toggle.replace(b"b2(v7", b"b255(v7"),
           toggle.replace(b"v16:u8", b"v2240:u8")]
    need(len(set(bad)) == len(bad) and toggle not in bad, "negative controls")
    for raw in bad:
        run(current, raw, b"", code=2)
    run(current, bytes(CAP + 1), b"", code=3)
    run(current, toggle, b"", code=64, extra=("unused",))
    for path, expected in paths.items():
        checked(path, expected)
    for path, expected, _ in tools.values():
        checked(path, expected)
    checked(qemu, qpin)
    return dict(schema="hia.experimental.arm64-assembler.v1", status="PASS",
                execution="qemu-aarch64 on Linux", android_device_run=False, default_abi_changed=False,
                general_core_verification_on_arm=False, deployable=False,
                source_v2=record(v2), source_v1=record(v1), functions=len(unit.doc["functions"]),
                core_sha256=unit.core, packet=record(unit.packet), interpreter_steps=steps,
                qemu_sha256=qpin, initial=record(initial), generations=generations,
                sensitivity=dict(edited_source=record(edited), first=record(changed1),
                                 second_and_third=record(changed2), reverted=record(reverted), restored=record(initial)),
                arm_to_x86=record(compiled), x86_to_arm=record(cross), b3=record(b3),
                arm_app=record(arm_app), app_calls_per_isa=len(samples)*2,
                arm_refusals=len(bad)+2, tools={k: v[1] for k, v in tools.items()},
                trials=rows, sources={p.name: pin(p.read_bytes()) for p in [Path(__file__), HERE / "arm_source.py"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qemu", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--linux-assembler", type=Path)
    parser.add_argument("--android-assembler", type=Path)
    args = parser.parse_args()
    report = exercise(args.qemu, args.out, args.linux_assembler, args.android_assembler)
    raw = json.dumps(report, indent=2, sort_keys=True).encode() + b"\n"
    (args.out / "observation.json").write_bytes(raw)
    print(report["status"], pin(raw), "calls", len(report["trials"]))
