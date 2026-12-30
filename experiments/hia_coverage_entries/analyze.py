"""Offline checks. Never import the native runner dependencies or load an ELF."""
from collections import Counter
from pathlib import Path
import argparse
import json
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from coverage import BASELINE,registry,setup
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
REFERENCE='2248aee9e4f24e4a7c28fe8c5234be0a15d61f9c031e8622f2d16b3e7b79df55'
BUDGETS='2bc1c2604cc474894e6498f9a4a0302760bf4c9d958ae62c9b5918124b334cdd'


def rows(path,sha):
    raw=path.read_bytes()
    need(digest(raw)==sha,'identity '+path.name)
    rows=list(map(json.loads,raw.splitlines()))
    data={r['path']:r for r in rows}
    need(len(data)==len(rows),'duplicate '+path.name)
    return data


def by_path(data,name):
    return data[BOOT+name+'.hepta']['checks']


def trace(calls,empty):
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
        need(out>0 and work>=0 and out+work+max(n,4)<=8*MIB and c['capture']==[out,work],'capture')
        for at,size in c['overlays']:
            need(0<=at<at+size<=work,'overlays')
        need(adapters.setdefault((out,work),c['adapter'])==c['adapter'],'adapter identity')
        if c['resume']:
            need(prev and c['capacity']==prev['capacity'] and prev['output']==c['initial_output'],'resume output')
            need(c['overlays'] or prev['state']==c['initial'],'resume state')
        prev=c
        counts.update(dict(calls=1,nonempty_calls=int(n>0),denied=int(c['denied']),
                           overlays=int(bool(c['overlays'])),resume=int(c['resume']),vm_steps=c['steps']))
    return counts


def cross(data,ledger,initial,budget):
    def checks(path):
        return by_path(data,path)
    def experiment(name):
        return data['experiments/hia_'+name+'.hepta']
    def app(name):
        return checks('agent_store/'+name)
    def valid(meta):
        path=meta['producer']
        return meta['object']==ledger[path]['sha256'] and meta['elf']==initial[path]['elf']
    need(budget['counted_as_paired'] is False,'budget class')
    refused=budget['vm_refusals']
    need(len(refused)==2 and all(r['budget']==3000000 and r['error']=='E_HIA_BUDGET_STEPS' for r in refused),
         'VM cap')
    blob=budget['workspace_build']
    need(valid(blob) and blob['producer']==refused[1]['path'] and blob['packet']==refused[1]['packet'] and
         blob['size']==1728518 and len(blob['components'])==4 and
         all(ledger[BOOT+k+'.hepta']['sha256']==v for k,v in blob['components'].items()),'workspace budget')
    filter_calls=app('word_filter')
    fixture=filter_calls[0]['facts']['fixture_production']
    need(valid(fixture) and fixture['producer']==refused[0]['path'] and fixture['packet']==refused[0]['packet'],
         'fixture source')
    need([x['facts']['phase'] for x in filter_calls[:-1]]==[1]*45+[2]*12+[3]*4+[4] and
         [x['facts']['cursor'] for x in filter_calls[:45]]==list(range(0,45057,1024)) and
         len({x['packet'] for x in filter_calls[:-1]})==1 and filter_calls[-1]['denied'],'filter progress')
    need(filter_calls[-2]['output']=='2fd5923d3f159d06867abd007da5fc3f9af638c58ff6a87171c0337f7239e458' and
         filter_calls[-2]['status']==49429,'filtered image')
    writer=experiment('workspace_writer/writer')['checks']
    resolved=checks('core_workspace_json')
    need(writer[1]['facts']['joined']==resolved[0]['packet']==resolved[0]['facts']['workspace'] and
         resolved[1]['denied'] and resolved[1]['status']==4294967289,'workspace transfer')
    linker=experiment('a64_static/linker')
    for i in range(2):
        info=linker['checks'][i]['facts']
        need(info['objects'][2]==linker['helpers'][0]['checks'][i]['facts']['object'] and
             info['file_bytes']==65536 and info['text_offset']==3312 and sum(info['relocations'].values())==48 and
             info['executable_sha256']==linker['checks'][i]['output'],'A64 link')
    need(linker['checks'][0]['output']!=linker['checks'][1]['output'],'different ARM text')
    for name in ('direct_artifacts/artifact_frame','direct_companions/companion'):
        row=experiment(name)
        for i,wire in enumerate(row['helpers'][0]['checks']):
            need(wire['facts']==row['checks'][i*2+1]['facts'],'object frame')
    owners=experiment('owner_transition/gate')['checks']
    need([c['facts']['event'] for c in owners[::2]]==[1,3,4,5,6,7,8,9] and
         all(c['denied'] and c['status']==0xffffffff for c in owners[1::2]) and
         all(a['facts']['after']==b['facts']['before'] for a,b in zip(owners[::2],owners[2::2])),'owner events')
    need([c['facts'].get('op') for c in checks('worker_report')]==[13,1,24,25,None,1,1,1,1,11,None],
         'worker callback order')
    c=app('controller')
    need(app('frontend')[0]['facts']['payload']==c[0]['packet'] and c[-1]['facts']['payload']==
         app('namespace_opener')[0]['packet'] and [r['facts']['descriptor'] for r in c[:-1]]==
         [9,10,12,13,14,16,17,18,19]+list(range(21,35)),'controller transfer')
    current=data[BOOT+'agent_store/current_insert_sequence.hepta']
    insert,unique=current['helpers']
    need(current['checks'][-2]['facts']['body']==unique['checks'][0]['packet'],'unique transfer')
    for fmt,op in zip(app('update_format')[:2],app('update_math'),strict=True):
        need(insert['checks'][0]['facts']['row']==fmt['facts']['row'] and
             fmt['facts']['assignment']==op['packet'] and (op['facts']['row']!=fmt['facts']['row'])==
             op['facts']['match'],'update transfer')
    need([r['facts']['kind'] for r in app('query_coprocessor')]==[22,3,3,3,24],'read requests')
    need(all(0<c['status']<c['bytes'] and c['facts'].get('unchanged')
             for c in checks('mcp_terminal_admission')[:2]),'wire identity')
    need(all(c['denied'] and c['status']>=0xfffffff0 for c in checks('mcp_terminal_admission')[2:]),
         'identity errors')
    need(checks('mcp_request_audit_index')[-1]['facts']['target']==16 and
         checks('mcp_service_audit_transport')[-1]['facts']['target']==3,'continuation edges')


def check(frames,ledger,initial,gaps,budget):
    tests=registry()
    rows={x['path']:x for x in frames}
    need(len(rows)==len(frames)==47 and list(rows)==list(tests),'inventory')
    states=set()
    groups=Counter()
    total=Counter()
    helpers=Counter()
    seen=set()
    def identity(r):
        p=r['path']
        need(r['object']==ledger[p]['sha256'] and r['elf']==initial[p]['elf'],'image')
    for path,row in rows.items():
        need(path in gaps and gaps[path]['source']==ledger[path]['v1_sha256'],'source')
        identity(row)
        role=tests[path].__module__
        groups[role]+=1
        empty=role=='terminals' and 'terminal_admission' not in path
        if empty:
            states.add(path)
        need(row['balanced_loans']==[],'unexpected local loans')
        total.update(trace(row['checks'],empty))
        for helper in row['helpers']:
            identity(helper)
            need(helper['path'] not in gaps,'coverage overlap')
            seen.add(helper['path'])
            helpers.update(trace(helper['checks'],False))
    other=set(gaps)-set(rows)
    need(len(other)==29 and len(states)==8 and len(seen)==4 and
         total['calls']==288 and helpers['calls']==8,'totals')
    cross(rows,ledger,initial,budget)
    stats=dict(group_paths=groups,nonempty_paths=len(rows)-len(states),state_only_paths=len(states),
               remaining_paths=len(other),remaining_by_purpose=Counter(gaps[p]['purpose'] for p in other),
               calls=total,helper_calls=helpers,helper_paths=len(seen))
    return stats,{name:[gaps[k] for k in sorted(items)] for name,items in
                  [('state_only',states),('remaining',other)]}


def inputs(a):
    setup(a.protocol,a.driver)
    ledger=rows(a.ledger,LEDGER)
    initial=rows(a.entries/'entries.jsonl',FIRST)
    gaps=rows(a.protocol/'remaining.jsonl',BASELINE)
    raw=a.observed.read_bytes()
    facts=a.budgets.read_bytes()
    need(digest(facts)==BUDGETS,'budget reports')
    return (list(map(json.loads,raw.splitlines())),ledger,initial,gaps,json.loads(facts))


def main():
    from limits_report import verify
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ('root','ledger','entries','driver','protocol','observed','budgets','output'):
        parser.add_argument('--'+field,type=Path,required=True)
    a=parser.parse_args()
    args=inputs(a)
    stats,files=check(*args)
    need(digest(a.observed.read_bytes())==REFERENCE,'full trace differs')
    stats.update(observed_sha256=REFERENCE,budgets_sha256=BUDGETS)
    reasons=files['boundaries']=[verify(a.root,r) for r in files['remaining']]
    stats.update(reasons=Counter(r['reason'] for r in reasons),
                 exceeds_48_mib=sum(r['exceeds_process_as_limit'] for r in reasons))
    for name,entries in files.items():
        contents=''.join(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n' for row in entries).encode()
        with (a.output/(name+'.jsonl')).open('xb') as f:
            f.write(contents)
        stats[name+'_sha256']=digest(contents)
    print(json.dumps(stats,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
