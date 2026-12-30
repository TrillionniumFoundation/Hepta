# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Closed HIAREG01 conformance suite. Never executes a checked object."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import os
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
SEEDS={
    "e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9",
    "4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2",
    "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e",
    "21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc",
}
SOURCE="2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3"
IMAGE="2ae65ab66cea1f21f3256be362231fba8ee70684745fd9edc4e39e35b77948ae"
BODY="07d41528a8d1826a28f8ea738a0699cd9398877b3e3d91cf4448e2ebdc842d6c"
TOOLS={
    "win":("hia_win64_coff/assemble.hepta",
           "6dd15f0b0a3d465923af9c6e198b0b64fa907db918430ec0b58de7166782bfca",
           "0299a466736c4cad33586be23b7999467d24c63bdc210c24da1026bf28d8b963"),
    "sysv":("hia_register_x64/assemble.hepta",
            "3f4a8bbb7cb9a33b822d9cc68e1f11ee0fdc4e42d786db82026fe5b461434d39",
            "35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040"),
    "a64":("hia_register_arm64/assemble.hepta",
           "c955ccd2669fb1ed7d662fe8029d1c6416be3ff0b1584f5c7a6b5ca0f8c36908",
           "f59de527ae018eab37ac774c3a8851e090775f83168b581616f5247f38d9a764"),
    "sysv-check":("hia_checked_register/check.hepta",
                  "3283b53c172ba555df4c88da03ce45ba69eae7136e3cf24cb3c5e46fd2a9dc8b",
                  "5da8f3ba469cc3e9d0cb2d29795a207b1e561a92cf830b2a98cc73e6fa92c955"),
    "a64-check":("hia_checked_register_arm64/check.hepta",
                 "3e78b8d896dd1bb39648f7eaee41fc5ae3b1272d90038eddfba86da003e62324",
                 "662850c71fe81983ea50286b0c3238ba8181bc71dcc933db9c0f2dbc5a412e9f"),
}
FRAME=struct.Struct("<8s7Q")


def need(value,label):
    if not value:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def pin(path,key):
    data=path.read_bytes()
    need(digest(data)==key,path.name)
    return data


def run(argv,data=b"",status=0):
    r=subprocess.run(argv,input=data,capture_output=True,timeout=45,
                     env=dict(PATH="/usr/bin:/bin",LC_ALL="C",TMPDIR=str(Path.cwd())))
    need(r.returncode==status and (not status or not r.stdout),
         (str(argv[0]),status,r.returncode,r.stderr[:200]))
    return r.stdout


def prepare(root,seed,command):
    need(digest(seed.read_bytes()) in SEEDS,"seed")
    source=pin(HERE/"check.hepta",SOURCE)
    image=pin(command,IMAGE)
    need(run([sys.executable,"-IB",HERE/"generate.py",root])==source,"checker source")
    need(run([seed],source)==image,"checker rebuild")
    need(run([seed],source.replace(b"hia-asm.v1",b"hia-asm.v2",1))==image,"v2 header")
    body=run([seed],source.replace(b" selfhost_exec\n",b" pipeline_native\n",1))
    need(digest(body)==BODY and image[542:]==body,"raw code")
    for name,(file,key,want) in TOOLS.items():
        product=run([seed],pin(root/"experiments"/file,key))
        need(digest(product)==want,name)
        Path(name).write_bytes(product)
        Path(name).chmod(0o500)
    start=bytearray(Path("win").read_bytes()[:542])
    struct.pack_into("<QQ",start,96,len(image),len(image))
    need(image==start+body,"wrapper")


def vm(root,wire,receipt):
    pin(root/"tests/test_hia_agent_stdio.py","aa79a178da8d7211f4c32fdb585ae2915ec65ce107ad9aaaae5b17ba2325f640")
    from tests.test_hia_agent_stdio import vm_window
    n=len(receipt)
    untouched=b"\xa5"*64
    controls=[(wire,n,n,0,receipt[:64]),(wire,n,n,64,receipt[64:96]),(wire,n,n,n-32,receipt[-32:]),
              (wire,n-1,0xfffffffe,0,untouched),(wire[:-1],n,0xffffffff,0,untouched),
              (wire.replace(b" 6 ",b" 5 ",1),n,0xffffffff,0,untouched)]
    for data,capacity,status,start,view in controls:
        result=vm_window(HERE/"check.hepta",data,capacity=capacity,start=start,count=len(view),
                         schema="hepta.hia.program.v9")
        need(result==(status,view),"Core VM window")
    return len(controls)


WIN=(0,1,2,8,9,10,11,7,6)
SYSV=(0,7,6,2,1,8,9,10,11)
A64=(9,0,1,2,3,4,5,10,11)


def predict(ops,n,mapping):
    """Plan-side prediction of logical state at the end of the operation stream."""
    ready=set(range(1,n+1))
    flags=0
    for op,dst,*_ in ops:
        if op in ("lit","mov"):
            ready.add(int(dst[1:]))
        if op in ("cmp","sub"):
            flags=2
        elif op=="add":
            flags=1
        elif op in ("xor","ior","and","mul"):
            flags=0
    return sum(1<<mapping[i] for i in ready),flags


def positive(reg):
    import z3
    from fixtures import fixtures,program
    from check import all_pairs,formulas
    for raw in fixtures(reg):
        yield "fixed",raw
    for lines in all_pairs():
        yield "ordered",program(6,"example",lines)
    for n in range(1,7):
        yield "argument",program(n,"T"+"x"*62,[f"mov r0 r{n}"])
    words=[z3.BitVec("arg"+str(i),64) for i in range(6)]
    for lines,_ in formulas(words):
        yield "formula",program(6,"example",lines)
    yield "frame",program(3,"Saved3",["mov r7 r1","mov r0 r7"])
    for count in range(1,129):
        n=1+(count-1)%6
        yield "length",program(n,"R"+"_"*((count-1)%63),[f"mov r0 r{n}"]+["inv r0"]*(count-1))
    yield "boundary",program(1,"L"+"1"*62,["lit r0 c3c3c3c3"]+["lit r8 c3c3c3c3"]*127)
    for op in ("cmp","sub","add"):
        lines=[f"{op} r1 r2","mov r0 r2","lit r8 00000020","inv r8"]
        for cc in ("clt","cge","ceq","cne","cle","cgt"):
            if op!="add" or cc in ("clt","cge"):
                lines.append(f"{cc} r0 r8")
        yield "boundary",program(2,"Flag_"+op,lines)


def compatibility(root,command):
    import z3
    import coff,frame_model,register_check,arm_read
    words=[z3.BitVec('input'+str(i),64) for i in range(6)]
    from fixtures import oracle,parts,framed
    from check import OP
    groups,classes=Counter(),Counter()
    trace,series=sha256(),sha256()
    pairs,used,shapes=set(),set(),set()
    samples=[]
    masks=set()
    symbols=set()
    rechecked=0
    inputs={}
    for i,(group,raw) in enumerate(positive(root/"experiments/hia_register_x64")):
        name,n,ops=parts(raw)
        groups[group]+=1
        symbols.add(len(name))
        used.add(len(ops))
        for op,d,*args in ops:
            if op in OP:
                pairs.add((op,d,args[0]))
        header=raw.splitlines(keepends=True)[0]
        objects={target:run(["./"+target],raw) for target in ("win","sysv","a64")}
        obj=objects["win"]
        if group in ("ordered","argument","formula"):
            series.update(objects["sysv"])
        saved=framed(ops)
        shapes.add((n,saved))
        code=coff.inspect(obj,name,saved)
        coff.strip(code,n,saved)
        # Reference mnemonics and hardware stack/unwind are independent
        # of the native checker, which sees only a trusted interface and COFF.
        run(["clang-21","--target=x86_64-pc-windows-msvc","-x","assembler","-c","-","-o","ref.obj"],
            oracle(name,n,ops))
        ref=coff.contents(Path("ref.obj").read_bytes())
        for section,info in coff.contents(obj).items():
            need(ref[section][0]==info[0],"independent section "+name+" "+section)
        coff.prove(register_check,objects["sysv"],code,name,n,saved,ops)
        left,metadata=arm_read.decode(objects["a64"],name,words[:n])
        right,_=register_check.decode(objects["sysv"],name,words[:n])
        solver=z3.Solver()
        solver.set(timeout=5000)
        solver.add(left!=right)
        need(solver.check()==z3.unsat,"ARM vs SysV return "+name)
        rechecked+=1
        if group=="fixed":
            frame_model.prove(code,n,saved,coff.UNWIND if saved else b"")
        classes[predict(ops,n,WIN)[1]]+=1
        counts={"win":len(ops)+1+6*saved+max(n-4,0),"sysv":len(ops)+1,
                "a64":metadata["instructions"]}
        trace.update(raw)
        receipts={}
        for target,mapping in (("win",WIN),("sysv",SYSV),("a64",A64)):
            checker=command if target=="win" else "./"+target+"-check"
            image=objects[target]
            receipt=run([checker],header+image)
            ready,flags=predict(ops,n,mapping)
            size=(len(code) if target=="win" else len(register_check.inspect(image,name))
                  if target=="sysv" else metadata["text_bytes"])
            meta=FRAME.pack(b"HIAOKR01",n,len(name),len(image),size,counts[target],ready,flags)
            need(receipt==meta+image,("receipt",i,name,target,FRAME.unpack_from(receipt),FRAME.unpack(meta)))
            trace.update(receipt)
            receipts[target]=receipt
        masks.add((saved,flags))
        if group=="fixed":
            inputs[name]=(header,objects)
            fields=FRAME.unpack_from(receipts["win"])
            samples.append(dict(name=name,arity=n,frame=saved,text_bytes=len(code),instructions=fields[5],
                           mask=fields[6],conditions=fields[7],object_sha256=digest(obj),
                           receipt_sha256=digest(receipts["win"])))
    need(series.hexdigest()=="8840fb664a0ecb5a601346da17033c9c4f5290900a58fcaff6601f7eecacb102",
         "published Linux corpus")
    need(len(pairs)==1134 and len(used)==128 and len(symbols)==63 and len(masks)==6 and len(shapes)==12,"coverage")
    return dict(plans=sum(groups.values()),groups=dict(groups),condition_classes=dict(classes),
                pairs=len(pairs),arity_frame=sorted(shapes),linux_corpus=series.hexdigest(),
                symbolic_win_sysv_arm_plan_returns=rechecked,win_stack_cases=len(samples),
                receipt_count=sum(groups.values())*3,stream_sha256=trace.hexdigest(),samples=samples),inputs


def controls(command,inputs,refusal=2):
    """Only fixed language conformance cases. No object is executed."""
    from fixtures import program
    labels=[]
    def reject(label,data):
        run(command,data,refusal)
        labels.append(label)
    header,objects=inputs["weighted_fold"]
    obj=objects["win"]
    wire=header+obj
    for target in ("sysv","a64"):
        reject(target+"_instead",header+objects[target])
        run(["./"+target+"-check"],wire,2)
    for label,prefix in (
        ("missing",b""),("wrong_name",b"HIAREG01 6 other\n"),
        ("wrong_stack_arity",b"HIAREG01 5 weighted_fold\n"),
        ("zero",b"HIAREG01 0 weighted_fold\n"),("seven",b"HIAREG01 7 weighted_fold\n"),
        ("digit",b"HIAREG01 6 3name\n"),("long_name",b"HIAREG01 6 "+b"a"*64+b"\n"),
        ("crlf",b"HIAREG01 6 weighted_fold\r\n")):
        reject(label,prefix+obj)
    reject("short",wire[:-1])
    reject("trailing",wire+b"\0")
    reject("size",wire+bytes(1170))
    # Fixed weighted_fold fixture. 144-byte headers + 44-byte body + unwind,
    # three relocations, two symbols, then the COFF strings.
    need(digest(obj)=="ea4ce097bba2b586530967519e6734a7cb4ae90e493908bc649a431223ee98cb","fixture")
    for label,at in (
        ("machine",0),("count",2),("stamp",4),("table",8),("symbols",12),("optional",16),
        ("text",20),("padding",140),("text_flags",56),("xdata_size",76),("pdata_fixups",124),
        ("save_order",144),("stack_fifth",154),("stack_sixth",159),("restore_order",185),
        ("return",187),("unwind_count",190),("unwind_register",195),("begin",200),("end",204),
        ("unwind_ref",208),("relocation0",212),("relocation1",226),("relocation2",240),
        ("name_offset",246),("public",258),("uw_name",260),("uw_section",272),
        ("strings",278),("export",282),("terminator",295)):
        changed=bytearray(obj)
        changed[at]^=1
        reject(label,header+changed)
    tiny=program(1,"F",["mov r0 r1"])
    raw=run(["./win"],tiny)
    first=tiny.splitlines(keepends=True)[0]
    need(len(raw)==90 and raw[64:67]==bytes.fromhex("89 c8 c3"),"minimal")
    need(run(command,first+raw)[64:]==raw,"minimum accepted")
    for label,code in (
        ("uninitialized", "01 c8"),("source", "89 d0"),("no_eax","89 c9"),
        ("not_register","89 08"),("literal_width","b8 00"),("early_ret","c3 c3"),
        ("nonvolatile","89 cf"),("undefined_condition","0f 44")):
        reject(label,first+raw[:64]+bytes.fromhex(code)+raw[66:])
    pred=program(2,"Flag",["mov r0 r1","cmp r1 r2","ceq r0 r1"])
    body=run(["./win"],pred)
    need(body[64:72]==bytes.fromhex("89 c8 39 d1 0f 44 c1 c3"),"condition")
    for op,label in ((1,"add_eq"),(0x89,"mov_eq"),(0x31,"xor_eq")):
        reject(label,pred.splitlines(keepends=True)[0]+body[:66]+bytes([op])+body[67:])
    saved3=program(3,"Saved3",["mov r7 r1","mov r0 r7"])
    framed=run(["./win"],saved3)
    need(framed[150:154]==bytes.fromhex("89 cf 89 f8"),"framed body")
    reject("redundant_frame",saved3.splitlines(keepends=True)[0]+framed[:150]+
           bytes.fromhex("89 c9 89 c8")+framed[154:])
    full=program(1,"Full",["mov r0 r1","lit r5 00000000"]+["inv r0"]*126)
    known=run(["./win"],full)
    need(known[66:72]==bytes.fromhex("41 ba 00 00 00 00"),"operation boundary")
    reject("operation_count",full.splitlines(keepends=True)[0]+known[:66]+
           bytes.fromhex("f7 d0")*3+known[72:])
    # Reading just ECX is compatible with either declaration. No register-only
    # machine code can reveal the number of unused trailing arguments.
    wider=run(command,b"HIAREG01 4 F\n"+raw)
    need(wider[64:]==raw and FRAME.unpack_from(wider)[1]==4,"unused arguments")
    # These different computations are both legal: a structure check is
    # deliberately not a proof that an object implements a particular plan.
    receipts=[]
    for k in (1,2):
        plan=program(1,"Choice",[f"lit r0 {k:08x}"])
        receipts.append(run(command,plan.splitlines(keepends=True)[0]+run(["./win"],plan)))
    need(receipts[0]!=receipts[1] and receipts[0][:64]==receipts[1][:64],"scope")
    return dict(rejected=labels,other_targets_reject_win=2,minimum_object=len(raw),
                unused_register_args_accepted=True,same_header_distinct_objects=[digest(r) for r in receipts])


def verify(root,seed,command):
    base=root/"experiments"
    reg=base/"hia_register_x64"
    win=base/"hia_win64_coff"
    arm=base/"hia_register_arm64"
    for file,key in (
        (arm/"arm_read.py","ce91349b5d7f3b46471d2d5b029ed81ad9c01629d1eb13236dc82b8a83fad7f9"),
        (reg/"register_check.py","17ffdd6bac96b93e632b3a12e0daa7a3a3fb6cb59d256cc327a11460d6c1b8a8"),
        (reg/"check.py","1bca9e0c4799131367fb4f6a41746dafdb51af955a3d60f498beca9237d56862"),
        (win/"fixtures.py","738cf8e52e314bed1f1d388007bf3779954cafa55dc5e6c9b023b86839c7d516"),
        (win/"coff.py","6560792406365bd3ba90977306a2659fa7a35a8453a7bd201e5c6e663ddacd1c"),
        (win/"frame_model.py","a12f3f4983579649e37b363f221193ff3b50ad66a24017c4960058040d178b85"),
    ):
        pin(file,key)
    sys.path[:0]=[str(root),str(win),str(reg),str(arm)]
    import z3
    prepare(root,seed,command)
    results,examples=compatibility(root,command)
    controls_result=controls([command],examples)
    header,objects=examples["weighted_fold"]
    wire=header+objects["win"]
    vms=vm(root,wire,run([command],wire))
    return dict(format="hia-win64-checked-register.v1",source=SOURCE,image=IMAGE,raw=BODY,
                application_objects_executed=False,comparison=results,controls=controls_result,
                vm_windows=vms,checker_host="Linux x86-64",z3=z3.get_version_string(),
                clang=run(["clang-21","--version"]).decode().splitlines()[0])


if __name__=="__main__":
    if len(sys.argv)!=4 or not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise SystemExit("python -IB verify.py ROOT SEED CHECKER")
    paths=[Path(p).resolve(strict=True) for p in sys.argv[1:]]
    home=Path.cwd()
    with TemporaryDirectory(dir=home) as tmp:
        try:
            os.chdir(tmp)
            report=verify(*paths)
        finally:
            os.chdir(home)
    print(json.dumps(report,sort_keys=True,indent=2))
