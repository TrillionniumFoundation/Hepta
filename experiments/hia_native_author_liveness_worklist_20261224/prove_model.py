"""Independent exhaustive small directed-graph closure and bounded arithmetic."""
import argparse,hashlib,json,struct
from pathlib import Path
from frame import *
def prove():
    cases=0;digest=hashlib.sha256()
    for n in range(4):
        for mask in range(1<<(n*n)):
            a=[(i,j) for i in range(n) for j in range(n) if mask&(1<<(i*n+j))]
            # Independent Boolean Warshall transitive closure with reflexivity.
            reach=[[i==j or bool(mask&(1<<(i*n+j))) for j in range(n)] for i in range(n)]
            for k in range(n):
                for i in range(n):
                    for j in range(n):reach[i][j]=reach[i][j] or (reach[i][k] and reach[k][j])
            for root in range(1<<n):
                roots=[i for i in range(n) if root&(1<<i)]
                expect=bytes(any(reach[r][j] for r in roots) for j in range(n))
                frame=pack([(1,0)]*n,[(r,1) for r in roots],a)
                code,actual=reference(frame,32+n,(2*n+1)*8)
                assert code==32+n and actual[32:]==expect and struct.unpack_from('<Q',actual,24)[0]==sum(expect)
                w=workspace_reference(frame,(2*n+1)*8)
                queue=[struct.unpack_from('<Q',w,i*8)[0] for i in range(sum(expect))]
                assert len(queue)==len(set(queue)) and set(queue)=={i for i,x in enumerate(expect) if x}
                digest.update(struct.pack('<QQQ',n,mask,root)+expect);cases+=1
    for n in range(MAX_SLOTS+1):
        assert 0<=32+n<=LIMIT and 8*(2*n+1)<=LIMIT
        if n:assert 8*(n-1)+8<=8*n and 8*(n+n)+8==8*(2*n+1)
    assert 40+16*(MAX_SLOTS+MAX_USES+MAX_ARCS)<1<<64
    return {'status':'EXHAUSTIVE_SMALL_GRAPH_MODEL_PASS','cases':cases,'all_graph_n_0_to_3':True,'arithmetic_slot_extents':MAX_SLOTS+1,'digest':digest.hexdigest(),'scope':'independent model, not native evidence'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(prove(),indent=2,sort_keys=True)+'\n')
