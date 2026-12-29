"""Cross-check both HIA JNI linkers and exercise the verified entry bytes in an offline Linux harness."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import jni_source
import read_jni as reader
import android_reference as sdk
from qualify_leaf import (SEEDS, TOOLS, BINS, LOCKS, change, checked, core_for, ex, invoke, need,
                          pin, proof, record, reference_fold, src, trial)
LEAF = (HERE.parent/"hia_a64_leaf").resolve()
REPORT = "c0c66b35ecdf50a5cfa994f6ce89223bcad8124154b47072c78eb2ba9eb2a0fe"
NDK = "893410c8f7d78801e4173d3d46ddbe2d8a235c97fe2cab38182e7cbede16c3a2"
JAVA = "4b384afb65f3d79edb5b8d0a089e7d50073c954e7a0b2775fc4c47ca50355d70"
ARM_LINK = "b7556877a90070e0387dcac9ec81e4a444d3ad25cc3474131ac591e72f34bb96"
X86_LINK = "0652441fca95a82735e4c15dd2097fd363887ab49d6f0aa0200d81a27f81f291"
PINS = {
    "shared.hepta":"7774c89bc678399e220d19be8f80d9e8216c176c196b63a12b37fc0cbf6024b0",
    "entry.S":"a9a1fca10a56a04e094a31801ae77f1bdc92edd0c629559b14a2f7c41e96dd92",
    "caller.S":"69bd7f4ad73ef9c3b6626a1fd82c0db70a868da75270aa9fc94d22455858a5ea",
    "strip.ld":"426127374c6caf8c1e532704275ad2325302664274d9a08a23b32efa01423390",
    "payload.S":"83a7eaf8e26948f69060e2d6f12b344e54cbbbe1391a30cdaae971bb8b3f69ee",
    "HiaCombine.java":sdk.BASE,
    "AndroidManifest.xml":"790a228e2ceacb8ac97054287807b5f50d5f6b766fa6f5ab9502b2e3fa81b8bd",
    "proguard.txt":"cd8c0c49b6ea533a1d854a1fd04d53967fc075b151972937dc7072a61d1dff25",
}


def build_tools(seed,qemu,work):
    source = checked(HERE/"shared.hepta",PINS["shared.hepta"])
    arm = invoke(seed,qemu,source,work)
    need(pin(arm)==ARM_LINK,"ARM linker")
    producer = invoke(seed,qemu,checked(LEAF/"object.hepta",LOCKS["object.hepta"]),work)
    need(pin(producer)==BINS["object.arm"],"HIA fold producer")
    return arm,producer


def controls(raw,obj,image,mode,arm,x86,qemu,work):
    out = []
    for name,pos in (("cpu",18),("code",64),("name",obj.index(b"combine")),("stack",len(obj)-56)):
        damaged = change(obj,pos)
        invoke(arm,qemu,damaged,work,2)
        invoke(x86,None,damaged,work,2)
        out.append(dict(stage="link",name=name,digest=pin(damaged)))
    for name,pos in (("load_flags",180),("load_alignment",224),("relro",344),("nx",404),
                     ("symbol",480),("name",561),("gnu_hash",520),("sysv_hash",540),
                     ("branch",648),("body",656),("dynamic",len(image)-816),("section",len(image)-64)):
        damaged = change(image,pos)
        try:
            reader.verify(raw,obj,damaged,mode)
        except ValueError:
            out.append(dict(stage="final_image",name=name,digest=pin(damaged)))
        else:
            raise AssertionError("accepted mutation "+name)
    # Change MOV W0,W2 to MOV W0,W3. Both are ordinary instructions,
    # but the result must no longer implement the original Java signature.
    wrong = change(image,626)
    entry,body = reader.read(wrong)
    q = reader.bridge(raw,entry,body,mode)
    need(q["result"]=="sat","missing JNI counterexample")
    try:
        reader.verify(raw,obj,wrong,mode)
    except ValueError:
        out.append(dict(stage="jni",name="wrong_argument",digest=pin(wrong),counterexample=q))
    else:
        raise AssertionError("incorrect JNI mapping accepted")
    return out


def replay(args,work):
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 replay")
    paths = {key:getattr(args,key).absolute() for key in (*TOOLS,"java")}
    pins = dict(TOOLS,java=JAVA)
    for key,h in pins.items():
        checked(paths[key],h)
    for name,digest in PINS.items():
        (work/name).write_bytes(checked(HERE/name,digest))
    (work/"layout.ld").write_bytes(checked(LEAF/"layout.ld",LOCKS["layout.ld"]))
    a64 = json.loads(checked(LEAF/"observation.json",REPORT))
    ndk = json.loads(checked(HERE/"ndk.json",NDK))
    checked(HERE/"android_reference.py",ndk["script"])
    need(len(a64["rows"])==62 and len(ndk["rows"])==124,"prior corpus")
    java,clang,lld,qemu = [paths[key] for key in ("java","clang","lld","qemu")]
    seed,x86,cross = [checked(getattr(args,key),h) for key,h in SEEDS.items()]
    source = PINS["shared.hepta"]
    raw = checked(HERE/"shared.hepta",source)
    need(raw==jni_source.assembly(),"HIA source reproduction")
    arm,producer = build_tools(seed,qemu,work)
    reference = src.oracle(raw)
    need(arm==reference[:240]+seed[240:704]+reference[704:],"independent ARM linker image")
    x = invoke(x86,None,raw,work)
    need(pin(x)==X86_LINK and invoke(cross,qemu,raw,work)==x,"x86 linker produced by both hosts")

    def command(*argv):
        p = subprocess.run(argv,env={"PATH":"","HOME":str(work),"TMPDIR":str(work)},cwd=work,
                           timeout=30,capture_output=True,stdin=subprocess.DEVNULL)
        need(not p.returncode and not p.stderr and not p.stdout,"reference tool "+repr(p.stderr[:160]))
    command(clang,"--target=aarch64-linux-android26","-c","entry.S","-o","entry.o")
    command(clang,"--target=aarch64-linux-gnu","-c","caller.S","-o","caller.o")
    checked(work/"entry.o","5b5277212ce44f8facb4d44a0778a57e850eaee5e421063d6ed82e021d231c75")
    checked(work/"caller.o","466779e1b329328cfcfebb75c6720ad045d9d66a79228226f87f969ac97e9b92")
    types = {}
    for n in range(2,7):
        binary,meta = sdk.classes(work,n,command,
               [java,"-m","jdk.compiler/com.sun.tools.javac.Main","-source","8","-target","8","-Xlint:-options"])
        need(meta=={k:v for k,v in ndk["types"][str(n)].items() if k!="dex"},"signature, header and class identity")
        types[n] = binary
    results,refused,pairs,example = [],[],[],None
    calls = 0
    for index,previous in enumerate(a64["rows"]):
        plan = previous["plan"]
        core = core_for(plan)
        need(core.sha256==previous["core"],"measured Core")
        source = src.asm.render_assembly(core).encode()
        packet,want = trial(plan)
        ordinary = invoke(seed,qemu,source,work)
        folded = invoke(producer,qemu,(plan+":combine").encode(),work)
        need(ordinary==ex.scalar(core) and folded==reference_fold(plan),"objects")
        for mode,obj in (("ordinary",ordinary),("fold",folded)):
            original = previous[mode]
            independent = ndk["rows"][len(results)]
            need(pin(obj)==original["object_sha256"] and independent["object"]==pin(obj)
                 and independent["plan"]==plan and independent["mode"]==mode,"qualified input")
            pairs.append(dict(plan=plan,mode=mode,object=obj.hex()))
            image = invoke(arm,qemu,obj,work)
            need(image==invoke(x,None,obj,work),"both HIA shared linkers")
            (work/"combine.o").write_bytes(obj)
            command(lld,*sdk.FLAGS,"combine.o","-o","independent.so")
            need(image==(work/"independent.so").read_bytes() and pin(image)==independent["library"],
                 "whole LLD image and Android NDK digest")
            result = reader.verify(source,obj,image,mode)
            need(all(result[k]==original[k] for k in ("core_sha256","queries","text_sha256","instructions",
                                                      "stack_bytes")),"previous exact function proof")
            archive = sdk.package(image,types[(len(plan)+1)//2])
            need(pin(archive)==independent["aar"],"same Java 8 and Android library package")
            (work/"library.so").write_bytes(image)
            command(clang,"--target=aarch64-linux-gnu","-c","payload.S","-o","payload.o")
            command(lld,"-static","--build-id=none","--no-relax","-T","layout.ld","caller.o","payload.o",
                    "-o","trial")
            executable = (work/"trial").read_bytes()
            reader.harness(executable,image)
            need(invoke(executable,qemu,packet,work)==want,"JNI register ABI through linked source bytes")
            need(original["calls"]==len(want),"same experiments")
            calls += len(want)
            results.append(dict(plan=plan,mode=mode,library=record(image),aar=record(archive),
                                source=pin(source),object=pin(obj),entry=result["wrapper"],core=core.sha256,
                                bridge=result["bridge"],text=result["text_sha256"],body_proof=pin(
                                json.dumps(result["queries"],sort_keys=True).encode()),harness=pin(executable),
                                calls=len(want),inputs=pin(packet),expected=pin(want)))
            if index==0:
                refused.extend(dict(row,mode=mode) for row in controls(source,obj,image,mode,arm,x,qemu,work))
                if mode=="fold":
                    example = archive
    for key,h in pins.items():
        checked(paths[key],h)
    need(len(results)==124 and len(refused)==34 and calls==2746288 and example,"complete trial")
    report = dict(schema="hia.experimental.jni.v1",status="PASS",prior=REPORT,ndk=NDK,
                  inputs=PINS,host_tools=pins,seeds=SEEDS,arm_linker=record(arm),x86_linker=record(x),
                  plans=62,libraries=124,aar=124,observed_calls=calls,prior_function_unsat_rechecked=496,
                  new_jni_unsat=124,rows=results,negative=refused,z3=proof.z.get_version_string(),
                  execution="Linux QEMU, direct BL to exact JNI entry in embedded shared object",
                  bionic_loader=False,java_vm_called_on_device=False,apk_installed=False,signed=False,
                  deployment_authorized=False,whole_linker_proved=False,
                  scripts={f:pin((HERE/f).read_bytes()) for f in
                           ("qualify_jni.py","android_reference.py","jni_source.py","read_jni.py")})
    return report,example,pairs


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in (*SEEDS,*TOOLS,"java","report"):
        parser.add_argument(key,type=Path)
    parser.add_argument("--example",type=Path)
    parser.add_argument("--ndk-objects",type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia-jni-offline-") as tmp:
        report,example,pairs = replay(args,Path(tmp))
    data = json.dumps(report,sort_keys=True,indent=2).encode()+b"\n"
    if args.example:
        with args.example.open("xb") as f:
            f.write(example)
    if args.ndk_objects:
        with args.ndk_objects.open("xb") as f:
            f.write(json.dumps(pairs,sort_keys=True).encode())
    with args.report.open("xb") as f:
        f.write(data)
    print(pin(data),report["libraries"],report["observed_calls"],pin(example))
