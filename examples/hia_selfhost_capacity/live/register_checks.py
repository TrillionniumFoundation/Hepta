"""Run a fixed grouped-source chain, typed controls and every u8 input pair."""
from pathlib import Path
from tempfile import TemporaryDirectory
import ctypes
import json
import operator
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import grouped
from registers import prepare, emit, build, encode, need, digest, check
from register_runs import closed, rotating, op, body, loaded, test, WORDS
from runs import execute_program, oracle, samples


OPS = {"int.add.wrap":operator.add, "int.sub.wrap":operator.sub,
       "int.mul.wrap":operator.mul, "bit.and":operator.and_,
       "bit.or":operator.or_, "bit.xor":operator.xor}


def single(word,kind,inputs=("arg0","arg1"),result="value"):
    return closed([op(kind,list(inputs),"value",word)],2,result,word)


def grouped_example(compiler,emitter,folder):
    source = (HERE/"grouped.v4.fixture").read_bytes()
    need(digest(source)=="27e5a109f5a39ba9a95be9dc59211fb3cba68de84a53ed59c1123322dcac65d9",
         "record fixture")
    editor = folder/"editor"
    grouped.build(compiler,editor)
    original,target,raw,baseline,edit = grouped.transform(compiler,editor,source,"combine")
    source_core,new,report = emit(emitter,raw)
    need(source_core.sha256==target.sha256 and
         report["proof"]["trace"]==edit["proof"]["trace"],"proof composition")
    expected = body(new)
    f, = target.as_dict()["functions"]
    value = loaded(folder,new,f,"u64")
    need(ctypes.string_at(value,len(expected))==expected,"loaded grouped")
    for a,b in samples(64):
        result = oracle(124,64,a,b,1,False)
        need(value(a,b)==result,"grouped machine value")
        for entry in (original,target):
            got = execute_program(entry,"reduce_inputs",[a,b])
            need(got["status"]=="returned" and list(got["values"])==[result],"grouped interpreter")
    need(ctypes.string_at(value,len(expected))==expected,"grouped after calls")
    return dict(edit=edit,emission=report,old_text=len(body(baseline)),native=8,interpreted=16)


def exhaustive(emitter):
    rows = []
    for name,fn in OPS.items():
        raw = single("u8",name)
        program,blob,data = emit(emitter,raw)
        f, = program.as_dict()["functions"]
        expected = body(blob)
        with TemporaryDirectory() as temp:
            value = loaded(Path(temp),blob,f,"u8")
            need(ctypes.string_at(value,len(expected))==expected,"loaded u8")
            values = bytearray()
            for x in range(256):
                for y in range(256):
                    result = value(x,y)
                    need(result==fn(x,y)&255,"exhaustive u8 pairs")
                    values.append(result)
            need(ctypes.string_at(value,len(expected))==expected,"u8 text after calls")
        rows.append([name,digest(blob),len(values),digest(values)])
    return rows


def different_source(emitter):
    rejected = []
    for word in WORDS:
        src = single(word,"int.sub.wrap")
        program,image,receipt = emit(emitter,src)
        for label,raw in (("arguments",single(word,"int.sub.wrap",("arg1","arg0"))),
                          ("operation",single(word,"int.add.wrap")),
                          ("result",single(word,"int.sub.wrap",result="arg0")),
                          ("symbol",src.replace(b'"calculate"',b'"another"'))):
            changed,_,wire = prepare(raw)
            need(program.sha256!=changed.sha256,"different Core")
            try:
                check(changed.as_dict(),image)
            except ValueError as e:
                need(str(e)==("ELF contents" if label=="symbol" else "machine trace"),label)
                rejected.append([word,label,str(e)])
            else:
                raise ValueError("unrelated trace")
    return rejected


def cli(compiler,core,reference):
    rows = []
    for label,payload,rc in (("ok",core,0),("input-kind",(HERE/"grouped.v4.fixture").read_bytes(),2),
                             ("pressure",rotating(6,"u64",0,10,11),2)):
        run = sp.run([sys.executable,"-IB",HERE/"registers.py",compiler,"--format","object"],
                     input=payload,capture_output=True,timeout=240)
        need(run.returncode==rc and bool(run.stderr)==bool(rc) and
             run.stdout==(b"" if rc else reference),"command "+label)
        rows.append([label,rc,len(run.stdout)])
    return rows


def run(compiler):
    with TemporaryDirectory() as temp:
        folder = Path(temp).resolve()
        emitter = folder/"registers"
        build(compiler,emitter)
        early = []
        for word in WORDS:
            for result in ("arg0","arg1"):
                raw = single(word,"int.add.wrap",result=result)
                early.append(test(compiler,emitter,raw))
        raw = single("u32","int.sub.wrap")
        _,obj,_ = emit(emitter,raw)
        return dict(schema="hepta.hia.register-checks.v1",
                    driver=digest(Path(__file__).read_bytes()),commands=cli(compiler,raw,obj),
                    grouped=grouped_example(compiler,emitter,folder),
                    early_results=dict(cases=len(early),native=8*len(early),ordered=digest(encode(early))),
                    exhaustive=exhaustive(emitter),mismatch=different_source(emitter))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
