"""Cross-build Darwin leaf libraries and check exact links on an offline Linux host."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import apple_check as check
import apple_source as author
from qualify_leaf import (SEEDS, TOOLS, BINS, LOCKS, CALLER_O, change, checked, core_for, ex, invoke,
                          need, pin, proof, record, reference_fold, src, trial)

LEAF = (HERE.parent/"hia_a64_leaf").resolve()
REPORT = "c0c66b35ecdf50a5cfa994f6ce89223bcad8124154b47072c78eb2ba9eb2a0fe"
SUM = "9e0decfd4502c490cc746773baae2c32479d8832abf3b22020959cddfb6ca00d"
ARM = "204d96510bce7932fff6f1dbe7e4ddbc879182c33e77d6e0a5b6fb56b89e7ee5"
X86 = "cd8cd4e4fbc77fd756356d5979f5027838eb797c2c1597e45e1d916f06cd18e4"
PINS = {
    "apple.hepta":"ba07c2ef9a152a6e07218a2ae1defaa04558b78aa00ed3697ced37d56e988432",
    "HIACombine.h":"d94b20804abcd47ee906c5669ce853d5cdad0859db64b0f32427be397b3e0371",
    "client.c":"7924d0e26eb8008b8c37fa49985da287e6936146b0bd5761a02fd2cfe4054491",
    "client.swift":"15f41626e62d23eb1655633c749d9ffdfe079f77db41dc487784ea1340fbd792",
    "module.modulemap":"b2d315663a3e2f09eea649288792ad9141d45079b94012934af7713fa17403ce",
}
TOOLS = dict(TOOLS,ld64=TOOLS["lld"])


def arm_tools(seed,qemu,work):
    emitter = invoke(seed,qemu,checked(HERE/"apple.hepta",PINS["apple.hepta"]),work)
    producer = invoke(seed,qemu,checked(LEAF/"object.hepta",LOCKS["object.hepta"]),work)
    need(pin(emitter)==ARM and pin(producer)==BINS["object.arm"],"checked HIA executables")
    return emitter,producer


def source():
    data = checked(src.ROOT/"experiments/hia_assembler_android/sum.hepta",SUM)
    need(src.asm.assemble_program(data).sha256==core_for("a+b").sha256,"v2 sum Core identity")
    return data


def tool(argv,work,refuse=False):
    p = subprocess.run(argv,env={"PATH":"","HOME":str(work),"TMPDIR":str(work)},cwd=work,
                       timeout=30,capture_output=True,stdin=subprocess.DEVNULL)
    if refuse:
        need(p.returncode and b"different from target platform" in p.stderr,"expected ld64 mismatch")
    else:
        need(not p.returncode and not p.stderr and not p.stdout,"reference tool "+repr(p.stderr[:160]))


def compile_client(work,clang,target,module=False):
    flags = ["-fmodules","-fmodules-cache-path=mod-cache"] if module else []
    client = "client-module.c" if module else "client.c"
    tool([clang,"-target",check.TARGETS[target][1],"-nostdinc","-ffreestanding",
          "-fno-optimize-sibling-calls","-fno-stack-protector","-fno-asynchronous-unwind-tables",
          "-fno-unwind-tables","-O2","-I.","-Werror",*flags,"-c",client,"-o","client.o"],work)
    return (work/"client.o").read_bytes()


def clients(work,clang,n):
    # Only the arity-two header and example are distributed. For other
    # signatures, keep the ABI projection but omit the example comment.
    names = "abcdef"[:n]
    params = lambda spec:", ".join(spec+c for c in names)
    header = checked(HERE/"HIACombine.h",PINS["HIACombine.h"]).decode()
    body = checked(HERE/"client.c",PINS["client.c"]).decode()
    if n>2:
        header = "".join(line for line in header.splitlines(True) if not line.startswith("/*"))
        header = header.replace("unsigned char a, unsigned char b",params("unsigned char "))
        body = body.replace("unsigned int a, unsigned int b",params("unsigned int "))
        body = body.replace("(unsigned char)a, (unsigned char)b",params("(unsigned char)"))
    (work/"HIACombine.h").write_text(header)
    (work/"client.c").write_text(body)
    (work/"client-module.c").write_text(body.replace("#include <HIACombine.h>",
                                                     "#pragma clang module import HIACombine"))
    (work/"module.modulemap").write_bytes(checked(HERE/"module.modulemap",PINS["module.modulemap"]))
    result = {}
    for target in check.TARGETS:
        obj = compile_client(work,clang,target)
        need(compile_client(work,clang,target,True)==obj,"Clang module and C header client identity")
        result[target] = obj
    return result


def link(work,ld64,target,client,lib,is_archive,refuse=False):
    label,_,minimum,_ = check.TARGETS[target]
    v = str(minimum)+".0"
    filename = "libHIACombine.a" if is_archive else "combine.o"
    image = work/"HiaProbe.dylib"
    image.unlink(missing_ok=True)
    (work/filename).write_bytes(lib)
    (work/"client.o").write_bytes(client)
    tool([ld64,"-arch","arm64","-platform_version",label,v,v,"-no_adhoc_codesign","-no_uuid",
          "-fatal_warnings","-dylib","-install_name","@rpath/HiaProbe.dylib","client.o",
          filename,"-o",image.name],work,refuse)
    need((work/filename).read_bytes()==lib and (work/"client.o").read_bytes()==client,"link inputs")
    if refuse:
        need(not image.exists(),"unexpected output")
        return None
    return image.read_bytes()


def bridge(raw,body,mode):
    # Called after check.probe decodes the complete wrapper. The mask
    # operates on each W register, zero extending through all 64 bits.
    z = proof.z
    fn, = src.asm.assemble_program(raw).as_dict()["functions"]
    n = len(fn["params"])
    regs = tuple(z.BitVec("c"+str(i),64) for i in range(31))
    args = tuple((x & 255) if i<n else x for i,x in enumerate(regs))
    if mode=="ordinary":
        actual,details = proof.scalar.machine(body,args,z)
    else:
        actual,details = proof.register_leaf(body,args)
    expected = proof.scalar.core(fn,regs,z)
    terms = [(f"arg{i}",r&255) for i,r in enumerate(regs[:n])]
    terms += [("actual",actual),("expected",expected)]
    sp = z.BitVec("caller_sp",64)
    callee = sp-16
    depth = details["stack_bytes"]
    bad = z.Or(z.UGT(callee,sp),callee&15!=0,z.ULT(callee,depth),callee+16!=sp)
    premise = z.And(sp&15==0,z.UGE(sp,16+depth))
    return [
        proof.query("apple_u8_c_abi",actual!=expected,terms),
        proof.query("callee_frame_below_saved_pair",z.And(premise,bad)),
    ]


def execute(work,paths,code,packet,want):
    # No absolute references or external calls are admitted in these
    # sections. Move the complete C caller and leaf together into ELF.
    symbol = dict(name="combine",offset=0,size=len(code))
    symbol["global"] = True
    obj = ex.write_elf_object(code,[symbol],[])
    (work/"probe.o").write_bytes(obj)
    tool([paths["lld"],"-static","--build-id=none","--no-relax","-T","layout.ld",
          "caller.o","probe.o","-o","linux-trial"],work)
    image = (work/"linux-trial").read_bytes()
    address,offset,text = proof.scalar.linked_symbol(image,"combine")
    need(text==code and offset==528 and address==0x400210 and pin(image[240:524])==proof.CALLER,
         "unchanged C caller, leaf and Linux harness")
    need(invoke(image,paths["qemu"],packet,work)==want,"observed ARM results")
    return dict(image=pin(image),calls=len(want),output=pin(want))


def reject(label,data,reader,*args):
    try:
        reader(data,*args)
    except ValueError:
        return dict(test=label,sha256=pin(data))
    raise AssertionError("accepted "+label)


def controls(lib,target,image,n,body):
    result = []
    for label,pos in (("magic",0),("ranlib",88),("index_name",96),("member_size",160),
                      ("object_name",172),("cpu",188),("platform",376),("version",382),
                      ("symbol",-16),("padding",-1)):
        result.append(reject(label,change(lib,pos%len(lib)),check.read_library,target))
    for name,data in (("truncated",lib[:-1]),("trailing",lib+b"\0")):
        result.append(reject(name,data,check.read_library,target))
    _,address = check.probe(image,target,n,body)
    for label,pos in (("rx",92),("load_command",256),("version",448+(24 if target==2 else 0)),
                      ("caller",address["caller"]+8),("bl",address["site"]),
                      ("restore",address["return_to"]),("operation",address["callee"]),
                      ("exports",len(image)-88),("symbols",len(image)-16)):
        result.append(reject(label,change(image,pos),check.probe,target,n,body))
    return result


def replay(args,work):
    from hepta import hia_ios_arm64_scalar as ios
    hosted = {1:ex.host.emit_macos_arm64_scalar_object,2:ios.emit_ios_arm64_scalar_object,
              7:ios.emit_ios_simulator_arm64_scalar_object}
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 replay")
    paths = {key:getattr(args,key).absolute() for key in TOOLS}
    for key,h in TOOLS.items():
        checked(paths[key],h)
    for key,h in PINS.items():
        checked(HERE/key,h)
    prior = json.loads(checked(LEAF/"observation.json",REPORT))
    need(len(prior["rows"])==62 and prior["rows"][0]["plan"]=="a+b","prior corpus")
    seed,x86,cross = [checked(getattr(args,key),h) for key,h in SEEDS.items()]
    qemu = paths["qemu"]
    raw = checked(HERE/"apple.hepta",PINS["apple.hepta"])
    need(author.assembly()==raw,"HIA source reproduction")
    arm,producer = arm_tools(seed,qemu,work)
    expected = src.oracle(raw)
    need(arm==expected[:240]+seed[240:704]+expected[704:],"independent ARM encoding")
    x = invoke(x86,None,raw,work)
    need(pin(x)==X86 and invoke(cross,qemu,raw,work)==x,"same x86 emitter from both hosts")

    def emit(data,status=0):
        result = invoke(arm,qemu,data,work,status)
        need(result==invoke(x,None,data,work,status),"Apple emitters disagree")
        return result

    for key in ("caller.S","layout.ld"):
        (work/key).write_bytes(checked(LEAF/key,LOCKS[key]))
    tool([paths["clang"],"--target=aarch64-linux-gnu","-c","caller.S","-o","caller.o"],work)
    checked(work/"caller.o",CALLER_O)
    callers = {n:clients(work,paths["clang"],n) for n in range(2,7)}
    rows,negative,counter,mismatch,examples = [],[],[],[],{}
    calls = 0
    for i,previous in enumerate(prior["rows"]):
        plan = previous["plan"]
        n = (len(plan)+1)//2
        core = core_for(plan)
        raw = src.asm.render_assembly(core).encode()
        need(core.sha256==previous["core"] and record(raw)==previous["source"],"Core identity")
        packet,want = trial(plan)
        need(record(packet)==previous["input"] and record(want)==previous["expected"],"test vectors")
        direct = invoke(seed,qemu,raw,work)
        fold = invoke(producer,qemu,(plan+":combine").encode(),work)
        need(direct==ex.scalar(core) and fold==reference_fold(plan),"independent ELF objects")
        row = dict(plan=plan,core=core.sha256,input=pin(packet))
        for mode,elf in (("ordinary",direct),("fold",fold)):
            need(pin(elf)==previous[mode]["object_sha256"],"previous ELF identity")
            text = proof.scalar.bind_arm64_scalar_object(elf,"combine",proof.scalar.OBJECT_TARGET).text
            code = None
            outputs = {}
            for target,(name,_,_,_) in check.TARGETS.items():
                obj,lib = (emit(pack("<QQ",target,k)+elf) for k in (0,1))
                symbol = {"name":"combine","offset":0,"size":len(text),"global":True}
                ref = ex.host.write_macho_object(text,[symbol],[],platform=name)
                need(obj==ref and check.read_library(lib,target)==(obj,text),"complete Darwin library")
                if mode=="ordinary":
                    need(hosted[target](core).object_bytes==obj,"hosted Apple backend comparison")
                client = callers[n][target]
                image = link(work,paths["ld64"],target,client,lib,True)
                need(link(work,paths["ld64"],target,client,obj,False)==image,"archive and object link")
                current,info = check.probe(image,target,n,text)
                need(code is None or current==code,"same linked caller and leaf on three targets")
                code = current
                outputs[name] = dict(info,object=pin(obj),archive=pin(lib),image=pin(image))
                if i==0:
                    negative.extend(dict(r,target=name,mode=mode) for r in controls(lib,target,image,n,text))
                    if mode=="fold":
                        examples[target] = (lib,image)
            original = proof.prove(raw,text,mode)
            extra = bridge(raw,text,mode)
            need(original["queries"]==previous[mode]["queries"] and
                 all(r["result"]=="unsat" for r in original["queries"]+extra),"leaf and ABI proofs")
            trial_result = execute(work,paths,code,packet,want)
            calls += trial_result["calls"]
            row[mode] = dict(elf_object=pin(elf),leaf=pin(text),caller_and_leaf=pin(code),targets=outputs,
                             abi=extra,leaf_queries=original["queries"],stack_bytes=16+original["stack_bytes"],
                             linux_qemu=trial_result)
            if i==0:
                good = pack("<QQ",1,1)+elf
                for label,pos in (("unknown_platform",0),("unknown_format",8),("elf_header",16),
                                  ("wrong_cpu",34),("code",80),("stack",len(good)-56)):
                    bad = change(good,pos,128)
                    emit(bad,2)
                    negative.append(dict(test=label,mode=mode,sha256=pin(bad)))
                for label,bad in (("empty",b""),("short",good[:15]),("truncated",good[:-1]),
                                  ("extra",good+b"\0")):
                    emit(bad,2)
                    negative.append(dict(test=label,mode=mode,sha256=pin(bad)))
                # A structurally valid minus instead of plus must survive
                # the format checks, but fail the original Core obligation.
                wrong = change(elf,64+(68 if mode=="ordinary" else 0)+3,64)
                lib = emit(pack("<QQ",7,1)+wrong)
                _,body = check.read_library(lib,7)
                image = link(work,paths["ld64"],7,callers[2][7],lib,True)
                check.probe(image,7,2,body)
                q = bridge(raw,body,mode)[0]
                need(q["result"]=="sat","semantic counterexample")
                counter.append(dict(mode=mode,archive=pin(lib),image=pin(image),query=q))
        rows.append(row)

    for dst in check.TARGETS:
        for src_id in check.TARGETS:
            if src_id==dst:
                continue
            lib,_ = examples[src_id]
            reject("wrong target",lib,check.read_library,dst)
            refused = 1 in (src_id,dst)
            image = link(work,paths["ld64"],dst,callers[2][dst],lib,True,refused)
            need(refused or image==examples[dst][1],"different linker mismatch behavior")
            mismatch.append(dict(archive_target=src_id,link_target=dst,checker_rejected=True,
                                 ld64_rejected=refused,identical_to_correct_link=not refused))
    need(calls==2746288 and len(negative)==146 and len(counter)==2 and len(mismatch)==6,"full test matrix")
    for key,h in TOOLS.items():
        checked(paths[key],h)
    return dict(schema="hia.experimental.apple-a64-leaf.v1",status="PASS",prior_leaf=REPORT,
                seeds=SEEDS,tools=TOOLS,source=PINS,arm_emitter=ARM,x86_emitter=X86,
                v2_sum=record(source()),targets=check.TARGETS,plans=len(rows),rows=rows,
                clang_header_equals_module={n:{t:pin(o) for t,o in sets.items()} for n,sets in callers.items()},
                archive_and_object_links_equal=372,ordinary_hosted_matches=186,
                identical_sections_across_three_platforms=124,
                distinct_linked_texts=len({r[m]["caller_and_leaf"] for r in rows for m in ("fold","ordinary")}),
                z3=proof.z.get_version_string(),leaf_unsat=496,abi_unsat=248,
                linux_qemu_observed_calls=calls,negative=negative,semantic_counterexamples=counter,
                target_mismatch=mismatch,swift_compiled=False,apple_sdk=False,apple_execution=False,
                signed=False,production_enabled=False,whole_toolchain_verified=False,
                scripts={k:pin((HERE/k).read_bytes()) for k in
                         ("apple_source.py","apple_check.py","qualify_apple.py")})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in (*SEEDS,*TOOLS,"report"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia-apple-") as directory:
        result = replay(args,Path(directory))
    raw = json.dumps(result,sort_keys=True,indent=2).encode()+b"\n"
    with args.report.open("xb") as stream:
        stream.write(raw)
    print(pin(raw),result["distinct_linked_texts"],result["linux_qemu_observed_calls"])
