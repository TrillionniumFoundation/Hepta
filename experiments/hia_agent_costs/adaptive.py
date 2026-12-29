"""Reprice the same admissible schedules on a second machine, including negative samples."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,unpack,iter_unpack
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import horizon as h
from horizon import need,digest
import ordered
import recalibrate
import switch

MAGIC=b'HIAPATH2'
BIAS=1<<31
SOURCE='a3f33c028e5590c4f0e18d1c05e70aaf7ec2e24be4419849472bea76e6052e37'
X86='b6c73ab02ceb40ad484755d410ab7db3ba290109bcf7fddb9ba0a3ad87ea265c'
ARM='8de2d5672ddd261b2b2efeb472e223646653049497beeb2fd5c1a57bffe39ec0'
CALIBRATION=['d82469a8bd747c7636a26354893531710572b63ece8407b746c2cffd4a128aec',
             'a716e6c367529ef2c51e3214213218b15d6a0520ca1548dc59427c44754de0af',
             'b4d9bb61d4033313486d29f9c777da823e2f3442fc325ee73e5c00db0c63ec73']


def price():
    paths=[HERE/f'calibration{i}.json' for i in range(1,4)]
    need([digest(p) for p in paths]==CALIBRATION,'calibration')
    raw=[json.loads(p.read_bytes()) for p in paths]
    fees=[]
    tables=[]
    for s in raw:
        need(s['inputs']==switch.INPUT and s['source']==digest(HERE/'recalibrate.py')
             and s['driver']==sha256(recalibrate.caller().encode()).hexdigest()
             and all(s[k]==raw[0][k] for k in ('cpu','cpu_info','cpp','flags','caller'))
             and s['calls_per_batch']==1<<20,'settings')
        need(len(s['calls'])==120 and len(s['loads'])==384,'counts')
        diffs=[[] for _ in range(10)]
        for t,(r,k,x,y) in enumerate(s['calls']):
            need(r==t//10 and k==(t%10+3*r)%10 and min(x,y)>0,'paired control')
            diffs[k].append(x-y)
        table=list(map(min,diffs))
        need(all(-BIAS<=v<BIAS for v in table),'signed rate')
        tables.append(table)
        for t,(r,bits,initial,x,y) in enumerate(s['loads']):
            j=t%32
            need(r==t//32 and bits==(11*j+7*r)%32 and initial==(17*j+13*r+5)%32 and min(x,y)>0,'switch')
            n=bits.bit_count()
            if n:
                fees.append((max(x,y)+n-1)//n)
    return dict(fixed_ns=0,per_bit_ns=max(fees),calibration=CALIBRATION,minimum_rates_ns=tables,
                observed_negative_rates=sum(v<0 for table in tables for v in table),
                cpu=raw[0]['cpu_info'],inputs=switch.INPUT,lookup_calls=len(fees)*2)


def period(counts,cap,budget,fee,tables):
    need(0<=cap<=5 and 0<=budget<=1<<43 and 0<=fee<=1<<40,'limits')
    need(len(counts)==10 and all(type(n) is int and 0<=n<=65536 for n in counts),'batches')
    need(len(tables)==3 and all(len(t)==10 and all(type(v) is int and -BIAS<=v<BIAS for v in t)
                               for t in tables),'rate')
    out=pack('<8s3Q',MAGIC,cap,budget,0)
    for i in range(5):
        pairs=[t[j]+BIAS for t in tables for j in (i+5,i)]
        out+=pack('<9Q',counts[i+5],counts[i],fee,*pairs)
    return out


def reference(raw):
    """Reader uses signed prices directly in Python with no score offset."""
    need(0<len(raw)<=512*392 and len(raw)%392==0,'frames')
    frontier={0:(0,())}
    for end in reversed(range(392,len(raw)+1,392)):
        signature,cap,budget,base=unpack('<8s3Q',raw[end-392:end-360])
        need(signature==MAGIC,'magic')
        rows=list(iter_unpack('<9Q',raw[end-360:end]))
        incoming={}
        for new,(total,path) in frontier.items():
            gross=min(sum(row[0]*(row[t]-BIAS)+row[1]*(row[t+1]-BIAS)
                          for k,row in enumerate(rows) if (new>>k)&1) for t in (3,5,7))
            for old in range(32):
                bits=old^new
                price=(base if bits else 0)+sum(row[2] for k,row in enumerate(rows) if bits&(1<<k))
                if bits.bit_count()<=cap and price<=budget:
                    option=(total+price-gross,path+(new,))
                    if old not in incoming or option<incoming[old]:
                        incoming[old]=option
        frontier=incoming
    return (-frontier[0][0],*reversed(frontier[0][1]))


def replay(cmd,raw):
    result=subprocess.run(cmd,input=raw,capture_output=True,timeout=20,env={'PATH':''})
    need(not result.returncode and not result.stderr,'status')
    expected=reference(raw)
    need(result.stdout==pack('<'+'Q'*len(expected),*expected),'trajectory')
    return expected


def inspect_tools(x,a,q):
    source=subprocess.check_output(['sh',HERE/'signed.sh'],timeout=10)
    need(sha256(source).hexdigest()==SOURCE and digest(x)==X86 and digest(a)==ARM and
         digest(q)=='73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943','native identities')


def freeze(x,a,q):
    inspect_tools(x,a,q)
    need(digest(HERE/'paths.json')==ordered.INPUT,'previous')
    config=price()
    jobs=h.examples()
    cases=[]
    for r in json.loads((HERE/'paths.json').read_bytes())['cases']:
        b=r['batches']
        periods=[]
        caps=[]
        for name,count in zip(r['periods'],b,strict=True):
            j=jobs[name]
            need(len(set(j['incremental_ns']))==1 and j['incremental_ns'][0]>0,'symmetric old prices')
            cap=max(0,min(j['max_changes'],(j['budget_ns']-j['fixed_ns'])//j['incremental_ns'][0]))
            # Compare the pricing change on exactly the original state graph.
            need(config['per_bit_ns']*cap<=j['budget_ns'],'incomparable budgets')
            caps.append(cap)
            periods.append(period(count,cap,j['budget_ns'],config['per_bit_ns'],config['minimum_rates_ns']))
        raw=b''.join(periods)
        result=replay([x],raw)
        need(replay([q,a],raw)==result,'cross')
        score,*path=result
        need(score>=0 and path[-1]==0,'terminal')
        cases.append(dict(name=r['name'],batches=b,periods=r['periods'],greedy=r['path'],path=path,
                          original_greedy=r['greedy'],caps=caps,request=sha256(raw).hexdigest(),score_ns=score))
    return dict(schema='hia.experimental.adapted-input.v1',source=digest(Path(__file__)),previous=ordered.INPUT,
                cases=cases,profile=config,order=['ordinary','previous_path','calibrated_path','all'],
                all_respects_budgets=False,includes_build_and_review=False,production=False)


if __name__=='__main__':
    print(json.dumps(freeze(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,separators=(',',':')))
