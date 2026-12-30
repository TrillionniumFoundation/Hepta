# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Verify the closed source corpus only. No program or test vector paths accepted."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent

FLOW_PINS={
    "mix.hepta":"559acf4efb887fdbace8e25bad30f794755af3c7c6d91666e96403bf3c0b23ab",
    "late.hepta":"429988b23c0db9cda2a7f35d395a480c4cc1fcb315a0b975aa962a68eb66a80c",
    "loop.hepta":"d0bb7398f79bbbb61d5d15b505089e4e2354ee93af1cefb3273f6f680b821927",
    "logic.hepta":"b88b0f88202f9d6f75a5a476e98e50c5c2a63b5e62bc8430c8ab9ff71f747625",
    "cases.py":"1338250fcf80cdad25fc5433e05a4fdbfc294a468610929727f91b0d8fae65bc",
    "check.py":"59548a860ee3ce7ca08bcb941e9822402c5343053880e2c21f32df3a2c55ced3",
    "oracle.py":"f03901af2e939f641e46ddb41a194e4649ef15566cbe262830324df1ac989eda",
    "bounds.py":"3a3ae03cbcfb21e06a8d83718dd502c89f3cae9bff27de71481ca61ca703095b",
    "flow.hepta.inc":"12b6b2b76cfb2cb5cdc3b61297dbb19816a04fd0f75e1f7bc023da9934fe408b",
    "offset.patch":"134dbdc1e4c6fdc314abd2e6d94e46fe0f956292a89f9333e552fa2e2c091b2b",
}
PLAN_PINS={
    "assemble.hepta":"6dd15f0b0a3d465923af9c6e198b0b64fa907db918430ec0b58de7166782bfca",
    "fixtures.py":"738cf8e52e314bed1f1d388007bf3779954cafa55dc5e6c9b023b86839c7d516",
    "harness.py":"487d127df2cdf8cc3d37d93bc4dd28b6c53a022450125f4f263a7da259ff1e54",
    "coff.py":"6560792406365bd3ba90977306a2659fa7a35a8453a7bd201e5c6e663ddacd1c",
    "results.json":"a9f1dbae42ef8aa7c7122d73d798711e8d19ed1116bf3e82f31863f2b0edc1d9",
}
ASSEMBLER="232780cbbde57f903a5c812f97020bb29719e31f0f9cb16e7bd9b15f7c40d4a6"
# Pinned before any native fixture calls. Includes ordinary ELF and both flow targets.
LEDGER="4c811ab08d2bb5b37e41b945bde83bd6995842c8ebb047bc727792d8efa67b42"


def need(condition,why):
    if not condition:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path,key):
    data=path.read_bytes()
    need(digest(data)==key,path.name)
    return data


def run(argv,data=b"",reject=False):
    env={"LC_ALL":"C","PATH":"/usr/bin:/bin","TMPDIR":str(Path.cwd())}
    q=subprocess.run(argv,input=data,capture_output=True,timeout=60,env=env)
    if reject:
        need(q.returncode in (2,3,64) and not q.stdout,"unexpected acceptance or partial output")
        return q.returncode
    need(q.returncode==0,(str(argv[0]),q.returncode,q.stderr[:480]))
    return q.stdout


def prepare(root,seed,plan,flow):
    boot=root/"examples/hia_bootstrap"
    need(digest(seed.read_bytes()) in {
        "e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9",
        "4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2",
        "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e",
        "21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc",
    },"HIA seed")
    source=pinned(HERE/"assemble.hepta","b1d4f9737407b826113af73706a3207b4d616e8856427a2169992a04bd6fd1f7")
    need(run([sys.executable,"-IB",HERE/"author.py",root])==source,"source author")
    pack=run([sys.executable,"-IB",HERE/"pack_author.py",root])
    need(digest(pack)=="7495221603e0a587b0e2866f9cc0887f67e4b2ece449c71acff6ca7616469c2b","pack author")
    front=pinned(boot/"assembly_core_frontend.hepta","645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e")
    front=front.replace(b" assembly_core_frontend\n",b" selfhost_exec\n",1)
    original=pinned(boot/"core_admission.hepta","24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3")
    Path("original").write_bytes(original)
    run(["patch","--batch","--silent","--fuzz=0","-o","prefixed","original"],(flow/"offset.patch").read_bytes())
    suffix=Path("prefixed").read_bytes().split(b"\n",1)[1].replace(b"fn f0(",b"fn f76(",1)
    portable=(flow/"flow.hepta.inc").read_bytes()+suffix
    need(digest(portable)=="867d778742a7520bd953ad5bcb62009aee3d7ede31e1595dee223aba777d1e90","portable source")
    executables={}
    for label,src,key in (
        ("front",front,"f9168f18f9f78a233fec648178f4a9d151c4ee6f8a5b52514c19ebab46597078"),
        ("coff",source,"eafd5c27108861bdfc1b747efdc1af554e8505485c1f775156f5d362b840c09c"),
        ("flow",portable,"c5a4d78225f425b2ce7b072577bf606a17c0bb4085018a274faa6e6852bdf95e"),
        ("reg",(plan/"assemble.hepta").read_bytes(),"0299a466736c4cad33586be23b7999467d24c63bdc210c24da1026bf28d8b963"),
    ):
        image=run([seed],src)
        need(digest(image)==key,"compiled "+label)
        if label=="coff":
            need(run([seed],src.replace(b"hia-asm.v1",b"hia-asm.v2",1))==image,"v2 backend")
        Path(label).write_bytes(image)
        Path(label).chmod(0o500)
        executables[label]=key
    return executables


def verify(root,seed,asm,plan,flow):
    for folder,pins in ((flow,FLOW_PINS),(plan,PLAN_PINS)):
        for name,key in pins.items():
            pinned(folder/name,key)
    pinned(asm,ASSEMBLER)
    images=prepare(root,seed,plan,flow)
    sys.path[:0]=[str(HERE),str(plan),str(flow),str(root)]
    import z3
    from comparisons import suite
    from cases import vectors,negatives
    from fixtures import parts,interpret,framed
    from coff import inspect,prove as prove_plan
    from check import X86,ARM,ANDROID,MAC,IOS,elf,bind
    from oracle import assembly
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from hepta.hia_program_runtime import execute_program
    import objects,proof,native
    plans={r["symbol"]:r for r in json.loads((plan/"results.json").read_bytes())["objects"]}
    reg=root/"experiments/hia_register_x64"
    pinned(reg/"register_check.py","17ffdd6bac96b93e632b3a12e0daa7a3a3fb6cb59d256cc327a11460d6c1b8a8")
    sys.path.insert(0,str(reg))
    import register_check
    reg_src=pinned(reg/"assemble.hepta","3f4a8bbb7cb9a33b822d9cc68e1f11ee0fdc4e42d786db82026fe5b461434d39")
    native_reg=run([seed],reg_src)
    images["reg_sysv"]=digest(native_reg)
    need(images["reg_sysv"]=="35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040","SysV plan")
    Path("reg_sysv").write_bytes(native_reg)
    Path("reg_sysv").chmod(0o500)
    rows,functions,ledger,tests=[],{},[],[]
    proofs=0
    held={}
    arm={ARM:b"linux64\n",ANDROID:b"android\n",MAC:b"macos13\n",IOS:b"ios16.0\n"}
    for i,(raw,original,label) in enumerate(suite(reg)):
        program=assemble_program(raw)
        doc=program.as_dict()
        fn,=doc["functions"]
        name=fn["name"]
        n=len(fn["params"])
        need(name not in functions and raw.startswith(b"hia-asm.v2 "),"duplicate or non-v2")
        v1=render_assembly(doc).encode()
        core=run(["./front"],raw)
        need(assemble_program(v1).sha256==program.sha256 and json.loads(core)==doc
             and run(["./front"],v1)==core,"Core")
        obj=run([asm],raw)
        need(run([asm],v1)==obj==run(["./coff"],core),"single vs split")
        win=objects.compare(run,fn,obj,Path(f"flow{i}.obj"))
        functions[name]=win
        ordinary=run([seed],raw)
        need(ordinary==run([seed],v1) and ordinary[:4]==b"\x7fELF","ordinary spelling")
        Path(f"ordinary{i}.o").write_bytes(ordinary)
        sysv=run(["./flow"],b"x86_64g\n"+core)
        path=Path(f"portable{i}.o")
        path.write_bytes(sysv)
        text=bind(sysv,X86,name)
        run(["as","--64","-o","ref.o","-"],assembly(fn,False))
        need(text==elf(Path("ref.o").read_bytes(),62),"portable reference")
        run(["clang-21","--target="+ARM,"-x","assembler","-c","-","-o","arm.o"],assembly(fn,True))
        arm_code=elf(Path("arm.o").read_bytes(),183)
        targets={"x86_64-pc-windows-msvc":digest(obj),X86:digest(sysv)}
        for target,tag in arm.items():
            image=run(["./flow"],tag+core)
            need(bind(image,target,name)==arm_code,"ARM reference")
            targets[target]=digest(image)
        record=dict(name=name,arity=n,origin=label,v2_sha256=digest(raw),v1_sha256=digest(v1),
                    core_sha256=digest(core),ordinary_elf_sha256=digest(ordinary),
                    targets=targets,win_text_bytes=len(win))
        plan_code=None
        if original is not None:
            plan_name,arity,ops=parts(original)
            rec=plans[name]
            reg_obj=run(["./reg"],original)
            need((plan_name,arity)==(name,n) and digest(original)==rec["plan_sha256"]
                 and digest(reg_obj)==rec["coff_sha256"],"original plan identity")
            plan_code=inspect(reg_obj,name,framed(ops))
            old_elf=run(["./reg_sysv"],original)
            need(digest(old_elf)==rec["sysv_elf_sha256"],"SysV plan identity")
            prove_plan(register_check,old_elf,plan_code,name,n,framed(ops),ops)
            proof.prove(win,text,n,ops)
            proofs+=1
            record.update(plan_sha256=digest(original),plan_coff_sha256=digest(reg_obj),
                          plan_text_bytes=len(plan_code),z3_plan_difference="unsat")
            if name=="weighted_fold":
                held=dict(win=win,obj=obj,portable=text,ops=ops)
        concrete=[]
        for args in vectors(n):
            result=execute_program(program,name,list(args),max_steps=4096)
            need(result["status"]=="returned","VM")
            answer=result["result"]
            if original is not None:
                need(interpret(ops,args)==answer,"plan interpreter")
            concrete.append((args,answer))
        tests.append((name,n,win,plan_code,concrete))
        ledger.append([name,digest(raw),digest(ordinary),digest(sysv),digest(obj),
                       digest(original) if original else None])
        rows.append(dict(record,vectors=len(concrete)))
    need(len(rows)==34 and proofs==len(plans)==20 and
         digest(json.dumps(ledger,separators=(",",":")).encode())==LEDGER,"native input inventory")
    image,linked=objects.link(run,functions)
    rejected={key:run([asm],raw,True) for key,raw in negatives()}
    first=next(suite(reg))[0]
    rejected["raw_core"]=run([asm],run(["./front"],first),True)
    rejected["legacy_plan"]=run([asm],(reg/"saturate.reg").read_bytes(),True)
    rejected["argument"]=run([asm,"extra"],first,True)
    rejected["over_limit"]=run([asm],b" "*1048577,True)
    controls=proof.controls(held,image,functions)
    calls=native.run_cases(run,tests)
    tools={cmd:run([cmd,"--version"]).decode().splitlines()[0]
           for cmd in ("clang-21","gcc","lld-link-21","llvm-readobj-21","as")}
    tools["z3"]=z3.get_version_string()
    return dict(format="hia-win64-source.v1",command=ASSEMBLER,stages=images,tools=tools,
                programs=len(rows),paired_plan_checks=proofs,object_ledger_sha256=LEDGER,
                linked=linked,execution=calls,rejections=rejected,static_controls=controls,items=rows)


if __name__=="__main__":
    need(len(sys.argv) in (4,5,6),"usage: python -IB verify.py HEPTA SEED HIA_WIN_FLOW [WIN64_PLAN_DIR [CORRECTED_FLOW_DIR]]")
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 only")
    args=[Path(x).resolve(strict=True) for x in sys.argv[1:]]
    if len(args)==3:
        args.append(args[0]/"experiments/hia_win64_coff")
    if len(args)==4:
        args.append(args[0]/"experiments/hia_portable_flow")
    cwd=Path.cwd()
    with TemporaryDirectory(dir=cwd) as work:
        try:
            os.chdir(work)
            result=verify(*args)
        finally:
            os.chdir(cwd)
    print(json.dumps(result,sort_keys=True,indent=2))
