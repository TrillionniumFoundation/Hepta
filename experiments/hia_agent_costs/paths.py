"""Create and verify a frozen set of ordered forecasts before taking timings."""
from pathlib import Path
import json
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from horizon import examples,checked,need,X86,digest

CASES={
    'retirement':'mixed no_credit all retire empty',
    'repeated':'switch switch switch switch switch switch empty',
    'credit':'tight no_credit no_credit no_credit empty',
    'concentrated':'focused tight switch empty',
    'interleaved':'independent mixed tight independent empty',
    'single':'mixed empty',
}


def freeze(tool):
    configs=examples()
    jobs=[]
    for label,program in CASES.items():
        names=program.split()
        periods=[configs[k] for k in names]
        answer=checked(tool,periods)
        job=dict(name=label,periods=names,request=answer['request_sha256'],
                 batches=[j['free_batches']+j['chain_batches'] for j in periods],
                 path=answer['path'],greedy=answer['greedy_path'],projected_ns=answer['modeled_net_ns'],
                 greedy_projected_ns=answer['greedy_net_ns'])
        for route in ['path','greedy']:
            fees=[]
            previous=0
            for key,period in zip(job[route],periods,strict=True):
                changed=previous^key
                fee=sum(v for i,v in enumerate(period['incremental_ns']) if (changed>>i)&1)
                fee+=period['fixed_ns'] if changed else 0
                need(fee<=period['budget_ns'] and changed.bit_count()<=period['max_changes'],'infeasible')
                fees.append(fee)
                previous=key
            job[route+'_fees_ns']=fees
            need(previous==0,'rollback')
        need(len(periods)<=8 and 0<sum(map(sum,job['batches']))<=256,'size')
        jobs.append(job)
    return dict(schema='hia.experimental.paths.v1',tool=X86,source=digest(Path(__file__)),
                profile=answer['profile'],contexts=answer['contexts'],cases=jobs,
                order=['ordinary','greedy','path','all','rust','cpp'])


if __name__=='__main__':
    print(json.dumps(freeze(Path(sys.argv[1])),sort_keys=True,separators=(',',':')))
