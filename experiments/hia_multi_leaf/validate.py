"""Recalculate paired results without pooling unrelated functions or machines."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/name).read_bytes())


def digest(name):
    return sha256((HERE/name).read_bytes()).hexdigest()


def require(test):
    if not test:
        raise ValueError('inconsistent multi-argument benchmark evidence')


def summarize():
    build = read('proof.json')
    require(build['driver'] == digest('build.py') and build['source'] == digest('emit.hepta'))
    require(len(build['refused_plans']) == 9 and len(build['rows']) == 5)
    reference = read('../hia_assembler_android/multi-u8.json')
    a, b = [read('run%d.json'%i) for i in (1,2)]
    require([k for k in a if a[k] != b[k]] == ['times_ns'] and set(a) == set(b))
    require(a['routes'] == ['ordinary','fold','rust','cpp'] and a['calls_per_sample'] == 2**20
            and a['all_permutations'] == 24 and a['checks_per_image'] == 2**16 and len(a['times_ns']) == 10)
    rows = {}
    for n, (proof, prior) in enumerate(zip(build['rows'],reference['rows'],strict=True),2):
        require(proof['arity'] == n and proof['source_sha256'] == prior['source'] and proof['wrong_plan_refuted'])
        require(proof['ordinary']['subject'] == prior['subject'] and proof['fold']['text_bytes'] == 3*n+8)
        require(proof['fold']['model']['maximum_observed_stack_bytes'] == 0)
        for j,key in enumerate(a['routes'][:2]):
            item = proof[key]
            require(len(item['queries']) == 5 and item['subject']['u8_argument_count'] == n and
                    item['subject']['core_sha256'] == prior['subject']['core_sha256'] and
                    a['binaries'][str(n)][j] == item['subject']['final_image_sha256'])
        for mode in ('free','chain'):
            label = str(n)+'-'+mode
            rows[label] = []
            for doc in (a,b):
                samples = doc['times_ns'][label]
                require(len(samples)==24 and all(len(r)==4 and min(r)>0 for r in samples))
                costs = [median(t)/doc['calls_per_sample'] for t in zip(*samples)]
                effects = {}
                for idx in (0,2,3):
                    ratios = [r[1]/r[idx] for r in samples]
                    effects[doc['routes'][idx]] = dict(median_ratio=median(ratios),
                        paired_wins=sum(z<1 for z in ratios), paired_losses=sum(z>1 for z in ratios))
                rows[label].append(dict(ns=costs,fold_vs=effects))
    return dict(schema='hia.experimental.multi-leaf-summary.v1', pairs=24*2*10,
                samples=24*2*10*4, measured_calls=24*2*10*4*2**20,
                sources={k:digest(k) for k in ('measure.py','build.py','emit.hepta','run1.json',
                                              'run2.json','proof.json')}, rows=rows)


if __name__ == '__main__':
    print(json.dumps(summarize(), indent=2, sort_keys=True))
