"""Read-only structural and drift checks. Does not execute a target."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import argparse
import json
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from extension import digest,inventory,need,MIB

CHECKS_SHA='4ba126e9fb6b0054e439ffca4dff7377ba9b2b04bcbda1a8bb4dc6bd247d4d1c'
TRIPLE=['readbuf','mutbuf','mutbuf','u32']


def hashed(s):
    return isinstance(s,str) and bool(re.fullmatch('[a-f0-9]{64}',s))


def check(rows,fixtures):
    checks=[]
    formats=Counter()
    exports=0
    need(len(rows)==60 and sorted(r['index'] for r in rows)==list(range(60)),'inventory')
    for row in rows:
        index=row['index']
        expected=fixtures[index]
        for key in ('path','header','core','source','image'):
            need(row[key]==expected['output' if key=='image' else key],'fixture')
        need(hashed(row['text']) and row['format'] in ('flat','exec','relocatable'),'image')
        fmt=row['format']
        formats[fmt]+=1
        abi=row['abi']
        exports+=len(abi)
        series=row['checks']
        need(series and len(set(r['case'] for r in series))==len(series),'uniqueness')
        need({r['symbol'] for r in series if not r['denied']}==set(abi),'positive symbol coverage')
        for case in series:
            need(all(hashed(case[k]) for k in ('initial','readback','adapter')),'hash')
            need(0<case['steps']<=case['budget']<=40_000_000 and case['bytes_sent']>0,'limits')
            name=case['symbol']
            need(name in abi and type(case['denied']) is bool,'binding')
            if fmt=='relocatable':
                lengths=case['view_lengths']
                width=len(abi[name])-1
                size=16*(len(lengths)+1)+sum(lengths)
                need(not case['denied'] and len(case['args'])+len(lengths)==width,'export ABI')
                need(case['bytes_sent']==size and case['bytes_compared']==size+8,'guarded return')
                need(len(lengths)==len(case['changed']) and
                     all(0<=c<=n for c,n in zip(case['changed'],lengths,strict=True)),'changed bytes')
                need(not lengths or case['changed'][0]==0,'shared input')
            else:
                o,w=case['capacity']
                need(abi[name]==TRIPLE and case['bytes_compared']==o+w+4<=8*MIB and min(o,w)>0,'readback')
                need(hashed(case['output']) and hashed(case['state']),'state')
                if case['denied']:
                    need(case['result']==0xffffffff,'refusal')
                elif index==26 and case['case']=='plain':
                    need(case['result']==0,'no prefix')
                else:
                    need(0<case['result']<=o and hashed(case['used']),'length')
        if fmt!='relocatable':
            need(sum(r['denied'] for r in series)==1,'missing negative')
        checks.extend(series)
    denied=sum(r['denied'] for r in checks)
    need((exports,formats['relocatable'],len(checks),denied)==(61,31,139,29),'case count')
    return dict(files=len(rows),entries=exports,formats=dict(formats),explicit_headers=sum(bool(r['header']) for r in rows),
                native_vm_pairs=len(checks),positive=len(checks)-denied,denied=denied,
                vm_steps=sum(r['steps'] for r in checks),peak_steps=max(r['steps'] for r in checks),
                bytes_compared=sum(r['bytes_compared'] for r in checks),
                changed_view_pairs=sum(any(r.get('changed',[])) for r in checks))


def negative_controls(rows,fixtures):
    n=0
    for kind in ('drop','duplicate','digest','missing-negative','missing-positive','over-budget',
                 'incomplete-readback','wrong-refusal','changed-input'):
        copy=deepcopy(rows)
        row=next(r for r in copy if r['index']==0)
        if kind=='drop':
            copy.pop()
        elif kind=='duplicate':
            copy[-1]=copy[0]
        elif kind=='digest':
            row['core']='0'*64
        elif kind=='missing-negative':
            row['checks'].pop()
        elif kind=='missing-positive':
            row['checks'].pop(0)
        elif kind=='over-budget':
            row['checks'][0]['steps']=40_000_001
        elif kind=='incomplete-readback':
            row['checks'][0]['bytes_compared']-=1
        elif kind=='wrong-refusal':
            row['checks'][-1]['result']=0
        else:
            r=next(r for r in copy if r['index']==44)
            r['checks'][0]['changed'][0]=1
        try:
            check(copy,fixtures)
        except ValueError:
            n+=1
        else:
            raise ValueError('false positive '+kind)
    return n


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',required=True,type=Path)
    p.add_argument('--observed',required=True,type=Path)
    args=p.parse_args()
    fixtures=inventory(args.root)
    raw=args.observed.read_bytes()
    rows=[json.loads(line) for line in raw.splitlines()]
    summary=check(rows,fixtures)
    summary.update(report_controls=negative_controls(rows,fixtures),checks_sha256=digest(raw))
    need(digest(raw)==CHECKS_SHA,'changed evidence')
    print(json.dumps(summary,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
