"""Reproduce the combined v6/v8/v9 direct ARM64 object and executable checks."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import unit_source as author
import unit_trials as trials
from checked_unit import PRODUCT, prepare
from checked_local import PRODUCT as PRIOR
from qualify_arm import LINUX, checked, need, pin, record

SOURCE="c22d8783b74099cb16cd3425b09c0ac089539881aa1b4b3629a9595ac3922029"
PREVIOUS="5a5d3e46961d9807e4193838877ed80335f4d8850ebe4f6eeeb9a2c83bec1a80"
BRIDGE="e6eaf25ed0ca4686ca39fd008555feff3d6677596f632f73927bf2debe49ac93"
FUSED="9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59"
LEGACY="a81d0766e4f47f09f5378ae19208d21871a9da70e61c0ea18a45add2644a3caa"
TUPLE="f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece"
REQUEST="6455bc69114ef1d3523d6df6cfe63f543390c6bdd9988eed39e6e53c68efcc2b"
BODY="4335db826f37bb35dd830b0d3f8814644adf1f67d16e1094c7d4cfcfe7e1fc6c"
EXECUTABLES={
    "examples/hia_selfhost_capacity/author.hepta":(
        "285522c6181e5f41049e74e96ba474c810c5d5715f1b631b27738136217cf433",
        "b5abd7f32b9e913ef62841b0875f12f13dd37ca21ef1dbde53abf5790b9bf767"),
    "examples/hia_selfhost_capacity/normalize/author.hepta":(
        "261e9de0073de0f8afc9b76809e97f0d94f59e611ecc04c253ed8be535faab00",
        "62627f32e22b7f0d06b3242f961fddc6aa51b5aa33bc83e0b7f6e36afed96a5f"),
    "experiments/hia_multi_leaf/native/link.hepta":(
        "5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418",
        "a059d089f50ff0c25ae634b4a3b1d84875b104a15e536636893df7a61a01535c"),
    "experiments/hia_multi_leaf/native/object.hepta":(
        "e660b129e6ae9b558d43a14c460d33cef6b194867c8a3b731b2b3015d370c1ea",
        "11037fa3a446cadae8ad311c96b2f98c49b2817ac17063fde75436945442d5ba")
}


def cases():
    old=json.loads(checked(HERE.parent/"hia_a64_export/inventory.json",PREVIOUS))
    for row in old["previous_exclusions"]:
        if row["status"]=="direct":
            continue
        path=row["path"]
        raw=checked(author.src.ROOT/path,row["source"]["sha256"])
        kind="scalar" if row["status"]=="object" else "signed" if b"program.v6" in raw.splitlines()[0] else "local"
        yield path,kind,raw
    for path,(source,_) in EXECUTABLES.items():
        yield path,"exec",checked(author.src.ROOT/path,source)


def controls():
    root=author.src.ROOT
    pair=(root/"examples/hia_selfhost_capacity/normalize/author.hepta").read_bytes()
    triple=(root/"examples/hia_bootstrap/components.hepta").read_bytes()
    div=(root/"benchmarks/hia_upstream_factorial/floor_reference.hepta").read_bytes()
    return {
        "wrong_second":pair.replace(b"begin:usize,a:usize",b"begin:usize,a:u64"),
        "short_return":pair.replace(b"ret(number,pos)",b"ret(number)"),
        "unknown_trap":pair.replace(b"trap user",b"trap missing"),
        "third_kind":triple.replace(b"count_v3:usize",b"count_v3:u64",1),
        "missing_result":triple.replace(b",count_v3:usize",b"",1),
        "changed_export":div.replace(b"exports(target)",b"exports(other)"),
        "reserved":div.replace(b"target",b"_start"),
        "wrong_abi":div.replace(b"arg231:i32",b"arg231:u32"),
        "unsigned":div.replace(b"i32",b"u32"),
        "unsigned_literal":div.replace(b'{"value":1}',b'{"value":9223372036854775808}')
    }


def replay(args):
    out=args.out.resolve()
    need(not out.is_relative_to(author.src.ROOT) and not out.is_relative_to(HERE),"fresh external output")
    out.mkdir(mode=0o700,parents=True)
    qemu=args.qemu.resolve(strict=True)
    clang,ld=args.clang.absolute(),args.linker.absolute()
    external={k:pin(v.read_bytes()) for k,v in {"qemu":qemu,"clang":clang,"linker":ld}.items()}
    data=checked(HERE/"unit.hepta",SOURCE)
    need(data==author.assembly(),"authoring source drift")
    expected=author.src.oracle(data)
    need(pin(expected)==PRODUCT,"independent compiler encoding")
    calls,tools=[],{}

    def install(key,image,digest,arm=True):
        need(pin(image)==digest,"image identity "+key)
        file=out/key
        with file.open("xb") as f:
            f.write(image)
        file.chmod(0o500)
        tools[key]=(file,digest,arm)
        return key

    def call(key,raw,want,label="",status=0):
        file,digest,arm=tools[key]
        checked(file,digest)
        p=subprocess.run([qemu,file] if arm else [file],cwd=out,input=raw,env={"PATH":""},capture_output=True,timeout=60)
        need(p.returncode==status and not p.stderr and pin(p.stdout)==want,"invocation "+str((key,label,p.returncode)))
        calls.append(dict(tool=key,input=record(raw),output=record(p.stdout),label=label,status=status))
        return p.stdout

    tool=install("previous",args.seed.read_bytes(),PRIOR)
    for i in range(4):
        tool=install("stage"+str(i),call(tool,data,PRODUCT),PRODUCT)
    bridge=None
    if args.layout:
        need(platform.machine()=="x86_64" and platform.system()=="Linux","optional x86-64 replay")
        for name,file,digest in (("fused",args.layout/"hia-as",FUSED),("legacy",args.normalize/"legacy",LEGACY),
                                 ("tuples",args.normalize/"tuples",TUPLE)):
            prior=install(name,file.read_bytes(),digest,False)
            generated=call(prior,data,BRIDGE)
            if not bridge:
                bridge=install("x86-to-arm",generated,BRIDGE,False)
        call(bridge,data,PRODUCT)
    if args.old:
        old=install("old-x86",args.old.read_bytes(),LINUX,False)
        call(old,data,pin(b""),"older tool limit",2)

    rows=[]
    for path,kind,raw in cases():
        digest=pin(prepare(raw,kind=kind))
        product=call(tool,raw,digest,path)
        if bridge:
            call(bridge,raw,digest,path)
        name=Path(path).stem
        row=dict(path=path,kind=kind,input=record(raw),output=record(product))
        if kind=="signed":
            row["trial"]=trials.signed_calls(out/name,raw,product,clang,ld,qemu)
        if kind=="local":
            if name=="components":
                row["trial"]=trials.component_calls(out/name,raw,product,clang,ld,qemu)
            else:
                row["trial"]=trials.local.run_trials(name,out/name,raw,product,clang,ld,qemu)
        if kind=="exec":
            need(EXECUTABLES[path][1]==digest,"executable pin")
            if "normalize/" in path:
                install("normalizer",product,digest)
        rows.append(row)
    need(len(rows)==28,"all selected programs")
    if args.normalize:
        request=checked(args.normalize/"request",REQUEST)
        call("normalizer",request,BODY,"normalized body")
        call("normalizer",request[:-1],pin(b""),"short request",2)
        for bad in (b"/",b"x"):
            changed=request[:586366]+bad+request[586367:]
            call("normalizer",changed,pin(b""),"invalid edit",86)
    for key,bad in controls().items():
        call(tool,bad,pin(b""),key,2)
    for file,digest,_ in tools.values():
        checked(file,digest)
    for key,file in (("qemu",qemu),("clang",clang),("linker",ld)):
        checked(file,external[key])
    return dict(schema="hia.experimental.a64-unit.v1",status="PASS",execution="Linux and QEMU AArch64",
                dedicated_trial_cases=sum(r.get("trial",{}).get("cases",0) for r in rows),
                device_execution=False,original_source_rewrites=0,public_cli_changed=False,full_backend_proved=False,
                native_generations=3,source=record(data),cases=rows,negative_controls=len(controls()),calls=calls,
                tools={k:v[1] for k,v in tools.items()},external_tools=external,previous_inventory_sha256=PREVIOUS,
                sources={k:pin((HERE/k).read_bytes()) for k in ("unit_source.py","checked_unit.py","unit_reference.py",
                    "signed_reference.py","signed.c","unit_trials.py","qualify_unit.py")})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ("seed","qemu","clang","linker","out"):
        parser.add_argument(field,type=Path)
    for field in ("layout","normalize","old"):
        parser.add_argument("--"+field,type=Path)
    args=parser.parse_args()
    need(not args.layout or args.normalize is not None,"layout replay requires normalize")
    report=replay(args)
    raw=json.dumps(report,sort_keys=True,indent=2).encode()+b"\n"
    (args.out/"observation.json").write_bytes(raw)
    print(pin(raw),len(report["calls"]),report["dedicated_trial_cases"])
