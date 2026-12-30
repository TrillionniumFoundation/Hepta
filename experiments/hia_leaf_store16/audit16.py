"""Recompute all fixed-arm comparisons, including original workloads and losses."""
from collections import Counter
from dataclasses import asdict
from itertools import permutations
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus16 as corpus
from measure16 import A, B, NEW, ARMS, CASES, HERE, SECOND, describe, digest, first, generate, inputs, pins, require, schedule

CORPUS = '4956a6fa0d4b3fefeaff6de8a855859d664800a6d56be0eca6eaecaee8a6c123'


def observations(record, cases, events):
    times = {c.name: {a: [] for a in ARMS} for c in cases}
    order = {c.name: [] for c in cases}
    require(record['verified'] is True and set(record['contexts']) == set(times), 'input inventory')
    for (r, c, a), row in zip(events, record['samples'], strict=True):
        require(row[:4] == [r, c.name, a, a] and len(row) == 9
                and all(type(x) is int and x >= 0 for x in row[4:])
                and row[4] > 0 and row[5] == 0, 'fixed invocation')
        if r >= 0:
            times[c.name][a].append(row[4])
            order[c.name].append(a)
    for seq in order.values():
        rows = [seq[k:k+4] for k in range(0, len(seq), 4)]
        require(len(rows) == 12 and all(Counter(row) == Counter(ARMS) for row in rows), 'coverage')
        require(all(Counter(col) == {a: 3 for a in ARMS} for col in zip(*rows)), 'positions')
        edges = Counter(edge for row in rows for edge in zip(row, row[1:]))
        require(edges == {p: 3 for p in permutations(ARMS, 2)}, 'predecessors')
    return times


def replay(d, other):
    prior, previous = inputs()
    require(d['pins'] == pins() and d['host'] == prior['host'] and len(d['affinity']) == 1
            and d['earlier'] == [corpus.warm.ROUND1, SECOND], 'host or source')
    original = first.receipt('hia_leaf_pairs')
    for arm in ('paired', 'cpp_paired', 'rust_paired'):
        require(d['artifacts'][arm] == original['artifacts'][arm+'.so'], 'control identity')
    image, old = d['image'], original['images']['paired']
    require(all(image[k] == old[k] for k in ('core_sha256', 'ordinary_object_sha256'))
            and image['generator_sha256'] == pins()['store16.py']
            and image['production_qualified'] is False and image['machine_refinement_proved'] is False,
            'Core or limits')
    require([t['sha256'] for t in image['tables']['json_marks']] ==
            [t['sha256'] for t in old['tables']['json_marks']], 'table identity')
    require(d['static'] == dict(paired=dict(instructions=205, words=0, bytes=9),
                                store16=dict(instructions=193, words=4, bytes=1)), 'store sites')
    seen = {v['sha256'] for v in corpus.DATASETS.values()}
    for c in CASES:
        raw = generate(c)
        info = describe(c, raw, first.oracle(c, raw), prior, previous)
        require(info == d['contexts'][c.name] and info['sha256'] not in seen, 'batch or oracle')
        seen.add(info['sha256'])
    require(other['script'] == digest(Path(corpus.__file__).read_bytes()) and other['prior'] == corpus.PIN
            and other['artifacts'] == d['artifacts'], 'corpus controls')
    for c in corpus.CASES:
        meta = corpus.DATASETS[c.name]
        expected = dict(case=asdict(c), sha256=meta['sha256'], reference=meta['reference_sha256'],
                        chunks=meta['chunks'], checked_bytes=meta['reference_bytes'])
        require(other['contexts'][c.name] == expected, 'original comparison')
    return {**observations(d, CASES, schedule()), **observations(other, corpus.CASES, corpus.order())}


def ratio(a, b):
    values = [x/y for x, y in zip(a, b, strict=True)]
    return f'{median(values):.4f} ({sum(v < 1 for v in values)})'


def display(name, t):
    print(name, *(f'{median(t[k])/1e6:.3f}' for k in ARMS),
          *(ratio(t['store16'], t[k]) for k in ('paired', 'cpp_paired', 'rust_paired')), sep=',')


if __name__ == '__main__':
    mainfile = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE/'results.json'
    extra = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HERE/'corpus.json'
    data, old = mainfile.read_bytes(), extra.read_bytes()
    if mainfile == HERE/'results.json':
        require(digest(data) == corpus.PIN, 'frozen record changed')
    if extra == HERE/'corpus.json':
        require(digest(old) == CORPUS, 'corpus record changed')
    times = replay(json.loads(data), json.loads(old))
    print('input,paired_ms,store16_ms,cpp_ms,rust_ms,vs_paired,vs_cpp,vs_rust')
    for name, t in times.items():
        display(name, t)
    eligible = tuple(c for c in B if c.resident and c.pages >= 22)
    for label, group in [('all-first', A), ('all-second', B), ('eligible-second', eligible),
                         ('all-synthetic', A+B), ('new', NEW), ('corpus', corpus.CASES)]:
        display(label, {a: [sum(times[c.name][a][i] for c in group) for i in range(12)] for a in ARMS})
