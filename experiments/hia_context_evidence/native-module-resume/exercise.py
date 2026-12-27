from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import context,relay
from relay import q,sha,need,digest

def checkpoint(raw,ctrl,session,params,transfer):
    if transfer:
        return relay.separate(params,raw,session)
    return relay.advance(ctrl,raw,session)


def run(raw,ctrl,record,params,job,verbose=False,observer=None):
    session=relay.start(relay.ZERO,job)
    ledger=[]
    facts=[]
    service=[]
    for i in range(52):
        transferred=i==3
        code,state,a,b,ticks=checkpoint(raw,ctrl,session,params,transferred)
        need(code in (0,1,2,3),"refusal "+str(code)+" on ordinal "+str(i))
        if observer:
            observer(i,session,code,state,a,b,ticks)
        phase=q(state,16)
        n,m,at=q(state,40),q(state,48),q(state,56)
        ledger.append([i+1,phase,code,ticks,n,m,at,sha(state),transferred])
        if verbose:
            print(*ledger[-1][:7],file=sys.stderr,flush=True)
        if phase<=3:
            facts.append([q(state,88),n,m,at])
        session=relay.install(session,code,state,a,b,raw)
        if code==2 or code==3:
            response=session["reply"][3]
            service.append(dict(code=code,ordinal=i+1,payloads=[sha(v) for v in (a,b)],
                                sizes=[len(a),len(b)],reply=sha(response),reply_size=len(response)))
        if code==0:
            break
    else:
        raise ValueError("no terminal receipt")
    # Independent checks on the result only. Not used to schedule transitions.
    need(facts==[[r[0],*r[2:]] for r in record["segments"]],"all former boundaries")
    need([r["code"] for r in service]==[2,3] and service[1]["payloads"]==record["pages"]
         and service[1]["reply"]==record["receipt"],"re-admitted both pages")
    n,m=record["definitions"],record["calls"]
    size=record["metadata_bytes"]
    h=state[256:256+size]
    w=state[131328:]
    need(sha(h)==record["complete_metadata"] and sha(w)==record["scratch"] and volume(state,n,m),
         "bound terminal metadata")
    import bridge,compose
    doc=compose.snapshot(raw)
    need(bridge.facts(doc)==h and compose.size(doc)[0]==record["nodes"],"independent host readback")
    import pipeline
    outcome=pipeline.check_whole("general" if n==310 else "control",doc,raw)
    need(outcome==record["api"],"unchanged whole boundary")
    return dict(job=job,source=sha(raw),ledger=ledger,service=service,terminal=sha(state),metadata=sha(h),
                scratch=sha(w),steps=sum(x[3] for x in ledger),peak=max(x[3] for x in ledger),
                approved_pages=record["pages"],whole=outcome,delegated=4),session


def volume(state,n,m):
    return q(state,16)==7 and q(state,40)==n and q(state,48)==m and q(state,96)==0


def main():
    params=sys.argv[1:]
    args,c,records=context.init()
    import runfacts,driver
    ctrl,identity=context.build(records)
    results={}
    for ix,kind in enumerate(("general","control")):
        if args.kind in ("both",kind):
            raw=runfacts.material(kind,args,c)
            need(sha(raw)==records[ix]["source"],"pinned source")
            row,_=run(raw,ctrl,records[ix],params,5511+ix,args.verbose)
            results[kind]=row
    c.parent.checkout(c.h)
    return dict(activation=identity,previous=context.FACTS,records=results,checkout=c.parent.CHECKOUT,
                objects_emitted=False,objects_loaded=False,objects_executed=False,whole_approval_issued=False)


if __name__=="__main__":
    result=main()
    print(json.dumps(result,indent=2,sort_keys=True))
