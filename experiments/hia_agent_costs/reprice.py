"""Reprice frozen choices. The hardware timings do not measure an actual mixture."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
CALIBRATION=HERE.parent/'hia_multi_leaf'/'run1.json'
PREDICTION='16cc333550643ce2ce7ad8928b2418ff23382314d6d54fc932da418e0146e7a6'


def need(ok,label):
    if not ok:
        raise ValueError(label)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def run(path):
    frozen=HERE/'forecast.json'
    need(digest(frozen)==PREDICTION,'forecast')
    forecast=json.loads(frozen.read_bytes())
    current=json.loads(path.read_bytes())
    baseline=json.loads(CALIBRATION.read_bytes())
    need(digest(CALIBRATION)==forecast['calibration']['timing_sha256'],'calibration')
    times=current.pop('times_ns')
    need(times.keys()==baseline.pop('times_ns').keys() and current==baseline,'machine, controls or versions')
    floors={}
    for key, samples in times.items():
        need(len(samples)==24 and all(len(row)==4 and all(type(t) is int and t>0 for t in row)
                                      for row in samples),'measurement structure')
        # Signed differences on new timings, including slowdowns.
        floors[key]=min(p[0]-p[1] for p in samples)
    outcomes={}
    for name,row in forecast['forecasts'].items():
        case=row['request']
        if row['best'] is None:
            need(case['fixed_ns'] is None or None in case['incremental_ns'],'unknown')
            outcomes[name]=dict(decision='retain',reason='incomplete_costs')
            continue
        def assess(mask):
            chosen=[i for i in range(5) if (mask>>i)&1]
            cost=(case['fixed_ns'] if mask else 0)+sum(case['incremental_ns'][i] for i in chosen)
            benefit=sum(case[mode+'_batches'][i]*floors[str(i+2)+'-'+mode] for i in chosen for mode in ('chain','free'))
            feasible=len(chosen)<=case['max_changes'] and cost<=case['budget_ns']
            return feasible,(benefit-cost,-len(chosen),-cost,-mask)
        planned=row['best']['mask']
        ok,old_score=assess(planned)
        need(ok and -old_score[2]==row['best']['paid_ns'],'constraints')
        best=max(score for valid,score in map(assess,range(32)) if valid)
        outcomes[name]=dict(predicted_mask=planned,repriced_mask=-best[3],forecast_ns=row['best']['net_ns'],
                            repriced_ns=old_score[0],best_ns=best[0],gap_ns=best[0]-old_score[0])
        if path.read_bytes()==CALIBRATION.read_bytes():
            need(planned==-best[3] and best[0]==row['best']['net_ns'],'calibration mismatch')
    known=[v for v in outcomes.values() if 'predicted_mask' in v]
    return dict(schema='hia.experimental.repriced.v1',forecast=PREDICTION,hardware_run=digest(path),
                driver=digest(Path(__file__)),outcomes=outcomes,signed_paired_minimum_ns=floors,
                scored=len(known),retained_without_prices=len(outcomes)-len(known),
                chosen=sum(bool(r['predicted_mask']) for r in known),
                choice_unchanged=sum(r['predicted_mask']==r['repriced_mask'] for r in known),
                negative_after_repricing=sum(r['repriced_ns']<0 for r in known),
                costs_measured=False,mixtures_executed=False,production_changed=False)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,indent=2))
