# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Known memory exercises only. Check all compiler output before execution."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from oracle import check,model

BASE="""hia-asm.v1 hepta.hia.program.v9 memTest
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
"""
CAP=1<<20
# The Linux AArch64 CLI initializes output to A5 and workspace to zero.
PAD=b'\xa5'
DATA=bytes((i*137+5)%256 for i in range(97))
U=(1<<64)-1


def lit(i,n,ty="usize"):
    return '  v%d:%s = const() {"value":%d}\n'%(i,ty,n)


def finish(text,n):
    return (text+lit(30,n,"u32")+"  ret(v30)\nend\n").encode()


def fits(base,n,limit):
    return base+n<=limit


def examples():
    def source(a,b,n):
        return BASE+lit(4,a)+lit(5,b)+lit(6,n)
    spans=[(1,3,n) for n in (0,1,2,7,8,9,15,16,17,31,32,63,64,65,94,95)]
    spans+=[(0,0,len(DATA)),(CAP,97,0),(CAP-8,3,8),(CAP-7,3,8),
            (CAP+1,0,0),(5,98,0),(0,0,U),(U,1,2),(1,U,2),(CAP,97,1)]
    for a,b,n in spans:
        text=source(a,b,n)+"  _ = buffer.copy_range(v1,v0,v4,v5,v6)\n"
        ok=fits(a,n,CAP) and fits(b,n,len(DATA))
        out=bytearray(PAD*CAP)
        if ok:
            out[a:a+n]=DATA[b:b+n]
        size=min(CAP,max(97,a+n)) if ok else 1
        yield "copy",finish(text,size),out[:size] if ok else None
    init="  _ = buffer.copy_range(v1,v0,v3,v3,v7)\n"
    spans=[(a,b,n) for a,b in ((1,0),(0,1),(9,9),(21,8),(7,29)) for n in (0,1,7,8,9,33,65)]
    spans+=[(CAP,CAP,0),(CAP,0,1),(0,CAP,1),(U,0,0),(0,U,0),(1,2,U)]
    for a,b,n in spans:
        text=source(a,b,n)+lit(7,len(DATA))+init
        text+="  _ = buffer.move_within(v1,v4,v5,v6)\n"
        ok=fits(a,n,CAP) and fits(b,n,CAP)
        out=bytearray(DATA)
        if ok:
            out[a:a+n]=DATA[b:b+n]
        yield "move",finish(text,len(DATA)),out if ok else None
    for a,b in ((3,0),(1,5),(5,89),(3,90),(0,U),(U,3),(CAP-7,0),(CAP-8,0)):
        for store,load in (("le","be"),("be","le"),("be","be")):
            text=source(a,b,0)
            text+=f"  v3518:u64 = buffer.load.u64.{load}(v0,v5)\n"
            text+=f"  _ = buffer.store.u64.{store}(v1,v4,v3518)\n"
            ok=fits(a,8,CAP) and fits(b,8,len(DATA))
            word=DATA[b:b+8]
            size=a+8 if ok else 1
            expected=PAD*a+(word if store==load else word[::-1]) if ok else None
            yield "word",finish(text,size),expected
    for a,b,n in ((0,5,27),(8,3,9),(CAP-8,0,8),(CAP-8,0,9),(0,CAP,0),(0,CAP,1)):
        text=source(a,b,n)+lit(7,len(DATA))+lit(8,123,"u64")+init.replace("v1","v2")
        text+="""  v3519:readbuf = borrow.read(v2)
  _ = buffer.copy_range(v1,v3519,v4,v5,v6)
  _ = loan.end(v3519)
  _ = buffer.store.u64.be(v2,v3,v8)
"""
        ok=fits(a,n,CAP) and fits(b,n,CAP)
        size=max(a+n,1) if ok else 1
        out=bytearray(PAD*size)
        if ok:
            out[a:a+n]=DATA[b:b+n]
        yield "loan",finish(text,size),out if ok else None


def machine(raw,expect):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine,_Owner,_View,HIAProgramTrap
    core=assemble_program(raw)
    vm=_Machine(core,1000,CAP,None,128)
    buf=[bytearray(DATA),bytearray(PAD*CAP),bytearray(CAP)]
    args=[_View(_Owner(-i-1,b),i!=0) for i,b in enumerate(buf)]
    try:
        n,=vm.invoke(vm.functions["f0"],args)
    except HIAProgramTrap as trap:
        check(expect is None and trap.code=="bounds",trap)
        return
    check(expect is not None and n==len(expect) and buf[1][:n]==expect and buf[0]==DATA,"VM")
    state=vm.resources()
    check(state["loans_started"]==state["loans_ended"],"live loan")


def main(root,tool):
    product=model(root)
    from census import argv,run,digest
    check(digest(tool.read_bytes())=="faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa","tool")
    counts=Counter()
    with TemporaryDirectory() as folder:
        exe=Path(folder)/"sample"
        for i,(tag,raw,expect) in enumerate(examples()):
            machine(raw,expect)
            image,body=product(raw)
            actual=run(tool,raw)
            check(actual==image,(i,tag,"image"))
            exe.write_bytes(actual)
            exe.chmod(0o700)
            result=subprocess.run(argv(exe),input=DATA,capture_output=True,timeout=10,
                                  env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
            status=0 if expect is not None else 86
            check(not result.stderr and result.returncode==status and result.stdout==(expect or b""),
                  (i,tag,result.returncode,len(result.stdout),status,len(expect or b"")))
            counts[tag,status]+=1
            print(json.dumps(dict(case=i,category=tag,source=digest(raw),image=digest(actual),
                                  status=status,stdout=digest(result.stdout),size=len(result.stdout)),
                             sort_keys=True,separators=(",",":")),flush=True)
    print(sorted(counts.items()),file=sys.stderr)


if __name__=="__main__":
    main(*(Path(v).resolve(strict=True) for v in sys.argv[1:]))
