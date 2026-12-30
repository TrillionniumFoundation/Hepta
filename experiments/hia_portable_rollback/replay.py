"""Compare both native HIA emitters against the previous assembler oracle and VM corpus."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import argparse
import json
import os
import re
import resource
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from author import PINS
from fragments import fragments

PUBLISHED = {
  "images": {
    "original_aarch64-unknown-linux-gnu": "ffe9f59c2b657c5f01829eaa85d2207413890954537fcdb619a78105d8a53daf",
    "original_x86_64-unknown-linux-gnu": "daefac83d954e8e361b5a479d595741a33418578a3f2551c4e03dfc1e939d320",
    "transaction_aarch64-unknown-linux-gnu": "8e20a639fc1975599cb9d3b7277a77f62d0fc3b376b8146f4759a89d05458234",
    "transaction_x86_64-unknown-linux-gnu": "9feaa544a75fe16845e08341712c6f31a6c7f2cf28c786fe2b4d2e2020fd6fac"
  },
  "ledger": {
    "original": "4aa0b399c37c4f7fb276eebbbf19a69636ed697525c7922d8a10f8af61ac30ee",
    "transaction": "6e252d2c5d35a575b449834fcb9555cc39522d3733f3be163afbda44b2f7163a"
  }
}
TX="f9cf66d24f34cfb0c19b48fb45a696501d9050f40dcce7911398b04a3aed9e81"


def need(ok,why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return sha256(data).hexdigest()


def alternative(source,arm):
    """Only replace frame allocation and the original return suffix in the mnemonic oracle."""
    stage,commit=(HERE/("aarch64.S" if arm else "x86_64.S")).read_text().split("/* split */")
    enter="sub sp,sp,#1152" if arm else "sub rsp,1152"
    leave="add sp,sp,#1152\nret" if arm else "add rsp,1152\nret"
    need(source.count(enter)==1 and leave in source,"assembly shape")
    pieces=source.replace(enter,stage).split(leave)
    ans=pieces[0]
    for idx,tail in enumerate(pieces[1:]):
        ans+=commit.replace(".L",f".Lreturn{idx}_")+tail
    return ans.encode()


def exercise(a,work):
    sys.path[1:1]=[str(a.mutable),str(a.hepta)]
    import check
    import caller
    from fixtures import corpus,negatives
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    env=dict(PATH="/usr/bin:/bin",LC_ALL="C",TMPDIR=str(work))
    x86,arm,android,mac,ios=check.TARGETS

    def run(*cmd, data=b"",reject=False):
        p=subprocess.run(cmd,input=data,capture_output=True,cwd=work,env=env,timeout=90)
        if reject:
            need(p.returncode in (2,3,64) and not p.stdout and not p.stderr,"unaccepted negative")
        else:
            need(p.returncode==0 and not p.stderr,(str(cmd[0]),p.returncode,p.stderr[:256]))
        return p.stdout

    pins={**check.PINS,"transaction":TX,
          "hia-rollback":"bff634902b69aa7e969467b1d5667f6f0a3884628666d8659f490b630d7d3027"}
    for key,digest in pins.items():
        need(sha((a.install/key).read_bytes())==digest,key)
    need(tuple(fragments())==PINS,"mnemonic fragment mismatch")
    tools={"original":a.install/"hia-mutable","transaction":a.install/"hia-rollback"}
    files={key:{t:[] for t in check.TARGETS} for key in tools}
    tables={key:[] for key in tools}
    symbols={}
    records=[]
    arities={}
    moments=Counter()
    sizes={}
    for serial,raw in enumerate(corpus()):
        program=assemble_program(raw)
        fn,=program.as_dict()["functions"]
        name=fn["name"]
        arities[name]=len(fn["params"])-2
        expanded=render_assembly(program.as_dict()).encode()
        need(assemble_program(expanded).sha256==program.sha256,"spelling")
        cases=list(caller.vm_cases(program,name))
        records.extend(caller.packets(serial,name,cases))
        for _,before,_,ret,after in cases:
            if ret=="bounds":
                moments["changed" if before!=after else "unchanged"]+=1
            else:
                moments["returned"]+=1
        sizes[name]={}
        for key,tool in tools.items():
            references={}
            for target in (x86,arm):
                source=check.assembly(fn,target==arm)
                if key=="transaction":
                    source=alternative(source.decode(),target==arm)
                cmd=(["clang","--target="+arm,"-x","assembler","-c","-","-o","reference.o"]
                     if target==arm else ["as","--64","-o","reference.o","-"])
                run(*cmd,data=source)
                references[target]=check.elf((work/"reference.o").read_bytes(),183 if target==arm else 62)
            for j,target in enumerate(check.TARGETS):
                obj=run(tool,target,data=raw)
                need(run(tool,target,data=expanded)==obj,"v2/v1 differ")
                body=check.bind(obj,target,name)
                need(body==references[x86 if target==x86 else arm],("instruction mismatch",target,name,key))
                path=f"{key}_{serial}_{j}.o"
                (work/path).write_bytes(obj)
                files[key][target].append(path)
                tables[key].append([name,target,sha(raw),sha(expanded),program.sha256,sha(obj),sha(body)])
                if key=="transaction" and target==arm:
                    symbols[name]=body
            sizes[name][key]=[len(references[x86]),len(references[arm])]
    need(moments==dict(returned=164,changed=8,unchanged=34),"fixture baseline")
    controls=[]
    for label,raw in negatives():
        for target in (x86,arm):
            run(tools["transaction"],target,data=raw,reject=True)
        controls.append(label)
    alternative_records=[(k,v,src,dst,dst if k.startswith("trap") else after)
                         for k,v,src,dst,after in records]
    all_records={"original":records,"transaction":alternative_records}
    digests={k:sha(json.dumps([tables[k],caller.signature(all_records[k])],
                             separators=(",",":")).encode()) for k in tools}
    need(digests["original"]==check.LEDGER,"original corpus identity")
    links={}
    for target in (android,mac,ios):
        if target==android:
            run("ld.lld","-shared","-Bsymbolic-functions","-z","defs","-z","noexecstack",
                "-z","now","--build-id=none","-o","sample.so",*files["transaction"][target])
            image=(work/"sample.so").read_bytes()
            check.elf(image,183,symbols)
        else:
            platform,v=("ios","16.0") if target==ios else ("macos","13.0")
            run("ld64.lld","-dylib","-arch","arm64","-platform_version",platform,v,v,
                "-no_adhoc_codesign","-install_name","@rpath/libtest.dylib",
                "-o","sample.dylib",*files["transaction"][target])
            image=(work/"sample.dylib").read_bytes()
            check.apple(image,target,symbols)
        links[target]=sha(image)
    (work/"test.c").write_text(caller.caller(arities))
    (work/"start.S").write_bytes((a.mutable/"start.S").read_bytes())
    images={}
    commands={}
    for target in (x86,arm):
        run("clang","--target="+target,"-c","-std=c11","-O1","-ffreestanding","-fno-stack-protector",
            "-fno-builtin","-fno-ident","-Wall","-Wextra","-Werror","test.c","-o","test.o")
        run("clang","--target="+target,"-c","start.S","-o","start.o")
        for mode in tools:
            label=mode+"_"+target
            run("ld.lld","-static","--build-id=none","-z","noexecstack","-e","_start","-o",label,
                "start.o","test.o",*files[mode][target])
            image=(work/label).read_bytes()
            images[label]=sha(image)
            for i,path in enumerate(files[mode][target]):
                body=check.elf((work/path).read_bytes(),183 if target==arm else 62)
                need(image.count(body)==1,(target,mode,i,"lost function"))
            commands[label]=(["./"+label] if target==x86 else ["qemu-aarch64","./"+label],mode)
    identity=dict(ledger=digests,images=images)
    if a.build_only:
        return identity
    need(identity==PUBLISHED,"unexpected assembly outputs or test driver")
    results={}
    for k,(cmd,mode) in commands.items():
        out=caller.run_all(cmd,work,env,all_records[mode])
        hist=out["outcomes"]
        # Re-label the input class to avoid counting original writes as transaction writes.
        hist["trap_originally_changed"]=hist.pop("trap_committed")
        out["partial_writes"]=hist["trap_originally_changed"] if mode=="original" else 0
        results[k]=out
    return dict(source_and_image_bindings=identity,sizes_x86_arm=sizes,
                vm_snapshots=dict(moments),rejected_sources=controls,links_without_sdk=links,
                targets=list(check.TARGETS),native_replay=results,object_builds_per_mode=110,
                device_run=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("hepta","mutable","install"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--build-only",action="store_true")
    a=p.parse_args()
    for k in ("hepta","mutable","install"):
        setattr(a,k,getattr(a,k).resolve(strict=True))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(exercise(a,Path(tmp)),sort_keys=True,indent=2))


if __name__=="__main__":
    main()
