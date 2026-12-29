"""Verify explicit 3 MiB ARM64 and x86 compiler profiles on the original inputs."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import platform
from struct import pack, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from profile_source import assembly, src
from qualify_arm import pin, checked, record, need, CORE, B3

LOCK = "489376b80779002d5b42a3d20cc21fb178197e4c6b765d129000c3051345c4c7"
STATUS = "e59417af2455d5f5164eef1b4202a401eff5dae67e0289fd31504bf51505d466"
QEMU = "73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
MANIFEST = "f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0"
AUTHOR = "01eb4def65017746fda0a34717f18c001a2d734f2d1933a244b0387d4aab6718"
TOOL = "d5176ff293a6b4de1f99f2a8a02971c49fa275869289cc76048c526e02a5612c"
PROFILES = {
    "wide": (105,"3b1aba86f7b4daf156bf7532c93ff5a603d3275a8f77529764508076f780672c",
             "9febe86a9f15b947bffd0a7a0a758b2e9c748c0fe2a20f20a48b48cca33f5b18"),
    "bounded": (102,"c8e90aabc9657dc131c0c8865bb4b410d6ba88b058b83dbbe29de8bbf8dd5467",
                "f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501"),
}
MIB = 1<<20


def check_arm(regular, special):
    # The larger extent belongs solely to the RW zero-fill segment. x5 is
    # the length argument of the workspace starting at 0x820000.
    need(len(regular) == len(special) and regular[:160] == special[:160]
         and regular[168:428] == special[168:428] and regular[432:] == special[432:],
         "unchanged ARM64 compiler body and other runtime instructions")
    for image,capacity in ((regular,MIB),(special,3*MIB)):
        rw = unpack_from("<II6Q",image,120)
        need(rw == (1,6,len(image),0x500000,0x500000,0,0x440000+capacity,65536)
             and 0x820000+capacity <= rw[3]+rw[6],"bounded RW segment")
        need(unpack_from("<I",image,428)[0] == 0xf2a00005 | ((capacity>>16)<<5),
             "workspace length MOVK")


def check_x86(regular, special):
    need(len(regular) == len(special) and
         [i for i,(a,b) in enumerate(zip(regular,special,strict=True)) if a != b] == [244,387],
         "two x86 entry bytes")
    for image,capacity in ((regular,MIB),(special,3*MIB)):
        need(image[241] == 0xbe and unpack_from("<I",image,242)[0] == 2*MIB+capacity,
             "total mapping")
        need(image[383:385] == b"\x41\xb9" and unpack_from("<I",image,385)[0] == capacity,
             "workspace length")


def replay(args,tmp):
    need(platform.system() == "Linux" and platform.machine()=="x86_64","Linux x86-64 replay")
    root = src.ROOT
    ex = root/"experiments"
    bench = root/"examples/hia_bootstrap"
    docs = json.loads(checked(ex/"hia_a64_driver/explicit.json",LOCK))
    inventory = checked(ex/"hia_wide_direct/native.list",MANIFEST)
    lines = [line.split() for line in inventory.decode().splitlines()]
    need(len(lines)==62 and sum(d[1]=="HBR1" for d in lines)==3, "manifest size")
    qemu = args.qemu.resolve(strict=True)
    checked(qemu,QEMU)
    tools, boot, profiles = {}, [], {}

    def install(key, image, digest, arm=True):
        need(pin(image)==digest,"pinned image "+key)
        file = tmp/key
        with file.open("xb") as f:
            f.write(image)
        file.chmod(0o500)
        tools[key] = file,digest,arm
        return key

    def run(key, raw, digest, label, rc=0, trace=True):
        file,identity,arm = tools[key]
        checked(file,identity)
        p = subprocess.run([qemu,file] if arm else [file],cwd=tmp,input=raw,capture_output=True,
                           env={"PATH":""},timeout=60)
        need(not p.stderr and p.returncode == rc and len(p.stdout)<=MIB
             and (digest is None or pin(p.stdout)==digest),str((key,label,rc,p.returncode,pin(p.stdout))))
        if trace:
            boot.append(dict(tool=key,label=label,input=record(raw),output=record(p.stdout),status=rc))
        return p.stdout

    seed = checked(args.seed,STATUS)
    install("status",seed,STATUS)
    raw = checked(HERE/"workspace.hepta",AUTHOR)
    need(raw==assembly(),"authoring")
    reference = src.oracle(raw)
    code = run("status",raw,TOOL,"workspace generator")
    need(code == reference[:240]+seed[240:704]+reference[704:],"independent generator body")
    install("generator",code,TOOL)
    core = checked(bench/"selfhost.hepta",CORE)
    sources = {}
    for key,(n,arm_id,x86_id) in PROFILES.items():
        row = docs["rows"][n]
        need(row["path"]=="experiments/hia_wide_direct/"+key+".hepta","original program")
        source = checked(root/row["path"],row["sha256"])
        sources[key] = source
        old_x = checked(args.images/row["x86"]["file"],row["x86"]["sha256"])
        old_a = checked(args.images/row["arm"]["file"],row["arm"]["sha256"])
        regular = run("status",source,None,"regular "+key)
        need(regular == old_a[:240]+seed[240:704]+old_a[704:],"approved status segment")
        install(key+"-regular.arm",regular,pin(regular))
        install(key+"-regular.x86",old_x,row["x86"]["sha256"],False)
        for host in (".arm",".x86"):
            run(key+"-regular"+host,core,pin(b""),"1 MiB insufficient",3)
        special = run("generator",source,arm_id,"3 MiB "+key)
        check_arm(regular,special)
        arm = install(key+".arm",special,arm_id)
        compiled = run(arm,source,x86_id,"ARM to x86 self-compile")
        check_x86(old_x,compiled)
        native = install(key+".x86",compiled,x86_id,False)
        need(compiled == run(native,source,x86_id,"x86 fixed point"),"self-compile bytes")
        need(run(arm,core,B3,"B3.flat")==run(native,core,B3,"B3.flat"),"B3 bytes")
        profiles[key] = dict(source=record(source),regular_arm=record(regular),regular_x86=record(old_x),
                             explicit_arm=record(special),explicit_x86=record(compiled))
    for a,b in (("wide","bounded"),("bounded","wide")):
        digest = PROFILES[b][2]
        need(run(a+".arm",sources[b],digest,a+" to "+b) == run(a+".x86",sources[b],digest,a+" to "+b),
             "cross-version regeneration")

    def compare(key,label,data,digest,rc=0):
        x = run(key+".x86",data,digest,label,rc,False)
        a = run(key+".arm",data,digest,label,rc,False)
        need(a == x, "complete byte agreement "+label)
        return dict(compiler=key,label=label,input=record(data),output=record(x),status=rc)

    def execute(item):
        name,profile,source,flat,obj = item
        data = checked(bench/(name+".hepta"),source)
        tagged = profile=="HBR1"
        rows = []
        if tagged:
            for key in PROFILES:
                rows.append(compare(key,"untagged",data,pin(b""),2))
        # The same explicit workload requests as hia_wide_direct/selector.py.
        # Neither compiler's program text is edited.
        for label,digest in (("flat",flat),("object",obj)):
            frame = data if label=="flat" else data[:32]+b"selfhost_elf"+data[data.index(b"\n"):]
            if tagged:
                frame = b"HBR1"+frame
            rows.append(compare("bounded",label,frame,digest))
            rows.append(compare("wide",label,frame,pin(b"") if tagged else digest,2 if tagged else 0))
        return dict(name=name,profile=profile,source=record(data),pairs=rows)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        tests = list(pool.map(execute,lines))
    for path,digest,_ in tools.values():
        checked(path,digest)
    checked(qemu,QEMU)
    need(set(tmp.iterdir())=={path for path,_,_ in tools.values()},"unexpected child files")
    pairs = [p for test in tests for p in test["pairs"]]
    need(len(pairs)==254 and sum(p["status"]==0 for p in pairs)==242,"full paired corpus")
    return dict(schema="hia.experimental.explicit-3m.v1",status="PASS",tested=tests,bootstrap=boot,
                programs=profiles,original_inputs_modified=False,public_cli_changed=False,
                general_workspace_increased=False,execution="Linux x86-64 and QEMU AArch64",
                process_workspace=3*MIB,input_output_each=MIB,paired_corpus=len(pairs),refusals=12,
                successful_pairs=242,downstream_products_executed=False,device_execution=False,
                full_compiler_proved=False,qemu_sha256=QEMU,accepted_images=LOCK,inventory=MANIFEST,
                scripts={f:pin((HERE/f).read_bytes()) for f in ("profile_source.py","qualify_workspace.py")})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("qemu","seed","images","report"):
        cli.add_argument(field,type=Path)
    cli.add_argument("--jobs",type=int,choices=range(1,5),default=1)
    args = cli.parse_args()
    with TemporaryDirectory(prefix="hia-explicit-3m-") as work:
        info = replay(args,Path(work))
    data = json.dumps(info,sort_keys=True,indent=2).encode()+b"\n"
    with args.report.open("xb") as stream:
        stream.write(data)
    print(pin(data), info["paired_corpus"], info["successful_pairs"], info["refusals"])
