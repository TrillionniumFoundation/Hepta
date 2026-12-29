"""Check receipts against the frozen order and all twenty measured files."""
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from context import selection
from reprice import digest,need


def summary():
    context=selection()
    manifest=HERE/'context.json'
    need(json.loads(manifest.read_bytes())==context and
         digest(manifest)=='bec317e757a6fbf55a4058a698eed34f4af9627604ecd016d3b64250af5f7e34','jobs')
    prior=json.loads((HERE/'held-1.json').read_bytes())
    fields=('cpu','cpu_info','rust','cpp','rust_flags','cpp_flags','inputs')
    files=[HERE/('mix'+str(i)+'.json') for i in (1,2)]
    runs=[json.loads(p.read_bytes()) for p in files]
    need(runs[0]['caller']==runs[1]['caller'] and digest(files[0])!=digest(files[1]),'caller or repeat')
    for r in runs:
        need(r['context']==digest(manifest) and all(r[k]==prior[k] for k in fields)
             and r['calls_per_batch']==prior['calls_per_sample']==1048576 and
             r['binaries']=={k:v[:4] for k,v in prior['binaries'].items()} and
             set(r['measurements'])=={j['name'] for j in context['cases']},'timing control')
    def stats(t):
        return dict(min_ns=min(t),median_ns=median(t),max_ns=max(t),faster=sum(v>0 for v in t),pairs=len(t))
    rows={}
    pooled=[]
    for job in context['cases']:
        cases=[r['measurements'][job['name']] for r in runs]
        checksum=sum(int(prior['oracle'][f'{2+i%5}-{int(i>=5)}'])*n for i,n in enumerate(job['batches']))
        need(all(row['checksum']==checksum and len(row['times_ns'])==12 for row in cases),'workload oracle')
        times=[t for c in cases for t in c['times_ns']]
        need(all(len(t)==6 and all(type(z) is int and z>0 for z in t) for t in times),'time range')
        pooled.extend(times)
        fields={}
        for i,key in enumerate(('first','guard'),start=1):
            charged=job[key+'_fee']
            observed=[r[0]-r[i]-charged for r in times]
            fields[key]=dict(mask=job[key],decision='change' if job[key] else 'retain',
                             forecast_fee_ns=charged,paired_observations=stats(observed),
                             modeled_net_median_ns=median(observed) if job[key] else 0)
        fields['all_vs_ordinary_ns']=stats([r[0]-r[3] for r in times])
        rows[job['name']]=fields
    def compare(index):
        return dict(pairs=len(pooled),wins=sum(r[3]<r[index] for r in pooled),
                    median_ratio=median(r[3]/r[index] for r in pooled))
    return dict(schema='hia.experimental.mix-report.v1',context=digest(manifest),driver=digest(HERE/'mix.py'),
                raw=[digest(p) for p in files],checker=digest(Path(__file__)),workloads=rows,
                only_call_time_measured=True,adopted=False,cpu=prior['cpu_info'],
                all_vs_rust=compare(4),all_vs_cpp=compare(5),
                all_vs_ordinary=compare(0),times=len(pooled)*6,
                timed_calls=sum(sum(j['batches']) for j in context['cases'])*6*24*(1<<20))


if __name__=='__main__':
    print(json.dumps(summary(),sort_keys=True,indent=2))
