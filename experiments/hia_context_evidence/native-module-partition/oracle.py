"""Quadratic independent reference for the linear pass, all possible cuts."""
from bridge import need,q,sha


def audit(doc,w):
    import compose,model
    fs=doc["functions"]
    n=len(fs)
    index={f["name"]:i for i,f in enumerate(fs)}
    edges=[(i,index[op["attrs"]["function"]]) for i,f in enumerate(fs) for b in f["blocks"]
           for op in b["ops"] if op["op"]=="call"]
    out={i:set() for i in range(n)}
    for i,j in edges:
        out[i].add(j)
    # Mutual reachability using Python sets, no DFS stack or HIA scratch.
    reach=[compose.reach(out,[i]) for i in range(n)]
    need(reach[0]==set(range(n)),"single-root graph")
    classes={tuple(j for j in range(n) if i in reach[j] and j in reach[i]) for i in range(n)}
    leaders={}
    for i in range(n):
        leaders.setdefault(q(w,1080+128*i)-1,[]).append(i)
    need(all(k in v for k,v in leaders.items()) and classes=={tuple(x) for x in leaders.values()}
         and len(classes)==q(w,40),"exact SCCs")
    bodies=[compose.size(f)[0] for f in fs]
    stubs=[compose.size(compose.witness(f))[0] for f in fs]
    need([q(w,1048+i*128) for i in range(n)]==stubs,"stub node accounting")
    records=[]
    eligible=[]
    for cut in range(1,n):
        left=[j for i,j in edges if i<cut<=j]
        right=[j for i,j in edges if j<cut<=i]
        a=4+sum(bodies[:cut])+sum(stubs[i] for i in set(left))
        z=4+sum(bodies[cut:])+sum(stubs[i] for i in set(right))
        k=len(set(left+right))
        blocked=sum(r[0]<cut<=r[-1] for r in classes)
        need([q(w,49152+40*cut+t*8) for t in range(4)]==[a,z,k,blocked],"all cut metrics")
        records.append([cut,a,z,k,blocked,len(left)+len(right)])
        if max(cut,n-cut)<=192 and max(a,z)<=262144 and not blocked:
            eligible.append((k,max(a,z),cut))
    winner=min(eligible)[2] if eligible else 0
    need([q(w,p) for p in (0,32,48)]==[winner,len(eligible),sum(r[4]>0 for r in records)],
         "selection oracle")
    if winner:
        need([q(w,p) for p in (8,16,24)]==records[winner-1][1:4],"selected cost")
    detail=[[fs[i]["name"] for i in c] for c in sorted(classes) if len(c)>1 or c[0] in out[c[0]]]
    return dict(candidates=n-1,within_bounds=len(eligible),blocked=q(w,48),components=len(classes),
                recursive_groups=detail,all_metrics=sha(model.wire(records)),
                winner=records[winner-1] if winner else None,
                nearest=sorted(eligible)[:3],mode="min(unique_imports,peak_nodes,source_order)")
