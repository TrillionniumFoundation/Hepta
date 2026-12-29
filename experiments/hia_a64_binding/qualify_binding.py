"""Rebuild and check the uncalled internal void-function profile."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import binding_source as author
from checked_binding import PRODUCT, prepare
from checked_named import PRODUCT as PRIOR
from unpack_binding import unpack
from qualify_arm import LINUX, ANDROID, checked, need, pin, record

SOURCE = "bfb91cd63b58446b25e7fa9c97a10ce40a14eb8156c27863498582c0eafe91a8"
BRIDGE = "6f6461b0727842929e069043dd38ba167dcc1bf4cd858ad370677e655c2497f3"
SAMPLE = "c8d37be81214513fe2bd76652530b12d5a2935f5f3f282ef32ce66e1bbcef8cb"
APP = "54e29d899e7181844bf211521612b15392a0a8033acc4e3abe330f715fe920e9"
CHANGE = "d3253ec65ea0bd584ff74ae941d3caef091ed4f34f766106a8461846e7d1aaa5"
INVENTORY = "80378783a352dae028d216fb4534bebe98c94b32cfc491af89a6350ec670db4b"


def capacity(sample, count):
    start = sample.index(b"  first:u64 =")
    words = b"".join(f"  word{i}:u64 = const {i}\n".encode() for i in range(count))
    return sample[:start] + words + b"  ret()\nend\n"


def controls(sample):
    return {
        "65_constants": capacity(sample,65),
        "u32": sample.replace(b"first:u64", b"first:u32"),
        "usize": sample.replace(b"first:u64", b"first:usize"),
        "argument": sample.replace(b"fn words()",b"fn words(a:u64)"),
        "effect": sample.replace(b"effects()", b"effects(trap)"),
        "wrong_return": sample.replace(b"ret()", b"ret(last)"),
        "empty_entry": sample.replace(b"ret(out)", b"ret()"),
        "call": sample.replace(b"  ret(out)", b'  _ = call() {"function":"words"}\n  ret(out)'),
        "outgoing_call": sample.replace(b"  ret()", b'  _ = call() {"function":"words"}\n  ret()'),
        "expression": sample.replace(b"  ret()", b"  term:u64 = int.add.wrap(first,last)\n  ret()"),
        "multiple_blocks": sample.replace(b"  ret()", b"  jump finish()\nblock finish()\n  ret()"),
        "second_function": sample + b"fn more() -> () effects() entry(start)\nblock start()\n  ret()\nend\n"
    }


def audit_tail(raw, product, label):
    first, last, expected = author.binding(raw)
    off = 8192 + len(first)
    values = unpack(product, off)
    need(values == expected and product[8192:off] == first and product[off:off+len(last)] == last,
         "binding readback " + label)
    return dict(name=label, source=record(raw), product=record(product), offset=off,
                tail=record(last), values=values)


def replay(args):
    root = author.src.ROOT
    out = args.out.resolve()
    need(not out.is_relative_to(root) and not out.is_relative_to(HERE), "new external output")
    out.mkdir(mode=0o700, parents=True)
    qemu = args.qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())
    data = checked(HERE/"binding.hepta",SOURCE)
    sample = checked(HERE/"keep.hepta",SAMPLE)
    need(data == author.assembly(), "HIA source")
    machine = prepare(data)
    need(machine == author.src.oracle(data) and pin(machine) == PRODUCT, "predecessor encoding")
    previous = json.loads(checked(HERE.parent/"hia_a64_named/inventory.json",INVENTORY))
    paths = [row for row in previous["previous_exclusions"] if row.get("reason","").startswith("function f")]
    need(len(paths) == 6, "six internal void-function inputs")
    tools, calls, records = {}, [], []

    def install(name, image, digest, *, arm=True):
        need(pin(image) == digest, "tool " + name)
        path = out/name
        with path.open("xb") as file:
            file.write(image)
        path.chmod(0o500)
        tools[name] = (path, digest, arm)
        return name

    def launch(name, raw, expected=None, *, digest=None, status=0, label=None):
        file, image, arm = tools[name]
        checked(file,image)
        need(expected is not None or digest, "output expectation")
        command = [qemu,file] if arm else [file]
        p = subprocess.run(command, input=raw, capture_output=True, env={"PATH":""}, timeout=60, cwd=out)
        need(p.returncode == status and not p.stderr, "status " + str((name,label,p.returncode)))
        need(expected is None or p.stdout == expected, "output " + str((name,label)))
        need(digest is None or pin(p.stdout) == digest, "output digest " + str((name,label)))
        calls.append(dict(tool=name, input=record(raw), output=record(p.stdout), status=status, label=label))
        return p.stdout

    prior = install("previous",args.seed.read_bytes(),PRIOR)
    tool = prior
    for i in range(4):
        tool = install("stage"+str(i), launch(tool,data,machine), PRODUCT)
    bridges = []
    if args.linux_assembler:
        need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux bridge")
        bridges.append(install("linux",args.linux_assembler.read_bytes(),LINUX,arm=False))
    if args.android_assembler:
        bridges.append(install("android",args.android_assembler.read_bytes(),ANDROID))
    for name in bridges:
        bridge = launch(name,data,digest=BRIDGE)
        if name == "linux":
            install("x86-to-arm",bridge,BRIDGE,arm=False)
            launch("x86-to-arm",data,machine)
            launch("x86-to-arm",sample,prepare(sample),digest=APP)
    for row in paths:
        raw = checked(root/row["path"], row["source"]["sha256"])
        launch(prior,raw,b"",status=2,label=row["path"])
        image = launch(tool,raw,author.oracle(raw),label=row["path"])
        records.append(audit_tail(raw,image,row["path"]))
    need(sum(len(r["values"]) for r in records) == 65, "all binding constants")
    changed = sample.replace(b"81985529216486895", b"81985529216486894")
    app = launch(tool,sample,prepare(sample),digest=APP)
    other = launch(tool,changed,prepare(changed),digest=CHANGE)
    one, two = audit_tail(sample,app,"sample"), audit_tail(changed,other,"control")
    edits = [i for i,(a,b) in enumerate(zip(app,other,strict=True)) if a != b]
    need(one["offset"] == two["offset"] and len(edits) == 1 and edits[0] >= one["offset"], "one immediate")
    for n in (0,64):
        req = capacity(sample,n)
        response = launch(tool,req,prepare(req),label="constants_"+str(n))
        need(audit_tail(req,response,"limit")["values"] == list(range(n)), "full readback")
    for key, bad in controls(sample).items():
        try:
            prepare(bad)
        except ValueError:
            pass
        else:
            raise ValueError("admitted invalid program " + key)
        launch(tool,bad,b"",status=2,label=key)
    for key, raw, identity in (("sample",app,APP),("control",other,CHANGE)):
        install(key,raw,identity)
        for blob in (b"",b"\x00",bytes(range(256)),bytes(range(256))*4096):
            launch(key,blob,blob)
    for file,digest,_ in tools.values():
        checked(file,digest)
    checked(qemu,qpin)
    return dict(schema="hia.experimental.arm64-binding.v1", status="PASS", execution="Linux and QEMU ARM64",
                source=record(data), native_generations=3, device_execution=False, default_abi_changed=False,
                corpus_products_executed=False, full_core_verified_on_device=False, negative_controls=len(controls(sample)),
                records=records, sample=one, control=two, edited_offsets=edits, qemu_sha256=qpin, calls=calls,
                tools={k:v[1] for k,v in tools.items()},
                sources={k:pin((HERE/k).read_bytes()) for k in
                         ("binding_source.py", "checked_binding.py", "unpack_binding.py", "qualify_binding.py")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed",type=Path)
    parser.add_argument("qemu",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--linux-assembler",type=Path)
    parser.add_argument("--android-assembler",type=Path)
    args = parser.parse_args()
    report = replay(args)
    raw = json.dumps(report,sort_keys=True,indent=2).encode()+b"\n"
    (args.out/"observation.json").write_bytes(raw)
    print(pin(raw),len(report["calls"]))
