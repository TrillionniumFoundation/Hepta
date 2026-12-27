"""Exercise failed continuations. Inputs are generated locally from one actual run."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import context,exercise,relay
from relay import q,need,sha,digest,NO_REPLY


def toggle(buf,pos):
    return buf[:pos]+bytes([buf[pos]^1])+buf[pos+1:]


def run():
    params=sys.argv[1:]
    args,c,records=context.init()
    import offline,runfacts
    need(args.kind=="control","fixed challenge program")
    ctrl,identity=context.build(records)
    raw=runfacts.material("control",args,c)
    foreign=offline.load()[0]
    need([sha(foreign),sha(raw)]==[item["source"] for item in records],"only frozen examples")
    stages={}
    def capture(ix,session,code,state,a,b,ticks):
        stages[q(session["prev"],16)]=session
    baseline,terminal=exercise.run(raw,ctrl,records[1],params,5512,args.verbose,capture)
    need(set(stages)==set(range(7)),"observed all pre-states")
    rejected={}
    def refuse(label,request,want,source=raw):
        code,out,a,b,cost=relay.advance(ctrl,source,request)
        if args.verbose:
            print(label,code,cost,file=sys.stderr,flush=True)
        need(code==want and out is None and a==b==b"","wrong refusal "+label+" got "+str(code))
        rejected[label]=dict(code=code,steps=cost,checkpoint=sha(request["prev"]),
                            seq=request["anchor"][0],reply=sha(request["reply"][3]))
    start=stages[1]
    prev=start["prev"]
    seq,pin=start["anchor"]
    refuse("skip_sequence",dict(start,anchor=(seq+1,pin)),41)
    refuse("previous_sequence",dict(start,anchor=(seq-1,pin)),41)
    refuse("foreign_anchor",dict(start,anchor=(seq,stages[2]["anchor"][1])),42)
    refuse("changed_header",dict(start,prev=toggle(prev,16)),42)
    refuse("changed_prior_type",dict(start,prev=toggle(prev,256+128+40)),42)
    refuse("changed_prior_edge",dict(start,prev=toggle(prev,256+65536)),42)
    refuse("changed_workspace",dict(start,prev=toggle(prev,131328+128)),42)
    refuse("source_changed",start,43,toggle(raw,37))
    refuse("another_job",dict(start,job=start["job"]+1),45)
    refuse("other_pinned_source",start,46,foreign)
    refuse("completed",terminal,47)
    ready=stages[4]
    hashes=ready["reply"]
    attest=stages[6]
    approval=attest["reply"]
    refuse("early_hashes",dict(stages[2],reply=hashes),49)
    refuse("early_approval",dict(stages[5],reply=approval),49)
    refuse("missing_hashes",dict(ready,reply=NO_REPLY),50)
    refuse("reply_at_other_height",dict(ready,reply=(hashes[0]-1,*hashes[1:])),50)
    refuse("reply_from_other_job",dict(ready,reply=(hashes[0],hashes[1]+1,*hashes[2:])),50)
    refuse("wrong_service",dict(ready,reply=(hashes[0],hashes[1],3,*hashes[3:])),50)
    def payload(session,data):
        packed=session["reply"]
        return dict(session,reply=(*packed[:3],data,*packed[4:]))
    data=hashes[3]
    refuse("truncated",payload(ready,data[:-40]),57)
    refuse("trailing",payload(ready,data+data[-40:]),57)
    refuse("hash_pair_swapped",payload(ready,data[40:80]+data[:40]+data[80:]),58)
    refuse("hash_id_repeated",payload(ready,data[:-40]+data[-80:-40]),58)
    # A changed digest with a valid position is not detectable until the
    # host measures the candidate metadata; no page or authority has issued.
    changed=payload(ready,toggle(data,len(data)-1))
    stage,tainted,a,b,ticks=relay.advance(ctrl,raw,changed)
    need(stage==1 and q(tainted,16)==5 and tainted!=stages[5]["prev"] and not a and not b,
         "quarantined continuation")
    refuse("hash_substitution",relay.install(changed,stage,tainted,a,b,raw),60)
    refuse("missing_approval",dict(attest,reply=NO_REPLY),50)
    refuse("reversed_pages",dict(attest,reply=(*approval[:4],approval[5],approval[4])),63)
    refuse("wrong_authorized_page",dict(attest,reply=(*approval[:4],bytes.fromhex(records[0]["pages"][0]),
                                                    approval[5])),63)
    refuse("empty_approval",payload(attest,b""),64)
    refuse("changed_last_commitment",payload(attest,toggle(approval[3],len(approval[3])-1)),64)
    # Explicit limitation: rolling back BOTH host cursor and state reproduces
    # a valid pure transition. Only a still-current journal rejects its reuse.
    code,out,a,b,cost=relay.advance(ctrl,raw,ready)
    need(code==1 and out==stages[5]["prev"] and not a and not b,"repeatable pure step")
    try:
        relay.install(stages[5],code,out,a,b,raw)
    except ValueError as err:
        need(str(err)=="install only successor","journal refusal")
    else:
        raise ValueError("duplicate install")
    c.parent.checkout(c.h)
    return dict(program=identity,reference_terminal=baseline["terminal"],single_digest_failure_deferred=True,
                refusal_count=len(rejected),refusals=rejected,host_duplicate_install_rejected=True,
                both_state_and_anchor_rollback_reproduces_step=True,authority_published_for_bad_data=False,
                vm_only=True,object_invoked=False)


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
