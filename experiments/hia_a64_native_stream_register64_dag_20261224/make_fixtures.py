"""Predeclared finite 33–64-op pure word DAG fixture corpus, no target executor."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
import json,random,sys,hashlib
from pathlib import Path
def cases():
    rows=[]
    for n in range(33,65):
        for v in range(3):
            ops=[]
            for k in range(n):
                prev=k+1
                if v==0:a,b=prev,k%2
                elif v==1:a,b=prev,max(0,prev-1)
                else:a,b=k%2,prev
                ops.append((1+(k+v)%6,a,b))
            ret=n+1 if v!=2 else (0 if n%2 else n//2+1)
            rows.append({'name':f'long_chain_{n}_{v}','ops':ops,'result':ret,'category':'ordered_chain' if v!=2 else 'dead_tail'})
        for v in range(3):
            rng=random.Random(202612240000+n*31+v);ops=[]
            for k in range(n):
                pool=list(range(max(0,k+2-5),k+2))+[0,1]
                a,b=rng.choice(pool),rng.choice(pool);ops.append((rng.randrange(1,7),a,b))
            rows.append({'name':f'long_width_{n}_{v}','ops':ops,'result':n+1,'category':'bounded_recent_width'})
        ops=[(1+i%6,0,1) for i in range(11)]
        acc=2
        for i in range(1,11):
            ops.append((1+i%6,acc,2+i));acc=len(ops)+1
        ret=acc
        while len(ops)<n:
            ops.append((1+len(ops)%6,0,1))
        rows.append({'name':f'long_pressure_{n}','ops':ops,'result':ret,'category':'deliberate_pressure'})
    # Last instruction of a 64-op graph has SSA value 64 as actual right
    # input and 65 as result; the standalone 63-op graph returns 64.
    for swap in (0,1):
        ops=[(1+i%6,i+1,0) for i in range(63)]
        pair=(63,64) if swap else (64,63)
        ops.append((2,*pair))
        rows.append({'name':f'long_cross_word_{swap}','ops':ops,'result':65,'category':'explicit_high_word_crossing'})
    assert len(rows)==226 and len({r['name'] for r in rows})==226
    return rows
if __name__=='__main__':
    out=Path(sys.argv[1]);assert not out.exists()
    raw=(json.dumps(cases(),sort_keys=True,indent=2)+'\n').encode();out.write_bytes(raw)
    print(json.dumps({'predeclared_source_graphs':226,'fixture_sha256':hashlib.sha256(raw).hexdigest()},sort_keys=True))
