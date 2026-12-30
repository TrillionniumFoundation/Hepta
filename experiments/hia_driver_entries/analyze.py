"""Offline checks. Never import the native runner dependencies or load an ELF."""
from collections import Counter
from pathlib import Path
import argparse
import json
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from drive import BOOT,PRIOR,MIB,digest,need,registry

LEDGER='271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681'
FIRST='e372a9035401ef55c4ba1f0ea6c2aea4e08fb04327015c00dbebe714762af499'
REFERENCE='3bb3f1c259b9b71fa0081599d7d3cf9ebc5ec107a8e0a0c598822407450604e3'


def rows(path,sha):
    raw=path.read_bytes()
    need(digest(raw)==sha,'identity '+path.name)
    rows=list(map(json.loads,raw.splitlines()))
    data={r['path']:r for r in rows}
    need(len(data)==len(rows),'duplicate '+path.name)
    return data


def by_path(data,name):
    return data[BOOT+name+'.hepta']['checks']


def check(frames,ledger,initial,gaps):
    data={r['path']:r for r in frames}
    tests=registry()
    need(list(data)==list(tests) and len(frames)==len(data)==65,'test order')
    group=Counter()
    states=set()
    summary=Counter()
    for path,r in data.items():
        need(path in gaps and ledger[path]['sha256']==r['object'] and initial[path]['elf']==r['elf'] and
             gaps[path]['source']==ledger[path]['v1_sha256'],'program binding')
        calls=r['checks']
        need(any(not c['denied'] for c in calls) and len(calls)==len({c['case'] for c in calls}),'no positive or duplicate')
        if all(not c['bytes'] for c in calls):
            states.add(path)
        role=tests[path].__module__
        group[role]+=1
        prev=None
        adapters={}
        for c in calls:
            for k in ('packet','initial','initial_output','output','state','adapter'):
                need(re.fullmatch('[a-f0-9]{64}',c[k]),'missing '+k)
            n=c['bytes']
            need(0<=n<=8*MIB and (n==0)==(c['packet']==digest(b'')),'payload size')
            need(0<c['steps']<=3_000_000 and 0<=c['status']<1<<32 and c['facts'],'output type')
            out,work=c['capacity']
            limited=path==BOOT+'worker_prepare.hepta'
            if limited:
                need([out,work]==[8*MIB,65536] and c['capture']==[4096,0] and not c['resume'],'bounded prefix')
            else:
                need(min(out,work)>0 and out+work+max(n,4)<=8*MIB and c['capture']==[out,work],'capture')
            for at,size in c['overlays']:
                need(0<=at<at+size<=work,'overlays')
            need(adapters.setdefault((out,work),c['adapter'])==c['adapter'],'adapter identity')
            if c['resume']:
                need(prev and c['capacity']==prev['capacity'] and prev['output']==c['initial_output'],'resume output')
                if not c['overlays']:
                    need(prev['state']==c['initial'],'resume state')
            prev=c
            summary.update(dict(calls=1,nonempty_calls=int(n>0),denied=int(c['denied']),
                                prefix=int(limited),resume=int(c['resume']),vm_steps=c['steps']))
    need(len(states)==18 and all('mcp_' in p or p.endswith('controller_probe.hepta') for p in states),
         'state-only classification')
    for src,idx,dst in [('mcp_job_bridge_fence',-1,'mcp_job_bridge_files'),
                        ('mcp_job_bridge_result',0,'mcp_job_bridge_status'),
                        ('mcp_service_response',0,'mcp_service_stream')]:
        src_digest=by_path(data,src)[idx]['state']
        need(any(c['initial']==src_digest for c in by_path(data,dst)),'inter-module transfer')
    events=by_path(data,'installed_release_ledger')
    need([c['facts']['sequence'] for c in events]==[1,2,2,2,2,3,4,5,6,7,7,8,8,8,9,10,11,11],
         'ledger sequence')
    need([c['facts']['phase'] for c in events]==[1]*8+[2]*7+[3,4,4],'ledger phase')
    wire=by_path(data,'json_wire')
    need([c['status'] for c in wire if c['status']!=1]==[2,2,107,104,108],'wire outcomes')
    lower=by_path(data,'arm64_scalar_lowering')
    obj=by_path(data,'arm64_object_container')
    for i in range(6):
        need(obj[i]['facts']['text']==lower[i//2]['facts']['text'],'A64 machine text')
    x86=[[c['facts']['length'] for c in by_path(data,path) if not c['denied']]
         for path in ('scalar_leaf_native','scalar_leaf_immediates_native')]
    need(x86==[[30,30],[21,24]],'explicit plans')
    other=set(gaps)-set(data)
    need(len(other)==130 and len(gaps)==195,'residual')
    stats=dict(group_paths=group,nonempty_paths=len(data)-len(states),state_only_paths=len(states),
               remaining_paths=len(other),remaining_by_purpose=Counter(gaps[p]['purpose'] for p in other),
               a64_objects=[o['facts']['product'] for o in obj[:6]],scalar_leaf_text_lengths=x86,
               stages=summary)
    return stats,{name:[gaps[k] for k in sorted(items)] for name,items in
                  [('state_only',states),('remaining',other)]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ('ledger','entries','previous','observed','output'):
        parser.add_argument('--'+field,type=Path,required=True)
    a=parser.parse_args()
    ledger=rows(a.ledger,LEDGER)
    initial=rows(a.entries/'entries.jsonl',FIRST)
    gaps=rows(a.previous/'remaining.jsonl',PRIOR)
    raw=a.observed.read_bytes()
    stats,files=check(list(map(json.loads,raw.splitlines())),ledger,initial,gaps)
    need(digest(raw)==REFERENCE,'full trace differs')
    stats['observed_sha256']=digest(raw)
    for name,entries in files.items():
        contents=''.join(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n' for row in entries).encode()
        with (a.output/(name+'.jsonl')).open('xb') as f:
            f.write(contents)
        stats[name+'_sha256']=digest(contents)
    print(json.dumps(stats,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
