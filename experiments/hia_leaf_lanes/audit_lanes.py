"""Recheck the frozen workload, measurement coverage, arm balance and ratios."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure_lanes import (ARMS, base, commands, digest, events, lanes, original,
                           previous, require, sources)

RECORDED = '631b1cad48d895dd0388324701b6fce0244834b2356363c869edbf4e19605113'


def verify(data):
    require(data['schema'] == 'hepta.hia.leaf-lanes.v1' and data['post_run_verified'] is True,
            'incomplete run')
    hist = previous.inputs()['histogram']
    prior = json.loads((original.HERE/'results.json').read_bytes())
    require(data['prior'] == previous.PORTABLE and data['corpus'] == prior['corpus'], 'corpus')
    require(data['arms'] == list(ARMS) and data['commands'] == commands() and data['sources'] == sources()
            and data['fields'] == list(base.FIELDS) and len(data['affinity']) == 1, 'driver or controls')
    require(data['controls'] == {a: dict(calls=1068, exit=0, stderr_bytes=0, stderr_sha256=digest(b''))
                                  for a in ARMS}, 'ABI checks')
    images = data['images']
    baseline, candidate = images['tables'], images['lanes']
    require(set(data['artifacts']) == {'observe', *(a+'.so' for a in ARMS)}
            and baseline['artifact_sha256'] == data['artifacts']['tables.so'], 'artifacts')
    for name in ('core_sha256', 'ordinary_object_sha256'):
        require(baseline[name] == candidate[name] == prior['images']['tables'][name], 'Core or ABI')
    require(candidate['production_qualified'] is False and candidate['machine_refinement_proved'] is False
            and candidate['core_sha256'] == lanes.CORE and candidate['frames']['histogram'] == lanes.EXTRA+48,
            'bounded profile')
    timings = {a: [] for a in ARMS}
    sequence = []
    for expected, row in zip(events(), data['samples'], strict=True):
        r, arm, values = row
        require((r, arm) == expected and isinstance(values, list)
                and all(type(x) is int and x >= 0 for x in values), 'process order or values')
        stats = dict(zip(base.FIELDS, values, strict=True))
        require(stats['chunks'] == hist['chunks'] and stats['checked_bytes'] == hist['reference_bytes']
                and stats['peak_hwm_kib'] >= stats['ready_hwm_kib'] > 0 and stats['elapsed_ns'] > 0,
                'measurement coverage')
        if r >= 0:
            sequence.append(arm)
            timings[arm].append(stats['elapsed_ns'])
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
    print('arm,median_ms,p95_ms,four_way_hia_over_arm,hia_faster')
    arms = verify(json.loads(raw))
    for name, times in arms.items():
        ratios = [x/y for x, y in zip(arms['lanes'], times, strict=True)]
        print(f'{name},{median(times)/1e6:.3f},{sorted(times)[22]/1e6:.3f},'
              f'{median(ratios):.4f},{sum(r < 1 for r in ratios)}')
