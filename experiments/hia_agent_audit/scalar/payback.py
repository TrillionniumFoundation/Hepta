"""Evaluate explicit search budgets against paired samples. Never authorizes adoption."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

HERE=Path(__file__).resolve().parent


def threshold(cost, margin):
    # Strictly positive incremental surplus, including at exact equality.
    return int(cost // margin)+1 if margin>0 else None


def compare(raw, cost, stress):
    d=json.loads(raw)
    times={(group,rep,route):elapsed for group,rep,route,elapsed
           in d['rows_distribution_round_route_ns']}
    n=d['calls_per_sample']
    if (len(times)!=len(d['rows_distribution_round_route_ns']) or
        len(times)!=192 or d['paired_rounds']!=24 or type(n) is not int or n<=0 or
        d['routes']!=['original','candidate','rust','cpp'] or
        d['distributions']!=['permuted','mostly_zero'] or
        any(type(t) is not int or t<=0 for t in times.values())):
        raise ValueError('incomplete timing design')
    rows={}
    for i in [0,2,3]:
        margins=[]
        groups={}
        for g,distribution in enumerate(d['distributions']):
            diffs=[(times[g,j,i]-times[g,j,1])/Fraction(n)-stress for j in range(24)]
            margins.extend(diffs)
            m=median(diffs)
            groups[distribution]=dict(paired_faster=sum(v>0 for v in diffs),
                median_margin_ns=round(float(m),8),median_calls=threshold(cost,m))
        lower=min(margins)
        rows[d['routes'][i]]=dict(groups=groups,minimum_margin_ns=round(float(lower),8),
                                   all_observed_pairs_calls=threshold(cost,lower))
    return dict(input_sha256=sha256(raw).hexdigest(),comparisons=rows)


def project(cost,stress):
    if type(cost) is not int or cost<0 or stress<0:
        raise ValueError('nonnegative costs required')
    result=dict(one_time_wall_ns=cost,additional_ns_per_call=str(stress),trials={})
    for name in ['measurement','leaf-measurement','abi-measurement','explicit-measurement']:
        result['trials'][name]=compare((HERE/(name+'.json')).read_bytes(),cost,stress)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wall-ns',type=int,required=True)
    parser.add_argument('--extra-ns-per-call',type=Fraction,default=Fraction(0))
    args=parser.parse_args()
    print(json.dumps(project(args.wall_ns,args.extra_ns_per_call),indent=2,sort_keys=True))
