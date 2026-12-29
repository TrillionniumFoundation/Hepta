"""Batch context scoring for a fixed x86 workload. The emitted masks are proposals only."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from reprice import run as prices, CALIBRATION, PREDICTION, need, digest
from context import choose

X86='7cf925fdd05bd1b5580ca512cf5147f89d8d191b61990ce2c64f7f9a46d1a1d4'
ARM='8af305756531f547bc81646a20688e954594705e781c9ba44d8fc26a6a6a2c9c'
SOURCE='8fd3784ab9d87fd87eb6e3722986eb9804532b7e6de9aba0718493b7ed0e1d65'
PROFILE='0188bd59bc2837819708e18f2ada9019dcab8eb1e343c481faed1eb2108d589a'
CONTEXT='bec317e757a6fbf55a4058a698eed34f4af9627604ecd016d3b64250af5f7e34'
LIMIT=(1<<20)//392
TARGET='x86_64-unknown-linux-gnu'


def freeze():
    paths=[CALIBRATION,CALIBRATION.with_name('run2.json'),HERE/'held-1.json']
    doc=HERE/'context.json'
    need(digest(doc)==CONTEXT and digest(HERE/'forecast.json')==PREDICTION and
         json.loads(doc.read_bytes())['profiles']==[digest(p) for p in paths],'measurement versions')
    rates=[prices(p)['signed_paired_minimum_ns'] for p in paths]
    need(all(type(v) is int and 0<=v<(1<<32) for table in rates for v in table.values()),'unsupported rates')
    return rates


def frame(job,rates):
    fields={'target','profile_sha256','chain_batches','free_batches','max_changes',
            'budget_ns','fixed_ns','incremental_ns','proposal_mask'}
    need(type(job) is dict and set(job)==fields and job['target']==TARGET and
         job['profile_sha256']==PROFILE,'unknown request or stale profile')
    def bound(v,n,optional=False):
        need((optional and v is None) or (type(v) is int and 0<=v<=n),'invalid integer')
    for key,n in [('chain_batches',1<<16),('free_batches',1<<16),('incremental_ns',1<<40)]:
        need(type(job[key]) is list and len(job[key])==5,'expected five items')
        for value in job[key]:
            bound(value,n,key=='incremental_ns')
    bound(job['max_changes'],5)
    bound(job['proposal_mask'],31)
    bound(job['fixed_ns'],1<<40,True)
    bound(job['budget_ns'],1<<43)
    if job['fixed_ns'] is None or None in job['incremental_ns']:
        return None
    packet=struct.pack('<8s3Q',b'HIAPLAN1',job['max_changes'],job['budget_ns'],job['fixed_ns'])
    for i in range(5):
        amounts=[t[f'{i+2}-{m}'] for t in rates for m in ('chain','free')]
        packet+=struct.pack('<9Q',job['chain_batches'][i],job['free_batches'][i],job['incremental_ns'][i],*amounts)
    return packet


def checked(tool,jobs):
    need(type(jobs) is list and 0<len(jobs)<=LIMIT,'request count')
    rates=freeze()
    packets=[frame(job,rates) for job in jobs]
    raw=b''.join(p for p in packets if p)
    code=tool.read_bytes()
    need(sha256(code).hexdigest()==X86 and digest(HERE/'plan.hepta')==SOURCE,'fixed tool')
    response=b''
    if raw:
        with tempfile.TemporaryDirectory() as work:
            exe=Path(work)/'plan'
            exe.write_bytes(code)
            exe.chmod(0o500)
            proc=subprocess.run([exe],cwd=work,capture_output=True,timeout=30,input=raw,env={'PATH':''})
            need(proc.returncode==0 and not proc.stderr and len(proc.stdout)==32*(len(raw)//392),'planner failure')
            response=proc.stdout
    rows=iter(struct.iter_unpack('<4Q',response))
    results=[]
    for job,p in zip(jobs,packets):
        if p is None:
            results.append(dict(decision='retain',mask=0,reason='incomplete_costs'))
            continue
        mask,count,paid,gross=next(rows)
        reference=choose(job,rates)
        need(mask==reference['mask'] and count==mask.bit_count() and paid==reference['fee_ns'] and
             gross-paid==reference['net_ns'],'selection differed')
        results.append(dict(mask=mask,changes=count,fee_ns=paid,modeled_net_ns=gross-paid,
                            proposal_mask=job['proposal_mask'],decision='review' if mask else 'retain'))
    need(next(rows,None) is None,'surplus')
    return dict(schema='hia.experimental.batch-context.v1',target=TARGET,profile=PROFILE,
                contexts=CONTEXT,tool=X86,requests=len(jobs),priced=len(raw)//392,results=results,
                generated_code_executed=False,adoption_authorized=False,performance_proved=False)


if __name__=='__main__':
    body=sys.stdin.buffer.read((2<<20)+1)
    need(len(body)<=2<<20,'request bytes')
    print(json.dumps(checked(Path(sys.argv[1]),json.loads(body)),sort_keys=True,indent=2))
