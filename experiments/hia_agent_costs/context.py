"""Freeze six nonempty proposed changes and a worst-of-three comparison before mixed timing."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from reprice import PREDICTION, CALIBRATION, digest, need, run

ROUTES=['ordinary','first','guard','all','rust','cpp']


def choose(job, floors):
    def evaluate(mask):
        group=[i for i in range(5) if mask & (1<<i)]
        paid=(job['fixed_ns'] if group else 0)+sum(job['incremental_ns'][i] for i in group)
        if paid>job['budget_ns'] or len(group)>job['max_changes']:
            return None
        scores=[sum(job[m+'_batches'][i]*floor[f'{i+2}-{m}'] for m in ('free','chain') for i in group)
                -paid for floor in floors]
        return min(scores),-len(group),-paid,-mask
    net,_,cost,negative=max(row for mask in range(32) if (row:=evaluate(mask)) is not None)
    return dict(mask=-negative,net_ns=net,fee_ns=-cost)


def selection():
    samples=[CALIBRATION,CALIBRATION.with_name('run2.json'),HERE/'held-1.json']
    tables=[run(path)['signed_paired_minimum_ns'] for path in samples]
    frozen=json.loads((HERE/'forecast.json').read_bytes())
    cases=[]
    for label,item in sorted(frozen['forecasts'].items()):
        first=item['best']
        if first is None or not first['mask']:
            continue
        job=item['request']
        guard=choose(job,tables)
        need(choose(job,tables[:1])==dict(mask=first['mask'],net_ns=first['net_ns'],fee_ns=first['paid_ns']),
             'forecast changed')
        batches=job['free_batches']+job['chain_batches']
        cases.append(dict(name=label,batches=batches,first=first['mask'],guard=guard['mask'],
                          first_fee=first['paid_ns'],guard_fee=guard['fee_ns'],worst_for_guard_ns=guard['net_ns']))
    need(len(cases)==6 and all(0<sum(c['batches'])<=256 for c in cases),'workload')
    return dict(schema='hia.experimental.mix-context.v1',routes=ROUTES,source=digest(Path(__file__)),
                forecast=PREDICTION,profiles=[digest(path) for path in samples],cases=cases)


if __name__=='__main__':
    print(json.dumps(selection(),sort_keys=True,indent=2))
