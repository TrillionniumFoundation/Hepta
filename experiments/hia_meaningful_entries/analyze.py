"""Audit recorded coverage against both original ledgers without running any ELF."""
from collections import Counter
from pathlib import Path
import argparse
import json
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import replay
from replay import digest,pin,require


def purpose(path):
    if '/agent_store/' in path:
        return 'store'
    if path.startswith('experiments/'):
        directory=path.split('/')[1]
        for label,prefix in [('arm','hia_a64_'), ('module',('hia_compiler_','hia_word64_')),
                             ('store',('hia_store_','hia_direct_store')), ('core','hia_workspace_'),
                             ('bundle',('hia_direct_','hia_mcp_')),
                             ('source-build',('hia_agent_rebuild','hia_wide_direct','hia_owner_transition'))]:
            if directory.startswith(prefix):
                return label
    name=Path(path).stem
    for label,pattern in [
        ('mcp-state',r'^mcp_(service|request_audit|job_bridge|terminal)'),
        ('mcp-wire',r'^mcp_'),
        ('object-state',r'^(core_lowering|core_emitter|machine_object|byte_wrapper|execution_observation)_\d+$'),
        ('store',r'^(sqlite_|agent_transaction_|slot_|retirement_|owned_lease_)'),
        ('controller',r'^(worker_|job_|subprocess|controller_)'),
        ('agent',r'^agent_'), ('arm',r'^arm64_'), ('module',r'^.*_module_'),
        ('composite',r'^(task_helpers|composite_|nominal_)'),
        ('source-build',r'(^source_|_build$|^installed_release_|^release_|^artifact_|^keyword_|^runtime_)'),
        ('core',r'^(workspace_|core_|program_shape|function_shape|capability_renaming|json_wire)'),
        ('machine',r'^(machine_|instruction_|execution_|scalar_|continuation_|elf_|fd_transfer_|candidate_)')
    ]:
        if re.search(pattern,name):
            return label
    raise ValueError('unclassified '+path)


def audit(entries,ledger,observed):
    prior=replay.load(entries)
    previous={r['path']:r for r in map(json.loads,pin(entries/'entries.jsonl',replay.PRIOR).splitlines())
              if len(r['checks'])==1}
    original={r['path']:r for r in map(json.loads,pin(ledger,prior.LEDGER).splitlines())}
    rows=list(map(json.loads,observed.read_bytes().splitlines()))
    selected=[r['path'] for r in rows]
    require(len(previous)==409 and len(original)==441 and set(previous)<=set(original),'inventory')
    require(len(selected)==131 and set(selected)<=set(previous) and
            selected==[p for p in original if p in set(selected)],'selection or order')
    pending,continued={},{}
    cases,scope,profiles=Counter(),Counter(),Counter()
    ordinary=0
    for r in rows:
        path=r['path']
        checks=r['checks']
        need=previous[path]
        profiles[need['profile']]+=1
        require(need['elf']==r['elf'] and original[path]['sha256']==r['object'],'ELF binding')
        labels={c['case']:c for c in checks}
        require(len(labels)==len(checks)>0,(path,'duplicate or no cases'))
        groups={c['group'] for c in checks}
        require(groups-{'negative'},'negative-only path')
        if groups=={'pack'}:
            label='package'
        elif groups<={'first-operation','handoff'}:
            label='first_operation'
        elif groups=={'initializer'}:
            label='initializer'
        elif groups=={'nullary'}:
            label='contract_empty'
        else:
            label='workload'
        scope[label]+=1
        for c in checks:
            group=c['group']
            cases[group]+=1
            name=c['case']
            require(0<c['vm_ticks']<=3000000 and (c['bytes']>0)==(group!='nullary') and
                    0<=c['u32']<2**32 and c['facts'] and len(c['capture'])==2 and
                    all(0<=i<=n for i,n in zip(c['capture'],c['capacity'],strict=True)),(path,name,'bounds'))
            for key in ('input','initial','workspace','adapter','output'):
                require(re.fullmatch(r'[0-9a-f]{64}',c[key]),(path,name,key))
            require(type(c['ordinary']) is bool,'ordinary flag')
            if c['ordinary']:
                expected=[1<<20,3<<20] if need['profile']=='exec-wide' else [8<<20,16<<20]
                require(c['capacity']==expected and c['initial']==digest(b'') and c['capture'][0]>=c['u32'],
                        'ordinary ABI')
            ordinary+=int(c['ordinary'])
            if group=='negative':
                require(c['u32'] in (1,24,0xffffffff),'negative response')
            if group=='agent-shape':
                minus=labels[name+'-extra']
                require(c['u32']==0 and minus['u32']==1 and minus['group']=='negative' and
                        c['initial']==minus['initial'] and c['input']!=minus['input'],'schema pair')
            if group in ('first-operation','handoff'):
                unit=Path(path).stem.rsplit('_',1)[0]
                key=unit,name
                if group=='handoff':
                    require(key not in pending and c['u32']==2,'handoff')
                    pending[key]=c['workspace']
                else:
                    require(c['u32']==1,'operation')
                    if c['initial']!=digest(b''):
                        require(key not in continued,'duplicate continuation')
                        continued[key]=c['initial']
            if group=='stream' and name!='digest-2':
                require(c['workspace']==labels['digest-'+str(int(name[-1])+1)]['initial'],'stream state')
        if groups=={'stream'}:
            require(list(labels)==['digest-0','digest-1','digest-2'],'stream order')
    require(pending==continued and len(pending)==40 and cases['first-operation']==50,'incomplete handoff')
    require(scope==dict(package=37,first_operation=25,initializer=1,contract_empty=6,workload=62),'coverage')
    require(cases['agent-shape']==9 and cases['negative']==11 and sum(cases.values())==224 and ordinary==64,
            'missing cases')
    remaining=[]
    roles=Counter()
    for path in sorted(set(previous)-set(selected)):
        kind=purpose(path)
        roles[kind]+=1
        old=previous[path]
        first=old['checks'][0]
        require(first['case']=='empty' and first['input_sha256']==digest(b''),'prior input')
        remaining.append(dict(path=path,purpose=kind,profile=old['profile'],source=original[path]['v1_sha256'],
                              initial_status=first['status']))
    return remaining,dict(prior_empty_only=len(previous),new_paths=len(rows),scopes=scope,profiles=profiles,
                          cases=cases,adapter_calls=sum(cases.values()),ordinary_calls=ordinary,
                          total_native_calls=sum(cases.values())+ordinary,matched_handoffs=len(pending),
                          added_nonempty_paths=len(rows)-scope['contract_empty'],
                          still_empty_only=len(remaining)+scope['contract_empty'],
                          untested_this_round=len(remaining),remaining_by_purpose=roles)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('entries','ledger','observed','remaining'):
        p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args()
    remaining,summary=audit(a.entries,a.ledger,a.observed)
    payload=''.join(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n' for row in remaining).encode()
    with a.remaining.open('xb') as out:
        out.write(payload)
    summary.update(remaining_sha256=digest(payload),observed_sha256=digest(a.observed.read_bytes()))
    print(json.dumps(summary,indent=2,sort_keys=True))


if __name__=='__main__':
    main()
