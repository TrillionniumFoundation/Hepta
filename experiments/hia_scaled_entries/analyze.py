"""Offline, nonexecuting inspection of scaled and historical ledgers."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup_scaled import previous,pinned
from nominal_pins import ORDERS,REFERENCE,CANONICAL

WS='examples/hia_bootstrap/workspace_build.hepta'
MIB=1<<20
LEDGER='271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681'
FIRST='e372a9035401ef55c4ba1f0ea6c2aea4e08fb04327015c00dbebe714762af499'
WORKSPACE='8d9c47232a2a20f5c884ec07d234c4a030d49b748314e751aa7bd2d36e54ae2a'


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def hexdigest(x):
    return type(x) is str and re.fullmatch('[a-f0-9]{64}',x)


def unique(data):
    rows={row['path']:row for row in data}
    need(len(rows)==len(data),'duplicate row')
    return rows


def get_inputs(a):
    gaps,history=previous(a.coverage)
    for path,row in gaps.items():
        pinned(a.root/path,row['source'])
    first=unique(list(map(json.loads,pinned(a.entries/'entries.jsonl',FIRST).splitlines())))
    ledger=unique(list(map(json.loads,pinned(a.ledger,LEDGER).splitlines())))
    ws=json.loads(a.workspace.read_bytes())
    rows=list(map(json.loads,a.observed.read_bytes().splitlines()))
    return rows,ws,gaps,history,first,ledger


def check_ws(row,history,ledger,first):
    prior=history['vm_refusals'][1]
    image=history['workspace_build']
    need(row['baseline']==prior and row['producer']==image and image['producer']==row['path']==WS,'ws origin')
    need(row['source']==ledger[WS]['v1_sha256'] and image['object']==ledger[WS]['sha256'] and
         image['elf']==first[WS]['elf'] and not row['native_limits_changed'],'ws identity')
    need((row['scaled_budget']==3_000_000+32*prior['input_bytes'] and
          prior['budget']<row['vm_steps']<=row['scaled_budget']<60_000_000),'ws budget')
    sizes=row['bytes_per_component']
    need(sizes==[358526,516444,225392,628108] and sum(sizes)+32==prior['input_bytes'] and
         row['status']==image['size']==sum(sizes)+48,'ws frame')
    need(row['state']==image['work']==digest(bytes(MIB)) and row['compared']==3*MIB+4 and
         row['framed_digest']=='e40c2a5468520586b9f53f961a094775f1e25d94c1ef4e45e97c0448415a3872','ws readback')


def identity(row,ledger,first):
    path=row['path']
    need(row['object']==ledger[path]['sha256'] and row['elf']==first[path]['elf'],'object and ELF')
    need(row['checks'] and len({x['case'] for x in row['checks']})==len(row['checks']) and
         any(not x['denied'] for x in row['checks']),'missing or duplicated cases')


def limits(shape,o,w):
    for field,value in shape.items():
        if field=='write_offset':
            need(value<w,'insufficient workspace')
        else:
            target=o if field.startswith('out_') else w
            if field.endswith('min'):
                need(target>=value,'below declared floor')
            elif field.endswith('exact'):
                need(target==value,'wrong ABI capacity')
            else:
                need(field.endswith('one_of') and target in value,'unknown profile')


def details(c,i,path,shape):
    for key in ('full','packet','stub','elf','work','output','seed_wire'):
        need(hexdigest(c[key]),'digest '+key)
    need(len(c['initial'])==2 and all(map(hexdigest,c['initial'])),'initial pair')
    n=c['bytes']
    o,w=c['capacity']
    limits(shape,o,w)
    need(0<=n<=192*MIB and 0<o<=96*MIB and 0<w<=224*MIB and o+w<=256*MIB,'capacities')
    need((n==0)==(c['packet']==digest(b'')),'packet class')
    need(0<=c['pieces']<=8188 and 256<=c['wire_bytes']<=8*MIB,'sparse frame')
    total=256+o+w+n+4+c['wire_bytes']
    need(c['compared']==total and total<=457*MIB and
         c['rlimit_as']==48*MIB+4096*((total+4095)//4096)<=505*MIB,'comparison or AS')
    budget=3_000_000
    if '/composite_' in path:
        budget+=4096*min(n,8192)
        if path.endswith('/composite_function_admit.hepta') and (i==0 or c['facts'].get('next',False)):
            budget+=256*2*(8192+262144)
    need(c['vm_budget']==budget and 0<c['vm_steps']<=budget and c['loans']>=0,'VM limits')
    need(type(c['denied']) is bool and c['facts'] and 0<=c['status']<1<<32,'status and facts')


def chain(rows):
    events=[]
    for p,row in rows.items():
        name=Path(p).stem
        if name.startswith('composite_'):
            events.extend((c['facts']['index'],name,c) for c in row['checks'])
    events.sort(key=lambda e:e[0])
    previous={}
    stepped=0
    large=0
    need(len(events)==len(ORDERS)<=512,'nominal length')
    for i,(index,name,c) in enumerate(events):
        role=name.split('_')[1]
        observed=c['facts']
        need(index==i and c['case']==str(i) and ORDERS[i]==name and stepped<600_000_000,'nominal sequence')
        need(c['status']<=c['capacity'][0] and c['status']>0 and hexdigest(observed['body']) and
             re.fullmatch('[a-f0-9]{16}',observed['header']),'stream frame')
        stepped+=c['vm_steps']
        if role in previous:
            prior=previous[role]
            need(c['initial']==[prior['output'],prior['work']],'owner state progression')
        if c['bytes']>=128*MIB:
            held={128*MIB:'types',192*MIB:'function'}.get(c['bytes'])
            need(held in previous and previous[held]['work']==c['packet'],'borrowed state')
            large+=1
        previous[role]=c
    final=events[-1][-1]['facts']
    need(final['input_sha256']=='9c9f18f21e7d202ba9f3a75c7fb23df41e53aa1df85989ec87d50d6289d5558d'
         and final['canonical']==CANONICAL and final['canonical_size']>0,'canonical readback')
    return dict(calls=len(events),steps=stepped,borrowed_calls=large,
                canonical=CANONICAL,canonical_bytes=final['canonical_size'])


def service_checks(rows,ledger,first):
    def cases(name):
        return rows['examples/hia_bootstrap/'+name+'.hepta']['checks']
    helper={}
    for path,row in rows.items():
        for c in row['checks']:
            facts=c['facts']
            if 'helper' in facts:
                r=facts['helper']
                identity(r,ledger,first)
                need(r['path'] not in rows and len(r['checks'])==1 and
                     helper.setdefault(r['path'],r)==r,'supplemental helper changed')
                prior=r['checks'][0]
                need(prior['capture']==prior['capacity'] and 0<prior['steps']<=3_000_000,'helper budget')
                if path.endswith('slot_status_result.hepta'):
                    need(facts['receipt']==prior['facts']['receipt'] and
                         prior['status']==64 and c['denied']==(c['status']==4294967249),'snapshot transfer')
                else:
                    need(facts['sdk']==prior['facts']['sdk'] and prior['packet']==c['packet']
                         and prior['status']==160,'SDK transfer')
    need(len(helper)==2,'helper count')
    a=cases('mcp_service_session')[0]
    b=cases('mcp_service_http_session')[0]
    need(a['packet']==b['packet'] and a['facts']==b['facts'] and a['status']==b['status']==44,'session ping')
    journal=cases('agent_journal')
    need([c['status'] for c in journal]==[2,3,1] and
         [c['facts']['phase'] for c in journal]==[1,2,3] and
         all(a['facts']['next']==b['facts']['incoming'] for a,b in zip(journal,journal[1:])),'journal handoff')
    admitted=cases('mcp_service_admission')
    need([c['status'] for c in admitted]==[53,4294967267] and admitted[1]['denied']
         and len({c['facts']['context'] for c in admitted})==1,'resource policy')
    need(cases('core_workspace_facts')[0]['packet']==cases('core_workspace_materialize')[0]['packet'],'module graph input')
    need([c['status'] for c in cases('mcp_input_diagnostic')]==[0,114],'diagnostics')
    need([c['status'] for c in cases('mcp_canonical')]==[35,1,0xfffffff0],'canonicalizer')
    for name,ops in [('job_submit',[107,102,39]),('job_launch',[107]),('job_submit_launch',[257]),
                     ('job_cancel',[107,39]),('job_observation',[107,257])]:
        seq=cases(name)
        need([r['facts']['request'] for r in seq]==ops and all(r['status']==1 for r in seq),'job protocol')
        for a,b in zip(seq,seq[1:]):
            need(a['output']==b['initial'][0] and a['packet']==b['packet'],'reply progress')
    for name in ('job_submit','job_submit_launch'):
        need(cases(name)[0]['packet']==cases('job_submit')[0]['packet'],'submit envelope')
    need([c['facts']['op'] for c in cases('mcp_job_bridge_compat')]==['status','read'] and
         all(c['facts']['offset']==32*MIB for c in cases('mcp_job_bridge_compat')),'bridge transfer')
    return dict(paths=len(helper),calls=len(helper),steps=sum(v['checks'][0]['steps'] for v in helper.values()))


def check(data,ws,gaps,history,first,ledger):
    rows=unique(data)
    need(len(rows)==28 and rows.keys()==set(gaps)-{WS},'inventory')
    check_ws(ws,history,ledger,first)
    classes={'state_only':[],'borrowed_only':[],'nonempty':[]}
    counters=Counter()
    for path,row in rows.items():
        identity(row,ledger,first)
        need(row['source']==gaps[path]['source']==ledger[path]['v1_sha256'],'source identity')
        sizes=[]
        for i,c in enumerate(row['checks']):
            details(c,i,path,gaps[path]['requirements'])
            counters.update(calls=1,denied=int(c['denied']),nonempty=int(c['bytes']>0),steps=c['vm_steps'],
                            bytes_compared=c['compared'],above_original_steps=int(c['vm_steps']>3_000_000),
                            nonzero_initial_calls=int(c['initial'][0]!=zero_digest(c['capacity'][0]) or
                                                 c['initial'][1]!=zero_digest(c['capacity'][1])))
            if not c['denied']:
                sizes.append(c['bytes'])
        category=('state_only' if max(sizes)==0 else
                  'borrowed_only' if all(n in (128*MIB,192*MIB) for n in sizes) else 'nonempty')
        classes[category].append(path)
    classes['nonempty'].append(WS)
    for names in classes.values():
        names.sort()
    need(len(classes['state_only'])==3,'state-only classification')
    nominal=chain(rows)
    helpers=service_checks(rows,ledger,first)
    return dict(classes=classes,remaining_scaled=[],remaining_at_original_limits=29,
                paths_by_class={k:len(v) for k,v in classes.items()},expanded_calls=dict(counters),nominal=nominal,
                original_helpers=helpers,workspace_steps=ws['vm_steps'],workspace_budget=ws['scaled_budget'],
                main_steps=counters['steps']+ws['vm_steps'],main_calls=counters['calls']+1,
                total_comparison_bytes=counters['bytes_compared']+ws['compared'],
                highest_native_as=max(c['rlimit_as'] for r in rows.values() for c in r['checks']),
                largest_wire=max(c['wire_bytes'] for r in rows.values() for c in r['checks']))


def zero_digest(size):
    if size not in ZEROS:
        h=sha256()
        for i in range(0,size,MIB):
            h.update(bytes(min(MIB,size-i)))
        ZEROS[size]=h.hexdigest()
    return ZEROS[size]


ZEROS={}


def parse():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('root','ledger','entries','coverage','observed','workspace'):
        p.add_argument('--'+key,required=True,type=Path)
    return p.parse_args()


def main():
    args=parse()
    summary=check(*get_inputs(args))
    need(digest(args.observed.read_bytes())==REFERENCE and
         digest(args.workspace.read_bytes())==WORKSPACE,'full runs differ')
    summary.update(observed_sha256=REFERENCE,workspace_sha256=WORKSPACE)
    print(json.dumps(summary,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
