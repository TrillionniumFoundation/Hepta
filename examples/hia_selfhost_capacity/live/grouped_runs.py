"""Replay the v4 specialization on a fixed family of live word operations."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from grouped import build, transform, invoke, need, digest, encode, UPDATED, PLAN, EDITOR, PLAN_CORE
from fields import FIRST, SECOND
from cases import example
from inline import WORDS
from runs import link, samples, oracle, execute_program


def case(compiler, editor, typ, width, distinct):
    raw = example(width,typ,True,1,distinct)
    old, new, _, image, row = transform(compiler,editor,raw,"combine")
    expected_ops = width-1+(width-2 if distinct else 0)
    need(row["proof"]["operations"]==expected_ops and row["width"]==width,"operation count")
    base, previous = invoke(compiler,SECOND+raw)
    need(base==(2 if width>16 else 0),"previous object")
    stage, core = invoke(compiler,FIRST+raw)
    if not stage:
        need(old.as_dict()==json.loads(core),"previous expansion")
    else:
        need(stage==2 and not core, "ordinary refusal")
    hit = []
    with TemporaryDirectory() as tmp:
        fn = link(Path(tmp),image,typ)
        bits = WORDS[typ]
        for x,y in samples(bits):
            a = execute_program(old,"reduce_inputs",[x,y])
            b = execute_program(new,"reduce_inputs",[x,y])
            c = fn(x,y)
            expected = oracle(width,bits,x,y,1,distinct)
            need(a["status"]==b["status"]=="returned" and
                 list(a["values"])==list(b["values"])==[expected] and c==expected,
                 "value mismatch")
            hit.append(c)
    return [width,distinct,stage,base,digest(core),digest(previous),row["source"],
            row["wire"],row["core"],row["target"],row["proof"]["trace"],
            row["proof"]["operations"],row["product"],digest(encode(hit))]


def part(args):
    compiler,editor,typ,smoke = args
    extra = [2,16,17,63,64,65,123,124,128,129,192,221,248,256,384,511,512]
    base = extra if smoke else list(range(2,513))
    records = [case(compiler,editor,typ,n,False) for n in base]
    failures = [r[0] for r in records if r[2]]
    need(failures==[n for n in base if n>=124],"original frontend boundary")
    more = [case(compiler,editor,typ,n,True) for n in extra]
    all_cases = records+more
    return typ,dict(ordinary=len(records),first_frontend_failure=failures[0],
                    ordinary_original_refused=len(failures),distinct=len(more),
                    distinct_original_refused=[r[0] for r in more if r[2]],
                    cases=len(all_cases),newly_emitted=sum(bool(r[3]) for r in all_cases),
                    last=more[-1],ordered=digest(encode(all_cases)),
                    operations=sum(r[-3] for r in all_cases)), {r[-2] for r in all_cases}


def run(compiler,smoke):
    with TemporaryDirectory() as tmp:
        editor = Path(tmp)/"editor"
        build(compiler,editor)
        jobs = [(compiler,editor,typ,smoke) for typ in WORDS]
        with ProcessPoolExecutor(max_workers=2) as pool:
            observed = list(pool.map(part,jobs))
        need(digest(editor.read_bytes())==EDITOR and digest(compiler.read_bytes())==UPDATED,
             "tool identity")
    by_type = {typ:result for typ,result,_ in observed}
    products = set().union(*(group for _,_,group in observed))
    def total(field):
        return sum(item[field] for item in by_type.values())
    count = total("cases")
    return dict(schema="hepta.hia.record-inline-runs.v1",plan=PLAN,editor=EDITOR,
                plan_core=PLAN_CORE,compiler=UPDATED,smoke=smoke,cases=count,
                newly_emitted=total("newly_emitted"),unique_products=len(products),
                original_frontend_refusals=total("ordinary_original_refused")+
                    sum(len(r["distinct_original_refused"]) for r in by_type.values()),
                native_invocations=count*8,interpreter_invocations=count*16,
                operations=total("operations"),by_type=by_type,
                drivers={n:digest((HERE/n).read_bytes()) for n in (
                    "cases.py","certificate.py","runs.py","inline.py","grouped.py","grouped_runs.py")},
                linux_x86_64=True,production_changed=False)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    cli.add_argument("--smoke",action="store_true")
    opts = cli.parse_args()
    print(json.dumps(run(opts.compiler.resolve(strict=True),opts.smoke),indent=2,sort_keys=True))
