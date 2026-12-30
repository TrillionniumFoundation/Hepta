"""Recheck all observations, then summarize within-round elapsed time ratios."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure_pairs import (ARMS, TASKS, PORTABLE, base, commands, controls, digest, events,
                           inputs, original, require, sources)


RECORDED = '63a7c09c49cc2d44c281f916494ec8384b98340130cba979ea5fa6d5503adb00'


def verify(data):
    require(data['schema'] == 'hepta.hia.leaf-pairs.v1' and data['post_run_verified'] is True,
            'incomplete run')
    previous = json.loads((original.HERE/'results.json').read_bytes())
    datasets = inputs()
    require(data['prior'] == PORTABLE and data['corpus'] == previous['corpus'], 'corpus')
    require(data['arms'] == list(ARMS) and data['commands'] == commands() and data['sources'] == sources()
            and data['fields'] == list(base.FIELDS) and len(data['affinity']) == 1, 'driver or controls')
    require(data['controls'] == {a: dict(calls=1068, exit=0, stderr_bytes=0, stderr_sha256=digest(b''))
                                  for a in ARMS}, 'ABI checks')
    images = data['images']
    baseline, pair = images['tables'], images['paired']
    require(set(data['artifacts']) == {'observe', *(a+'.so' for a in ARMS)}
            and baseline['artifact_sha256'] == data['artifacts']['tables.so'], 'artifacts')
    for name in ('core_sha256', 'ordinary_object_sha256'):
        require(baseline[name] == pair[name] == previous['images']['tables'][name], 'Core or ABI')
    require(pair['production_qualified'] is False and pair['machine_refinement_proved'] is False
            and pair['generator_sha256'] == data['sources']['paired.py']
            and pair['tables']['histogram'] == [], 'bounded profile')
    one, keys, rows = pair['tables']['json_marks']
    require(one['sha256'] == baseline['functions']['json_marks']['tables'][0]['sha256'], 'scalar tail')
    for entry, raw in zip((keys, rows), controls.oracle(), strict=True):
        require(len(raw) == entry['bytes'] and digest(raw) == entry['sha256'], 'pair oracle')
    timings = {t: {a: [] for a in ARMS} for t in TASKS}
    for expected, row in zip(events(), data['samples'], strict=True):
        r, task, arm, values = row
        require((r, task, arm) == expected and isinstance(values, list) and
                all(type(x) is int and x >= 0 for x in values), 'process order or values')
        stats = dict(zip(base.FIELDS, values, strict=True))
        require(stats['chunks'] == datasets[task]['chunks']
                and stats['checked_bytes'] == datasets[task]['reference_bytes']
                and stats['peak_hwm_kib'] >= stats['ready_hwm_kib'] > 0 and stats['elapsed_ns'] > 0,
                'measurement coverage')
        if r >= 0:
            timings[task][arm].append(stats['elapsed_ns'])
    for task in TASKS:
        sequence = [a for r, t, a, _ in data['samples'] if t == task and r >= 0]
        rounds = [sequence[i:i+6] for i in range(0, len(sequence), 6)]
        require(len(rounds) == 24 and all(sorted(row) == sorted(ARMS) for row in rounds), 'rounds')
        require(all(Counter(col) == {a: 4 for a in ARMS} for col in zip(*rounds)), 'positions')
        pairs = Counter(pair for row in rounds for pair in zip(row, row[1:]))
        require(pairs == {p: 4 for p in permutations(ARMS, 2)}, 'predecessors')
    return timings


if __name__ == '__main__':
    path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE/'results.json'
    raw = path.read_bytes()
    if path == HERE/'results.json':
        require(digest(raw) == RECORDED, 'recorded run changed')
    print('receipt', digest(raw))
    print('input,arm,median_ms,p95_ms,paired_hia_over_arm,hia_faster')
    for label, arms in verify(json.loads(raw)).items():
        for name, times in arms.items():
            ratios = [x/y for x, y in zip(arms['paired'], times, strict=True)]
            print(f'{label},{name},{median(times)/1e6:.3f},{sorted(times)[22]/1e6:.3f},'
                  f'{median(ratios):.4f},{sum(r < 1 for r in ratios)}')
