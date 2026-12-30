"""Verify second holdout independence, routes, timing and balanced comparisons."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from warm import ARMS, CASES, COMMAND, H, ROUND1, digest, first, generate, library, metadata, require, schedule, sources, training

PIN = '25dc42d55afe462fa53631d523d7f19fd310fa304413e0d4bce21a5bd41b9036'
FIELDS = ['round', 'input', 'arm', 'image', 'elapsed_ns', 'choice_ns', 'minor_faults', 'major_faults',
          'involuntary']


def replay(record):
    prior, costs = training()
    require(record['verified'] is True and record['schema'] == 'hepta.hia.resident-dispatch.v1'
            and record['prior'] == ROUND1 and record['sources'] == sources()
            and record['command'] == COMMAND and record['fields'] == FIELDS, 'driver changed')
    require(record['host'] == prior['host'] and len(record['affinity']) == 1
            and set(record['contexts']) == {c.name for c in CASES}, 'host or input set')
    seen = {v['sha256'] for v in prior['contexts'].values()}
    seen.update(v['sha256'] for v in first.receipt('hia_leaf_portable')['datasets'].values())
    for case in CASES:
        data = generate(case)
        info = metadata(case, data, first.oracle(case, data), prior, costs)
        require(info == record['contexts'][case.name] and info['sha256'] not in seen, 'input or route')
        seen.add(info['sha256'])
    return verify_samples(record)


def verify_samples(record):
    timing = {c.name: {k: [] for k in ARMS} for c in CASES}
    choice = {c.name: [] for c in CASES}
    order = {c.name: [] for c in CASES}
    for (r, case, arm), row in zip(schedule(), record['samples'], strict=True):
        logical = library(case, arm, record['contexts'][case.name]['decision'])
        require(row[:4] == [r, case.name, arm, logical] and len(row) == len(FIELDS), 'order or route')
        require(all(type(v) is int and v >= 0 for v in row[4:]), 'invalid sample')
        elapsed, decision = row[4:6]
        require(elapsed > decision and (decision > 0 if arm == 'dispatch' else decision == 0), 'choice duration')
        if r >= 0:
            timing[case.name][arm].append(elapsed)
            order[case.name].append(arm)
            if arm == 'dispatch':
                choice[case.name].append(decision)
    for seq in order.values():
        rounds = [seq[i:i+7] for i in range(0, len(seq), 7)]
        require(len(rounds) == 14 and all(Counter(r) == Counter(ARMS) for r in rounds), 'coverage')
        require(all(Counter(c) == {a: 2 for a in ARMS} for c in zip(*rounds)), 'positions')
        consecutive = Counter(p for r in rounds for p in zip(r, r[1:]))
        require(consecutive == {p: 2 for p in permutations(ARMS, 2)}, 'predecessors')
    return timing, choice


def ratio(a, b):
    values = [x/y for x, y in zip(a, b, strict=True)]
    return f'{median(values):.4f} ({sum(v < 1 for v in values)})'


def summary(timing, choice, record):
    print('input,decision,reason,choice_us,'+','.join(a+'_ms' for a in ARMS)+
          ',vs_tables,vs_candidate,fastest_other,vs_other,fastest_fixed,vs_fixed')
    for name, t in timing.items():
        best_other = min(ARMS[2:6], key=lambda a: median(t[a]))
        best_fixed = min(ARMS[:-1], key=lambda a: median(t[a]))
        info = record['contexts'][name]
        print(name, info['decision'], info['reason'], f'{median(choice[name])/1000:.2f}',
              *(f'{median(t[a])/1e6:.3f}' for a in ARMS),
              ratio(t['dispatch'], t['tables']), ratio(t['dispatch'], t['candidate']),
              best_other, ratio(t['dispatch'], t[best_other]),
              best_fixed, ratio(t['dispatch'], t[best_fixed]), sep=',')
    # Each input contributes exactly one complete batch per round.
    for label, subset in (
            ('selected', [c.name for c in CASES if record['contexts'][c.name]['decision'] == 'paired']),
            ('eligible JSON', [c.name for c in CASES if c.task != H and c.resident and c.pages >= 22])):
        totals = {a: [sum(timing[n][a][i] for n in subset) for i in range(14)] for a in ARMS}
        best = min(ARMS[:-1], key=lambda a: median(totals[a]))
        print(label, subset, 'tables', ratio(totals['dispatch'], totals['tables']),
              'paired', ratio(totals['dispatch'], totals['candidate']),
              'best', best, ratio(totals['dispatch'], totals[best]))
    for i in range(6, 9):
        print(FIELDS[i], 'all', sum(r[i] for r in record['samples']),
              'measured', sum(r[i] for r in record['samples'] if r[0] >= 0))


if __name__ == '__main__':
    path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE/'results.json'
    raw = path.read_bytes()
    if path == HERE/'results.json':
        require(digest(raw) == PIN, 'recorded measurement changed')
    report = json.loads(raw)
    print('receipt', digest(raw))
    summary(*replay(report), report)
