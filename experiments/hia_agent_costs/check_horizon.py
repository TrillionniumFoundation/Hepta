"""Check two native planners, brute-force short trajectories and bound integer arithmetic."""
from itertools import product
from pathlib import Path
from struct import pack,unpack_from,iter_unpack
import json
import random
import subprocess
import sys
import tempfile
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import horizon as h
from horizon import need,digest,sha256
from check_batch import synthetic,EMU
import paths
import ordered


def brute(frames):
    """Full product enumeration, explicitly replay each transition from zero."""
    terms=[]
    for packet in frames:
        signature,allowed,budget,charge=unpack_from('<8s3Q',packet)
        need(signature==h.MAGIC,'frame')
        options={}
        gross={}
        for i in range(32):
            fees=charge if i else 0
            exposure=[0]*3
            for j,(a,b,f,*r) in enumerate(iter_unpack('<9Q',packet[32:])):
                if i>>j & 1:
                    fees+=f
                    for k in range(3):
                        exposure[k]+=r[k*2]*a+r[k*2+1]*b
            gross[i]=min(exposure)
            if fees<=budget and i.bit_count()<=allowed:
                options[i]=fees
        terms.append((options,gross))
    best=None
    for prefix in product(range(32),repeat=len(terms)-1):
        old=0
        value=0
        for new,(fees,gross) in zip((*prefix,0),terms,strict=True):
            change=old^new
            if change not in fees:
                break
            value+=gross[new]-fees[change]
            old=new
        else:
            entry=(-value,prefix[::-1])
            if best is None or entry<best:
                best=entry
    return -best[0],list(reversed(best[1]))+[0]


def bounds():
    n,t,i,j=z.Ints('n t mask previous')
    gross,base,price,score=z.Ints('gross base price score')
    cases=[]
    def check(label,assume,failure):
        s=z.Solver()
        s.set(timeout=5000)
        s.add(assume,failure)
        need(s.check()==z.unsat,label)
        cases.append(label)
    valid=z.And(n>=1,n<=512,t>=1,t<=n,i>=0,i<32,j>=0,j<32)
    check('frame and return bounds',valid,z.Or(392*t>200704,8*n+8>4104,8*t<8,8*t+8>8*n+8))
    check('score and parent rows',valid,z.Or(t*512+256+i*8+8>262656,
        (t-1)*512+j*8+8>t*512,t*512+i*8+8>t*512+256,t*512-512<0))
    x,y=z.BitVecs('key prior',64)
    check('five bit cast and fee address',z.And(z.ULT(x,32),z.ULT(y,32)),z.Or(
        z.UGE(x^y,32),z.UGT(262656+8*(x^y)+8,262912),z.ULT(262656+8*(x^y),262656)))
    a,b,m=z.Ints('count rate active')
    check('gain upper bound',z.And(a>=0,a<=65536,b>=0,b<(1<<32),m>=0,m<=5),
          2*m*a*b>=10*(1<<48))
    check('transition price distinct from rejection',z.And(base>=0,base<=1<<40,m>=0,m<=5),
          base+m*(1<<40)>=1<<43)
    origin=1<<53
    maximum=10*(1<<48)
    peak=6*(1<<40)
    limits=z.And(valid,price>=0,price<=peak,gross>=0,gross<maximum,
                 score>=origin-(t-1)*peak,score<=origin+(t-1)*maximum)
    check('score induction',limits,z.Or(score-price<=0,score-price+gross>=1<<61,
          score-price+gross<origin-t*peak,score-price+gross>origin+t*maximum))
    check('unchanged reachable gives zero lower bound',z.And(score>=origin,price==0,gross==0),
          score-price+gross<origin)
    s=z.Solver()
    s.add(valid,score==1<<51,t==512,score<t*peak)
    need(s.check()==z.sat,'control')
    return cases


def test(x,arm,q):
    for p,pin in ((x,h.X86),(arm,h.ARM),(q,EMU),(HERE/'horizon.hepta',h.SOURCE),
                  (HERE/'plan.hepta',h.batch.SOURCE),(HERE/'paths.json',ordered.INPUT)):
        need(digest(p)==pin,str(p))
    common=(HERE/'plan.hepta').read_text().split('fn valid_rows')[1].split('fn best')[0]
    need((HERE/'horizon.hepta').read_text().split('fn valid_rows')[1]==common,'common routines')
    frozen=paths.freeze(x)
    need(frozen==json.loads((HERE/'paths.json').read_bytes()),'campaign')
    data=[h.MAGIC+b[8:] for b in synthetic()]
    cases=[[frame,data[0]] for frame in data[:39]]
    rng=random.Random(395281)
    for n in [1,2,3,4,5,8,16,32,128,511,512]:
        cases.extend([rng.choices(data,k=n) for _ in range(3)])
    cases.extend([[data[32]]*512,[data[0]]*512])
    profiles=h.examples()
    rates=h.batch.freeze()
    for job in frozen['cases']:
        cases.append([h.MAGIC+h.batch.frame(dict(profiles[k],proposal_mask=0),rates)[8:] for k in job['periods']])
    brute_count=0
    expected=[]
    for i,frames in enumerate(cases):
        raw=b''.join(frames)
        ref=h.evaluate(raw)
        net,path=ref['modeled_net_ns'],ref['path']
        if i<32:
            need(path==[i,0],'all masks')
        if len(frames)<=4:
            need(brute(frames)==(net,path),'enumeration')
            brute_count+=32**(len(frames)-1)
        expected.append((raw,pack('<'+'Q'*(1+len(path)),net,*path)))
    unit=data[0]
    bad=[b'',unit[:391],unit+b'x',unit+bytes(392),unit*513,unit*511+unit[:-1],b'HIAPLAN1'+unit[8:]]
    limits=[0,5,1<<43,1<<40]+([1<<16,1<<16,1<<40]+[(1<<32)-1]*6)*5
    for i,m in enumerate(limits):
        bad.append(unit+unit[:8*i]+pack('<Q',m+1)+unit[8*i+8:])
    with tempfile.TemporaryDirectory() as tmp:
        for cmd in ([x],[q,arm]):
            def run(data,status=0):
                p=subprocess.run(cmd,input=data,env={'PATH':''},cwd=tmp,capture_output=True,timeout=30)
                need(not p.stderr and p.returncode==status,'execution')
                return p.stdout
            for raw,out in expected:
                need(run(raw)==out,'schedule')
            for raw in bad:
                need(not run(raw,2),'partial output')
        need(not list(Path(tmp).iterdir()),'work files')
    a=profiles['mixed']
    b=profiles['empty']
    for k in ('unknown','one_missing'):
        r=h.checked(x,[a,profiles[k],b])
        need(r['path']==[0,0,0] and r['decision']=='retain','missing costs')
    rejected=[[],[a],[a,a],[a]*512+[b],[dict(a,budget_ns=True),b],
              [dict(a,proposal_mask=31),b],[dict(a,target='other'),b],[dict(a,profile_sha256=''),b]]
    for job in rejected:
        try:
            h.checked(x,job)
        except ValueError:
            continue
        raise ValueError('request accepted')
    frames=sum(map(len,cases))
    return dict(schema='hia.experimental.horizon-check.v1',source=h.SOURCE,host=digest(HERE/'horizon.py'),
                checker=digest(Path(__file__)),x86=h.X86,arm=h.ARM,emulator=EMU,campaign=ordered.INPUT,
                driver=sha256(ordered.driver().encode()).hexdigest(),z3=z.get_version_string(),
                arithmetic_unsat=bounds(),control_sat=1,full_translation_proved=False,
                sequences=len(cases),frames=frames,edge_visits_per_target=frames*1024,
                exhaustive_sequences=sum(len(r)<=4 for r in cases),exhaustive_paths=brute_count,
                malformed_per_target=len(bad),request_rejections=len(rejected),unpriced_retained=2,
                all_masks_reached=True,answers=sha256(b''.join(out for _,out in expected)).hexdigest(),
                physical_arm=False,performance_proved=False,adoption_authorized=False)


if __name__=='__main__':
    print(json.dumps(test(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
