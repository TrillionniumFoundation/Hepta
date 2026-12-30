# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only fixed mutable fixtures, never a caller-provided program or binary."""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

MUTABLE={
    "author.py": "5a92e85160e3a4f8a8707dec0b16db6efccd6c4684b9b4171e9d2e832eb9e34b",
    "bounds.py": "8433038ca2aa72f6fa2dbb5c2c6b2ee39da7e871074cda9cbba7e2421f0bac14",
    "caller.py": "bb4d431d86f1d06f4896f3a8fcf2ea86e165ab91e59287e4f96e6b869f43aae1",
    "check.py": "60ed9a6c16f9eafd05150c6a396bc0a29addfe8093d8bf3019577062d73891bb",
    "clamp.hepta": "5d0c4e495663c2c19ed48b7fa8d817925c9ab5209d0eafcd6df84d133182b429",
    "commit.hepta": "2b5755fae6b605d3c232452125a0421670cd5e6200661e071dd68158a6d6939f",
    "fixtures.py": "217f7a09d05afe5b5873b0b3ca40e18c1c441b9abefee9fbdc7fad1737db1971",
    "indirect.hepta": "b543e88bd70ec36d3ea009907cb4bc0a96e3735dff751a502f96ddb037067c85",
    "mix.hepta": "1316c9201a3c969807da6b391a6b44be4cffe11e41eb4255d8f9504c49bd9dad",
    "mutable.hepta.inc": "c2b49eb4d96e39d0514d403316c5f9a646f5b912c9e50de2cc9a7f694302f4eb",
    "offset.patch": "134dbdc1e4c6fdc314abd2e6d94e46fe0f956292a89f9333e552fa2e2c091b2b",
    "oracle.py": "b60d8217bf92db2bb61f4446d2cda4a53f5fc0002047bbb6dc7ee53b76d5792b",
    "paint.hepta": "ff0ddc2ea925d593a586e84bf9ff9f0f5fa6228d971bb9972a8dcf9dc84d5f01",
    "pixel.hepta": "ac3f9b8bd8c900cfc0ffdbd342d7b0dba0cfe4e1bfa90340b694713fe06f8c94",
    "prefix.hepta": "2ca80e8cc52ff5b9654402deec9c8a138e1039dfabd7eedf3c52ccfee8b7683e",
    "reverse.hepta": "a58927c8d9580e964cd3693574505575640afb8608ebe0132e7b885c14a2d0f0",
    "slice.hepta": "0c6e7e44f2334c0925f28b0405da5cd6e30363beab0eafc33b84b4d36a511ab3",
    "snippets.py": "fdfb94f3430771bef9aab58272d80621e20a4d5ef8d27a7761813ef1aea04e26",
    "stamp.hepta": "251ec427741ce6355b9a32e13a6d92247ab041649ba12cc2033426171246130e",
    "start.S": "9cf58f5ba9cb516ea1be2ca609d488f4f53e86d995fa4ba9fb3c7594c1714026",
    "word.hepta": "b74b6d889b0159e22c61ead3e3fc452fe793b0dceebbc447f864577dcbe539c1"
}
SEEDS={
    "e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9",
    "4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2",
    "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e",
    "21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc",
}
COMMANDS={
    "mutable":"039e97e72dbb5e5034a57642c3312cdd2b31935a592affa827beb722b1beba44",
    "rollback":"e3c335172323e3f619ef5b05e29fcdd18a23a5946a3049c65835d89e4c0a9dab",
}
BASELINES={
    "mutable":"4aa0b399c37c4f7fb276eebbbf19a69636ed697525c7922d8a10f8af61ac30ee",
    "rollback":"6e252d2c5d35a575b449834fcb9555cc39522d3733f3be163afbda44b2f7163a",
}
LEDGERS={
    "mutable": "d886c66961f87ec0a90cb465bbbc812be988f4f29d37164aeb5a8c471ebdd5b0",
    "rollback": "107153bf0f9ccf6856335a7900834fd2e7a0bbbcc1b2dde5cacd3571800554e6"
}
PINS={
    "mutable": {
        "mutable-clang": "af39af72bd3c3f558029dd0a47a0eaa4ec30bf6686d46e4df1f39fefad3f3f98",
        "mutable-gcc": "745a31deba0f4512473807f833a1dd3c46016fc6e421ee15e0a4b26ffe1fcedc",
        "mutable-guarded": "a17f5974f36ea56b254311ab7ce683805f4049f05d3cce0e775cfeb6b2c28a64",
        "mutable-sysv": "daefac83d954e8e361b5a479d595741a33418578a3f2551c4e03dfc1e939d320"
    },
    "rollback": {
        "rollback-clang": "33082dad4b46931be2fcadd15211d7e90ee44f95bd007698cc41c4801cbaa426",
        "rollback-gcc": "105c958dd4fd091c27f94a2030afc443791e56bdb5dbb443eb4b5734295e8e01",
        "rollback-guarded": "53d06a7e572f49b6902a89f88e8a027d073bb14a70cfaacd6aa1871543b5ff31",
        "rollback-sysv": "9feaa544a75fe16845e08341712c6f31a6c7f2cf28c786fe2b4d2e2020fd6fac"
    }
}


def run(argv,data=b"",status=0):
    env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":str(Path.cwd())}
    result=subprocess.run(argv,input=data,capture_output=True,timeout=60,env=env)
    if result.returncode!=status or (status and result.stdout):
        raise ValueError((str(argv[0]),result.returncode,result.stderr[:300]))
    return result.stdout


def prepare(root,seed,scalar,mutable,rollback):
    from objects import need,digest
    need(digest(seed.read_bytes()) in SEEDS,"seed")
    boot=root/"examples/hia_bootstrap"
    front=(boot/"assembly_core_frontend.hepta").read_bytes()
    need(digest(front)=="645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e","frontend")
    core=(boot/"core_admission.hepta").read_bytes()
    need(digest(core)=="24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3","admission")
    Path("core").write_bytes(core)
    def patched(path,patch,dest):
        run(["patch","--batch","--silent","--fuzz=0","-o",dest,path],patch.read_bytes())
        return Path(dest).read_bytes()
    tagged=patched("core",mutable/"offset.patch","tagged")
    suffix=tagged.split(b"\n",1)[1].replace(b"fn f0(",b"fn f76(",1)
    original=mutable/"mutable.hepta.inc"
    need(digest((rollback/"transaction.patch").read_bytes())==
         "4e8d304416b8bbef700bc5514c79d2812b890c3609c3aab11d49af5e885b5996","portable rollback")
    portable=patched(original,rollback/"transaction.patch","transaction.inc")
    need(digest(portable)=="6f07131853ddd96138857a5f81f5849b4e17b7e31508a996d950ef577337ca3b","transaction")
    direct=HERE/"mutable.hepta.inc"
    need(digest(direct.read_bytes())=="d1e789578a02b26b6bf3ead04ca98936b6880aa5cfaf21489b6ac77036cd7f56","mutable prefix")
    need(digest((HERE/"transaction.patch").read_bytes())=="e9c0b7f7c712f3971488d1a75f9742fee40af7446e7e11e23ee446633d555f48","rollback patch")
    for label,prefix in (("mutable",direct.read_bytes()),
                         ("rollback",patched(direct,HERE/"transaction.patch","rollback.inc"))):
        need(run([sys.executable,"-IB",HERE/"author.py",root,scalar,mutable,label])==prefix,"source "+label)
    images={}
    for label,raw,key in (
        ("frontend",front.replace(b" assembly_core_frontend\n",b" selfhost_exec\n",1),
         "f9168f18f9f78a233fec648178f4a9d151c4ee6f8a5b52514c19ebab46597078"),
        ("mutable",original.read_bytes()+suffix,"bf72178309bedcbf39cadd9d12deeadba2a034f117442fc77d04ed884ff911e2"),
        ("rollback",portable+suffix,"adbc39ed6baf3b57bb516e3a12591125880c669e73046bbd405c0d8079f4c6cb"),
    ):
        image=run([seed],raw)
        need(digest(image)==key,"stage "+label)
        Path(label).write_bytes(image)
        Path(label).chmod(0o500)
        images[label]=key
    return images


def extra(serial,program):
    """Use a real store together with successful high-bit u32 results."""
    from caller import SPAN
    from fixtures import expected
    from objects import need,digest
    from hepta.hia_agent_buffers import reference_observation
    for seed,answer in ((0x7fffff88,0x80000000),(0xffffff87,0xffffffff)):
        src,dst=b"\x01",b"\x77"
        args=(0,seed)
        name="mix_bytes"
        case=dict(function=name,arguments=[dict(bytes_hex=src.hex()),dict(bytes_hex=dst.hex()),*args])
        state=reference_observation(program,case,((name,65535),),steps=3_000_000,heap=4<<20)
        need(state["status"]=="returned" and state["values"][0]==answer and
             [b["sha256"] for b in state["buffers"]]==[digest(src),digest(b"x")] and
             expected(name,src,dst,args)==(answer,b"x"),"successful high bit with store")
        yield "high_result",(serial,SPAN,1,3*SPAN,1,0,seed,answer),src,dst,b"x"


def test_mode(build,mode,mutable):
    from caller import vm_cases,packets,signature,SPAN
    from fixtures import corpus,negatives
    from objects import digest,need
    import check,native,objects,model
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    tx=mode=="rollback"
    exe=build/("hia-win-"+mode)
    need(digest(exe.read_bytes())==COMMANDS[mode],"command")
    arities,functions,ledger,records,additional,items,changes={},{},[],[],[],[],[]
    tags=(b"x86_64g\n",b"linux64\n",b"android\n",b"macos13\n",b"ios16.0\n")
    for index,raw in enumerate(corpus()):
        program=assemble_program(raw)
        doc=program.as_dict()
        fn,=doc["functions"]
        name=fn["name"]
        v1=render_assembly(doc).encode()
        core=run(["./frontend"],raw)
        need(raw.startswith(b"hia-asm.v2 ") and json.loads(core)==doc and run(["./frontend"],v1)==core
             and program.sha256==assemble_program(v1).sha256,"source identity")
        need(name not in arities and fn["effects"]==["read","write","trap"],"effects")
        arities[name]=len(fn["params"])-2
        out=run([exe],raw)
        need(out==run([exe],v1),"v2/v1 object mismatch")
        code=objects.compare(run,fn,out,Path(f"flow{index}.obj"),tx)
        functions[name]=code
        ops=sorted({op["op"] for b in fn["blocks"] for op in b["ops"] if op["op"].startswith("buffer.")})
        targets={"x86_64-pc-windows-msvc":digest(out)}
        for target,tag in zip(check.TARGETS,tags,strict=True):
            obj=run(["./"+mode],tag+core)
            body=check.bind(obj,target,name)
            ledger.append([name,target,digest(raw),digest(v1),program.sha256,digest(obj),digest(body)])
            targets[target]=digest(obj)
            if target==check.X86:
                Path(f"sysv{index}.o").write_bytes(obj)
        cases=list(vm_cases(program,name))
        rows=list(packets(index,name,cases))
        for case,(src,dst,args,answer,after) in enumerate(cases):
            if answer=="bounds" and dst!=after:
                diff=[[i,a,b] for i,(a,b) in enumerate(zip(dst,after,strict=True)) if a!=b]
                changes.append(dict(name=name,case=case,input_size=len(src),output_size=len(dst),args=args,
                                    vm_pretrap_delta=diff,expected_external_delta=[] if tx else diff))
        if tx:
            rows=[("trap_rolled_back" if k=="trap_committed" else k,v,s,d,
                   d if k.startswith("trap") else a) for k,v,s,d,a in rows]
        records.extend(rows)
        if name=="mix_bytes":
            additional.extend(extra(index,program))
        for n,m in ((0x100000001,1),(1,0x100000001)):
            fields=(index,SPAN,n,3*SPAN,m,0,0,1<<32)
            additional.append(("high_length",fields,b"",b"",b""))
        items.append(dict(name=name,arity=arities[name],effects=fn["effects"],operations=ops,
                          raw=digest(raw),v1=digest(v1),core=digest(core),objects=targets,
                          win_text_sha256=digest(code),win_bytes=len(code),vm_cases=len(cases)))
    need(len(items)==11 and len(changes)==8 and len(additional)==24,"corpus cardinality")
    old=digest(json.dumps([ledger,signature(records)],separators=(",",":")).encode())
    need(old==BASELINES[mode],"published ledger")
    records.extend(additional)
    stamp=digest(json.dumps([items,signature(records)],sort_keys=True,separators=(",",":")).encode())
    image,link=objects.link(run,functions,tx)
    bins=native.build(run,mutable,functions,arities,mode)
    need(stamp==LEDGERS[mode],"object ledger")
    rejected=[]
    for label,data in negatives():
        run([exe],data,2)
        rejected.append(label)
    first=next(corpus())
    run([exe],run(["./frontend"],first),2)
    run([exe,"extra"],first,64)
    run([exe],b" "*1048577,3)
    rejected.extend(["bare_core","extra_argv","oversize"])
    controls=model.controls(functions,image,tx)
    local=model.check(tx)
    result=native.execute(bins,PINS[mode],records)
    return dict(command_sha256=COMMANDS[mode],baseline=old,ledger_sha256=stamp,link=link,fixtures=items,
                traps_after_writes=changes,execution=result,rejected=rejected,
                static_controls=controls,local_lemmas=local)


def verify(root,seed,build,scalar,mutable,rollback):
    sys.path[1:1]=[str(mutable),str(root)]
    from hashlib import sha256
    for file,key in MUTABLE.items():
        if sha256((mutable/file).read_bytes()).hexdigest()!=key:
            raise ValueError(file)
    from bounds import prove
    images=prepare(root,seed,scalar,mutable,rollback)
    modes={mode:test_mode(build,mode,mutable) for mode in COMMANDS}
    tools={cmd:run([cmd,"--version"]).decode().splitlines()[0]
           for cmd in ("clang-21","gcc","ld.lld-21","lld-link-21","llvm-readobj-21")}
    return dict(format="hia-win64-mutable.v1",tools=tools,stages=images,modes=modes,layout=prove())


if __name__=="__main__":
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if len(sys.argv) not in (4,7):
        raise SystemExit("usage: python -IB verify.py ROOT SEED BUILD [WIN64_SOURCE_DIR MUTABLE_DIR ROLLBACK_DIR]")
    paths=[Path(x).resolve(strict=True) for x in sys.argv[1:]]
    if len(paths)==3:
        paths+=[paths[0]/"experiments"/x for x in ("hia_win64_source","hia_portable_mutable","hia_portable_rollback")]
    cwd=Path.cwd()
    with TemporaryDirectory(dir=cwd) as tmp:
        try:
            os.chdir(tmp)
            report=verify(*paths)
        finally:
            os.chdir(cwd)
    print(json.dumps(report,indent=2,sort_keys=True))
