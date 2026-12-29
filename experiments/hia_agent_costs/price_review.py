"""Recompute single-use margins and repeat counts, without treating sample minima as guarantees."""
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cold_review import ORDER,TIMING,FORECAST,PORTFOLIO,read,pin,check

COLD='4bcb44f6eff04269af656f4075b48571e2e8482b3789cedd05814708e00ee693'


def report():
    trials=read('cold-review.json',COLD)
    book=read('portfolio.json',PORTFOLIO)
    calls=read('mix-summary.json',TIMING)
    requests=read('forecast.json',FORECAST)['forecasts']
    strategy={r['key']:r for r in book['records'][1]['results']}
    check(trials['timer']==pin((HERE/'cold_review.py').read_bytes()) and
          trials['forecast']==FORECAST and trials['portfolio']==PORTFOLIO and trials['cli']==book['client'] and
          trials['target']==calls['cpu'] and trials['call_time']==TIMING and
          not trials['activated'] and not trials['generated_code_executed'],'evidence')
    samples=trials['rows']
    order=[(i,k) for i,block in enumerate((ORDER,ORDER[::-1],ORDER[3:]+ORDER[:3])) for k in block]
    check([(s['round'],s['key']) for s in samples]==order,'order')
    results={}
    for k in ORDER:
        rows=[s for s in samples if s['key']==k]
        mask=strategy[k]['assessment']['mask']
        check(all(s['mask']==mask and s['objects']==mask.bit_count() and s['requests']==2+mask.bit_count() and
                  type(s['time_ns']) is int and s['time_ns']>0 for s in rows) and
              len({(s['output'],s['wire']) for s in rows})==1,k)
        times=[s['time_ns'] for s in rows]
        budget=requests[k]['request']['budget_ns']
        row=dict(mask=mask,process_ns=dict(min=min(times),median=median(times),max=max(times)),
                 stated_budget_ns=budget,review_within_budget=sum(t<=budget for t in times))
        if mask:
            chosen=calls['workloads'][k]['guard']
            obs=chosen['paired_observations']
            check(chosen['mask']==mask and obs['min_ns']>0 and obs['pairs']==obs['faster']==24,k)
            # The old observations already subtract a simulated fee. Add it back exactly once.
            gross={v:obs[v+'_ns']+chosen['forecast_fee_ns'] for v in ('min','median','max')}
            row.update(gross_call_savings_ns=gross,
                       one_use_median_ns=gross['median']-median(times),
                       best_observed_pairing_ns=gross['max']-min(times),
                       repeats_at_medians=int(median(times)//gross['median'])+1,
                       repeats_at_sample_extremes=max(times)//gross['min']+1,
                       full_charge_budget_exceeded=min(times)>budget)
        results[k]=row
    return dict(schema='hia.experimental.split-cold.v1',cold=COLD,checker=pin(Path(__file__).read_bytes()),
                launches=len(samples),requests=sum(s['requests'] for s in samples),rows=results,
                modeled_hosts=[trials['cpu'],trials['target']],full_review_charged_once=True,
                distribution_repeats_assumed=True,model_network_switch_and_rollback_measured=False,
                marginal_cost_identified=False,adopted=False)


if __name__=='__main__':
    print(json.dumps(report(),sort_keys=True,indent=2))
