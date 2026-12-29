"""Rebuild and check two native HIA Windows COFF targets and their actual linked C callers."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
from struct import pack,unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import windows_check as check
import windows_source as author
from windows_check import TARGETS, X64, ARM64
from qualify_leaf import (SEEDS, TOOLS, LOCKS, CALLER_O, change, checked, core_for, ex, invoke,
                          need, pin, proof, record, reference_fold, src, trial)
from hepta.hia_machine_elf import _reference_write_elf_object as x64_object
from experiments.hia_scalar_windows.scalar_coff import _object as x64_coff

LEAF = (HERE.parent/"hia_a64_leaf").resolve()
REPORT = "c0c66b35ecdf50a5cfa994f6ce89223bcad8124154b47072c78eb2ba9eb2a0fe"
SUM = "9e0decfd4502c490cc746773baae2c32479d8832abf3b22020959cddfb6ca00d"
ARM = "22f2b32e1beff880b8a57894ef1ed98aff33d8cc826eca54694a90efaed65c9f"
X86 = "54d356959b328c499ca2cb37dc0f6c407644512d994f807cc98b0f02061c8d17"
X_CALLER = "e735ef212fb8d1b4af04068b05c71c3fce4a5bc72ecc2474824709009cc1f86d"
X_OBJECT = "f2f87ad7c14958f03a178f258a8a0de0e04a9c96ef640dfcd182a45274d4230f"
PINS = {
    "windows.hepta":"e52b2798f84d40e2cf87ce923a773b1ff4f6e4b82c527974c1dc6270c88327df",
    "HIACombine.h":"d94b20804abcd47ee906c5669ce853d5cdad0859db64b0f32427be397b3e0371",
    "client.c":"7924d0e26eb8008b8c37fa49985da287e6936146b0bd5761a02fd2cfe4054491",
    "caller_x64.S":"44e2f09949282ddad04f5d0eae35a5ff3d89456f3e63932395199d00c2386a59",
}
TOOLS = dict(TOOLS,link=TOOLS["lld"])


def source():
    data = checked(src.ROOT/"experiments/hia_assembler_android/sum.hepta",SUM)
    need(src.asm.assemble_program(data).sha256==core_for("a+b").sha256,"v2 sum Core identity")
    return data


def tool(argv,work,refuse=False):
    p = subprocess.run(argv,env={"PATH":"","HOME":str(work),"TMPDIR":str(work)},cwd=work,
                       timeout=30,capture_output=True,stdin=subprocess.DEVNULL)
    if refuse:
        need(p.returncode and b"machine type" in p.stderr and b"conflicts with" in p.stderr,
             "expected lld-link mismatch")
    else:
        need(not p.returncode and not p.stderr and not p.stdout,"tool "+repr(p.stderr[:160]+p.stdout[:160]))


def clients(work,clang,n):
    header = checked(HERE/"HIACombine.h",PINS["HIACombine.h"]).decode()
    body = checked(HERE/"client.c",PINS["client.c"]).decode()
    if n>2:
        params = lambda spec:", ".join(spec+c for c in "abcdef"[:n])
        header = "".join(line for line in header.splitlines(True) if not line.startswith("/*"))
        header = header.replace("unsigned char a, unsigned char b",params("unsigned char "))
        body = body.replace("unsigned int a, unsigned int b",params("unsigned int "))
        body = body.replace("(unsigned char)a, (unsigned char)b",params("(unsigned char)"))
    (work/"HIACombine.h").write_text(header)
    (work/"client.c").write_text(body)
    return {t:compile_client(work,clang,t) for t in TARGETS}


def compile_client(work,clang,target):
    tool([clang,"--driver-mode=cl","--target="+TARGETS[target][1],"/Brepro","/O2","/Gy-",
          "/clang:-ffreestanding","/clang:-nostdinc","/clang:-fno-optimize-sibling-calls",
          "/clang:-funwind-tables","/GS-","/WX","/I.","/c","client.c","/Foclient.obj"],work)
    obj = (work/"client.obj").read_bytes()
    need(unpack_from("<H",obj)==(target,) and not any(obj[4:8]),"caller CPU and zero timestamp")
    return obj


def reference(work,linker,obj):
    (work/"combine.obj").write_bytes(obj)
    tool([linker,"/lib","/out:reference.lib","combine.obj"],work)
    return (work/"reference.lib").read_bytes()


def link(work,linker,target,caller,material,is_archive,refuse=False):
    filename = "HIACombine.lib" if is_archive else "combine.obj"
    image = work/"probe.dll"
    image.unlink(missing_ok=True)
    (work/filename).write_bytes(material)
    (work/"client.obj").write_bytes(caller)
    tool([linker,"/nodefaultlib","/noentry","/dll","/export:hia_probe","/export:combine",
          "/noimplib","/timestamp:0","/machine:"+TARGETS[target][0],"/out:probe.dll",
          "client.obj",filename],work,refuse)
    need((work/filename).read_bytes()==material and (work/"client.obj").read_bytes()==caller,
         "unchanged linker inputs")
    if refuse:
        need(not image.exists(),"unexpected mismatch image")
        return None
    return image.read_bytes()


def verify(raw,body,machine,info):
    z = proof.z
    fn, = src.asm.assemble_program(raw).as_dict()["functions"]
    n = len(fn["params"])
    need(2<=n<=6 and fn["returns"]==["u8"] and all(p["type"]=="u8" for p in fn["params"]),
         "single byte signature")
    args = tuple(z.BitVec("a"+str(i),64) for i in range(n))
    sp = z.BitVec("caller_sp",64)
    frame = info["frame"]
    after = sp-frame
    if machine==X64:
        # check.probe has decoded each incoming and outgoing byte
        # offset. A CALL pushes eight bytes below the caller frame.
        leaf_sp = after-8
        signs = check.x64_body(body,n)
        value = args[0] & 0xffffffff
        for i,op in enumerate(signs,1):
            width = 0xffffffff if i<=3 else 255
            a,b = value & width,args[i] & width
            part = (a+b if op=="+" else a-b) & width
            value = part if i<=3 else ((value & ~255)|part)
        actual = value & 255
        premise = z.And(sp&15==8,z.UGE(sp,frame+8),z.ULE(sp,(1<<64)-57))
        bad = [after&15!=0,leaf_sp&15!=8,leaf_sp+8!=after,z.UGT(after+32,sp),after+frame!=sp]
        for i in range(4,n):
            incoming = after+frame+8*(i+1)
            outgoing = after+i*8
            bad += [incoming!=sp+8*(i+1),outgoing!=leaf_sp+8*(i+1),z.UGE(outgoing,sp),
                    z.ULT(outgoing,after+32),z.ULT(incoming,sp+40),z.UGE(incoming,sp+56)]
    else:
        need(machine==ARM64 and len(body)==4*(n+1),"ARM64 leaf shape")
        actual,_ = proof.register_leaf(body,args)
        premise = z.And(sp&15==0,z.UGE(sp,16))
        bad = [after&15!=0,after+16!=sp,z.UGT(after+8,sp)]
    expected = proof.scalar.core(fn,args,z)
    terms = [(f"arg{i}",r&255) for i,r in enumerate(args)]
    terms += [("actual",actual),("expected",expected)]
    # The probe masks the return to one byte. At the boundary all
    # upper input bits can vary independently; at the leaf, stack
    # arguments are byte reads. Also require a zero-extended leaf result.
    return [proof.query("full_leaf_result_matches_core",actual!=expected,terms),
            proof.query("c_probe_result_matches_core",(actual&255)!=expected,terms),
            proof.query("aligned_call_and_stack_slots",z.And(premise,z.Or(*bad)))]


def linux_callers(paths,work):
    (work/"layout.ld").write_bytes(checked(LEAF/"layout.ld",LOCKS["layout.ld"]))
    (work/"caller.S").write_bytes(checked(LEAF/"caller.S",LOCKS["caller.S"]))
    (work/"caller_x64.S").write_bytes(checked(HERE/"caller_x64.S",PINS["caller_x64.S"]))
    for target,source_file,digest in (("x86_64","caller_x64.S",X_OBJECT),("aarch64","caller.S",CALLER_O)):
        name = target+".o"
        tool([paths["clang"],"--target="+target+"-linux-gnu","-c",source_file,"-o",name],work)
        checked(work/name,digest)


def execute(work,paths,machine,code,packet,want):
    x64 = machine==X64
    symbol = {"name":"combine","offset":0,"size":len(code),"global":True}
    obj = (x64_object if x64 else ex.write_elf_object)(code,[symbol],[])
    (work/"probe.o").write_bytes(obj)
    caller = "x86_64.o" if x64 else "aarch64.o"
    tool([paths["lld"],"-static","--build-id=none","--no-relax","-T","layout.ld",
          caller,"probe.o","-o","linux-trial"],work)
    image = (work/"linux-trial").read_bytes()
    if x64:
        need(unpack_from("<HHIQQ",image,16)==(2,62,1,0x4000f0,64) and
             unpack_from("<HHH",image,52)==(64,56,3),"static Linux x86-64 trial")
        extent = 544+len(code)
        need(unpack_from("<IIQQQQQQ",image,64)==(1,5,0,0x400000,0x400000,extent,extent,4096) and
             unpack_from("<IIQQQQQQ",image,120)==(1,6,4096,0x500000,0x500000,0,1048577,4096)
             and unpack_from("<II",image,176)==(0x6474e551,6),"RX, RW and NX stack")
        need(pin(image[240:544])==X_CALLER and image[435:440]==bytes.fromhex("e868000000")
             and image[544:extent]==code,"direct call and unchanged x64 text")
    else:
        address,offset,text = proof.scalar.linked_symbol(image,"combine")
        need(text==code and offset==528 and address==0x400210 and pin(image[240:524])==proof.CALLER,
             "direct call and unchanged ARM64 text")
    need(invoke(image,None if x64 else paths["qemu"],packet,work)==want,"observed Windows ABI results")
    return dict(image=pin(image),calls=len(want),output=pin(want))


def rejected(reader,data,*args):
    try:
        reader(data,*args)
    except ValueError:
        return pin(data)
    raise AssertionError("accepted malformed "+reader.__name__)


def mutations(machine,lib,pe,body,info):
    bad = {}
    for label,at in (("magic",0),("first_offset",75),("first_name",76),("second_offset",148),
                     ("index",156),("name",158),("member",166),("size",214),("cpu",226),
                     ("symbols",234),("flags",282),("definition",len(lib)-22)):
        bad[label] = rejected(check.read_library,change(lib,at),machine)
    for label,blob in (("truncated",lib[:-1]),("extra",lib+b"\0")):
        bad[label] = rejected(check.read_library,blob,machine)
    for label,at in (("pe_cpu",124),("imports",264),("rx_flags",420),("caller",1024),
                     ("call",1024+info["call_rva"]-4096),("function",1024+info["callee_rva"]-4096),
                     ("export",1586),("exception",2052)):
        bad[label] = rejected(check.probe,change(pe,at),machine,2,body)
    return bad


def replay(args,work):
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
    raw = checked(HERE/"windows.hepta",PINS["windows.hepta"])
    need(author.assembly()==raw,"HIA source reproduction")
    arm = invoke(seed,qemu,raw,work)
    expected = src.oracle(raw)
    need(pin(arm)==ARM and arm==expected[:240]+seed[240:704]+expected[704:],"independent ARM encoding")
    x = invoke(x86,None,raw,work)
    need(pin(x)==X86 and invoke(cross,qemu,raw,work)==x,"same x86 executable from both hosts")

    def emit(data,status=0):
        result = invoke(arm,qemu,data,work,status)
        need(result==invoke(x,None,data,work,status),"HIA hosts disagree")
        return result

    linux_callers(paths,work)
    callers = {n:clients(work,paths["clang"],n) for n in range(2,7)}
    rows,counter,negative,wrong = [],[],{},{}
    totals = {name:0 for name,_ in TARGETS.values()}
    for i,previous in enumerate(prior["rows"]):
        plan = previous["plan"]
        n = (len(plan)+1)//2
        core = core_for(plan)
        raw = src.asm.render_assembly(core).encode()
        need(core.sha256==previous["core"] and record(raw)==previous["source"],"Core identity")
        packet,want = trial(plan)
        need(record(packet)==previous["input"] and record(want)==previous["expected"],"test vectors")
        row = dict(plan=plan,core=core.sha256,input=pin(packet))
        for machine,(name,_) in TARGETS.items():
            obj,lib = (emit(pack("<QQ",machine,k)+(plan+":combine").encode()) for k in (0,1))
            member,body = check.read_library(lib,machine)
            need(member==obj and reference(work,paths["link"],obj)==lib,"LLD library")
            if machine==ARM64:
                ref = reference_fold(plan)
                need(pin(ref)==previous["fold"]["object_sha256"] and pin(body)==previous["fold"]["text_sha256"],
                     "same register leaf as ARM Linux")
            else:
                need(x64_coff("combine",body)==obj and "".join(check.x64_body(body,n))==plan[1::2],
                     "hosted x64 COFF container and operands")
            caller = callers[n][machine]
            pe = link(work,paths["link"],machine,caller,lib,True)
            need(link(work,paths["link"],machine,caller,obj,False)==pe,"archive and object PE identity")
            code,info = check.probe(pe,machine,n,body)
            queries = verify(raw,body,machine,info)
            need(all(q["result"]=="unsat" for q in queries),"semantic or ABI failure")
            run = execute(work,paths,machine,code,packet,want)
            totals[name] += run["calls"]
            row[name] = dict(info,leaf=pin(body),object=pin(obj),library=pin(lib),pe=pin(pe),
                             caller_and_leaf=pin(code),queries=queries,linux_execution=run)
            if i==0:
                negative[name] = mutations(machine,lib,pe,body,info)
                other = ARM64 if machine==X64 else X64
                rejected(check.read_library,lib,other)
                link(work,paths["link"],other,callers[2][other],lib,True,True)
                wrong[name] = dict(reader_rejected=True,lld_link_rejected=True)
                # Read and link a structurally correct subtraction under
                # the original addition obligation. Do not run this image.
                changed = emit(pack("<QQ",machine,1)+b"a-b:combine")
                _,sub = check.read_library(changed,machine)
                image = link(work,paths["link"],machine,caller,changed,True)
                _,meta = check.probe(image,machine,2,sub)
                q = verify(raw,sub,machine,meta)[0]
                need(q["result"]=="sat","expected a semantic counterexample")
                counter.append(dict(machine=name,archive=pin(changed),image=pin(image),query=q))
        rows.append(row)
    invalid = [b"",bytes(15),pack("<QQ",0,1)+b"a+b:combine",pack("<QQ",0x14c,0)+b"a+b:combine",
               pack("<QQ",X64,2)+b"a+b:combine",pack("<QQ",ARM64,0x100000001)+b"a+b:combine"]
    for machine in TARGETS:
        invalid.extend(pack("<QQ",machine,1)+plan for plan in (
            b"a:combine",b"a+b",b"a+b:x",b"a+b:combine\n",b"b+a:combine",b"a+a:combine",
            b"a+c:combine",b"a+b-:combine",b"a*b:combine",b"a+b:COMBINE",b"a+b+c+d+e+f+g:combine"))
    for data in invalid:
        emit(data,2)
    for key,h in TOOLS.items():
        checked(paths[key],h)
    need(all(n==1373144 for n in totals.values()) and len(counter)==2 and len(invalid)==28
         and sum(len(v) for v in negative.values())==44 and len(wrong)==2,"trial counts")
    return dict(schema="hia.experimental.windows-leaf.v1",status="PASS",prior_leaf=REPORT,
                seeds=SEEDS,tools=TOOLS,source=PINS,arm_emitter=ARM,x86_emitter=X86,
                v2_sum=record(source()),targets=TARGETS,plans=len(rows),rows=rows,
                clients={n:{TARGETS[t][0]:pin(o) for t,o in sets.items()} for n,sets in callers.items()},
                hia_and_lld_archives_equal=124,archive_and_object_links_equal=124,
                z3=proof.z.get_version_string(),function_and_abi_unsat=372,
                linux_calls=totals,linux_arm64_qemu=True,linux_x64_native=True,
                linux_callers=dict(x64=X_CALLER,arm64=proof.CALLER),
                format_rejections=negative,invalid_input=[p.hex() for p in invalid],
                semantic_counterexamples=counter,target_mismatch=wrong,
                windows_sdk=False,windows_execution=False,signed=False,production_enabled=False,
                whole_toolchain_verified=False,
                scripts={k:pin((HERE/k).read_bytes()) for k in
                         ("windows_source.py","windows_check.py","qualify_windows.py")})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in (*SEEDS,*TOOLS,"report"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia-windows-") as directory:
        result = replay(args,Path(directory))
    raw = json.dumps(result,sort_keys=True,indent=2).encode()+b"\n"
    with args.report.open("xb") as stream:
        stream.write(raw)
    print(pin(raw),result["linux_calls"],result["function_and_abi_unsat"])
