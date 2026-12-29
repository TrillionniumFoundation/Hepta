"""Exercise the exact score binary, including all field boundaries and raw refusal."""
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
from struct import pack,pack_into,iter_unpack
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'examples/hia_assembler/agent_bridge'))
import cost
from backend import Backend
from trial import check,digest,encoded
from hepta.hia_agent_assembly import assemble_program


def run(classic,fused):
    src=(HERE/'score.hepta').read_bytes()
    check(digest(src)==cost.COST_SOURCE,'source')
    core=assemble_program(src)
    limits=[5,2**43,2**40]+[65536,65536,2**32-1,2**32-1,2**40]*5
    small=[0]*28
    totals=sha256()
    seed=Random(123451)
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        def compiler(path,name):
            engine=Backend(path,name,linker='hia')
            return cost.invoke(engine.code,src,work)
        image=compiler(classic,'classic')
        check(digest(image)==cost.COST_TOOL and image==compiler(fused,'fused'),'compiler')
        path=work/'score'
        path.write_bytes(image)
        path.chmod(0o500)
        def exercise(packet,refuse=False):
            p=subprocess.run([path],input=packet,timeout=10,capture_output=True,cwd=work,env={'PATH':''})
            check(p.returncode==(2 if refuse else 0) and not p.stderr and len(p.stdout)==(0 if refuse else 1024),
                  'exit contract')
            totals.update(encoded([digest(packet),p.returncode,digest(p.stdout)]))
            return list(iter_unpack('<4Q',p.stdout))
        def send(vector):
            rows=exercise(pack('<8s28Q',b'HIACOST1',*vector))
            for key,row in enumerate(rows):
                paid=vector[2] if key else 0
                saved=0
                for i in range(5):
                    if key&(1<<i):
                        nc,nf,dc,df,fee=vector[3+5*i:8+5*i]
                        paid+=fee
                        saved+=nc*dc+nf*df
                ok=key.bit_count()<=vector[0] and paid<=vector[1]
                check(row==(key.bit_count(),paid,saved,int(ok)),'score mismatch')
        good=pack('<8s28Q',b'HIACOST1',*limits)
        refused=[b'',good[:-1],good+b'0',b'HIACOST2'+good[8:]]
        for i,lim in enumerate(limits):
            test=bytearray(good)
            pack_into('<Q',test,8+i*8,lim+1)
            refused.append(bytes(test))
        for data in refused:
            exercise(data,True)
        vectors=[small,limits,[5,0,0]+[65536,65536,0,0,0]*5]
        for _ in range(128):
            vectors.append([seed.randrange(k+1) for k in limits])
        for vector in vectors:
            send(vector)
        check(len(list(work.iterdir()))==1,'residue')
    return dict(schema='hia.experimental.cost-boundaries.v1',source=digest(src),core=core.sha256,
                tool=digest(image),driver=digest(Path(__file__).read_bytes()),refused=len(refused),
                accepted=len(vectors),rows=len(vectors)*32,trace=totals.hexdigest())


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
