"""Account for the aggregate workspace and six native filter acceptance gates."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def main(work):
    groups = {}
    ids = set()
    for name, count in (('reg', 78), ('filters-consumers', 61), ('kernel', 29), ('existing', 14), ('consumers', 54)):
        text = (work / (name + '.err')).read_text()
        tests = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', text, re.MULTILINE)
        if (not text.strip().endswith('OK') or len(tests) != count or len(set(tests)) != count
                or ids.intersection(tests)):
            raise ValueError('incomplete or overlapping original test set ' + name)
        ids.update(tests)
        groups[name] = {'tests': len(tests),
                        'ids_sha256': sha256(('\n'.join(sorted(tests)) + '\n').encode()).hexdigest()}
    cold = read(work / 'cold1.json')
    files = ('audit', 'controls', 'bounds', 'consumers', 'existing',
             'filters-audit', 'filters-controls', 'filters-bounds', 'filters-consumers')
    evidence = {name: work / (name + '.json') for name in files}
    rows = {name: read(p) for name, p in evidence.items()}
    audit, consumer, other = rows['audit'], rows['consumers'], rows['existing']
    filters, old = rows['filters-audit'], rows['filters-consumers']
    worker = consumer['worker_observations']
    if (cold['status'] != 'COLD_SELFHOST_REPLAY_PASS' or len(cold['checks']) != 11 or not all(cold['checks'].values())
            or not all(v['status'] == 'PASS' for v in rows.values())
            or not all(v['cold_report_sha256'] == pin(work / 'cold1.json') and
                       v['source_builder_manifest_sha256'] == pin(work / 'builder/build.json') for v in (audit, filters))
            or audit['selected_manifest_sha256'] != pin(work / 'selected/build.json') or audit['native_children'] != 53
            or len(rows['controls']['refused']) != 57 or rows['controls']['native_starts'] != 1613
            or len(rows['bounds']['cases']) != 45 or len(filters['profiles']) != 6
            or len(rows['filters-controls']['refused']) != 78 or rows['filters-controls']['native_starts'] != 890
            or len(rows['filters-bounds']['cases']) != 121
            or sum(v['native_children'] for v in filters['profiles'].values()) != 150
            or old['product_sha256'] != {k: v['image_sha256'] for k, v in filters['profiles'].items()}
            or not all(old['direct_or_traced_starts'].values()) or old['selected_api_builds'] != 1
            or not all(set(v['tests']) <= ids and len(v['tests']) == v['test_count'] for v in (consumer, old, other))
            or not consumer['direct_or_traced_starts'] or consumer['selected_api_builds'] != 3
            or consumer['public_status'] != 'ACTUAL_PUBLIC_OBJECT_AND_CAPTURE_PASS'
            or consumer['worker_status'] != 'ACTUAL_NATIVE_AGENT_OBJECT_AND_RESTART_REPLAY_PASS'
            or len(worker) != 13 or [r['label'] for r in worker][-4:] != ['emit', 'candidate-replay', 'verify-replay', 'emit-replay']
            or any(r['returncode'] or r['native_compiler_exec_count'] != int(r['label'] == 'emit') for r in worker)
            or other['scalar_status'] != 'ACTUAL_NATIVE_RECORD_OBJECT_AND_FIELD_REFUSAL_PASS'
            or other['packaging_exit_codes'] != [0]*4 or len(other['selected_images']) != 14
            or other['observed_native_children'] != 179 or other['selected_workspace_builds'] != 1
            or not all(v['product_sha256'] == pin(work / 'selected/hia-workspace-compile')
                       for v in (audit, consumer, other))):
        raise ValueError('incomplete source, installed or workspace evidence')
    print(json.dumps({'schema': 'hepta.hia.native-workspace-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(ids), 'cold_checks': len(cold['checks']),
                      'workspace_build_children': audit['native_children'], 'workspace_controls': 57, 'workspace_bounds': 45,
                      'filter_build_children': 150, 'filter_controls': 78, 'filter_bounds': 121,
                      'selected_workspace_starts': consumer['direct_or_traced_starts'],
                      'selected_filter_starts': sum(old['direct_or_traced_starts'].values()),
                      'worker_starts': len(worker), 'worker_compiler_starts': 1, 'replay_compiler_starts': 0,
                      'evidence_sha256': {name: pin(path) for name, path in evidence.items()},
                      'host_validation_and_publication': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
