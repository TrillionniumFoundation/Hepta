"""Replay both host directions using six original x86 backend sources."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import owner_source as author
from checked_owner import PRODUCT, SOURCE, ARM, SOURCES, prepare
from checked_unit import PRODUCT as PRIOR
from qualify_arm import checked, pin, need, record, B3, CORE, X86_APP

BRIDGE = "4ad186019243e1f08e6f44f0aafa4659090bdd9605fb8b275125b01f5fb5d300"
CANONICAL = "2bc9d541ddaa4cea744165825bb16fb45586c66e54e347ff8f2b317657fbd637"
TOGGLE = "daa4cf0c07f46494b261710d72495e65a8a4d3abfdc531ebea8a9e1b8d3b4d8e"
SUM = "9e0decfd4502c490cc746773baae2c32479d8832abf3b22020959cddfb6ca00d"
OBJECT = "e8257ed268cdb067a4ba2b2ef21d8773efc581164320361478fc7303c60aecce"
X86 = {
    "large":    "7f7226b729d378eac59e839a95a971fcd7ab9c5c0dee8429a114f26240cea499",
    "fused":    "9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59",
    "wide":     "34c20c3745ac26b636b7bebbee3e528009af1b8a3736f6595298d5a7c2837c7c",
    "legacy":   "a81d0766e4f47f09f5378ae19208d21871a9da70e61c0ea18a45add2644a3caa",
    "tuples":   "f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece",
    "borrowed": "a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb",
}


def controls():
    return {
        "wrong_ok": (b"storage:buffer,ok:bool", b"storage:buffer,ok:u8"),
        "wrong_mutable": (b"borrow.mut(owner)", b"borrow.mut(source)"),
        "drop_view": (b"owner.drop(owner)", b"owner.drop(workspace)"),
        "swap_copy": (b"buffer.copy(dest,original,length)", b"buffer.copy(original,dest,length)"),
        "end_owner": (b"loan.end(workspace)", b"loan.end(owner)"),
        "read_size": (b"borrow.read(owner)", b"borrow.read(length)"),
        "length_type": (b"buffer.try_new(bytes)", b"buffer.try_new(out)"),
        "not_owner": (b"owner:buffer", b"owner:mutbuf"),
        "third_site": (b"  branch ok b3(", b"  second:buffer,good:bool = buffer.try_new(size)\n  branch ok b3("),
        "missing_end": (b"  _ = loan.end(workspace)\n", b""),
        "missing_drop": (b"  _ = owner.drop(owner)\n", b""),
    }


def replay(args):
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    root = author.src.ROOT
    out = args.out.resolve()
    need(not out.is_relative_to(root) and not out.is_relative_to(HERE), "fresh external output")
    out.mkdir(mode=0o700, parents=True)
    qemu = args.qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())
    old = checked(args.seed, PRIOR)
    data = checked(HERE/"owner.hepta", SOURCE)
    need(data == author.assembly(), "authoring repeatability")
    reference = author.src.oracle(data)
    need(pin(reference) == PRODUCT, "independent owner assembler bytes")
    v1 = author.src.asm.render_assembly(author.src.asm.assemble_program(data)).encode()
    need(pin(v1) == CANONICAL, "expanded owner source")
    core = checked(root/"examples/hia_bootstrap/selfhost.hepta", CORE)
    sample = root/"experiments/hia_assembler_android"
    toggle = checked(sample/"toggle.hepta", TOGGLE)
    summation = checked(sample/"sum.hepta", SUM)
    folders = {"large":args.layout, "fused":args.layout, "wide":args.wide, "legacy":args.normalize,
               "tuples":args.normalize, "borrowed":args.borrowed}
    raws = {k:checked(d/(k+".hepta"), SOURCES[k]) for k,d in folders.items()}
    files = {"wide":"first", "fused":"hia-as"}
    baseline = {k:checked(d/files.get(k,k), X86[k]) for k,d in folders.items()}
    images, calls = {}, []

    def install(key, image, expected, arm=True):
        need(pin(image) == expected, "tool identity " + key)
        path = out/key
        with path.open("xb") as f:
            f.write(image)
        path.chmod(0o500)
        images[key] = path, expected, arm
        return key

    def invoke(key, raw, digest, label, status=0):
        path, expected, arm = images[key]
        checked(path, expected)
        p = subprocess.run([qemu, path] if arm else [path], input=raw, capture_output=True,
                           cwd=out, env={"PATH":""}, timeout=60)
        need(not p.stderr and p.returncode == status and (digest is None or pin(p.stdout) == digest),
             str((key, label, status, p.returncode, pin(p.stdout))))
        calls.append(dict(tool=key, label=label, input=record(raw), output=record(p.stdout), status=status))
        return p.stdout

    tool = install("previous", old, PRIOR)
    for i in range(4):
        product = invoke(tool, data, PRODUCT, "bootstrap")
        need(product == reference, "complete assembler image")
        tool = install("stage"+str(i), product, PRODUCT)

    def exercise(name):
        expected = prepare(name, raws[name])
        image = invoke(tool, raws[name], ARM[name], name)
        need(image == expected, "independent ARM encoding")
        arm = install(name+".arm", image, ARM[name])
        first = invoke(arm, raws[name], X86[name], "ARM to x86")
        need(first == baseline[name], "original x86 executable")
        x86 = install(name+".x86", first, X86[name], False)
        need(invoke(x86, raws[name], X86[name], "x86 fixed point") == first, "fixed point")
        invoke(arm, core, B3, "B3.flat")
        raw = v1 if name == "large" else data
        if name == "large":
            invoke(arm, data, pin(b""), "v1 only", 2)
        else:
            invoke(arm, toggle, X86_APP, "toggle ELF")
            invoke(arm, summation, OBJECT, "sum ET_REL")
        bridge = invoke(arm, raw, BRIDGE, "ARM to bridge")
        need(bridge == invoke(x86, raw, BRIDGE, "x86 to bridge"), "bridge bytes")
        return dict(profile=name, source=record(raws[name]), arm=record(image), x86=record(first),
                    bridge_input="canonical v1" if name == "large" else "original v2"), bridge

    def negative(item):
        label, (before, after) = item
        bad = raws["fused"].replace(before, after, 1)
        need(bad != raws["fused"], "control substitution")
        try:
            prepare("fused", bad)
        except ValueError:
            pass
        else:
            raise ValueError("unexpected checked acceptance")
        try:
            author.src.asm.assemble_program(bad)
        except ValueError:
            pass
        else:
            raise ValueError("unexpected Core acceptance "+label)
        gap = label in ("missing_end", "missing_drop")
        observed = invoke(tool, bad, None if gap else pin(b""), label, 0 if gap else 2)
        need(bool(observed) == gap, "raw lowering result")
        return dict(name=label, raw_emitted=bool(observed), core_accepted=False,
                    checked_accepted=False, executed=False)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(exercise, SOURCES))
        back = install("bridge", results[0][1], BRIDGE, False)
        need(invoke(back, data, PRODUCT, "x86 to owner") == reference, "closed loop")
        for name in SOURCES:
            arm = invoke(back, raws[name], ARM[name], "x86 to ARM "+name)
            need(arm == checked(images[name+".arm"][0], ARM[name]), "host-independent ARM product")
        negatives = list(pool.map(negative, controls().items()))
    for path, digest, _ in images.values():
        checked(path, digest)
    checked(qemu, qpin)
    return dict(schema="hia.experimental.a64-owner.v1", status="PASS_WITH_RAW_GAPS",
                execution="Linux x86-64 and QEMU AArch64", source=record(data), canonical=record(v1),
                stages_after_seed=3, profiles=[row for row,_ in results], controls=negatives,
                calls=sorted(calls,key=lambda row:(row["tool"],row["label"])),
                tools={k:v[1] for k,v in images.items()}, qemu_sha256=qpin, general_heap=False,
                device_execution=False, public_cli_changed=False, verified_full_backend=False,
                raw_lifetime_gaps=[row["name"] for row in negatives if row["raw_emitted"]],
                scripts={k:pin((HERE/k).read_bytes()) for k in (
                    "owner_source.py", "owner_reference.py", "checked_owner.py", "qualify_owner.py")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("seed", "qemu", "layout", "wide", "normalize", "borrowed", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1,5), default=1)
    args = parser.parse_args()
    result = replay(args)
    report = json.dumps(result, sort_keys=True, indent=2).encode() + b"\n"
    (args.out/"observation.json").write_bytes(report)
    print(pin(report), len(result["calls"]), len(result["controls"]), result["raw_lifetime_gaps"])
