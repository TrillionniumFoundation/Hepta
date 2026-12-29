"""Check observed loads, calls and returns to the five original images."""
import json
from pathlib import Path
from statistics import median
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import switch
import switch_driver
from horizon import digest,need,sha256

def summary():
    files=[HERE/f'local-load{i}.json' for i in (1,2)]
    runs=[json.loads(p.read_bytes()) for p in files]
    need(digest(files[0])!=digest(files[1]) and runs[0]['caller']==runs[1]['caller'],'two sessions')
    oracle=json.loads((HERE/'local1.json').read_bytes())
    need(digest(HERE/'paths.json')==switch.FORECAST,'profile')
    manifest=json.loads((HERE/'paths.json').read_bytes())
    cases=manifest['cases']
    source=switch.source(switch_driver.HARNESS,cases).encode()
    values={j['name']:[] for j in cases}
    for r in runs:
        need(r['driver']==sha256(source).hexdigest() and not r['production'] and
             all(r[k]==oracle[k] for k in ('cpu','cpu_info','inputs','context','cpp','cpp_flags','calls_per_batch')),
             'platform')
        need(len(r['rows'])==48 and {(a,b) for a,b,*_ in r['rows']}=={(i,j) for i in range(8) for j in range(6)},
             'set')
        for _,index,check,*numbers in r['rows']:
            j=cases[index]
            need(check==oracle['measurements'][j['name']]['checksum'] and len(numbers)==16,'call results')
            n=len(j['periods'])
            for i,mask in enumerate(([0]*n,j['greedy'],j['path'],[31]*(n-1)+[0])):
                flips=[p^q for p,q in zip([0]+mask[:-1],mask,strict=True)]
                total,time,changes,events=numbers[4*i:4*i+4]
                need(0<time<total and mask[-1]==0 and changes==sum(m.bit_count() for m in flips)
                     and events==sum(bool(m) for m in flips),'events')
            values[j['name']].append(numbers)
    def delta(rows,i,k):
        a=[row[i]-row[k] for row in rows]
        return dict(wins=sum(v>0 for v in a),pairs=len(a),min_ns=min(a),max_ns=max(a),median_ns=median(a))
    rows={}
    for j in cases:
        times=values[j['name']]
        rows[j['name']]=dict(identical_masks=j['greedy']==j['path'],
            loader_median_ns=[median(r[i] for r in times) for i in (1,5,9,13)],
            loader_saving_vs_greedy=delta(times,5,9),total_vs_greedy=delta(times,4,8),
            total_vs_ordinary=delta(times,0,8),total_vs_all=delta(times,12,8))
    return dict(schema='hia.experimental.switch-check.v1',inputs=[digest(f) for f in files],
                checker=digest(Path(__file__)),driver=sha256(switch_driver.script().encode()).hexdigest(),
                cpu=oracle['cpu_info'],rows=rows,order=manifest['order'][:4],outside_calibration=True,
                timed_calls=sum(sum(map(sum,j['batches'])) for j in cases)*16*4*(1<<20),
                online=False,transition_includes_dlopen_dlsym_dlclose=True,
                includes_startup_build_proof_mcp=False,observed_real_deployment=False)


if __name__=='__main__':
    print(json.dumps(summary(),sort_keys=True,indent=2))
