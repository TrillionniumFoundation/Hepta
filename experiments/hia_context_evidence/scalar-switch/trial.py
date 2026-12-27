"""Out-of-sample inputs and logical CPU set. Frozen bodies, same three layouts and workload sizes."""
import itertools, json, math, random, runpy, sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
CAL=HERE.parent/"scalar-factor"
def digest(raw):
    return sha256(raw).hexdigest()

assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
raw=(HERE/"protocol.json").read_bytes()
PIN="facdfb04732d4de6216ae94f15b9ca46587ed6e24d5c82ce4822afb731ba007f"
assert digest(raw)==PIN
P=json.loads(raw)
assert digest((CAL/"measure.py").read_bytes())=="14526d98ccac20be017ebf5711206f83cd5c9dfc640c7b109eed5fbe227bbe2c"
m=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(CAL/"measure.py")).items() if not k.startswith("_")})
b=m.m
c=b.core

def policy():
    data=(CAL/"analysis.json").read_bytes()
    assert digest(data)==P["calibration_sha256"]
    v=json.loads(data)
    names=v["proposed"]
    sample=v["runs"][:2]
    assert len(names)==9 and all(r["mode"]=="prior" for r in sample)
    def scores(n,r):
        return [v["pairs"][n]["prior"][0] for v in r["results"].values()]
    fixed=[n for n in names if math.prod(t for r in sample for t in scores(n,r))<.95**4]
    def use_new(name,run):
        ratios=scores(name,run)
        return not all(t>1/.95 for t in ratios) if name in fixed else all(t<.95 for t in ratios)
    decisions={str(r["lanes"]):[n for n in names if use_new(n,r)] for r in sample}
    assert fixed==P["static"] and decisions==P["selected"]
    assert sorted(fixed+["dag23"])==P["alternate"]
    assert decisions["1"]==fixed and decisions["8"]==P["alternate"]
    return decisions,fixed

def plan(layout):
    rng=random.Random(P["rotation_seed"]+layout)
    orders=[]
    for i in range(47):
        seq=list(itertools.permutations(range(3)))*2
        rng.shuffle(seq)
        orders.append(seq)
    schedule=[]
    for r in range(P["rounds"]):
        perm=list(range(47))
        rng.shuffle(perm)
        schedule.extend((i,*orders[i][r]) for i in perm)
    return schedule

def bind():
    decisions,fixed=policy()
    m.install("prior")
    prepare=b.prepare
    c.plan=plan
    def choose(lanes):
        assert lanes in P["lanes"] and c.COUNT==P["iterations"]
        pre,proof,_=prepare(lanes)
        assert c.LANG==["hia","prior","rust"]
        c.LANG=P["columns"]
        initial=[r for r in json.loads(c.SOURCE.read_bytes())["cases"] if r["mode"]=="automatic"]
        rng=random.Random(P["new_input_seed"])
        vectors=[[rng.getrandbits(64) for _ in range(6)] for _ in range(256)]
        totals=[]
        expected=[]
        for row,p in zip(initial,proof,strict=True):
            name=p["name"]
            funcs=p["functions"]
            assert row["case"]==name
            for tag,wanted in [("context",decisions[str(lanes)]),("static",fixed),("alternate",P["alternate"])]:
                funcs[tag]=funcs["hia" if name in wanted else "prior"]
            assert (funcs["context"]["body_hex"]!=funcs["static"]["body_hex"])==(name in set(decisions[str(lanes)])^set(fixed))
            assert (funcs["context"]["body_hex"]!=funcs["alternate"]["body_hex"])==(name=="dag23" and lanes==1)
            state=[0]*lanes
            ys=[]
            for i,v in enumerate(vectors):
                lane=i%lanes
                state[lane]=c.oracle(row,[v[0]^state[lane],*v[1:]])
                ys.append(state[lane])
            totals.append((sum(ys)*(c.COUNT//256))&c.MASK)
            expected.append(ys)
        assert pre[-3].startswith("static const U inputs") and pre[-2].startswith("static const U expected")
        pre[-3]="static const U inputs[][6]="+c.matrix(vectors)+";"
        pre[-2]="static const U expected[][256]="+c.matrix(expected)+";"
        return pre,proof,totals
    b.prepare=choose

# The historical timing harness explicitly required exactly two CPUs.
# Its schedule and body checks are unchanged. Bind its symbols after bind().
def run_three(cpus,lanes):
    import os,tempfile
    core,prepare,resolved,C,sources,HERE = b.core,b.prepare,b.resolved,b.C,b.sources,b.HERE
    assert len(cpus)==len(set(cpus))==3 and set(cpus)<=os.sched_getaffinity(0)
    replay=json.loads(core.cmd([sys.executable,"-I","-B",core.REPORT.parent/"compare.py","replay",core.REPORT],HERE))
    assert replay["report_sha256"]==core.PROOF and replay["summary"]["functions_proved"]==141
    pre,proof,totals=prepare(lanes)
    result=dict(schema="hia.u64.feedback.v1",lanes=lanes,cpus=cpus,calls=core.COUNT,flags=core.FLAGS,
                mode="resolved",compiler=core.cmd(["/usr/bin/gcc","--version"],HERE).splitlines()[0],
                machine=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),
                schedule=core.ROUNDS,proof=core.PROOF,campaign=core.CAMPAIGN,selected=resolved.PIN,
                driver=digest(m.BENCH.read_bytes()),measure=digest(C),layouts=[])
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"feedback.c").write_bytes(C)
        for l in range(3):
            order,header,asm,bodies=sources(pre,proof,l)
            (root/"fixed.h").write_bytes(header)
            (root/"bodies.S").write_bytes(asm)
            core.cmd(["/usr/bin/gcc",*core.FLAGS,"feedback.c","bodies.S","-o","time"],root)
            image=core.validate(root,bodies)
            record=dict(layout=l,header=digest(header),assembly=digest(asm),image=image,runs=[])
            for cpu in (cpus if l!=1 else cpus[::-1]):
                rows=[list(map(int,row.split())) for row in core.cmd([root/"time",str(cpu)],root).splitlines()]
                assert len(rows)==len(order)*3 and core.validate(root,bodies)==image
                for j,(trial,i,k,ns,thread,cs,total) in enumerate(rows):
                    assert (trial,i,k)==(j//3,order[j//3][0],order[j//3][j%3+1])
                    assert min(ns,thread)>0 and cs>=0 and total==totals[i]
                record["runs"].append(dict(cpu=cpu,rows=rows))
            result["layouts"].append(record)
    return result

if __name__=="__main__":
    lanes=int(sys.argv[1])
    bind()
    result=run_three(P["logical_cpus"],lanes)
    result.update(schema="hia.u64.switch-trial.v1",mode="context",columns=P["columns"],
                  protocol=PIN,body_choices=m.PIN,wrapper=digest(Path(__file__).read_bytes()))
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
