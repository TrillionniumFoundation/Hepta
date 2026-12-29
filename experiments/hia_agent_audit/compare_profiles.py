"""Separate route selection from a real compilation refusal on the measured sources."""
from collections import Counter
from pathlib import Path
import json

def require(test, message):
    if not test:
        raise ValueError(message)

def combine(flat, profiles):
    require(flat['head']==profiles['head'], 'wrong source')
    totals = flat['counts']
    require(totals['same_native_core_json']+totals['json_separate']==flat['files'], 'frontend inventory')
    require(totals.get('only_direct_refuses',0)==0, 'unexpected direct refusal')
    exceptions = {r['path']:r for r in flat['exceptions']}
    require(len(exceptions)==len(flat['exceptions'])==totals['same_native_core_json']-totals['same_machine_bytes'],
            'flat results')
    require(Counter(r['outcome'] for r in exceptions.values())==
            Counter({k:v for k,v in totals.items() if 'refuse' in k}), 'flat refusal counts')
    matched = Counter(flat=totals['same_machine_bytes'])
    selected = set()
    observed = Counter()
    for r in profiles['rows']:
        name = r['path']
        require(r['profile'] in ('elf','exec') and name not in selected, 'repeated or unknown profile')
        selected.add(name)
        item = exceptions.pop(name)
        require(r['core']==item['core'] and r['wire_sha256']==item['v1_json_sha256']==item['v2_json_sha256']
                and r['direct_exit']==item['direct_compiler_exit'], 'different subjects')
        if r['selected_exit']==0:
            require(item['outcome']=='only_json_refuses' and r['direct_exit']==0 and r['bytes']>0,
                    'unmatched output')
            matched[r['profile']]+=1
            observed[r['profile']+'_same_bytes']+=1
        else:
            require(item['outcome']=='both_refuse' and r['direct_exit']!=0, 'different refusal')
            observed[r['profile']+'_refused']+=1
    require(observed==profiles['counts'], 'profile counts')
    residual = [r['path'] for r in exceptions.values() if r['outcome']!='both_refuse']
    refused = sorted([r['path'] for r in profiles['rows'] if r['selected_exit']!=0]+
                     [r['path'] for r in exceptions.values() if r['outcome']=='both_refuse'])
    require(sum(matched.values())+len(refused)+len(residual)==totals['same_native_core_json'],
            'wrong denominator')
    return dict(head=flat['head'], matched=matched, same_machine_bytes=sum(matched.values()),
                assembly_inputs=totals['same_native_core_json'], both_refused=refused,
                unresolved=sorted(residual), external_execution=False)

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    result=combine(*(json.loads((here/name).read_bytes()) for name in
                     ('flat-1d4bfca.json','nonflat-1d4bfca.json')))
    print(json.dumps(result,indent=2,sort_keys=True))
