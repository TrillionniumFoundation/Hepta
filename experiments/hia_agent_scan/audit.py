"""Audit the matched timing records and derive ratios without executing the objects."""
from pathlib import Path
import json
import random
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure import CONTEXT, choice
from verify import ALL, OLD, check, digest


def audit(raw):
    r = json.loads(raw)
    out = {}
    for i, task in enumerate(CONTEXT):
        for phase, seed, names, reps in (('tuning',2670+i,ALL,1),('holdout',8560+i,ALL+['policy'],2)):
            cell = r[phase][task]
            check(set(cell['ns']) == set(names), 'methods')
            rng = random.Random(seed)
            orders = []
            for _ in range(reps):
                line = names[:]
                rng.shuffle(line)
                starts = list(range(len(line)))
                rng.shuffle(starts)
                orders.extend(line[j:]+line[:j] for j in starts)
            check(digest(json.dumps(orders).encode()) == cell['order_sha256'], 'order')
            for k,v in cell['ns'].items():
                check(len(v) == len(orders) and all(type(x) is int and x > 0 for x in v), 'samples')
                check(median(v) == cell['median_ns'][k], 'median')
        trained = r['tuning'][task]
        selected = choice(trained['median_ns'])
        check(list(selected) == r['proposal'][task], 'proposal')
        hold = r['holdout'][task]
        check(hold['data']['source_list'] != trained['data']['source_list'], 'input binding')
        times = hold['median_ns']
        old = min(OLD, key=times.get)
        ratios = {k:round(times['policy']/times[k],5) for k in (old, 'rust', 'cpp')}
        out[task] = dict(baseline=old, selected=selected[0] if selected[1] else selected[2],
                         elapsed_ratios=ratios, policy_ns=times['policy'], bytes=hold['data']['bytes'])
    return out


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1]).read_bytes()), indent=2, sort_keys=True))
