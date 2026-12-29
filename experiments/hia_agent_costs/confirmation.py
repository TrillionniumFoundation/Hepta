"""Apply a review rule to fixed comparisons, never authorize activation."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from struct import pack
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from horizon import digest,need
import report_reprice

PLAN='82c1da64b7f11e0e329c0496d5b506c18201fcbc5068087fcef558f8c408f959'
SOURCE='0e9c832554821eae2840bcdd0f3c7dfb1f09ac73116c92797f9213427ad74493'
X86='02b723a1188b0f6a99fe17768629379e82b576b24dcc62a0f36c12b2ba6c25c0'
ARM='79be3775837da1bc8a359ecc503b1e57568052bc76f947d0b8af93b5b3c9b8f4'
LIMIT=1<<43
CONFIRM=['11abf96e2f18b7e39225088f587055d1f0f07bc79ac3c1ce71210a27733d13df', '1ba800059c896422a3deff0df4d7f3d9cadb1cfd5de5b2e08e90fa35e925c559']


def encode(pairs,extra):
    need(len(pairs)==4 and all(len(p)==8 for p in pairs),'trials')
    return pack('<8sQ',b'HIAWIN01',extra)+b''.join(pack('<QQ',a,b) for trial in pairs for a,b in trial)


def predicted(pairs,extra):
    wins=[sum(a-b>extra for a,b in trial) for trial in pairs]
    return wins+[int(min(wins)>=7)]


def execute(cmd,raw,ref):
    r=subprocess.run(cmd,input=raw,env={'PATH':''},timeout=10,capture_output=True)
    if ref is None:
        need(r.returncode==2 and not r.stderr and not r.stdout,'rejection')
    else:
        need(r.returncode==0 and not r.stderr and r.stdout==pack('<5Q',*ref),'different verdict')


def observations():
    plan=HERE/'confirmation-plan.json'
    need(digest(plan)==PLAN,'rule')
    policy=json.loads(plan.read_bytes())
    baseline=HERE/'reprice-test.json'
    need(digest(baseline)==policy['previous_report'] and
         report_reprice.run()==json.loads(baseline.read_bytes()),'previous results')
    matrix=HERE/'priced.json'
    need(digest(matrix)==policy['trial_manifest'],'pricing')
    data=json.loads(matrix.read_bytes())
    files=[HERE/f'held-price{k}.json' for k in range(1,5)]
    pins=list(map(digest,files))
    need(len(set(pins))==4 and pins[2:]==CONFIRM,'fresh measurements')
    raw=[json.loads(p.read_bytes()) for p in files]
    # Timings are allowed to vary. Source, caller, masks, checksums and counts stay fixed.
    def fixed(d):
        logs=d['rows']
        need(len(logs)==48 and all(len(v)==19 and all(v[i]>v[i+1]>0 for i in (3,7,11,15))
                                  for v in logs),'rows')
        return dict(d,rows=[v[:3]+[x for i in (5,9,13,17) for x in v[i:i+2]] for v in logs])
    need(all(fixed(v)==fixed(raw[0]) for v in raw[1:]),'control changes')
    samples={}
    chosen=[]
    for i,j in enumerate(data['cases']):
        pairs=[[(v[7],v[11]) for v in d['rows'] if v[1]==i] for d in raw]
        changed=j['greedy']!=j['path']
        eligible=changed and min(predicted(pairs,0)[:2])>=7
        if eligible:
            chosen.append(j['name'])
        samples[j['name']]=dict(pairs=pairs,changed=changed,prior_eligible=eligible,request=j['request'],
                                previous=j['greedy'],candidate=j['path'])
    need(chosen==policy['prior_eligible'],'prior selection')
    return samples,pins


def evaluate(cmd,entry,extra):
    need(type(extra) is int and 0<=extra<=LIMIT,'charge')
    pairs=entry['pairs']
    reference=predicted(pairs,extra)
    execute(cmd,encode(pairs,extra),reference)
    eligible=entry['prior_eligible'] and bool(reference[-1])
    return dict(wins=reference[:4],extra_ns=extra,decision='review' if eligible else 'retain',
                reason='unchanged' if not entry['changed'] else 'earlier_evidence' if not entry['prior_eligible']
                    else 'paired_measurements' if eligible else 'insufficient_after_cost',
                proposed=entry['candidate'],review_path=entry['candidate'] if eligible else entry['previous'])


def checked(x,arm,q):
    for p,h in [(x,X86),(arm,ARM),(q,'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'),
                (HERE/'paired.hepta',SOURCE)]:
        need(digest(p)==h,'tool')
    samples,files=observations()
    all_=[]
    for cmd in ([x],[q,arm]):
        rows={}
        for key,item in samples.items():
            pairs=item['pairs']
            differences=[[a-b for a,b in trial] for trial in pairs]
            break_even=min(sorted(trial)[1] for trial in differences)
            decisions=[evaluate(cmd,item,n) for n in sorted({0,max(0,break_even-1),max(0,break_even),LIMIT})]
            need(decisions[-1]['decision']=='retain','cost refusal')
            rows[key]=dict(changed=item['changed'],prior_eligible=item['prior_eligible'],
                           paired_median_ns_by_launch=[median(x) for x in differences],
                           future_median_ns=median(differences[2]+differences[3]),
                           zero_cost_decision=decisions[0],strict_cost_ceiling_ns=break_even,
                           other_decisions=decisions[1:])
        valid=0
        for i in range(4):
            for count in range(9):
                trials=[[(LIMIT,1)]*8 for _ in range(4)]
                trials[i]=[(4,1)]*count+[(3,1)]*(8-count)
                execute(cmd,encode(trials,2),predicted(trials,2))
                valid+=1
        unit=encode([[(3,2)]*8]*4,0)
        invalid=[b'',unit[:-1],unit+b'x',bytes(528),unit[:8]+pack('<Q',LIMIT+1)+unit[16:]]
        for i in (16,24,144,272,400,512,520):
            for v in (0,LIMIT+1):
                invalid.append(unit[:i]+pack('<Q',v)+unit[i+8:])
        for buf in invalid:
            execute(cmd,buf,None)
        all_.append(rows)
    need(all_[0]==all_[1],'cross')
    return dict(schema='hia.experimental.paired-check.v1',plan=PLAN,files=files,source=SOURCE,
                checker=digest(Path(__file__)),x86=X86,arm=ARM,rows=all_[0],controls_per_host=valid,
                refused_per_host=len(invalid),fresh_launches=2,independent_exposure_patterns=False,
                adopted=False,emulated_arm=True,performance_proved=False)


if __name__=='__main__':
    print(json.dumps(checked(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
