"""Validate retained business records and derive a reproducible residual workload."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

BASE='ee9c314382358de9b4dab3d5bd7412b4e9823e896ff80df9f109151c179a06b0'
LEDGER='ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
OBSERVED='484d51d061bed336ff50ce8777f1072e69ed5977ea36b8d27facefcbec3e74ee'
KIND={
    'packaging':{'image-template','packed-bytes','link-image'},
    'handoff':{'audit-handoff','read-description','sdk-eof','config-owner','config-descriptor'},
    'map':{'source-map-component','source-map-linked','source-map-report'},
    'text':{'json-tree','text-record','event-json','error-text','error-message','json-indent'},
    'rpc':{'input-schema','rpc-session','admission','canonical-json','rpc-response','configuration'},
    'arithmetic':{'finite-binary64','elapsed','byte-fold'},
    'decisions':{'inode-prefix','context-policy','test-state'},
}


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def read(path,stamp):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==stamp,('evidence digest',path.name))
    return list(map(json.loads,raw.splitlines()))


def analyze(prior,ledger,records):
    base=read(prior,BASE)
    sources=read(ledger,LEDGER)
    results=read(records,OBSERVED)
    remaining={r['index']:r for r in base}
    need(len(remaining)==len(base)==667 and len(sources)==791,'base')
    groups={v:k for k,values in KIND.items() for v in values}
    counts=Counter()
    compared=denied=total=scaled=0
    peaks={}
    budget=[]
    for r in results:
        i=r['index']
        need(i in remaining and r['path']==remaining.pop(i)['path']==sources[i]['path'],'target')
        need(r['source']==sources[i]['source'] and r['core']==sources[i]['core'] and
             r['image']==sources[i]['output'],'artifact')
        category=r['category']
        counts[groups[category]]+=1
        checks=r['checks']
        need(len(checks)==len({c['case'] for c in checks}) and
             {c['symbol'] for c in checks if not c['denied']}==set(r['abi']),'entry checks')
        if 'baseline' in r:
            stop=r['baseline']
            need(stop['cap']==1<<20 and stop['vm']=='E_HIA_BUDGET_HEAP' and stop['native'] is False
                 and checks[0]['initial']==stop['request'],'baseline')
            budget.append(i)
        for c in checks:
            o,w=c['capacity']
            request=c.get('packet_bytes',c['bytes_sent'])
            need(0<request<=65536 and 0<c['steps']<=c['budget']==3_000_000,'packet and steps')
            if 'rlimit_as' in c:
                size=o+w+request+4*64+4+c['bytes_sent']
                need(c['rlimit_as']==(48<<20)+((size+4095)&~4095),'address cap')
                scaled+=1
            else:
                size=o+w+4
            need(size==c['bytes_compared'],'readback extent')
            if i in (238,242,247):
                heap={238:3,242:2,247:1}[i]<<20
                stats=c['vm_resources']
                need(c['heap_limit']==heap and stats['peak_bytes']<=heap and
                     not any(value for k,value in stats.items() if k.startswith('live_')) and
                     stats['frees']==stats['allocations'],'ownership')
                peaks[i]=max(stats['peak_bytes'],peaks.get(i,0))
            compared+=size
            total+=1
            denied+=int(c['denied'])
    need(sorted(budget)==[238,242] and len(peaks)==3,'offline heap tier')
    gap=list(remaining.values())
    stats=dict(paths=len(results),sources=len({r['source'] for r in results}),invocations=total,
               categories=Counter(r['category'] for r in results),scope=counts,refusals=denied,
               vm_only_baseline_stops=sorted(budget),vm_peak_bytes=peaks,scaled_invocations=scaled,
               bytes_compared=compared,remaining=len(gap),remaining_groups=Counter(r['group'] for r in gap))
    return stats,gap


def main():
    cli=ArgumentParser(description=__doc__)
    for k in ('prior','ledger','records'):
        cli.add_argument('--'+k,type=Path,required=True)
    cli.add_argument('--remaining',action='store_true')
    args=cli.parse_args()
    stats,gap=analyze(args.prior,args.ledger,args.records)
    if args.remaining:
        for r in gap:
            print(json.dumps(r,sort_keys=True,separators=(',',':')))
    else:
        print(json.dumps(stats,indent=2,sort_keys=True))


if __name__=='__main__':
    main()
