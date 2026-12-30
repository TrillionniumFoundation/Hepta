"""Check one complete experiment and summarize all measured paired rounds."""
import argparse
from collections import Counter
from copy import deepcopy
from itertools import permutations
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run import ARMS, MATCHED, TASKS, base, commands, digest, events, require, sources, stream, matched


def verify(data):
    require(data['schema'] == 'hepta.hia.leaf-portable.v1' and data['post_run_verified'] is True,
            'incomplete or unknown experiment')
    require(data['arms'] == list(ARMS) and data['fields'] == list(base.FIELDS)
            and data['commands'] == commands() and data['sources'] == sources(), 'sources and builds')
    require(len(data['affinity']) == 1 and data['cpu'] and data['kernel'], 'host')
    require(data['corpus'] == dict(commit=base.COMMIT, tree=base.TREE, tracked_files=4644,
            manifest_sha256='8b5656108400476b1fc067822cabbaa3e2b164262feb6f2b9f3f290f7a14dc55'), 'corpus')
    prior = (MATCHED/'results.json').read_bytes()
    require(digest(prior) == 'bde94041eaf2a871e07f04d97fcc3e1ad1af0fb336a1a84259df25c74c9ad858'
            and data['datasets'] == json.loads(prior)['datasets'], 'datasets and oracles')
    require(set(data['artifacts']) == {'observe', *(a+'.so' for a in ARMS)}, 'artifact inventory')
    reference = data['images']['hia']
    for arm in ARMS[:4]:
        image = data['images'][arm]
        require(image['artifact_sha256'] == data['artifacts'][arm+'.so']
                and image['core_sha256'] == reference['core_sha256']
                and image['foreign_buffer_exports'] == reference['foreign_buffer_exports'], 'HIA receipts')
        if arm != 'hia':
            require(image['mode'] == arm and image['ordinary_object_sha256'] == reference['object_sha256'],
                    'ordinary object')
    require(data['controls'] == {a: dict(exit=0, calls=1068, stderr_bytes=0, stderr_sha256=digest(b''))
                                 for a in ARMS}, 'ABI calls')
    errors = [('histogram', 984, 0, 1), ('histogram', 2055, 1, 0),
              ('json_marks', 0, 122, 123), ('json_marks', 8, 1, 0)]
    require(data['negative_controls'] == [
        [task, a, pos, 71, f'MISMATCH {pos} {bad} {good}'] for group in (stream.ARMS, matched.ARMS)
        for task, pos, bad, good in errors for a in group], 'negative checks')

    measured = {task: {a: [] for a in ARMS} for task in TASKS}
    for row, event in zip(data['samples'], events(), strict=True):
        r, task, arm, values = row
        require((r, task, arm) == event and isinstance(values, list)
                and all(type(v) is int and v >= 0 for v in values), 'sample or schedule')
        stats = dict(zip(base.FIELDS, values, strict=True))
        oracle = data['datasets'][task]
        require(stats['chunks'] == oracle['chunks'] and stats['checked_bytes'] == oracle['reference_bytes']
                and stats['peak_hwm_kib'] >= stats['ready_hwm_kib'] > 0 and stats['elapsed_ns'] > 0,
                'counters and full outputs')
        if r >= 0:
            measured[task][arm].append(stats['elapsed_ns'])
    for task in TASKS:
        arms = [a for r, t, a, _ in data['samples'] if t == task and r >= 0]
        rows = [arms[i:i+8] for i in range(0, len(arms), 8)]
        require(len(rows) == 24 and all(sorted(row) == sorted(ARMS) for row in rows), 'rounds')
        require(all(Counter(col) == {a: 3 for a in ARMS} for col in zip(*rows)), 'position balance')
        pairs = Counter((a, b) for row in rows for a, b in zip(row, row[1:]))
        require(pairs == {p: 3 for p in permutations(ARMS, 2)}, 'predecessor balance')
    return measured


def regressions(data):
    for path in [('samples',), ('samples', 0, 3, 0), ('samples', 25, 2), ('samples', 26, 3, -1),
                 ('commands', 'cpp', 1), ('images', 'tables', 'ordinary_object_sha256'),
                 ('controls', 'hia', 'calls'), ('negative_controls', 0, 3),
                 ('datasets', 'ci_record', 'sha256'), ('post_run_verified',)]:
        broken = deepcopy(data)
        obj = broken
        for key in path[:-1]:
            obj = obj[key]
        obj[path[-1]] = obj[path[-1]][:-1] if path == ('samples',) else 0
        try:
            verify(broken)
        except ValueError:
            continue
        raise ValueError(f'accepted changed evidence at {path}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path, nargs='?', default=HERE/'results.json')
    path = parser.parse_args().results.resolve()
    raw = path.read_bytes()
    if path == HERE/'results.json':
        require(digest(raw) == '73b41c36ad83d719909b24962271063ebdcd5e2936af992c98a4d4717fafcf3d',
                'published receipt changed')
    report = json.loads(raw)
    times = verify(report)
    regressions(report)
    print('receipt', digest(raw))
    print('task,arm,median_ms,p95_ms,paired_tables_over_arm,tables_faster')
    for task, arms in times.items():
        for arm, values in arms.items():
            ratios = [a/b for a, b in zip(arms['tables'], values, strict=True)]
            print(f'{task},{arm},{median(values)/1e6:.3f},{sorted(values)[22]/1e6:.3f},'
                  f'{median(ratios):.4f},{sum(x < 1 for x in ratios)}')
