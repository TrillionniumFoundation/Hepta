"""Check exhaustive finite masks on both HIA targets and bound the framing arithmetic."""
import json
from pathlib import Path
import random
from struct import pack,unpack,iter_unpack
import subprocess
import sys
from tempfile import TemporaryDirectory
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import batch_plan as plan
from batch_plan import LIMIT,need
from hashlib import sha256

EMU='73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'


def pin(b):
    return sha256(b).hexdigest()


def oracle(buf):
    rows=[]
    for p in range(0,len(buf),392):
        h,allowed,budget,fixed=unpack('<8s3Q',buf[p:p+32])
        need(h==b'HIAPLAN1','header')
        entries=list(iter_unpack('<9Q',buf[p+32:p+392]))
        eligible=[]
        for i in range(32):
            group=[r for j,r in enumerate(entries) if (i>>j)&1]
            fee=sum(r[2] for r in group)+(fixed if i else 0)
            gross=min(sum(r[0]*r[a]+r[1]*r[a+1] for r in group) for a in (3,5,7))
            if len(group)<=allowed and fee<=budget:
                eligible.append((fee-gross,len(group),fee,i,gross))
        net,count,fee,i,gross=min(eligible)
        need(net<=0,'empty should be feasible')
        rows.append(pack('<4Q',i,count,fee,gross))
    return b''.join(rows)


def synthetic():
    rng=random.Random(4980456)
    def make(items,changes=5,budget=1<<43,fixed=0):
        return pack('<8s3Q',b'HIAPLAN1',changes,budget,fixed)+b''.join(pack('<9Q',*r) for r in items)
    def item(n=1,fee=0,value=10):
        return [n,n,fee]+[value]*6
    for mask in range(32):
        yield make([item(n=(mask>>i)&1) for i in range(5)])
    yield make([item(1<<16,1<<40,(1<<32)-1)]*5,fixed=1<<40)
    yield make([item()]*5,changes=1)
    yield make([item()]*5,changes=0)
    yield make([item()]*5,fixed=100)
    yield make([item(fee=1)]*5,budget=2)
    yield make([item(fee=2,value=11),item()]+[item(0)]*3,changes=1)
    # Complementary measurements. Taking each item's minimum separately would return zero.
    yield make([[1,0,1,50,0,0,0,30,0],[1,0,1,0,0,50,0,30,0]]+[item(0)]*3)
    for n in range(LIMIT-39):
        def number(cap):
            return rng.choice([0,1,cap,rng.randint(0,cap),rng.randint(0,12)])
        values=[[number(1<<16),number(1<<16),number(1<<40)]+[number((1<<32)-1) for _ in range(6)] for i in range(5)]
        yield make(values,rng.randrange(6),number(1<<43),number(1<<40))


def bounds():
    n,p,c,b=z.Ints('frames cursor changes index')
    maximum=1<<20
    checks=[]
    def prove(name,condition):
        solver=z.Solver()
        solver.add(condition)
        need(solver.check()==z.unsat,name)
        checks.append(name)
    prove('frame extents',z.And(1<=n,392*n<=maximum,p>=0,p<n,b>=0,b<5,
          z.Or(392*p+32+72*b+64+8>392*n,32*p+32>maximum,392*p+392>=1<<64)))
    prove('output size',z.And(n>=0,392*n<=maximum,32*n>=(1<<32)))
    v,g=z.Ints('rate batches')
    prove('monetary sums',z.And(c>=0,c<=5,v>=0,v<1<<32,g>=0,g<=1<<16,
          z.Or(c*2*g*v>=1<<64,(c+1)*(1<<40)>=1<<64)))
    return checks


def test(x,arm,qemu):
    for p,d in ((x,plan.X86),(arm,plan.ARM),(qemu,EMU),(HERE/'plan.hepta',plan.SOURCE)):
        need(plan.digest(p)==d,'tool')
    jobs={k:r['request'] for k,r in json.loads((HERE/'forecast.json').read_bytes())['forecasts'].items()}
    results=plan.checked(x,list(jobs.values()))
    rates=plan.freeze()
    measured=b''.join(plan.frame(j,rates) or b'' for j in jobs.values())
    varied=b''.join(synthetic())
    need(len(varied)==LIMIT*392,'packet count')
    reference=oracle(varied)
    need([m for m,*_ in iter_unpack('<4Q',reference[:1024])]==list(range(32)),'every mask')
    need([m for m,*_ in iter_unpack('<4Q',reference[1024:39*32])]==[31,1,0,0,3,2,3],'edge controls')
    unit=varied[:392]
    invalid=[b'',unit[:-1],unit+b'!',unit+unit[:17],unit+bytes(392),varied+b'x']
    limits=[0,5,1<<43,1<<40]+([1<<16,1<<16,1<<40]+[(1<<32)-1]*6)*5
    for i,value in enumerate(limits):
        bad=unit[:8*i]+pack('<Q',value+1)+unit[8*i+8:]
        invalid.append(unit+bad)
    commands=([x],[qemu,arm])
    with TemporaryDirectory() as tmp:
        def run(cmd,data,status=0):
            r=subprocess.run(cmd,cwd=tmp,capture_output=True,timeout=75,input=data,env={'PATH':''})
            need(r.returncode==status and not r.stderr and (status==0 or not r.stdout),str(len(data))+' '+str(r.returncode))
            return r.stdout
        for cmd in commands:
            need(run(cmd,measured)==oracle(measured),'profiles')
            need(run(cmd,varied)==reference,'table')
            for bad in invalid:
                run(cmd,bad,2)
        need(not any(Path(tmp).iterdir()),'side effects')
    return dict(schema='hia.experimental.plan-batch.v1',source=plan.SOURCE,host=plan.digest(HERE/'batch_plan.py'),
                checker=plan.digest(Path(__file__)),arm=plan.ARM,x86=plan.X86,emulator=EMU,
                rows=LIMIT,bytes=len(varied),subsets_checked=32*(LIMIT+10),invalid_per_target=len(invalid),
                all_masks_reached=True,records=pin(varied),answers=pin(reference),oracle=pin(oracle(measured)),
                results=results,order=list(jobs),integer_bounds_unsat=bounds(),z3=z.get_version_string(),
                translation_proved=False,physical_device=False)


if __name__=='__main__':
    print(json.dumps(test(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
