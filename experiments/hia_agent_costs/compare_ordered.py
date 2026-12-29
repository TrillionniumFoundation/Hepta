"""Separate actual times from hypothetical fees, keeping each hardware stratum independent."""
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import ordered
from horizon import digest,need,sha256


def compare(label,manifest):
    paths=[HERE/f'{label}{i}.json' for i in (1,2)]
    runs=[json.loads(p.read_bytes()) for p in paths]
    remote=label=='ordered'
    lanes=6 if remote else 4
    need(runs[0]['caller']==runs[1]['caller'] and digest(paths[0])!=digest(paths[1]),'repeat')
    prior=json.loads((HERE/'held-1.json').read_bytes())
    for r in runs:
        need(r['context']==ordered.INPUT and r['inputs']==prior['inputs'] and
             r['calls_per_batch']==1<<20 and set(r['measurements'])=={c['name'] for c in manifest['cases']}
             and all(r[k]==runs[0][k] for k in ('cpu_info','cpu','cpp','cpp_flags')),'workload')
        if remote:
            need(all(r[key]==prior[key] for key in ('cpu','cpu_info','rust','cpp','rust_flags','cpp_flags'))
                and r['binaries']=={k:v[:4] for k,v in prior['binaries'].items()},'hardware controls')
        else:
            need(r['outside_calibration'] and r['checker']==digest(HERE/'local_ordered.py') and
                 r['routes']==manifest['order'][:4] and r['driver']==runs[0]['driver']
                 and r['cpu_info']!=prior['cpu_info'],'other machine')
    def savings(v):
        return dict(median_ns=median(v),min_ns=min(v),max_ns=max(v),wins=sum(s>0 for s in v),pairs=len(v))
    rows={}
    pooled=[]
    for j in manifest['cases']:
        check=sum(c*int(prior['oracle'][f'{2+i%5}-{int(i>=5)}']) for period in j['batches']
                  for i,c in enumerate(period))
        values=[]
        for r in runs:
            m=r['measurements'][j['name']]
            need(m['checksum']==check and len(m['times_ns'])==12,'independent checksum')
            values.extend(m['times_ns'])
        need(all(len(t)==lanes and all(type(d)==int and d>0 for d in t) for t in values),'measurements')
        pooled.extend(values)
        delta=sum(j['greedy_fees_ns'])-sum(j['path_fees_ns'])
        actual=[v[1]-v[2] for v in values]
        data=dict(identical_masks=j['greedy']==j['path'],actual_vs_greedy=savings(actual),
                  actual_vs_ordinary=savings([v[0]-v[2] for v in values]),
                  actual_vs_all=savings([v[3]-v[2] for v in values]))
        if remote:
            data.update(hypothetical_cost_difference_ns=delta,
                        modeled_vs_greedy=savings([v+delta for v in actual]),
                        modeled_vs_ordinary=savings([v[0]-v[2]-sum(j['path_fees_ns']) for v in values]),
                        forecast_vs_greedy_ns=j['projected_ns']-j['greedy_projected_ns'])
        rows[j['name']]=data
    def compare_lanes(a,b):
        return dict(pairs=len(pooled),wins=sum(v[a]<v[b] for v in pooled),median_ratio=median(v[a]/v[b] for v in pooled))
    contrasts={manifest['order'][a]+'_vs_'+manifest['order'][b]:compare_lanes(a,b)
               for a in [2,3] for b in range(lanes) if a!=b}
    return dict(cpu=runs[0]['cpu_info'],measured_call_comparisons=contrasts,
                raw=[digest(p) for p in paths],rows=rows,timed_calls=sum(sum(map(sum,j['batches']))
                for j in manifest['cases'])*24*lanes*(1<<20),outside_calibration=not remote)


def summary():
    need(digest(HERE/'paths.json')==ordered.INPUT,'manifest')
    info=json.loads((HERE/'horizon-check.json').read_bytes())
    manifest=json.loads((HERE/'paths.json').read_bytes())
    need(sha256(ordered.driver().encode()).hexdigest()==info['driver'] and
         manifest['source']==digest(HERE/'paths.py'),'driver')
    return dict(schema='hia.experimental.ordered-outcomes.v1',forecast=ordered.INPUT,checker=digest(Path(__file__)),
                same_host=compare('ordered',manifest),transfer=compare('local',manifest),
                only_call_times_measured=True,switching_cost_measured=False,adoption_authorized=False)


if __name__=='__main__':
    print(json.dumps(summary(),sort_keys=True,indent=2))
