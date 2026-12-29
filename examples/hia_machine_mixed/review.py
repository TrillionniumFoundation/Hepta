"""Recheck retained Worker cases and export a small, path-free supplement."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from tools.qualify_hia_machine_encoding_release import (
    CASES, SCHEMA, digest, require, summarize_case, wire, worker_selection)


def review(directory, evidence):
    raw = (directory / 'report.json').read_bytes()
    original = json.loads(raw)
    require(original['schema'] == SCHEMA and original['status'] == 'PASS'
            and original['source_stable'] is True and original['system_default_changed'] is False
            and original['same_native_images_after_selection_and_rollback'] is True,
            'complete original qualification required')
    require(all(original[k] == evidence[k] for k in ('compiler_sha256', 'source_manifest_sha256',
            'cold_report_sha256', 'encoding_manifest_sha256')), 'mixed observation selection differs')
    plain, encoded = [digest((directory / ('package-%d.hiapack' % i)).read_bytes()) for i in (0, 1)]
    require(encoded == evidence['package_sha256'], 'observed package differs')
    stages = original['stages']
    expected = [('activate', plain), ('activate', encoded), ('rollback', plain)]
    require([(row['operation'], row['release_sha256']) for row in stages] == expected,
            'expected the reference, selected encoder and reference rollback')
    counts = Counter()
    rows = []
    for i, stage in enumerate(stages):
        root = directory / 'releases' / stage['release_sha256']
        files = {path.name: path.read_bytes() for path in root.iterdir()}
        options = worker_selection(root, files, original['source_manifest_sha256'])
        require(bool(options) == (i == 1), 'wrong selection')
        cases = {}
        for j, case in enumerate(CASES):
            folder = directory / ('stage-%d-%s' % (i, case))
            result = json.loads((folder / 'report.json').read_bytes())
            item = summarize_case(folder, result, options)
            require(item == stage['cases'][j] and item['case'] == case, 'retained case differs')
            for key in ('worker_calls', 'owned_execution_children'):
                counts[key] += item[key]
            calls = sorted(folder.glob('worker-*/process.json'))
            rates = Counter()
            for path in calls:
                tool = json.loads(path.with_name('stdin.json').read_bytes())['tool']
                rates[tool] += int(json.loads(path.read_bytes())['wall_ns'])
            cases[case] = {**item, 'sum_worker_wall_ns': rates.total(), 'sum_hia_emit_wall_ns': rates['hia_emit']}
        rows.append({'operation': stage['operation'], 'sequence': stage['sequence'],
                     'package_sha256': stage['release_sha256'], 'cases': cases})
    for case in CASES:
        a, b, c = [row['cases'][case] for row in rows]
        require(a['installation'] == c['installation']
                and a['installation']['backend_sha256'] != b['installation']['backend_sha256']
                and all(a[k] == b[k] == c[k] for k in ('baseline_image_sha256', 'native_image_sha256')),
                'backend identity or native image pair differs')
    require(counts['worker_calls'] == original['worker_calls']
            and counts['owned_execution_children'] == original['actual_owned_children'], 'counts differ')
    return {'schema': 'hepta.hia.machine-mixed-release-review.v1',
            'script_sha256': digest(Path(__file__).read_bytes()), 'release_report_sha256': digest(raw),
            'head': original['source_checkout']['head'], 'seconds': original['seconds'],
            'cold_report_sha256': original['cold_report_sha256'],
            'encoding_manifest_sha256': original['encoding_manifest_sha256'],
            'native_release_calls': len(original['native_release_calls']), 'status': original['status'],
            **counts, 'v9_release_qualified': False, 'system_default_changed': False, 'stages': rows}


if __name__ == '__main__':
    release, observation = map(Path, sys.argv[1:])
    sys.stdout.buffer.write(wire(review(release.resolve(), json.loads(observation.read_bytes()))))
