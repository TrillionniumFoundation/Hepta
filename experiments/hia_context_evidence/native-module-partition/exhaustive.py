"""All 512 directed graphs over three ordered HIA definitions, self edges included."""
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bridge as b
from bridge import q,need,pretty
import controls,oracle


def run():
    args,c,*_=b.setup()
    import compose,model
    from hepta.hia_program import verify_program
    ctrl,identity=b.kernel()
    outcomes=Counter()
    trace=b.sha256()
    total=0
    for bits in range(512):
        out={i:{j for j in range(3) if (bits>>(i*3+j))&1} for i in range(3)}
        sample=controls.tiny([sorted(out[i]) for i in range(3)])
        doc=sample.as_dict()
        h=b.facts(doc)
        code,w,pages,steps=b.split(ctrl,h,sample.canonical_bytes,(4096,4096))
        total+=steps
        if compose.reach(out,[0])!={0,1,2}:
            need(code==13,"unreachable")
            outcomes["unreachable"]+=1
        else:
            audit=oracle.audit(doc,w)
            outcomes["all_reachable"]+=1
            outcomes["blocked_cuts"]+=audit["blocked"]
            need([q(w,1096+128*(q(w,1080+128*i)-1)) for i in range(3)]==
                 [8*int(2 in compose.reach(out,[i])) for i in range(3)],"recursive effect propagation")
            if audit["winner"] is None:
                need(code==14 and not pages,"no permitted cut")
                outcomes["indivisible"]+=1
            else:
                cut=audit["winner"][0]
                need(code==0 and pages==[model.wire(d) for d in compose.project(doc,(cut,3-cut))],
                     "byte-exact generation")
                accepted=[verify_program(p) for p in pages]
                status,cost=b.accept(ctrl,h,w,b.receipt(doc,accepted))
                need(status==0,"recheck signature")
                outcomes["accepted_pairs"]+=1
                outcomes["accepted_pages"]+=2
                total+=cost
        trace.update(model.wire([bits,sample.sha256,code,b.sha(w),list(map(b.sha,pages))])+b"\n")
    c.parent.checkout(c.h)
    return dict(program=identity,outcomes=outcomes,graphs=512,accumulated_steps=total,trace=trace.hexdigest(),
                emitted=False,executed_targets=False)

if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run()))
