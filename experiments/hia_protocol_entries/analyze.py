"""Offline checks. Never import the native runner dependencies or load an ELF."""
from collections import Counter
from pathlib import Path
import argparse
import json
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from protocols import BASELINE,registry,setup
from hashlib import sha256
BOOT='examples/hia_bootstrap/'
MIB=1<<20


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


LEDGER='271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681'
FIRST='e372a9035401ef55c4ba1f0ea6c2aea4e08fb04327015c00dbebe714762af499'
REFERENCE='b1fed04b95c2a05ff93d5bcbcb244c1054349ec644fd932b1976be9f975f7572'


def rows(path,sha):
    raw=path.read_bytes()
    need(digest(raw)==sha,'identity '+path.name)
    rows=list(map(json.loads,raw.splitlines()))
    data={r['path']:r for r in rows}
    need(len(data)==len(rows),'duplicate '+path.name)
    return data


def by_path(data,name):
    return data[BOOT+name+'.hepta']['checks']


def trace(calls,limited,empty):
    need(any(not c['denied'] for c in calls) and len(calls)==len({c['case'] for c in calls}),'positive and unique')
    counts=Counter()
    adapters={}
    prev=None
    for c in calls:
        for k in ('packet','initial','initial_output','output','state','adapter'):
            need(re.fullmatch('[a-f0-9]{64}',c[k]),'missing '+k)
        n=c['bytes']
        need(0<=n<=8*MIB and (n==0)==(c['packet']==digest(b''))==empty,'input class')
        need(0<c['steps']<=3_000_000 and 0<=c['status']<1<<32 and c['facts'],'output type')
        out,work=c['capacity']
        if limited:
            need([out,work]==[8*MIB,16*MIB] and c['capture']==[65536,128] and not c['resume'],'prefix')
        else:
            need(out>0 and work>=0 and out+work+max(n,4)<=8*MIB and c['capture']==[out,work],'capture')
        for at,size in c['overlays']:
            need(0<=at<at+size<=work,'overlays')
        need(adapters.setdefault((out,work),c['adapter'])==c['adapter'],'adapter identity')
        if c['resume']:
            need(prev and c['capacity']==prev['capacity'] and prev['output']==c['initial_output'],'resume output')
            need(not c['overlays'] and prev['state']==c['initial'],'resume state')
        prev=c
        counts.update(dict(calls=1,nonempty_calls=int(n>0),denied=int(c['denied']),
                           prefix=int(limited),resume=int(c['resume']),vm_steps=c['steps']))
    return counts


def routing(data,states):
    import audit
    scenarios={}
    hops=0
    events=0
    for path in states:
        for c in data[path]['checks']:
            f=c['facts']
            need(path==BOOT+audit.NAME+audit.NAMES[f['source']]+'.hepta','module number')
            need(c['status']==(6 if f['syscall'] is None else 1),'request class')
            scenarios.setdefault(f['scenario'],[]).append(c)
    for name,steps in scenarios.items():
        prev=None
        for i,c in enumerate(sorted(steps,key=lambda c:c['facts']['ordinal'])):
            f=c['facts']
            need(c['case']==name+'-'+str(i) and f['ordinal']==i,'event sequence')
            if prev:
                before=prev['facts']
                need(f['previous']==prev['state'] and prev['output']==c['initial_output'] and
                     (c['overlays'] or prev['state']==c['initial']),'audit handoff bytes')
                need(f['source']==before['target'] and f['phase']==before['next'],'audit transition')
                hops+=int(f['source']!=before['source'])
                events+=1
            else:
                need(not f['previous'] and c['overlays'],'initial state')
            prev=c
    need(len(scenarios)==10 and len(scenarios['history'])==37 and len(scenarios['record'])==21,
         ('scenarios',{k:len(v) for k,v in scenarios.items()}))
    return dict(scenarios={k:len(v) for k,v in scenarios.items()},transfers=events,intermodule=hops)


def pipeline(data):
    packets={}
    linked={}
    for path,r in data.items():
        first=r['checks'][0]
        facts=first['facts']
        if 'frame' in facts and 'profile' in facts:
            need([x['status'] for x in r['checks']][-1]==0xfffffffb,'frontend negative')
            v=facts['profile']
            pair=[x['facts']['frame'] for x in r['checks'][:2]]
            need(packets.setdefault(v,pair)==pair,'equivalent frontends')
        if 'objects' not in facts:
            continue
        v=facts['profile']
        objects=r['helpers'][0]['checks']
        need([z['facts']['product'] for z in objects]==facts['objects'],'link objects')
        if v!=7:
            need([z['packet'] for z in objects]==packets[v],'object input')
        need(first['status']==facts['size']<=65536 and r['checks'][1]['denied'] and
             r['checks'][1]['status']==0xffffffff,'link result')
        linked[v]=facts['product']
    need(len(linked)==7 and len(packets)==6,'profiles')
    for path,r in data.items():
        if path.endswith(('bridge_packer.hepta','slot_bridge.hepta','elf_embed_image.hepta')):
            v=6 if 'embed' in path else 5
            need(r['checks'][0]['facts']['source']==linked[v],'wrapper input')
    store='agent_store/'
    anchor=by_path(data,store+'namespace_init')[-1]['facts']['writer_input']
    row=by_path(data,store+'insert')[0]['facts']['row']
    for prefix in (store,'agent_transaction_'):
        generated=[c['facts'] for c in by_path(data,prefix+'producer')[:-1]]
        staged=[c['facts'] for c in by_path(data,prefix+'stager')[:-1]]
        tokens=[f['producer_frame'] for f in staged if f['kind']==31]
        need(tokens==[f['frame'] for f in generated] and len(tokens)==13,'producer handoff')
        need([f['arg'] for f in staged if f['kind']==45]==[96,96,256,19,32,96],'chunk sizes')
        need(staged[-1]['kind']==50 and staged[-1]['wal_bytes']==595 and
             all(f['wal']==staged[-1]['staged'] and f['row']==row for f in generated),'staged WAL')
        need(by_path(data,prefix+'writer')[0]['packet']==anchor,'anchor')
    need(by_path(data,'sqlite_agent_cost_sequence')[0]['facts']['row']==
         by_path(data,store+'sequence')[2]['facts']['row'],'SQLite row')
    tree=by_path(data,'mcp_request_audit_index_tree')
    ends={c['case'].rsplit('-',1)[0]:c['facts'] for c in tree if c['facts']['kind']==0}
    need(len(tree)==71 and ends['commit']['view']==ends['abort']['view']!=ends['init']['view'] and
         ends['restored']['entry']!=ends['new-row']['entry'] and tree[-1]['denied'],'COW readback')
    return dict(linked=linked,wal=staged[-1]['staged'],tree_committed=ends['commit']['view'])



def check(frames,ledger,initial,gaps):
    data={r['path']:r for r in frames}
    tests=registry()
    need(list(data)==list(tests) and len(data)==len(frames)==54,'test order')
    counts=Counter()
    groups=Counter()
    helpers=Counter()
    seen=set()
    states=set()
    loans=0

    def identity(row):
        p=row['path']
        need(p in ledger and row['object']==ledger[p]['sha256'] and row['elf']==initial[p]['elf'],'binding')

    for path,r in data.items():
        need(path in gaps and gaps[path]['source']==ledger[path]['v1_sha256'],'source binding')
        identity(r)
        group=tests[path].__module__
        groups[group]+=1
        if group=='audit':
            states.add(path)
        limited=path.endswith('_linker.hepta')
        counts.update(trace(r['checks'],limited,group=='audit'))
        events=r['balanced_loans']
        expected=[]
        if path==BOOT+'agent_store/producer.hepta':
            expected=[6,10,11]
        if path==BOOT+'agent_store/stager.hepta':
            expected=[12,14,16,18,20,22]
        need(events==[[n,1,1] for n in expected],'loan balance')
        loans+=len(events)
        for h in r['helpers']:
            identity(h)
            need(h['path'] not in gaps and h['path'] not in seen,'helper overlap')
            seen.add(h['path'])
            helpers.update(trace(h['checks'],False,False))
    other=set(gaps)-set(data)
    need(len(other)==76 and len(states)==17 and counts['calls']==341 and
         len(seen)==9 and helpers['calls']==18,'residual')
    stats=dict(group_paths=groups,nonempty_paths=len(data)-len(states),state_only_paths=len(states),
               remaining_paths=len(other),remaining_by_purpose=Counter(gaps[p]['purpose'] for p in other),
               audit=routing(data,states),products=pipeline(data),balanced_loans=loans,
               calls=counts,helper_calls=helpers,helper_paths=len(seen))
    return stats,{name:[gaps[k] for k in sorted(items)] for name,items in
                  [('state_only',states),('remaining',other)]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ('ledger','entries','driver','observed','output'):
        parser.add_argument('--'+field,type=Path,required=True)
    a=parser.parse_args()
    setup(a.driver)
    ledger=rows(a.ledger,LEDGER)
    initial=rows(a.entries/'entries.jsonl',FIRST)
    gaps=rows(a.driver/'remaining.jsonl',BASELINE)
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
