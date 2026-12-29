"""Check the standalone sharing CLI, final bindings, and graph certificate."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from share import verify_program, transform, prove, build, invoke, digest, encode
from inline import PURE, WORDS, order, need
from cases import op, function, example, row
from runs import samples, link, execute_program


def source(typ,kind):
    # Duplicate expression at a different depth via two prior aliases.
    ops = [op(kind,["x","y"],"v10",typ),
           op(kind,["y","x"],"v100",typ),
           op(kind,["x","y"],"v1",typ),
           op("int.sub.wrap",["v10","v100"],"reused",typ),
           op("int.sub.wrap",["v1","v100"],"alias",typ),
           op("bit.xor",["alias","v1"],"first",typ),
           op("bit.xor",["reused","v10"],"answer",typ)]
    fun = function("reduce_inputs",[row("x",typ),row("y",typ)],ops,"answer",typ)
    return dict(module="test_sharing",schema="hepta.hia.program.v8",
                exports=["reduce_inputs"],functions=[fun])


def rejected(old,new):
    program = verify_program(encode(new)).as_dict()
    try:
        prove(old,program)
    except ValueError as exc:
        need("unequal expression graphs" in str(exc),"wrong refusal")
        return
    raise ValueError("incorrect proof")


def run(compiler):
    def cmd(raw,mode,ok=True,helper=False):
        args = [sys.executable,"-IB",HERE/"share.py",compiler,"--format",mode]
        if helper:
            args += ["--helper","combine"]
        ret = subprocess.run(args,input=raw,capture_output=True,timeout=180)
        need(ret.returncode==(0 if ok else 2) and bool(ret.stdout)==ok and bool(ret.stderr)!=ok,
             ("CLI response",ret.returncode,ret.stderr[:180]))
        return ret.stdout

    rows = []
    with TemporaryDirectory() as tmp:
        editor = Path(tmp)/"share"
        build(compiler,editor)
        for typ,bits in WORDS.items():
            for kind in sorted(PURE):
                obj = source(typ,kind)
                raw = encode(obj)
                old,new,core,image,receipt = transform(compiler,editor,raw)
                expected_ops = new.as_dict()["functions"][0]["blocks"][0]
                need(expected_ops["term"]["values"]==["first"] and
                     expected_ops["ops"][1]["args"]==["y","x"] and
                     receipt["proof"]["eliminated"]==3,"ordered operands and return")
                for mutation in ("operator","first","return"):
                    altered = new.as_dict()
                    b = altered["functions"][0]["blocks"][0]
                    if mutation=="operator":
                        b["ops"][2]["op"] = "int.add.wrap"
                    elif mutation=="first":
                        b["ops"][0]["args"].reverse()
                    else:
                        b["term"]["values"] = ["v100"]
                    rejected(old.as_dict(),altered)
                with TemporaryDirectory() as folder:
                    fn = link(Path(folder),image,typ)
                    vals = []
                    for x,y in samples(bits):
                        left = execute_program(old,"reduce_inputs",[x,y])
                        right = execute_program(new,"reduce_inputs",[x,y])
                        value = fn(x,y)
                        need(left["status"]==right["status"]=="returned" and
                             list(left["values"])==list(right["values"])==[value],"value")
                        vals.append(value)
                rows.append([typ,kind,receipt["proof"],digest(image),vals])
        need(cmd(raw,"object")==image and cmd(raw,"core")==core and
             json.loads(cmd(raw,"receipt"))==receipt,"CLI products")
        cmd(example(17,"u64",False),"core",False)
        cmd(example(17,"u64",True),"object",False)
        pair = example(17,"u64",False,3)
        receipt = json.loads(cmd(pair,"receipt",True,True))
        need(receipt["proof"]["eliminated"]==16,"two-stage request")
        bad = source("u8","bit.and")
        node = bad["functions"][0]["blocks"][0]
        node["ops"][0]["op"] = "int.add.checked"
        bad["functions"][0]["effects"] = ["trap"]
        verify_program(encode(bad))
        cmd(encode(bad),"object",False)
        # A return can select a leaf. Do not eliminate its computations
        # based on liveness. They remain distinct in the proof.
        leaf = source("u32","bit.or")
        leaf["functions"][0]["blocks"][0]["term"]["values"] = ["y"]
        result = transform(compiler,editor,encode(leaf))
        need(result[1].as_dict()["functions"][0]["blocks"][0]["term"]["values"]==["y"],
             "leaf return")
    return dict(schema="hepta.hia.share-checks.v1",driver=digest(Path(__file__).read_bytes()),
                rows=len(rows),graphs_declined=len(rows)*3,cli_ok=4,cli_refused=3,
                native=8*len(rows),interpreter=16*len(rows),ordered=digest(encode(rows)),
                opcodes=sorted(PURE),leaf_return=True)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
