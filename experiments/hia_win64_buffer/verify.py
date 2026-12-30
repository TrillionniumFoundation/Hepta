# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only fixed scalar-buffer fixtures, never a caller-provided program or binary."""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

BUFFER={
    "author.py":"af34f9ff5209ff3da26999563b1b6bde3c421c26806bcd1330560fb322993326",
    "bounds.py":"c1c194793b847c5a84ca1013bc6a857c5f5d0d73bba5abf3877c295b27f62e59",
    "buffer.hepta.inc":"08d1f93eb55cb391a481b17ef432dbfbbd63738784953927e470550166dfd233",
    "caller.py":"fe447d0c69cef10d9f64808df4ab9589787688f41307e3174ec233b3844197e3",
    "check.py":"035866ea39a9a25768e40ea543c251f747981ceac6f856d9e7c5365ac0f4946c",
    "fixtures.py":"a545495143979d93624af7ba1ed2152394349f113b2ec27b25a12f48cb7f6b44",
    "offset.patch":"134dbdc1e4c6fdc314abd2e6d94e46fe0f956292a89f9333e552fa2e2c091b2b",
    "oracle.py":"944b157dce51f186f0b22936b922e9bbd723aadf1e541d6c9b8c9b9ea7c5bfff",
    "start.S":"f7a97ac9c647d54e99498e5b0bed5b244c4c36c84dc400a65a978f94783c754d",
}
SEEDS={
    "e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9",
    "4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2",
    "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e",
    "21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc",
}
COMMAND="acf5e9352de9f2e535d4bfdd1aa05e5654d450c29690c4330e22b283539fa80c"
LEDGER="e38749441028a576f3e25cd476f694fd531467c67588210f25a7e26d328fae35"


def run(argv,data=b"",status=0):
    env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":str(Path.cwd())}
    result=subprocess.run(argv,input=data,capture_output=True,timeout=60,env=env)
    if result.returncode!=status or (status and result.stdout):
        raise ValueError((str(argv[0]),result.returncode,result.stderr[:300]))
    return result.stdout


def prepare(root,seed,scalar,buffer):
    from objects import need,digest
    need(digest(seed.read_bytes()) in SEEDS,"seed")
    src=(HERE/"assemble.hepta").read_bytes()
    need(digest(src)=="0d19c073dae4a8928008bff73740ca7b0f7ae5a124330eb80067b81efcbc2351","backend")
    need(run([sys.executable,"-IB",HERE/"author.py",root,scalar,buffer])==src,"source reproduction")
    boot=root/"examples/hia_bootstrap"
    front=(boot/"assembly_core_frontend.hepta").read_bytes()
    need(digest(front)=="645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e","frontend")
    front=front.replace(b" assembly_core_frontend\n",b" selfhost_exec\n",1)
    core=(boot/"core_admission.hepta").read_bytes()
    need(digest(core)=="24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3","admission")
    Path("core").write_bytes(core)
    run(["patch","--batch","--silent","--fuzz=0","-o","tagged","core"],(buffer/"offset.patch").read_bytes())
    suffix=Path("tagged").read_bytes().split(b"\n",1)[1].replace(b"fn f0(",b"fn f76(",1)
    portable=(buffer/"buffer.hepta.inc").read_bytes()+suffix
    need(digest(portable)=="00c7add255e2c50b1e8e925ad7ea9cafa10ca6e3ed7cc18003d95ebe482ec6b3","portable source")
    result={}
    for label,raw,expected in (
        ("frontend",front,"f9168f18f9f78a233fec648178f4a9d151c4ee6f8a5b52514c19ebab46597078"),
        ("portable",portable,"adc1901dda3647357bf86e1631e56cccb0b538407ee738d545d83bc554198408"),
        ("win",src,"97359de964b4fa4c53607af16b69eb0b82099c413dde157da5305dbba18e23c3"),
    ):
        image=run([seed],raw)
        need(digest(image)==expected,label)
        if label=="win":
            need(run([seed],raw.replace(b"hia-asm.v1",b"hia-asm.v2",1))==image,"backend v2")
        Path(label).write_bytes(image)
        Path(label).chmod(0o500)
        result[label]=expected
    return result


def verify(root,seed,command,scalar,buffer):
    sys.path[1:1]=[str(buffer),str(root)]
    from hashlib import sha256
    for file,key in BUFFER.items():
        if sha256((buffer/file).read_bytes()).hexdigest()!=key:
            raise ValueError(file)
    import objects,native,model
    from bounds import prove
    from objects import need,digest
    from fixtures import corpus,negatives
    from caller import vm_cases
    from check import bind,elf,X86,ARM,ANDROID,MAC,IOS
    from oracle import assembly
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    need(digest(command.read_bytes())==COMMAND,"command")
    stages=prepare(root,seed,scalar,buffer)
    rows,functions,arities,ledger,records=[],{},{},[],[]
    tags={X86:b"x86_64g\n",ARM:b"linux64\n",ANDROID:b"android\n",MAC:b"macos13\n",IOS:b"ios16.0\n"}
    for index,raw in enumerate(corpus(root)):
        program=assemble_program(raw)
        doc=program.as_dict()
        fn,=doc["functions"]
        name=fn["name"]
        need(name not in functions,"duplicate export")
        v1=render_assembly(doc).encode()
        core=run(["./frontend"],raw)
        need(raw.startswith(b"hia-asm.v2 ") and json.loads(core)==doc and
             run(["./frontend"],v1)==core and assemble_program(v1).sha256==program.sha256,"Core")
        obj=run([command],raw)
        need(obj==run([command],v1)==run(["./win"],core),"source identity")
        code=objects.compare(run,fn,obj,Path(f"flow{index}.obj"))
        functions[name]=code
        arities[name]=len(fn["params"])-1
        targets={"x86_64-pc-windows-msvc":digest(obj)}
        ref={}
        run(["as","--64","-o","ref.o","-"],assembly(fn,False))
        ref[X86]=elf(Path("ref.o").read_bytes(),62)
        run(["clang-21","--target="+ARM,"-x","assembler","-c","-","-o","ref.o"],assembly(fn,True))
        ref[ARM]=elf(Path("ref.o").read_bytes(),183)
        for target,tag in tags.items():
            product=run(["./portable"],tag+core)
            need(bind(product,target,name)==ref[X86 if target==X86 else ARM],"portable "+target)
            targets[target]=digest(product)
            if target in (X86,ARM):
                prefix="sysv" if target==X86 else "arm"
                Path(f"{prefix}{index}.o").write_bytes(product)
        ledger.append([name,digest(raw),digest(obj),targets[X86]])
        rows.append(dict(name=name,arity=arities[name],win_bytes=len(code),sysv_bytes=len(ref[X86]),
                         v2=digest(raw),v1=digest(v1),core=digest(core),objects=targets))
    need(len(rows)==12 and digest(json.dumps(ledger,separators=(",",":")).encode())==LEDGER,"object ledger")
    for raw in corpus(root):
        program=assemble_program(raw)
        name=program.as_dict()["functions"][0]["name"]
        records.extend(vm_cases(program,name))
    image,link=objects.link(run,functions)
    rejected=[]
    for label,data in negatives():
        run([command],data,2)
        rejected.append(label)
    first=next(corpus(root))
    run([command],run(["./frontend"],first),2)
    run([command,"extra"],first,64)
    run([command],b" "*1048577,3)
    rejected.extend(["bare_core","extra_argv","oversize"])
    calls,bins=native.build(run,buffer,functions,arities,records)
    pins={
        "arm": "65a7280a6306b8b20b450e0de6cfd827c0edf92c9670604331c86ff15db1ce53",
        "sysv": "bc1afa0fde3b5b4b87f8552f7ea23a05d471b4aa96dea6e73b14e005898e70ee",
        "win-clang": "054b10e7babdc0911a67997ed63008d59f829c96355bee38d37c68a4b1769d52",
        "win-gcc": "b82343772ed822a8de43f043092ab197a9e651057d97d6c7e741e5bdb263947b"
}
    model_checks={name:model.inspect(code,arities[name]) for name,code in functions.items()}
    controls=model.controls(functions,arities,image)
    local=model.logic()
    inherited=prove()
    execution=native.execute(run,bins,calls,pins)
    tools={cmd:run([cmd,"--version"]).decode().splitlines()[0]
           for cmd in ("clang-21","gcc","ld.lld-21","lld-link-21","llvm-readobj-21","qemu-aarch64")}
    return dict(format="hia-win64-buffer.v1",command_sha256=COMMAND,stages=stages,programs=len(rows),
                object_ledger_sha256=LEDGER,rejected=rejected,items=rows,link=link,tools=tools,
                snapshot_ledger_sha256=digest(json.dumps(records,separators=(",",":")).encode()),
                win_shape=model_checks,win_conditions=local,layout_checks=inherited,static_controls=controls,
                vm_snapshots=len(records),traps=calls["traps"],execution=execution)


if __name__=="__main__":
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if len(sys.argv) not in (4,6):
        raise SystemExit("usage: python -IB verify.py ROOT SEED COMMAND [WIN64_SOURCE_DIR PORTABLE_BUFFER_DIR]")
    paths=[Path(x).resolve(strict=True) for x in sys.argv[1:]]
    if len(paths)==3:
        paths+=[paths[0]/"experiments/hia_win64_source",paths[0]/"experiments/hia_portable_buffer"]
    cwd=Path.cwd()
    with TemporaryDirectory(dir=cwd) as tmp:
        try:
            os.chdir(tmp)
            report=verify(*paths)
        finally:
            os.chdir(cwd)
    print(json.dumps(report,indent=2,sort_keys=True))
