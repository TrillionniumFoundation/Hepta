"""Cross-rebuild, independently link and check the exact 62 AArch64 Core pairs."""
from __future__ import annotations

import argparse
import fcntl
from functools import lru_cache
from itertools import product
import json
import os
from pathlib import Path
import platform
from struct import pack, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import leaf_source as author
from leaf_source import ex, src, need
import read_leaf as proof
from qualify_arm import checked, pin, record
from experiments.hia_multi_leaf.native.check import core_for

SEEDS = {
    "status":"e59417af2455d5f5164eef1b4202a401eff5dae67e0289fd31504bf51505d466",
    "x86":"a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb",
    "cross":"1a4320c6ef930e8f4077ec47e94a904fc8cfb21eb2350f207aed1e22f16788ba",
}
TOOLS = {
    "clang":"0a3c55936ac43954fbe4914e6e73b577ca9e35e75d89ef13d3e28c187f41ca1a",
    "lld":"7a2fd87d82662beac4371a1a21067b37cd4b7d43777aa61c089d85c45f772f6e",
    "qemu":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943",
}
LOCKS = {
    "caller.S":"753edafe084ef014413ccbe58cf35117687aefd57be0564167f6430b511ea16e",
    "layout.ld":"91ae9bb31b4de83a440835d412a3572ed91a556f8e52239b73b55e51dbd1789f",
    "object.hepta":"12cde5a86145fad09e78baedde1005fdfb1dfb925641095c5e77e274c508832f",
    "link.hepta":"0d21b1b419bac49d630656c76fbdcd119924b1aae029fcf39ad9ac5ecb023cc4",
}
BINS = {
    "object.arm":"21b85545cc605fad8cc144e5df65f1e34b49e89621b83e22ead9aed9cb8cf5af",
    "object.x86":"29eb2326a9ec86378a90adf024c2028ef66c51f01fd8cb7dae9cf65c44c298c9",
    "link.arm":"9495043ca09a4ae5a1736e4fe316f93617d1fdd73da27d85d43689ae2012026c",
    "link.x86":"1c0201aedcbb06766e26cb4bfc2704daa65556e13b6f76feec40202c3508c9ee",
}
X86_TRIALS = "2a3041aed4440beca6ba8e26febfd737043f50bbb9d150840de2ee63e42913d5"
CALLER_O = "601b23f00a795d794e0b9ea91187f4711eba6f7f9e7398ffe796a30809247591"


def reference_fold(plan):
    words = [(0x8b000000 if op=="+" else 0xcb000000) | i<<16 for i,op in enumerate(plan[1::2],1)]
    text = b"".join(pack("<I",x) for x in (*words,0x92401c00,0xd65f03c0))
    symbol = {"name":"combine","offset":0,"size":len(text),"global":True}
    return ex.write_elf_object(text,[symbol],[])


@lru_cache(maxsize=5)
def vectors(n):
    values = range(256) if n==2 else (0,1,127,128,255)
    rows = tuple(product(values,repeat=n))
    packet = b"".join(bytes(row).ljust(6,b"\0")+bytes((flag,0)) for row in rows for flag in (0,1))
    need(len(packet)<=1<<20,"input capacity")
    return rows,packet


def trial(plan):
    signs = (1,)+tuple(1 if s=="+" else -1 for s in plan[1::2])
    rows,packet = vectors(len(signs))
    want = bytes(sum(x*y for x,y in zip(row,signs,strict=True))&255 for row in rows for _ in range(2))
    return packet,want


def change(data,pos,mask=1):
    return data[:pos]+bytes([data[pos]^mask])+data[pos+1:]


def damaged(obj):
    sec = len(obj)-448
    symbols = unpack_from("<Q",obj,sec+192+24)[0]
    size = unpack_from("<Q",obj,sec+96)[0]
    edits = {
        "magic":0,"bits":4,"endian":5,"type":16,"cpu":18,"section_offset":40,
        "section_count":60,"code_word":64,"return":64+size-1,
        "mapping":symbols+48,"symbol_type":symbols+76,"symbol_value":symbols+80,
        "symbol_size":symbols+88,"symbol_name":symbols+100,"null_section":sec,
        "text_flags":sec+72,"text_offset":sec+88,"text_extent":sec+96,
        "relocation_size":sec+160,"symbol_link":sec+232,"stack_flags":sec+392,
    }
    return {**{k:change(obj,i) for k,i in edits.items()},"truncated":obj[:-1],"trailing":obj+b"\0"}


def invoke(image, tool, packet, work, status=0):
    # Linux memfd seals bind the complete file across both reads and
    # the QEMU call. This does not inspect the emulator's internal mappings.
    with os.fdopen(os.memfd_create("checked-hia",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING),"w+b") as f:
        fd = f.fileno()
        f.write(image)
        f.flush()
        os.fchmod(fd,0o500)
        # Linux F_ADD_SEALS / F_GET_SEALS and SEAL|SHRINK|GROW|WRITE.
        fcntl.fcntl(fd,getattr(fcntl,"F_ADD_SEALS",1033),15)
        def inspect():
            need(fcntl.fcntl(fd,getattr(fcntl,"F_GET_SEALS",1034))==15
                 and os.pread(fd,len(image)+1,0)==image,"sealed file bytes")
        inspect()
        path = f"/proc/self/fd/{fd}"
        run = subprocess.run([tool,path] if tool else [path],input=packet,cwd=work,pass_fds=(fd,),
                             capture_output=True,env={"PATH":""},timeout=60)
        inspect()
    need(run.returncode==status and not run.stderr and len(run.stdout)<=1<<20
         and (status==0 or not run.stdout),f"unexpected process result {run.returncode}, {len(run.stdout)}")
    return run.stdout


def replay(args, work):
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 replay")
    paths = {key:getattr(args,key).absolute() for key in TOOLS}
    for key,h in TOOLS.items():
        checked(paths[key],h)
    qemu = paths["qemu"]
    programs = {key:checked(getattr(args,key),h) for key,h in SEEDS.items()}
    sources = {key:checked(HERE/key,h) for key,h in LOCKS.items()}

    def run(name,packet,status=0):
        tool = None if name=="x86" or name.endswith(".x86") else qemu
        return invoke(programs[name],tool,packet,work,status)

    def both(name,packet,status=0):
        a = run(name+".arm",packet,status)
        b = run(name+".x86",packet,status)
        need(a==b,"different host output "+name)
        return a

    for name in ("object","link"):
        raw = sources[name+".hepta"]
        need(author.assembly(name)==raw,"HIA authoring round trip")
        expect = src.oracle(raw)
        actual = run("status",raw)
        need(actual==expect[:240]+programs["status"][240:704]+expect[704:],"A64 independent encoding")
        x = run("x86",raw)
        need(run("cross",raw)==x,"ARM-hosted x86 backend")
        for arch,output in (("arm",actual),("x86",x)):
            key = name+"."+arch
            need(pin(output)==BINS[key],"pinned compiler product "+key)
            programs[key] = output

    def external(key,*flags):
        p = subprocess.run([paths[key],*flags],cwd=work,env={"PATH":""},capture_output=True,
                           stdin=subprocess.DEVNULL,timeout=30)
        need(p.returncode==0 and not p.stdout and not p.stderr,"reference "+key+" "+repr(p.stderr[:160]))

    for f in ("caller.S","layout.ld"):
        (work/f).write_bytes(sources[f])
    external("clang","--target=aarch64-linux-gnu","-c","caller.S","-o","caller.o")
    caller = checked(work/"caller.o",CALLER_O)
    relas = [unpack_from("<QQq",caller,520+i*24) for i in range(3)]
    need(relas==[(0,3<<32|275,0),(4,3<<32|277,0),(180,6<<32|283,0)]
         and unpack_from("<71I",caller,64)==author.CALLER,"reference relocations and startup")

    def relink(obj):
        (work/"combine.o").write_bytes(obj)
        external("lld","-static","--build-id=none","--no-relax","-T","layout.ld",
                 "caller.o","combine.o","-o","reference")
        need(checked(work/"caller.o",CALLER_O)==caller and (work/"combine.o").read_bytes()==obj,
             "reference input changed")
        return (work/"reference").read_bytes()

    prior = json.loads(checked(src.ROOT/"experiments/hia_multi_leaf/native/links.json",X86_TRIALS))
    plans = ["a"+"".join(s+c for s,c in zip(signs,"bcdef"[:n-1],strict=True))
             for n in range(2,7) for signs in product("+-",repeat=n-1)]
    need([row["plan"] for row in prior["rows"]]==plans and len(plans)==62,"full plan inventory")
    rows, controls, sats, calls, caller_check = [], [], [], 0, None
    for index,previous in enumerate(prior["rows"]):
        plan = previous["plan"]
        core = core_for(plan)
        raw = src.asm.render_assembly(core).encode()
        need(src.asm.assemble_program(raw).sha256==core.sha256==previous["core"], "pinned canonical Core")
        packet,want = trial(plan)
        ordinary = run("status",raw)
        folded = both("object",(plan+":combine").encode())
        need(ordinary==ex.scalar(core) and folded==reference_fold(plan),"object bytes")
        row = dict(plan=plan,core=core.sha256,source=record(raw),input=record(packet),expected=record(want))
        for name,obj in (("ordinary",ordinary),("fold",folded)):
            image = both("link",obj)
            need(image==relink(obj),"different LLD image")
            result = proof.linked(raw,obj,image,name)
            if caller_check is None:
                caller_check = proof.caller_proof(image)
            need(invoke(image,qemu,packet,work)==want,"AAPCS64 full x0 result")
            need(previous[name]["live"]["calls"]==len(want),"matching SysV sample count")
            row[name] = dict(result,calls=len(want))
            calls += len(want)
            if index==0:
                for label,broken in damaged(obj).items():
                    both("link",broken,2)
                    controls.append(dict(tool="link",mode=name,test=label,input=record(broken)))
                for label,offset in (("rw_flags",124),("call",420),("text",528),("extent",96),("symbol",65688)):
                    bad = change(image,offset)
                    try:
                        proof.linked(raw,obj,bad,name)
                    except ValueError:
                        controls.append(dict(tool="checker",mode=name,test=label,input=record(bad)))
                    else:
                        raise AssertionError("unrecognized image mutation "+label)
                # A changed sign still encodes a valid program. The linker
                # must accept that object, and the original Core must reject it.
                altered = change(obj,64+(68 if name=="ordinary" else 0)+3,64)
                other = both("link",altered)
                need(other==relink(altered),"changed operation relink")
                _,_,text = proof.scalar.linked_symbol(other,"combine")
                q = proof.prove(raw,text,name)["queries"][0]
                need(q["result"]=="sat","missing semantic counterexample")
                sats.append(dict(mode=name,object=pin(altered),image=pin(other),query=q))
                for label,wrong in (("empty",b""),("partial",bytes(7)),("reserved",bytes(7)+b"\1"),
                                    ("flag",bytes(6)+b"\2\0"),("oversize",bytes(1048577))):
                    invoke(image,qemu,wrong,work,2)
                    controls.append(dict(tool="caller",mode=name,test=label,input=record(wrong)))
        rows.append(row)
    bad = [b"",b"a:combine",b"a+b",b"a+b:x",b"a+b:combine\n",b"b+a:combine",b"a+a:combine",
           b"a+c:combine",b"a+b-:combine",b"a*b:combine",b"a+b:COMBINE",b"a+b+c+d+e+f+g:combine"]
    for i,data in enumerate(bad):
        both("object",data,2)
        controls.append(dict(tool="object",test=str(i),input=record(data)))
    for key,h in TOOLS.items():
        checked(paths[key],h)
    checks = sum(len(row[mode]["queries"]) for row in rows for mode in ("ordinary","fold"))
    need(checks==496 and len(controls)==78 and len(sats)==2 and calls==2746288,"complete trial counts")
    return dict(schema="hia.experimental.a64-combine.v1",status="PASS",reference_x86=X86_TRIALS,
                seeds=SEEDS,sources=LOCKS,generated=BINS,tools=TOOLS,linux_aarch64="QEMU user mode",
                caller_object=CALLER_O,caller_text=proof.CALLER,caller_query=caller_check,
                rows=rows,images=124,matched_lld_images=124,plans=62,observed_calls=calls,
                z3=proof.z.get_version_string(),function_unsat=checks,caller_unsat=1,
                rejected=controls,semantic_counterexamples=sats,sealed_file_before_after=True,
                host_memory_mapping_observed=False,device=False,production_enabled=False,
                whole_linker_correctness_proved=False,arbitrary_programs_proved=False,
                scripts={name:pin((HERE/name).read_bytes()) for name in
                         ("leaf_source.py","read_leaf.py","qualify_leaf.py")})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in (*SEEDS,*TOOLS,"report"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia-a64-leaf-") as directory:
        result = replay(args,Path(directory))
    raw = json.dumps(result,sort_keys=True,indent=2).encode()+b"\n"
    with args.report.open("xb") as stream:
        stream.write(raw)
    print(pin(raw),result["images"],result["observed_calls"],result["function_unsat"],len(result["rejected"]))
