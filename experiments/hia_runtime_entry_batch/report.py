"""Validate the fixed measurement archive, produce totals or remaining-work inventory."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

SHARDS=[
    '756dae9086ed8a966eef360d98be52a218d8c6f364bd3dca74f450b56a7736e7',
    '0ea3d32b29f70d46f2175483494db39e5b240f20111257f9b483e318c58faea0',
    'c9be487671fc747ace891a3773fb803466868279f7dd39f95e6ed7fc5707be78',
]
SEM='56dc8819541ebebdbb1c58c0e3375a1baec1fb4e3a383fa68684268220d04d95'
FP64='8f087c1fdf0c6362159fada329143272ec15c486fd5d199c884dcb51de077e3e'
PATHS='6c1ae05e952817c0d81b43931a9ff13400b64e560da94bf10cb63cba067f2983'
LEDGER='ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def read(path,sha):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==sha,('archive identity',path.name))
    return [json.loads(line) for line in raw.splitlines()]


def tally(rows):
    cases=[c for r in rows for c in r['checks']]
    return dict(paths=len(rows),unique_sources=len({r['source'] for r in rows}),
                invocations=len(cases),bytes_compared=sum(c['bytes_compared'] for c in cases),
                peak_vm_steps=max(c['steps'] for c in cases),
                categories=Counter(r['category'] for r in rows))


def analyze(first,ledger,measure):
    roster=read(first/'paths.jsonl',PATHS)
    records=read(ledger,LEDGER)
    need(len(roster)==len(records)==791,'roster')
    need(all(r['index']==i and records[i]['path']==r['path'] for i,r in enumerate(roster)),'paths')
    previous=json.loads(read_summary(first/'summary.json'))
    complete={r['index'] for r in roster if r['group']!='incomplete'}
    raw={r['index'] for r in roster if r['group'] in ('different-source','no-fixture')}
    extra=read(measure/'semantic.jsonl',SEM)
    research=read(measure/'research.jsonl',FP64)
    controls=[]
    for j,sha in enumerate(SHARDS):
        part=read(measure/('controls-'+str(j)+'.jsonl'),sha)
        need([r['index'] for r in part]==sorted(i for i in raw if i%3==j),'shard')
        controls.extend(part)
    need(len(raw)==630 and [r['index'] for r in research]==[13],'scope')
    for r in controls+extra+research:
        i=r['index']
        rec=records[i]
        need(r['source']==rec['source'] and r['path']==rec['path'] and r['abi']==roster[i]['abi'],'origin')
        if i==13:
            need(r['core'] is None and r['header']=='48424631','research protocol')
        else:
            need(i in raw and rec['core']==r['core'] and rec['output']==r['image'] and
                 r['header']==('48425231' if rec['route']=='bounded' else ''),'compiler')
            need((roster[i]['form']=='elf-object')==('linked' in r),'static link')
        cases=r['checks']
        need({c['symbol'] for c in cases}==set(r['abi']) and len({c['case'] for c in cases})==len(cases),
             'coverage')
        for c in cases:
            need(0<c['steps']<=c['budget'] and c['bytes_compared']>0,'bounds')
            if i!=13:
                need(c['bytes_compared']==sum(c['capacity'])+4 and c['budget']==3_000_000,
                     'all mutable bytes')

    controls_only=[r for r in controls if r['category']=='control']
    state={r['index'] for r in controls if r['category']=='state'}
    for row in controls_only:
        cases=row['checks']
        need([c['initial'] for c in cases]==[sha256(s).hexdigest() for s in (b'',b'{}')],'controls')
    need(state=={111,145,150,435,438,442},'state controls')
    groups={r['index']:r['category'] for r in extra}
    active={i for i,g in groups.items() if g!='map-inner-refusal'}
    refused=set(groups)-active
    need(len(groups)==len(extra) and not set(groups)&state and refused=={238,242,247},'categories')
    need([r['index'] for r in extra if 'blocked' in r]==[238,242],'heap controls')
    historical={r['index'] for r in roster if r['group'].startswith('prior.')}
    prior_inputs={r['index'] for r in roster if r['group'] in ('prior.input','paired')}
    previous_paths=complete-raw-{13}
    direct=complete-historical
    ordinary=complete-{13}
    need(len(previous_paths)==previous['direct_and_history']==158 and len(historical)==104 and
         len(complete)==789 and len(prior_inputs)==75,'previous stage')
    gap=[]
    for i in sorted(ordinary-(active|prior_inputs)):
        row=roster[i]
        kind=('control-only' if i in raw else row['group'])
        if i in state:
            kind='state'
        if i in refused:
            kind='structured-refusal'
        gap.append(dict(index=i,path=row['path'],group=kind))
    def count(ids):
        return dict(paths=len(ids),sources=len({records[i]['source'] for i in ids}),
                    entries=sum(len(roster[i]['abi']) for i in ids))
    ordinary_stats=tally(controls+extra)
    ordinary_stats.pop('paths')
    ordinary_stats.pop('categories')
    diffs=Counter()
    changed=Counter()
    for r in controls_only:
        x,y=r['checks']
        for key in ('result','output','state','readback'):
            diffs[key]+=int(x[key]!=y[key])
        for c in (x,y):
            for field in ('output_changed','work_changed'):
                changed[field]+=int(c[field]>0)
    summary=dict(complete=count(complete),generic_controls=tally(controls_only),
                 controls_with_state=tally(controls),semantic=tally(extra),increment=ordinary_stats,
                 prior_matching=count(historical),direct_including_previous=count(direct),
                 ordinary_vm_with_history=count(ordinary),ordinary_supported_unpaired=0,
                 experimental_reference=tally(research),
                 experimental_positive=sum(c['status']==0 for c in research[0]['checks']),
                 paired_controls_differ_by_path=diffs,control_writes_by_invocation=changed,
                 control_high_u32=sum(c['result']>=0xffff0000 for r in controls_only for c in r['checks']),
                 nonempty_selected=count(active|prior_inputs),new_selected=count(active),
                 nonempty_unknown_ordinary=len(gap),nonempty_gap_groups=Counter(r['group'] for r in gap),
                 vm_only_heap_stops=[238,242],fragments=[i for i in range(791) if i not in complete])
    return summary,gap


def read_summary(path):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()=='93fcbaade9a73844625fdea2dacb4c2f4bca95dbc02825b0a75bfd401f88dc94',
         'previous report')
    return raw


def main():
    cli=ArgumentParser(description=__doc__)
    for k in ('first','ledger','measure'):
        cli.add_argument('--'+k,type=Path,required=True)
    cli.add_argument('--remaining',action='store_true')
    args=cli.parse_args()
    summary,gap=analyze(args.first,args.ledger,args.measure)
    if args.remaining:
        for r in gap:
            print(json.dumps(r,sort_keys=True,separators=(',',':')))
    else:
        print(json.dumps(summary,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
