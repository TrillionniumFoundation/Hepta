"""Command checks for the grouped record specialization."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from grouped import build, transform, source, digest, encode, packed, need, invoke
from cases import example
from fields import FIRST, SECOND, verify_program


def check(compiler):
    def cli(raw, mode, ok=True):
        result = subprocess.run([sys.executable,"-IB",HERE/"grouped.py",compiler,
                                "--format",mode,"--helper","combine"],
                                input=raw,capture_output=True,cwd=Path.cwd(),timeout=120)
        need(result.returncode==(0 if ok else 2) and bool(result.stdout)==ok and
             bool(result.stderr)!=ok, ("CLI",mode,ok,result.returncode,result.stderr[:200]))
        return result.stdout
    successes = []
    errors = []
    with TemporaryDirectory() as folder:
        ed = Path(folder)/"editor"
        build(compiler,ed)
        fixture = (HERE/"grouped.v4.fixture").read_bytes()
        need(fixture==packed(json.loads(example(124))),"ordered source")
        for prefix in (FIRST,SECOND):
            need(invoke(compiler,prefix+fixture)==(2,b""),"existing refusal")
        for w,t,distinct in ((124,"u64",False),(512,"u64",True),(512,"u8",True)):
            raw = fixture if w==124 else example(w,t,True,1,distinct)
            p,q,body,product,receipt = transform(compiler,ed,raw,"combine")
            need(cli(raw,"core")==body and cli(raw,"object")==product and
                 json.loads(cli(raw,"receipt"))==receipt,"CLI consistency")
            if w==124:
                need(invoke(ed,raw)==(0,body),"direct editor")
            successes.append(receipt)
        # Swap two independent record operations without changing the use
        # of their distinct SSA results. These are legal but out of scope.
        for role in ("pack","unpack"):
            bad = json.loads(fixture)
            ops = bad["functions"][int(role=="pack")]["blocks"][0]["ops"]
            ops[0],ops[1] = ops[1],ops[0]
            altered = encode(bad)
            verify_program(altered)
            cli(altered,"object",False)
            errors.append([role,digest(altered)])
        for name,data in (("multiple",example(17,"u64",True,2)),
                          ("primitive",example(17,"u64",False)),
                          ("collision",fixture.replace(b'"x"',b'"ia_r1"'))):
            verify_program(data)
            cli(data,"object",False)
            errors.append([name,digest(data)])
        # Distinct post-call arithmetic, with a known value already
        # computed by the caller feeding the last result.
        new = json.loads(fixture)
        b = new["functions"][1]["blocks"][0]
        b["ops"].append(dict(op="bit.xor",args=["v0","x"],attrs={},
                             out=[{"name":"answer","type":"u64"}]))
        b["term"]["values"] = ["answer"]
        _,_,core,_,row = transform(compiler,ed,encode(new),"combine")
        need(cli(encode(new),"core")==core and row["proof"]["operations"]==124,"suffix")
    return dict(schema="hepta.hia.grouped-checks.v1",successes=successes,declined=errors,
                suffix=row,editor=digest(source()),driver=digest(Path(__file__).read_bytes()),
                cli_accepts=10,cli_refusals=5,executed_products=False)


if __name__=="__main__":
    print(json.dumps(check(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
