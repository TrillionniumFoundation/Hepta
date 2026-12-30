"""Check the two ledgers, action tapes, instruction counts and fixed outcomes."""
from collections import Counter
from pathlib import Path
import argparse
import json
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import replay_states as rs
from replay_states import pin,digest,need

# This check can also run without an installed HIA toolchain or native execution.
LEDGER='271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681'
FIRST='e372a9035401ef55c4ba1f0ea6c2aea4e08fb04327015c00dbebe714762af499'
OBJECTS=[
    'ab7c0e42f7fab7cb4a96fa867e7d5fb920db814c622c3a098e9945797c1d1cbc',
    'e36168332942552ad51fe5c786e7a3ada1bf99aa4069abfe1c937049f91f9290',
    'a0c235e14687b7070b711200078b4b589781dce0b35563d64b7d463c8706cfe9',
]
HEAD='examples/hia_bootstrap/'


def check_hash(value):
    need(re.fullmatch('[a-f0-9]{64}',value),'bad digest')


def registry(raw):
    rows=list(map(json.loads,raw.splitlines()))
    table={r['path']:r for r in rows}
    need(len(rows)==len(table),'duplicated path')
    return table


def ledger_entries(rows,ledger,first):
    paths=set()
    for row in rows:
        path=row['path']
        need(path not in paths and path in first and path in ledger,'unexpected image inventory')
        need(row['object']==ledger[path]['sha256'] and row['elf']==first[path]['elf'],'object identity')
        paths.add(path)
    return paths


def transitions(rows,paired):
    steps,calls=0,0
    fixtures=Counter()
    for row in rows:
        check_hash(row['trace'])
        need(row['vm_steps']>=row['calls']>0 and row['calls']==sum(row['results'].values())==
             sum(row['fixtures'].values()),'invalid steps')
        if paired:
            for key,sha in row['adapters'].items():
                check_hash(sha)
                need(re.fullmatch(r'[1-9]\d*/\d+',key),'buffer shape')
            need(row['adapters'] and 0<=row['nonempty']<=row['calls'],'adapter profile')
        else:
            check_hash(row['adapter'])
            for key in ('input','reply','state','final'):
                check_hash(row['first'][key])
            need(row['first']['fixture'] in row['fixtures'] and
                 str(row['first']['status']) in row['results'],'first event')
            if row['prior_gap']:
                need(row['input_bytes']==128 and row['first']['input']!=digest(b'') and
                     row['first']['state']!=digest(bytes(row['workspace_bytes'])),'no prior state')
        steps+=row['vm_steps']
        calls+=row['calls']
        fixtures.update(row['fixtures'])
    return dict(calls=calls,images=len(rows),steps=steps,fixtures=fixtures)


def packets(rows):
    checks=[]
    for row in rows:
        local=row['checks']
        need(len({c['case'] for c in local})==len(local)>0,'duplicate or absent case')
        need(any(c.get('group')!='negative' for c in local),'negative-only')
        for c in local:
            check_hash(c['adapter'])
            check_hash(c['output'])
            check_hash(c.get('request',c.get('input')))
            need(c['bytes']>0 and c['ticks']>0,'empty packet')
            if 'capture' in c:
                need(all(0<=a<=b for a,b in zip(c['capture'],c['capacity'],strict=True)),'capture limit')
            if c.get('group')=='edit':
                need(c['facts']['vm']==[1234,42] and c['facts']['before']!=c['facts']['after'],'edit')
        if local[0].get('group') in ('attempt','retire','budget'):
            need(all(a['work']==b['initial'] for a,b in zip(local,local[1:])),'disconnected state')
        checks.extend(local)
    return dict(calls=len(checks),images=len(rows),steps=sum(c['ticks'] for c in checks),
                titles=Counter(c.get('group','build') for c in checks))


def inspect(entries,ledger,tests,observed):
    original=registry(pin(ledger,LEDGER))
    initial=registry(pin(entries/'entries.jsonl',FIRST))
    gaps=registry(pin(tests/'remaining.jsonl',rs.SUPPORT['remaining.jsonl']))
    need(len(original)==441 and len(initial)==420 and len(gaps)==278,'initial inventory')
    for path,r in gaps.items():
        need(r['source']==original[path]['v1_sha256'] and len(initial[path]['checks'])==1,'gap identity')
    data={name:(observed/(name+'.jsonl')).read_bytes() for name in ('states','machine','probe','build')}
    states,machine,probe,build=[list(map(json.loads,raw.splitlines())) for raw in data.values()]
    need([r['result'] for r in states[:3]]==['accepted']*3 and
         'ordinary scalar return retains resources' in states[3]['result'],'ledger decision')
    code=states[4:7]
    need(code==machine[1:4] and [r['elf'] for r in code]==OBJECTS and
         [r['source'] for r in code]==[digest(r) for r in (rs.SCALAR,rs.BYTES,rs.CHAIN)],'cross-stage ELF')
    need(machine[0]['admitted']['core_sha256']==code[0]['core'] and machine[0]['refused_alignment']==7,
         'plan binding')
    s=states[7:]
    m=machine[5:]
    left=ledger_entries(s,original,initial)
    right=ledger_entries(m,original,initial)
    additional=ledger_entries(probe+build,original,initial)
    need(len(left)==72 and len(right)==69 and len(additional)==37,'stage inventory')
    need( not (additional & (left|right)) and additional<=set(gaps),'overlapping controls')
    owners={k for k,r in gaps.items() if r['purpose']=='object-state'}
    need(owners==left&set(gaps)=={r['path'] for r in s if r['prior_gap']} and len(owners)==42,
         'incomplete continuations')
    machine_names=['machine_encoding','machine_state','machine_instructions','machine_plan']
    fresh={HEAD+n+'.hepta' for n in machine_names}
    need(right-left==fresh and fresh<=set(gaps),'missing machine stage')
    controls={Path(r['path']).stem:r for r in m if r['path'] in fresh}
    need(all(r['nonempty']>0 for r in controls.values()),'empty machine packets')
    for name,methods in zip(machine_names[:3],machine[4]['calls'],strict=True):
        need(sum(methods.values())==controls[name]['results']['0'],'control entry count')
    need(controls['machine_plan']['results'][str(0x80000000+14)]==1,'plan rejection')
    summaries=dict(states=transitions(s,False),machine=transitions(m,True),probe=packets(probe),build=packets(build))
    need([r['calls'] for r in summaries.values()]==[13325,25262,89,33],'transition count')
    need(summaries['probe']['titles']['negative']==8,'negative coverage')
    policy=next(r for r in build if r['path']==HEAD+'source_build_policy.hepta')
    envelope=next(r for r in build if r['path']==HEAD+'source_envelope.hepta')
    need(policy['component']==controls['machine_encoding']['object'] and
         policy['input_bundle']==envelope['checks'][0]['output'] and
         policy['pair']=='4ea053165398e44ea78e619018a3fd4fe517919af406350e513d52c0cd43a081' and
         [c['action'] for c in policy['checks']]==[1,2,3,2,7],'source-build chain')
    pending=[gaps[k] for k in sorted(set(gaps)-left-right-additional)]
    need(len(pending)==195,'coverage arithmetic')
    summary=dict(earlier_pending=len(gaps),added_nonempty=len(gaps)-len(pending),pending=len(pending),
                 pending_by_role=Counter(r['purpose'] for r in pending),total_calls=sum(v['calls'] for v in summaries.values()),
                 machine_calls={k:r['calls'] for k,r in controls.items()},stages=summaries,objects=code,
                 total_distinct_paths=len(left|right|additional),new_continuation_calls=sum(r['calls'] for r in s if r['prior_gap']),
                 reports={k:digest(raw) for k,raw in data.items()})
    return pending,summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for option in ('entries','ledger','tests','observed','remaining'):
        p.add_argument('--'+option,type=Path,required=True)
    args=p.parse_args()
    gaps,summary=inspect(args.entries,args.ledger,args.tests,args.observed)
    raw=''.join(json.dumps(r,separators=(',',':'),sort_keys=True)+'\n' for r in gaps).encode()
    with args.remaining.open('xb') as output:
        output.write(raw)
    summary['remaining_sha256']=digest(raw)
    print(json.dumps(summary,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
