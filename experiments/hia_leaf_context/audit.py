"""Regenerate holdouts and decisions, and account for each recorded process."""
from collections import Counter
import json
from itertools import permutations
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from experiments.hia_leaf_context import measure as run
from policy import CPU, CORE, TARGET, PAGES, FRAMES, require, decide
from holdout import CASES, ARMS, schedule

PIN = 'bfc240656bdb977ff6e035483cd5a1eb0ff5eb9a4f3485aa1498354056ec4148'


def replay(report):
    host, model = report['host'], run.fit()
    require(report['verified'] is True and report['schema'] == 'hepta.hia.held-out-dispatch.v1'
            and report['sources'] == run.sources() and len(report['affinity']) == 1, 'incomplete or changed')
    require(host == dict(cpu=CPU, target=TARGET, core=CORE, page_size=4096)
            and model == report['model'] and report['fields'] == list(run.mp.base.FIELDS), 'training or host')
    require(set(report['cold_ns']) == set(model) and set(report['contexts']) == {c.name for c in CASES},
            'inventory')
    for candidate, samples in report['cold_ns'].items():
        require(len(samples) == 3 and all(type(t) is int and t > 0 for t in samples), 'cold trials')
        require(report['registry'][candidate] == dict(pages=PAGES[candidate], private_frame=FRAMES[candidate]),
                'resource profile')
    costs = {k: max(v) for k, v in report['cold_ns'].items()}
    for case in CASES:
        data = run.generate(case)
        info = run.describe(case, data, run.oracle(case, data))
        decision, reason = decide(run.context(case, host), data, model, costs)
        require(report['contexts'][case.name] == dict(**info, decision=decision, reason=reason),
                'held-out data or route changed')
    return verify_samples(report)


def verify_samples(report):
    timings = {case.name: {a: [] for a in ARMS} for case in CASES}
    overhead = {case.name: [] for case in CASES}
    order = {case.name: [] for case in CASES}
    for (r, case, arm), row in zip(schedule(), report['samples'], strict=True):
        info = report['contexts'][case.name]
        logical = run.selected_arm(arm, case, info['decision'])
        require(row[:4] == [r, case.name, arm, logical], 'schedule or image')
        ns, values = row[4:]
        require(type(ns) is int and (ns > 0 if arm == 'dispatch' else ns == 0), 'selection charge')
        require(all(type(x) is int and x >= 0 for x in values), 'bad observation')
        stats = dict(zip(run.mp.base.FIELDS, values, strict=True))
        require(stats['elapsed_ns'] > 0 and stats['peak_hwm_kib'] >= stats['ready_hwm_kib'] > 0
                and stats['checked_bytes'] == info['checked_bytes'] and stats['chunks'] == info['chunks'],
                'incomplete work')
        if r >= 0:
            timings[case.name][arm].append(ns+stats['elapsed_ns'])
            order[case.name].append(arm)
            if arm == 'dispatch':
                overhead[case.name].append(ns)
    for seq in order.values():
        rows = [seq[k:k+5] for k in range(0, len(seq), 5)]
        require(len(rows) == 10 and all(Counter(r) == Counter(ARMS) for r in rows), 'rounds')
        require(all(Counter(col) == {a: 2 for a in ARMS} for col in zip(*rows)), 'positions')
        edges = Counter(edge for r in rows for edge in zip(r, r[1:]))
        require(edges == {p: 2 for p in permutations(ARMS, 2)}, 'predecessors')
    return timings, overhead


def ratio(a, b):
    paired = [x/y for x, y in zip(a, b, strict=True)]
    return f'{median(paired):.4f} ({sum(x < 1 for x in paired)})'


if __name__ == '__main__':
    path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE/'results.json'
    raw = path.read_bytes()
    if path == HERE/'results.json':
        require(run.digest(raw) == PIN, 'recorded measurement changed')
    report = json.loads(raw)
    times, overhead = replay(report)
    print('receipt', run.digest(raw))
    print('arm,cold_ms')
    for name, samples in report['cold_ns'].items():
        print(name, *(f'{n/1e6:.3f}' for n in samples), sep=',')
    print('input,route,reason,baseline_ms,candidate_ms,cpp_ms,rust_ms,dispatch_ms,choice_us,'
          'dispatch/base,candidate/base,candidate/cpp,candidate/rust')
    for name, values in times.items():
        c = report['contexts'][name]
        print(name, c['decision'], c['reason'], *(f'{median(values[a])/1e6:.3f}' for a in ARMS),
              f'{median(overhead[name])/1000:.2f}', ratio(values['dispatch'], values['tables']),
              *(ratio(values['candidate'], values[a]) for a in ('tables', 'cpp', 'rust')), sep=',')
