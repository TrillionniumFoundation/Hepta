"""Test the expanded records through a public scalar entry point."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fields
import json
from fields import need,verify_program,digest,encode,unpack,row,invoke,FIRST,SECOND
from specialize import build,transform,EDITOR,PLAN,PLAN_CORE,UPDATED,HERE
from hepta.hia_program_runtime import execute_program
from tempfile import TemporaryDirectory
import ctypes
import subprocess
import os
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

REFERENCE = "bd4e4d2958dfd1807f4110648363df9812918ba586eead7054a39091a8813236"
KINDS = ("readbuf","mutbuf")
SAMPLES = [(0,0),(1,255),(2,127),(7,1),(64,32),(255,254),(1024,128),(65535,42)]


def entry(i,permission):
    doc=fields.source(i,permission)
    typ=doc["types"]
    packs,remaining=divmod(i,64)
    ops=[]
    def emit(op,args,out=None,**attrs):
        ops.append(dict(op=op,args=args,attrs=attrs,out=out or []))
    emit("buffer.new",["n"],[row("owner","buffer")])
    emit("borrow."+permission[:-3],["owner"],[row("viewpoint",permission)])
    if packs:
        emit("record.make",["pad"]*64,[row("fill","Pack")])
    emit("record.make",["pad"]*remaining+["viewpoint"],[row("tail_val","Tail")])
    emit("record.make",["fill"]*packs+["tail_val"],[row("holder","Container")])
    emit("call",["holder"],[row("returned",permission)],function="view")
    emit("buffer.len",["returned"],[row("size","usize")])
    emit("loan.end",["returned"])
    ops.append(unpack("holder",typ[-1]["fields"]))
    ops.append(unpack("tail",typ[-2]["fields"]))
    emit("loan.end",["chosen"])
    emit("owner.drop",["owner"])
    params=[row("n","usize"),row("pad","u8")]
    block=dict(id="start",params=params,ops=ops,term=dict(op="ret",values=["size"]))
    doc["functions"].append(dict(name="view_size",params=params,returns=["usize"],
        effects=["alloc","read","write","trap"],entry="start",blocks=[block]))
    return encode(doc)



def load(td,compiler):
    code,image=invoke(compiler,SECOND+entry(0,"readbuf"))
    need(code==0 and digest(image)==REFERENCE,"original single loan reference")
    obj=td/"size.o"
    lib=td/"size.so"
    obj.write_bytes(image)
    subprocess.run(["/usr/bin/ld","-shared","-z","now","-z","noexecstack","-o",lib,obj],
                   cwd=td,env={"PATH":"/usr/bin:/bin"},check=True,timeout=30)
    binding=ctypes.CDLL(str(lib))
    need(not hasattr(binding,"view"),"private projection")
    run=binding.view_size
    run.argtypes=[ctypes.c_size_t,ctypes.c_uint8]
    run.restype=ctypes.c_size_t
    return run,image


def evaluate(compiler,editor,target_code):
    invoke_size,ref_image=target_code
    def check(pair):
        index,kind=pair
        raw=entry(index,kind)
        program=verify_program(raw)
        status,core=invoke(compiler,FIRST+raw)
        need(status==0 and program.as_dict()==json.loads(core),"full expanded Core")
        previous,direct=invoke(compiler,SECOND+raw)
        need((index<16 and previous==0) or (index>=16 and previous==2),"direct arity boundary")
        if index==0:
            updated,body,request=program,core,b""
        else:
            updated,body,request=transform(editor,core,"view")
        rc,product=invoke(compiler,body)
        need(not rc and product==ref_image,"identical to reference object")
        results=[]
        for size,pad in SAMPLES:
            before=execute_program(program,"view_size",[size,pad])
            after=execute_program(updated,"view_size",[size,pad])
            value=invoke_size(size,pad)
            need(before["status"]==after["status"]=="returned" and value==size
                 and list(before["values"])==list(after["values"])==[size],"semantic result")
            results.append(value)
        return [kind,index,digest(raw),digest(core),previous,digest(direct),digest(request),
                digest(body),digest(product),digest(encode(results)),len(core),len(body)]
    return check


def main(out,smoke=False):
    compiler=out/"second/compiler"
    slots=[0,1,15,16,311,312,511] if smoke else list(range(512))
    with TemporaryDirectory() as name:
        td=Path(name)
        editor=td/"editor"
        build(compiler,editor)
        check=evaluate(compiler,editor,load(td,compiler))
        with ThreadPoolExecutor(max_workers=2) as pool:
            rows=list(pool.map(check,[(i,k) for k in KINDS for i in slots]))
        need(digest(editor.read_bytes())==EDITOR and digest(compiler.read_bytes())==UPDATED,
             "tool identities")
    by_kind={}
    for k in KINDS:
        chosen=[r for r in rows if r[0]==k]
        changed=[r[1] for r in chosen if r[4]!=0]
        need([r[1] for r in chosen]==slots and changed==[i for i in slots if i>=16],"slot matrix")
        by_kind[k]=dict(cases=len(chosen),newly_emitted=len(changed),first=changed[0],last=chosen[-1],
                        ordered=digest(encode(chosen)))
    return dict(schema="hepta.hia.private-loan-projection.v1",compiler=UPDATED,plan=PLAN,
                plan_core=PLAN_CORE,editor=EDITOR,reference_object=REFERENCE,
                driver=digest(Path(__file__).read_bytes()),
                launcher=digest((HERE/"specialize.py").read_bytes()),
                by_kind=by_kind,smoke=smoke,invocations=len(rows)*len(SAMPLES),
                interpreter_calls=2*len(rows)*len(SAMPLES),cases=len(rows),samples=SAMPLES,
                edits=len(rows)-2,unique_native_objects=1,production_changed=False)


if __name__=="__main__":
    with patch.dict(os.environ,{"PATH":"/usr/bin:/bin"},clear=True):
        report=main(Path(sys.argv[1]).resolve(strict=True),sys.argv[2:]==["--smoke"])
    print(json.dumps(report,indent=2,sort_keys=True))
