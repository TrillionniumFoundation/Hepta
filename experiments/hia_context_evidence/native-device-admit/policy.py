"""Review policy over authenticated host claims. No signer, clock, journal or device access."""
from collections import Counter, namedtuple
from hashlib import sha256
from itertools import product
import z3 as z
from machines import NAMES, abstract, bv, dual
from profile_v5 import bundle, require

MAX=(1<<64)-1
TARGETS=("x86_64-unknown-linux-gnu","aarch64-unknown-linux-gnu","aarch64-linux-android",
         "arm64-apple-macos13","arm64-apple-ios16","arm64-apple-ios16-simulator","x86_64-pc-windows-msvc")
SLOTS=((1,4096),(2,4096),(2,16384),(2,65536),(3,4096),
       (3,16384),(4,16384),(5,16384),(6,16384),(7,4096))
Words=namedtuple("Words","slot target page abi artifact bundle now last issued expires lease flags "
                 "seq current previous highest incoming version floor claimed action role permit content anchor")


def route_spec(w):
    rows=[z.And(w.slot==i,w.target==t,w.page==size) for i,(t,size) in enumerate(SLOTS,1)]
    return z.And(z.Or(*rows),w.abi==w.target,w.artifact==w.abi,
                 z.Or(w.bundle==7,z.And(w.bundle==6,w.slot!=9)))


def coherent(seq,current,previous,high):
    """Invariant of a history, conditional on the host proving the complete prefix."""
    positive=z.And(current!=0,previous!=0,current!=previous)
    return z.Or(z.And(seq==0,current==0,previous==0,high==0),
                z.And(seq==1,current!=0,previous==0,high==current),
                z.And(z.UGT(seq,1),positive,high==z.If(z.UGT(current,previous),current,previous)))


def reference(w):
    # 65 bits avoid a modular successor at the top of the u64 space.
    successor=z.ZeroExt(1,w.incoming)==z.ZeroExt(1,w.seq)+1
    clean=z.And(coherent(w.seq,w.current,w.previous,w.highest),route_spec(w),
                z.UGE(w.now,w.issued),z.UGE(w.now,w.last),z.UGT(w.expires,w.now),z.UGT(w.lease,w.now),
                w.flags==255,w.floor==w.seq)
    release=z.And(w.role==1,w.action==1,w.permit==0)
    rollback=z.And(w.role==2,w.action==2,w.permit==1)
    exact_release=z.And(release,w.current==w.highest,z.UGT(w.current,w.claimed))
    exact_rollback=z.And(rollback,z.ULT(w.current,w.highest),w.claimed==w.highest)
    retry=z.And(w.seq!=0,w.incoming==w.seq,w.version==w.current,w.anchor==2,w.content==1,
                z.Or(exact_release,exact_rollback))
    fresh=z.And(successor,w.claimed==w.highest,w.anchor==1)
    up=z.And(fresh,release,w.content==3,z.UGT(w.version,w.highest))
    back=z.And(fresh,rollback,w.content==2,w.version==w.previous,w.version!=0,z.UGT(w.current,w.version))
    return z.If(z.And(clean,up),bv(1),z.If(z.And(clean,back),bv(2),z.If(z.And(clean,retry),bv(3),bv(0))))


def flow(fns):
    parent=fns[NAMES[-1]]
    require(parent["params"]==[dict(name=n,type="u64") for n in Words._fields],"complete ABI names")
    w=Words(*(z.BitVec(k,64) for k in Words._fields))
    syms=[z.BitVec("helper_"+name,32) for name in NAMES[:3]]
    abstract_out,events=abstract(parent,w,syms)
    replacements=[]
    for i,((name,args),token) in enumerate(zip(events,syms,strict=True)):
        require(name==NAMES[i] and all(z.eq(x,y) for x,y in zip(args,w[i*6:i*6+6],strict=True)),
                "each child consumes the exact six words independent of prior outcomes")
        expr,nested=abstract(fns[name],args,[])
        require(not nested,"leaf")
        replacements.append((token,expr))
    out=z.substitute(abstract_out,*replacements)
    commit=z.Or(out==1,out==2)
    next_high=z.If(out==1,w.version,w.highest)
    invalid_next=z.Not(coherent(w.incoming,w.version,w.current,next_high))
    stale=z.Or(w.floor!=w.seq,w.flags!=255,z.ULT(w.incoming,w.seq),z.ULT(w.now,w.last),
               z.UGE(w.now,w.lease),z.UGE(w.now,w.expires))
    old_version=z.And(commit,z.ULE(w.version,w.highest))
    return [
        dual("all_abi_and_page_routes",replacements[0][1]!=z.If(route_spec(w),bv(1),bv(0))),
        dual("all_25_words_vs_declarative_policy",out!=reference(w)),
        dual("new_records_advance_one_preserve_peak_invariant",
             z.And(commit,z.Or(invalid_next,z.ULT(next_high,w.highest),
                               z.ZeroExt(1,w.incoming)!=z.ZeroExt(1,w.floor)+1))),
        dual("no_stale_or_unattested_decision",z.And(stale,out!=0)),
        dual("lower_versions_only_under_a_new_separate_rollback_grant",
             z.And(old_version,z.Or(out!=2,w.action!=2,w.role!=2,w.permit!=1,w.content!=2,
                                    w.anchor!=1,w.version!=w.previous,z.UGE(w.version,w.current)))),
        dual("retry_never_commits",z.And(w.incoming==w.seq,out!=0,
                                         z.Or(out!=3,w.anchor!=2,w.content!=1,w.version!=w.current))),
        dual("witness_lower_version_with_new_sequence",z.And(w.seq==2,w.current==2,w.version==1,out==2),"sat"),
        dual("witness_exact_retry_after_rollback",z.And(w.seq==3,w.current==1,w.highest==2,out==3),"sat"),
        dual("witness_last_u64_sequence",z.And(w.incoming==MAX,out==1),"sat")]


def historical_words(j,offers,index,key,now):
    import fixtures as f
    record=j["grants"][key]
    body=record["body"]
    state=j["history"][index]
    target=TARGETS.index(j["target"])+1
    slot=j["local"]["slot"]
    previous=state["previous"]
    v=body["version"]
    versions={a["package_sha256"]:int(k) for k,a in j["local"]["historical_artifacts"].items()}
    previous_number=versions.get(previous,0)
    same=index>0 and record==j["grants"][f.ORDER[index-1]]
    require(same==(f.identity(record)==state["approval_sha256"]),"exact canonical last approval")
    bound=body["predecessor"]==state["approval_sha256"] and body["from_package"]==state["current"]
    content=body["package_sha256"]
    classification=1 if content==state["current"] else 2 if content==previous else 3
    permit=0
    if body["historical_permit"] is not None:
        # Exact retry refers to the state *before* the committed rollback.
        origin=j["history"][index-1] if same else state
        ticket=j["permit"]["body"]
        ok=(body["historical_permit"]==f.identity(j["permit"]) and ticket["target"]==j["target"]
            and ticket["expected_sequence"]==origin["sequence"] and ticket["from_sha256"]==origin["current"]
            and ticket["from_version"]==origin["current_version"] and ticket["to_version"]==v
            and ticket["to_sha256"]==content==origin["previous"] and ticket["issued"]<=now<ticket["expires"])
        permit=1 if ok else 2
    flags=255 if j["valid"][str(v)] else 255^8
    return Words(int(slot[-2:]),target,offers[slot]["device"]["page_bytes"],target,target,7,
                 now,j["log"][index-1]["stamp"] if index else f.T,body["issued"],body["expires"],
                 offers[slot]["expires"],flags,index,state["current_version"] or 0,previous_number,
                 state["highest_version"],body["sequence"],v,index,body["highest_seen"],
                 {"activate":1,"rollback":2}[body["action"]],{"release":1,"rollback":2}[record["role"]],
                 permit,classification,2 if same else 1 if bound else 0)


def concrete(program,programs):
    import fixtures as f
    from hepta.hia_program_runtime import execute_program
    counts,groups,h,examples=Counter(),Counter(),sha256(),[]

    def run(group,inputs,expected,label=None):
        leaf=len(inputs)==6
        fn="route" if leaf else "device_admit"
        p=programs[fn] if leaf else program
        steps=59 if leaf else 187
        require(len(inputs)==(6 if leaf else 25) and all(type(x) is int and 0<=x<=MAX for x in inputs),"ABI")
        r=execute_program(p,fn,list(inputs),max_steps=steps,max_heap_bytes=0)
        require(r["status"]=="returned" and r["values"]==[expected] and r["steps"]==steps
                and r["program_sha256"]==p.sha256 and not any(r["resources"].values()),
                f"VM mismatch {group} {inputs} {expected} actual {r.get('values')}")
        counts[fn+"/"+str(r["result"])]+=1
        groups[group]+=1
        h.update(bundle([group,fn,inputs,r["result"]]))
        if label:
            examples.append(dict(name=label,words=list(inputs),result=r["result"]))
        return r["result"]

    matched,offers,bundles=f.matrix(TARGETS,SLOTS)
    selected=[]
    for count,(i,(target,page)),abi,artifact in product((6,7),enumerate(SLOTS,1),range(1,8),range(1,8)):
        name=f"slot-{i:02d}"
        row=dict(bundle=count,slot=name,page=page,target=TARGETS[target-1])
        expected=int(row in matched and abi==target==artifact)
        route=(i,target,page,abi,artifact,count)
        if run("pairs",route,expected):
            selected.append(row)
            # ZIPs are only routing examples. No approval is inferred from byte identity.
            x=Words(*route,f.T+1,f.T,f.T,f.T+90,offers[name]["expires"],3,0,0,0,0,1,1,0,0,1,1,0,3,1)
            run("unsigned_archive_alone",x,0)
    require(selected==matched and len(selected)==19,"19 recorded eligible combinations")

    summaries={}
    for j in f.journals(bundles):
        t=j["target"]
        short="android" if t==f.MOBILE[0] else "ios"

        def trial(group,x,expected,name=None):
            return run(group,x,expected,short+"_"+name if name else None)

        def claim(i,key,at=6):
            return historical_words(j,offers,i,key,f.T+at)

        # Directly compare the retained floor chain at the three historical times.
        order=[]
        for i,(key,expected,event) in enumerate(zip(f.ORDER,(1,1,2),j["log"],strict=True)):
            w=claim(i,key,event["stamp"]-f.T)
            state=j["history"][i+1]
            result=trial("history",w,expected,key)
            projected=(w.incoming,w.version,w.current,max(w.version,w.highest))
            by_digest={a["package_sha256"]:int(k) for k,a in j["local"]["historical_artifacts"].items()}
            observed=(state["sequence"],state["current_version"],by_digest.get(state["previous"],0),state["highest_version"])
            require(projected==observed,"project to next cursor")
            order.append(dict(decision=result,sequence=w.incoming,version=w.version,peak=projected[3]))

        # Every retained grant at every prefix after the short grant expired.
        # The prior receipt log is the independent acceptance oracle.
        table={}
        for key in sorted(j["grants"]):
            table[key]=[]
            for i in range(4):
                canonical=[x["grant"] for x in j["log"]]
                tag=f.identity(j["grants"][key])
                is_current=i and tag==canonical[i-1]
                advances=i<3 and tag==canonical[i]
                expected=3 if is_current else (1,1,2)[i] if advances else 0
                table[key].append(trial("grant_prefix_matrix",claim(i,key),expected))
        refusals={"second_approval_same_content":(1,"duplicate"),"expired_grant":(1,"short_lived"),
                  "gap_rollback":(2,"gap_rollback"),"reapprove_old_highest":(3,"same_release"),
                  "silent":(2,"silent"),"stale_rollback":(2,"stale_rollback"),
                  "wrong_previous":(2,"wrong_previous"),"wrong_original_permit":(2,"wrong_original_permit"),
                  "wrong_role":(2,"wrong_role"),"wrong_arithmetic":(2,"wrong_arithmetic"),
                  "repeat_stale_first":(3,"first"),"older_second":(3,"second"),"start_from_second":(0,"second")}
        reasons={}
        for label,(i,k) in refusals.items():
            reasons[label]=j["local"]["negative_controls"][label]
            require(table[k][i]==0,"known negative")
        # All four-request words over the three canonical grants, including duplicates and inversions.
        histogram=Counter()
        for keys in product(f.ORDER,repeat=4):
            index=0
            for key in keys:
                mark=f.ORDER.index(key)+1
                expected=(1 if mark<=2 else 2) if mark==index+1 else 3 if mark==index else 0
                result=trial("orders",claim(index,key),expected)
                if result in (1,2):
                    index+=1
            histogram[str(index)]+=1

        first,second,rollback=claim(0,"first"),claim(1,"second"),claim(2,"rollback")
        retry=claim(3,"rollback")
        trial("boundary",claim(1,"short_lived",2),1,"before_expiry")
        trial("boundary",claim(1,"short_lived",3),0,"at_expiry")
        trial("boundary",claim(1,"second",20),0,"lease_expired")
        trial("boundary",claim(2,"rollback",2),0,"backwards_clock")
        trial("boundary",claim(2,"wrong_arithmetic"),0,"incompatible_v3")
        trial("boundary",claim(2,"silent"),0,"silent")
        trial("boundary",claim(3,"first"),0,"old_record")
        trial("boundary",claim(3,"same_release"),0,"equal_to_peak")
        trial("boundary",retry,3,"idempotent_rollback")
        # Current v1 bytes equal at seq1 and seq3. The durable floor distinguishes them.
        ext=j["external"]
        rewind=claim(ext["explicit_restore_from_sequence"],"first")
        head=ext["explicit_restore_to_sequence"]
        require(head==3 and ext["explicit_restore_from_sequence"]==1 and
                ext["negative"]["matched_pair_status"]=="local_behind"
                and ext["negative"]["floor_only_rewound"]=="floor_behind","frozen rewind exercises")
        trial("floors",rewind._replace(floor=head),0,"two_stores_old_status")
        trial("floors",second._replace(floor=head),0,"two_stores_old_write")
        trial("floors",rollback._replace(floor=head),0,"partial_restore")
        trial("floors",retry._replace(floor=1),0,"floor_only_rewound")
        trial("floors",retry._replace(flags=255^32),0,"head_disagreement")
        trial("floors",retry,3,"after_external_recovery")
        # This deliberately violates the trusted non-rewind premise. The same input
        # gives the same answer. No counter can distinguish indistinguishable worlds.
        trial("limit_all_stores_rewound",rewind,3,"untrusted_floor_retry_limit")
        trial("limit_all_stores_rewound",second,1,"untrusted_floor_readvance_limit")
        for x in (first,second,rollback,retry):
            for bit in range(64):
                trial("attestation_bits",x._replace(flags=255^(1<<bit)),0)
        for x in (first,rollback,retry):
            for changes in (dict(abi=6),dict(artifact=6),dict(page=65536),dict(bundle=8),dict(slot=9),
                            dict(target=6),dict(action=3),dict(role=3),dict(permit=2),dict(content=0),
                            dict(anchor=0),dict(floor=MAX),dict(now=MAX),dict(issued=x.now+1),dict(highest=MAX)):
                trial("field_changes",x._replace(**changes),0)
        trial("field_changes",rollback._replace(permit=0),0,"missing_permit")
        trial("field_changes",rollback._replace(content=3),0,"different_body")
        trial("field_changes",second._replace(claimed=0),0,"wrong_prior_peak")
        trial("field_changes",retry._replace(anchor=1),0,"nonidentical_retry")
        # Abstract u64 boundaries with synthetic claims. No such real grants are assumed to exist.
        last=second._replace(seq=MAX-1,floor=MAX-1,current=MAX-1,previous=MAX-2,highest=MAX-1,
                             incoming=MAX,version=MAX,claimed=MAX-1)
        trial("counters",last,1,"last_sequence")
        exhausted=second._replace(seq=MAX,floor=MAX,previous=1,current=2,highest=2,incoming=0,version=3,claimed=2)
        trial("counters",exhausted,0,"sequence_wrap")
        trial("counters",exhausted._replace(incoming=MAX,version=2,content=1,anchor=2,claimed=1),3)
        trial("counters",first._replace(version=0),0)
        trial("counters",second._replace(previous=1),0)
        trial("counters",rollback._replace(previous=0),0)
        summaries[t]=dict(history=order,grants_at_prefix_0_to_3=table,prior_rejections=reasons,
                          four_request_sequences=sum(histogram.values()),final_sequences=dict(histogram),
                          complete_rewind_detected=False,restoration_implemented=False)
    return dict(cases=sum(groups.values()),groups=dict(groups),outcomes=dict(counts),transcript_sha256=h.hexdigest(),
                historical_pins=f.PINS,eligible=selected,examples=examples,targets=summaries,abi=Words._fields,
                host_authentication_reperformed=False,physical_device=False,loaded=False)
