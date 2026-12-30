# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recompute a kernel theorem over instruction words extracted from the proposed object."""
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import iter_unpack
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
MODEL = "091a697ef29e3a69668df017f1da351f3c337238d204b799ef85b94f97dfb518"
READER = "5fd7faad554355d19873288c98b9fa0f0f2d26c210eadb51c2e8c41df5a7db2f"
AXIOMS = "[propext, Quot.sound]"
HEADER = """import Frame
open RegFrame
set_option maxRecDepth 6000
set_option maxHeartbeats 12000000
"""


def need(ok):
    if not ok:
        raise ValueError("frame certificate")


def sha(raw):
    return sha256(raw).hexdigest()


def pin(path,digest):
    raw = path.read_bytes()
    need(not path.is_symlink() and sha(raw)==digest)
    return raw


def statement(n,text,index=0,negative=False):
    need(type(n) is int and type(index) is int and index>=0 and 0<=n<8)
    need(isinstance(text,bytes) and len(text)<=1032)
    words = ",".join(hex(w) for w, in iter_unpack("<I",text))
    args = f"{n} [{words}]"
    if negative:
        return f"example : accept {args} = false := by decide +kernel\n"
    return (f"theorem body{index} : contract {args} := sound (by decide +kernel)\n"
            f"#print axioms body{index}\n")


def invoke(lean,work,args):
    p = subprocess.run([lean,"-s","64000",*args],cwd=work,capture_output=True,timeout=150,
                       env=dict(LEAN_PATH=str(work),LC_ALL="C",PATH="/usr/bin:/bin"))
    if p.returncode or p.stderr:
        raise ValueError((p.returncode,p.stderr[:400],p.stdout[:400]))
    return p.stdout


def axiom_report(name):
    return f"'{name}' depends on axioms: {AXIOMS}\n".encode()


def prove(lean,data,count):
    need(0<count<=256)
    with TemporaryDirectory() as folder:
        work = Path(folder)
        (work/"Frame.lean").write_bytes(pin(HERE/"Frame.lean",MODEL))
        need(invoke(lean,work,["-o","Frame.olean","Frame.lean"])==axiom_report("RegFrame.sound"))
        (work/"Replay.lean").write_bytes(data)
        report = invoke(lean,work,["Replay.lean"])
        need(report==b"".join(axiom_report("body"+str(i)) for i in range(count)))
        return dict(model=MODEL,replay=sha(data),report=sha(report),axioms=AXIOMS,
                    theorems=count,property="a64.leaf.frame_and_result_dependence.v1")


def inspect(kit,index,plan,obj):
    pin(kit/"leaf.py",READER)
    sys.path.insert(0,str(kit))
    import leaf
    need(type(index) is int and 0<=index<5 and Path(leaf.__file__).resolve()==kit/"leaf.py")
    name,n,off,text,_ = leaf.inspect(obj,index,plan)
    need(text==obj[off:off+len(text)])
    return n,text,dict(target=leaf.TARGETS[index],export=name,arity=n,offset=off,words=len(text)//4,
                       object=sha(obj),text=sha(text),plan=sha(plan.encode("ascii")),reader=READER)


def certificate(lean,kit,index,plan,obj):
    n,text,metadata = inspect(kit,index,plan,obj)
    data = (HEADER+statement(n,text)).encode("ascii")
    return dict(**metadata,**prove(lean,data,1),artifact_execution=False,source_equivalence=False)


if __name__=="__main__":
    if len(sys.argv)!=6 or not sys.flags.isolated:
        raise SystemExit("python3 -ISB certify.py LEAN KIT TARGET_INDEX PLAN OBJECT")
    lean,kit,plan,obj = [Path(sys.argv[i]).resolve(strict=True) for i in (1,2,4,5)]
    need(plan.stat().st_size<=4096 and obj.stat().st_size<=65536)
    result = certificate(lean,kit,int(sys.argv[3]),plan.read_bytes().decode("ascii"),obj.read_bytes())
    print(json.dumps(result,sort_keys=True,indent=2))
