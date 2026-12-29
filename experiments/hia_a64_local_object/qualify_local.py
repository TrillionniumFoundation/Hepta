"""Qualify a local-only private slot ABI on the remaining pinned assembly sources."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import local_source as author
from checked_local import PRODUCT, prepare
from checked_export import PRODUCT as PRIOR
import local_trials as trial
from qualify_arm import LINUX, ANDROID, checked, need, pin, record

SOURCE = "47e25e6dd54b5682b6aff91eaccf8cf2c9ab785baf5be23f4bd30b640b08b07d"
BRIDGE = "8b8e783bcb9a236d3da042f0d03c99600c94ca5ff768f861670062ef90a422a7"
INVENTORY = "5a5d3e46961d9807e4193838877ed80335f4d8850ebe4f6eeeb9a2c83bec1a80"


def samples():
    old = json.loads(checked(HERE.parent/"hia_a64_export/inventory.json",INVENTORY))
    cases = {}
    for row in old["previous_exclusions"]:
        if row["status"]=="unsupported":
            path = row["path"]
            key = Path(path).stem
            need(key not in cases,"unique key")
            cases[key]=(path,checked(author.src.ROOT/path,row["source"]["sha256"]))
    need(len(cases)==19,"all previous refusals")
    return cases


def controls():
    source = trial.arithmetic()[0]
    return {
        "signed_literal_too_large": b"hia-asm.v2 hepta.hia.program.v8 q\nfn x() -> (i64) effects() entry(a)\nblock a(*)\n  r:i64 = const 9223372036854775808\n  ret(r)\nend\n",
        "signed_literal_too_small": b"hia-asm.v1 hepta.hia.program.v8 q\nfn x() -> (i64) effects() entry(a)\nblock a()\n  r:i64 = const() {\"value\":-9223372036854775809}\n  ret(r)\nend\n",
        "public": (author.src.ROOT/"experiments/hia_assembler_android/sum.hepta").read_bytes(),
        "bad_block": source.replace(b"block start(*)",b"block other(*)",1),
        "duplicate": source.replace(b"sub_i64",b"add_i64"),
        "bad_arguments": source.replace(b"checked(a,b)",b"checked(a)",1),
        "unsigned_neg": source.replace(b"int.add.checked(a,b)",b"int.neg.checked(a)",1),
        "signed_division": source.replace(b"int.add.checked",b"int.div.checked"),
    }


def replay(args):
    root = author.src.ROOT
    out = args.out.resolve()
    need(not out.is_relative_to(root) and not out.is_relative_to(HERE), "new external output")
    out.mkdir(mode=0o700, parents=True)
    qemu = args.qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())

    clang, linker = args.clang.absolute(),args.linker.absolute()
    external = {"clang":pin(clang.read_bytes()), "linker":pin(linker.read_bytes()), "qemu":qpin}
    data = checked(HERE/"local.hepta",SOURCE)
    need(data == author.assembly(), "HIA source")
    machine = prepare(data,executable=True)
    need(machine == author.src.oracle(data) and pin(machine) == PRODUCT, "predecessor encoding")
    cases = samples()
    tools, calls, records = {}, [], {}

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
    refusals = {}
    for key,(path,raw) in cases.items():
        launch(prior,raw,b"",status=2,label=path)
        try:
            obj = prepare(raw)
        except ValueError as exc:
            launch(tool,raw,b"",status=2,label=path)
            refusals[key]=dict(path=path,source=record(raw),reason=str(exc)[:120])
            continue
        product = launch(tool,raw,obj,label=path)
        if "x86-to-arm" in tools:
            launch("x86-to-arm",raw,obj,label=path)
        trial_data = trial.run_trials(key,out/key,raw,product,clang,linker,qemu)
        records[key] = dict(trial_data,path=path,source=record(raw))
    need(len(records)==14 and set(refusals)=={"c_stb_div_floor-before","c_stb_mod_eucl-after",
         "c_stb_mod_eucl-before","floor_reference","components"},"14 objects and 5 refusals")
    more = trial.arithmetic()[0]
    arithmetic = launch(tool,more,prepare(more),label="arithmetic")
    extra = trial.run_trials("arithmetic",out/"arithmetic",more,arithmetic,clang,linker,qemu)
    invalid = controls()
    for key,bad in invalid.items():
        try:
            prepare(bad)
        except ValueError:
            pass
        else:
            raise ValueError("admitted invalid case "+key)
        launch(tool,bad,b"",status=2,label=key)
    for file,digest,_ in tools.values():
        checked(file,digest)
    checked(qemu,qpin)
    need(external["clang"]==pin(clang.read_bytes()) and external["linker"]==pin(linker.read_bytes()),"stable C tools")
    need(sum(v["cases"] for v in records.values())==758 and extra["cases"]==96,"fixed run count")
    return dict(schema="hia.experimental.arm64-local.v1",status="PASS",execution="Linux and QEMU AArch64",
                device_execution=False,external_assembler_for_hia_objects=False,default_abi_changed=False,
                local_hidden_functions_only=True,public_abi_qualified=False,host_rewritten_inputs=0,
                inventory_sha256=INVENTORY,remaining_inputs=19,accepted=14,refusals=refusals,
                records=records,arithmetic=extra,negative_controls=len(invalid),external_tools=external,
                source=record(data),native_generations=3,whole_backend_proved=False,full_executable_proved=False,
                input_fixture_hashes={"maxmargin_and_affine":trial.MARGIN,"read_bias":trial.BIAS},
                calls=calls,tools={k:v[1] for k,v in tools.items()},
                sources={k:pin((HERE/k).read_bytes()) for k in
                         ("local_source.py","checked_local.py","local_reference.py","local_trials.py",
                          "qualify_local.py","trial.ld","driver.c")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed",type=Path)
    parser.add_argument("qemu",type=Path)
    parser.add_argument("clang",type=Path)
    parser.add_argument("linker",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--linux-assembler",type=Path)
    parser.add_argument("--android-assembler",type=Path)
    args = parser.parse_args()
    report = replay(args)
    raw = json.dumps(report,sort_keys=True,indent=2).encode()+b"\n"
    (args.out/"observation.json").write_bytes(raw)
    print(pin(raw),len(report["calls"]))
