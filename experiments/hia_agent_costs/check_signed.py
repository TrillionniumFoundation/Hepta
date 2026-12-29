"""Differential signed-cost checks, exact independent short paths and score bounds."""
from itertools import product
import json
from pathlib import Path
import random
from struct import pack
import subprocess
import sys
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import adaptive as a
from horizon import need,digest,sha256


def score_bounds():
    i,t,e,f,w=z.Ints('i score exposed fee encoded')
    bias=1<<60
    gain=10*65536*(1<<31)
    cap=6*(1<<40)
    max_weight=2*(1<<31)-1
    valid=z.And(i>=1,i<=512,e>=0,e<=10*65536,f>=0,f<=cap,w>=0,w<=e*max_weight,
                t>=bias-(i-1)*(gain+cap),t<=bias+(i-1)*gain)
    price=t-f+w
    actual=price-e*(1<<31)
    cases=[
        ('intermediate',z.Or(price<=0,price>=1<<61)),
        ('offset product',z.Or(e*(1<<31)<0,e*(1<<31)>gain)),
        ('strictly positive',z.Or(t-f<=0,actual<=0,actual>=1<<61)),
        ('score induction',z.Or(actual<bias-i*(gain+cap),actual>bias+i*gain))]
    for key,bad in cases:
        s=z.Solver()
        s.add(valid,bad)
        need(s.check()==z.unsat,key)
    # An old offset that only covers fees can be exhausted by negative returns.
    s=z.Solver()
    s.add(valid,i==512,e==10*65536,w==0,(1<<53)-i*e*(1<<31)<=0)
    need(s.check()==z.sat,'negative control')
    return [k for k,_ in cases]


def oracle(cases):
    # Enumerate whole paths from scratch with the original signed Python values.
    steps=[]
    for counts,cap,funds,fee,tables in cases:
        gross=[min(sum(counts[i]*row[i] for i in range(10) if m&(1<<(i%5))) for row in tables)
               for m in range(32)]
        steps.append((cap,funds,fee,gross))
    best=None
    for prefix in product(range(32),repeat=len(cases)-1):
        before=0
        net=0
        for now,(cap,funds,fee,gain) in zip((*prefix,0),steps,strict=True):
            count=(now^before).bit_count()
            if count>cap or count*fee>funds:
                break
            net+=gain[now]-count*fee
            before=now
        else:
            rank=(-net,prefix[::-1])
            if best is None or rank<best:
                best=rank
    return (-best[0],*best[1][::-1],0)


def check(x,b,q):
    a.inspect_tools(x,b,q)
    need(a.freeze(x,b,q)==json.loads((HERE/'priced.json').read_bytes()),'frozen')
    rng=random.Random(89832)
    def item(values,count=1,fee=0):
        return ([count]*10,5,1<<43,fee,[values*2]*3)
    low=item([-a.BIAS]*5,65536,1<<40)
    high=item([a.BIAS-1]*5,65536,1<<40)
    blank=item([0]*5,0)
    cases=[[low]*512,[high]*512,[low,high]*256,[high,low,high,blank]]
    for mask in range(32):
        cases.append([item([1 if (mask>>i)&1 else -1 for i in range(5)]),blank])
    for n in (2,3,4,8,16):
        for _ in range(4):
            def number():
                return rng.choice([-a.BIAS,-20,-1,0,1,a.BIAS-1,rng.randrange(-a.BIAS,a.BIAS)])
            cases.append([([rng.choice([0,1,25,65536]) for _ in range(10)],
                 rng.randrange(6),rng.choice([0,100,1<<43]),rng.choice([0,7,1<<40]),
                 [[number() for _ in range(10)] for _ in range(3)]) for _ in range(n)])
    full=0
    paths=0
    summaries=[]
    for i,c in enumerate(cases):
        raw=b''.join(a.period(*p) for p in c)
        r=a.replay([x],raw)
        need(a.replay([q,b],raw)==r,'architectures')
        if len(c)<=4:
            full+=1
            paths+=32**(len(c)-1)
            need(r==oracle(c),'exhaustive')
        if i==0:
            need(not any(r),'retain through negative periods')
        if i==1:
            need(r[1:-1]==(31,)*511 and r[0]==511*10*65536*(a.BIAS-1)-10*(1<<40),'ceiling')
        if 4<=i<36:
            need(r[1]==i-4,'mixed sign choice')
        summaries.append((sha256(raw).hexdigest(),r))
    t=a.period(*high)
    bad=[b'',b'HIAPATH1'+t[8:],t[:-1],t*513,t+bytes(392)]
    for i in range(5):
        for j in range(6):
            at=32+72*i+24+8*j
            bad.append(t+t[:at]+pack('<Q',1<<32)+t[at+8:])
    for cmd in [[x],[q,b]]:
        for packet in bad:
            p=subprocess.run(cmd,input=packet,capture_output=True,timeout=20,env={'PATH':''})
            need(p.returncode==2 and not p.stdout and not p.stderr,'invalid')
    return dict(schema='hia.experimental.signed-context.v1',sequences=len(cases),periods=sum(map(len,cases)),
                exhaustive_sequences=full,exhaustive_paths=paths,invalid_per_target=len(bad),all_negative_retained=True,
                profile=digest(HERE/'priced.json'),source=a.SOURCE,x86=a.X86,arm=a.ARM,
                files={k:digest(HERE/k) for k in ('signed.sh','offset.hia.inc','adaptive.py','check_signed.py')},
                results=sha256(json.dumps(summaries).encode()).hexdigest(),z3=z.get_version_string(),
                bounds_unsat=score_bounds(),control_sat=1,translation_proved=False,physical_arm=False)


if __name__=='__main__':
    print(json.dumps(check(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
