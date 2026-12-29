"""Compare original and recalibrated paths in disjoint processes, including real transitions."""
import json
from pathlib import Path
from statistics import median
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import switch
import switch_driver
import trial_reprice as trial
import adaptive
from horizon import digest,need,sha256


def run():
    manifest=HERE/'priced.json'
    need(digest(manifest)==trial.NEW,'trial identity')
    spec=json.loads(manifest.read_bytes())
    need(spec['source']==digest(HERE/'adaptive.py') and spec['profile']==adaptive.price(),'prices')
    old=HERE/'paths.json'
    need(spec['previous']==digest(old)==switch.FORECAST,'counterfactual')
    earlier=json.loads(old.read_bytes())['cases']
    cases=spec['cases']
    source=switch.source(switch_driver.HARNESS,cases).encode()
    controls=json.loads((HERE/'local-load1.json').read_bytes())
    need(len(cases)==6 and all((j['name'],j['batches'],j['greedy'])==(p['name'],p['batches'],p['path'])
         for j,p in zip(cases,earlier,strict=True)),'baseline unchanged')
    paths=[HERE/f'held-price{i}.json' for i in (1,2)]
    runs=[json.loads(p.read_bytes()) for p in paths]
    need(digest(paths[0])!=digest(paths[1]) and runs[0]['caller']==runs[1]['caller'],'two launches')
    totals={j['name']:[] for j in cases}
    all_rows=[]
    for r in runs:
        need(r['inputs']==switch.INPUT and r['context']==trial.NEW and not r['production'] and
             r['driver']==sha256(source).hexdigest() and r['cpu_info']==spec['profile']['cpu']
             and all(r[k]==controls[k] for k in ('cpu','cpu_info','cpp','cpp_flags','calls_per_batch')),'hardware')
        need(len(r['rows'])==48 and {(a,b) for a,b,*_ in r['rows']}=={(i,j) for i in range(8) for j in range(6)},'grid')
        for t,i,checksum,*v in r['rows']:
            need([checksum]==[c for n,k,c,*_ in controls['rows'] if t==n and k==i] and len(v)==16,'outputs')
            j=cases[i]
            n=len(j['periods'])
            for lane,plan in enumerate(([0]*n,j['greedy'],j['path'],[31]*(n-1)+[0])):
                changes=[(a^b).bit_count() for a,b in zip([0]+plan[:-1],plan,strict=True)]
                total,elapsed,bits,switches=v[4*lane:4*lane+4]
                need(plan[-1]==0 and 0<elapsed<total and bits==sum(changes) and switches==sum(bool(c) for c in changes)
                     and (lane==3 or all(c<=limit for c,limit in zip(changes,j['caps'],strict=True))),'transitions')
            totals[j['name']].append(v)
            all_rows.append(v)
    def compare(v,i):
        difference=[p[i]-p[8] for p in v]
        return dict(wins=sum(t>0 for t in difference),pairs=len(v),median_ns=median(difference),
                    minimum_ns=min(difference),maximum_ns=max(difference),median_ratio=median(p[8]/p[i] for p in v))
    rows={}
    for job in cases:
        v=totals[job['name']]
        rows[job['name']]=dict(same_path=job['greedy']==job['path'],against_old=compare(v,4),
                               against_ordinary=compare(v,0),against_unrestricted=compare(v,12),
                               estimated_savings_ns=job['score_ns'],measured_median_load_ns=median(p[9] for p in v))
    changed=[p for name,v in totals.items() if not rows[name]['same_path'] for p in v]
    return dict(schema='hia.experimental.repricing-result.v1',rows=rows,raw=[digest(p) for p in paths],
                manifest=trial.NEW,driver=sha256(trial.script().encode()).hexdigest(),
                trial=digest(HERE/'trial_reprice.py'),checker=digest(Path(__file__)),cpu=spec['profile']['cpu'],
                calibration_inputs=adaptive.CALIBRATION,transitions_measured=True,
                exposure_patterns_held_out=False,new_timings_only=True,build_proof_search_included=False,
                timed_calls=sum(sum(map(sum,j['batches'])) for j in cases)*16*4*(1<<20),
                changed_vs_old=compare(changed,4),all_vs_ordinary=compare(all_rows,0),
                all_vs_unrestricted=compare(all_rows,12),authorized=False)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
