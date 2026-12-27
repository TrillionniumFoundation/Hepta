"""Compare 47 reviewed pure functions with one or eight independent recurrence lanes."""
import argparse, json, os, re, sys, tempfile
from pathlib import Path
from hashlib import sha256
from statistics import median

HERE=Path(__file__).resolve().parent
TIMING=HERE.parent/"scalar-timing"
def digest(x):
    return sha256(x).hexdigest()

assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
assert digest((TIMING/"resolved.py").read_bytes())=="711890a18ea53bbb5e7b85298bf3ab17383daf5e28c36dd56e7e3840d614e2d8"
assert digest((TIMING/"run.py").read_bytes())=="ff788204fadf02a1cdee253b15d23147d72da6c619376a62b996d5eec2b6e8d1"
sys.path.insert(0,str(TIMING))
import resolved
from resolved import core
C=(HERE/"feedback.c").read_bytes()

def prepare(lanes):
    assert lanes in (1,8)
    proof=resolved.selected("resolved")
    source=[r for r in json.loads(core.SOURCE.read_bytes())["cases"] if r["mode"]=="automatic"]
    pre,_=core.fixture(proof,source)
    # Reuse the exact original vector order and dispatch declarations.
    m=next(q for q in pre if q.startswith("static const U inputs"))
    flat=list(map(int,re.findall(r"([0-9]+)ULL",m)))
    assert len(flat)==256*6 and pre[-1].startswith("static const U expected")
    refs=[]
    for row in source:
        state=[0]*lanes
        outputs=[]
        for i in range(256):
            x=flat[6*i:6*i+6]
            lane=i%lanes
            x[0]^=state[lane]
            state[lane]=core.oracle(row,x)
            outputs.append(state[lane])
        refs.append(outputs)
    pre[-1]="static const U expected[][256]="+core.matrix(refs)+";"
    pre.append("#define LANES "+str(lanes))
    totals=[sum(v)*(core.COUNT//256)&core.MASK for v in refs]
    return pre,proof,totals

def sources(pre,proof,l):
    schedule=core.plan(l)
    header="\n".join(pre+["#define TRIALS "+str(len(schedule)),
            "static const unsigned schedule[][4]="+core.matrix(schedule)+";",""])
    asm,bodies=core.emit(proof,l)
    return schedule,header.encode(),asm.encode(),bodies

def run(cpus,lanes):
    assert len(set(cpus))==2 and set(cpus)<=os.sched_getaffinity(0)
    replay=json.loads(core.cmd([sys.executable,"-I","-B",core.REPORT.parent/"compare.py","replay",core.REPORT],HERE))
    assert replay["report_sha256"]==core.PROOF and replay["summary"]["functions_proved"]==141
    pre,proof,totals=prepare(lanes)
    result=dict(schema="hia.u64.feedback.v1",lanes=lanes,cpus=cpus,calls=core.COUNT,flags=core.FLAGS,
                mode="resolved",compiler=core.cmd(["/usr/bin/gcc","--version"],HERE).splitlines()[0],
                machine=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),
                schedule=core.ROUNDS,proof=core.PROOF,campaign=core.CAMPAIGN,selected=resolved.PIN,
                driver=digest(Path(__file__).read_bytes()),measure=digest(C),layouts=[])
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
    p=argparse.ArgumentParser(allow_abbrev=False,description=__doc__)
    p.add_argument("lanes",choices=(1,8),type=int)
    p.add_argument("cpus",nargs=2,type=int)
    args=p.parse_args()
    print(json.dumps(run(args.cpus,args.lanes),sort_keys=True,separators=(",",":")))
