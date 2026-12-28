"""Account for three backend products and their installed acceptance gates."""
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
    for name, count in (('reg', 83), ('consumers', 35)):
        text = (work / (name + '.err')).read_text()
        tests = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', text, re.MULTILINE)
        if (not text.strip().endswith('OK') or len(tests) != count or len(set(tests)) != count
                or ids.intersection(tests)):
            raise ValueError('incomplete or overlapping original test set ' + name)
        ids.update(tests)
        groups[name] = {'tests': len(tests),
                        'ids_sha256': sha256(('\n'.join(sorted(tests)) + '\n').encode()).hexdigest()}
    cold = read(work / 'cold1.json')
    files = ('audit', 'controls', 'bounds', 'consumers')
    evidence = {name: work / (name + '.json') for name in files}
    rows = {name: read(p) for name, p in evidence.items()}
    audit = rows['audit']
    consumers = rows['consumers']
    old = read(Path(__file__).with_name('original.json'))
    products = {group: item['manifest_sha256'] for group, item in audit['groups'].items()}
    builds = consumers['selected_builds']
    wheels = consumers['wheels']
    if (cold['status'] != 'COLD_SELFHOST_REPLAY_PASS' or len(cold['checks']) != 11 or not all(cold['checks'].values())
            or cold['qualification_wall_limit_seconds'] != 180 or not all(v['status'] == 'PASS' for v in rows.values())
            or audit['cold_report_sha256'] != pin(work / 'cold1.json')
            or audit['source_builder_manifest_sha256'] != pin(work / 'builder/build.json')
            or len(set(rows['controls']['refused'])) != 138 or rows['controls']['native_starts'] != 4989
            or len(set(case['label'] for case in rows['bounds']['cases'])) != 487
            or sum(row['compiled_units'] for row in audit['groups'].values()) != 51
            or sum(row['verified_manifests'] for row in audit['groups'].values()) != 54
            or sum(row['native_children'] for row in audit['groups'].values()) != 324
            or products != {group: item['manifest.json']['manifest_sha256'] for group, item in old.items()}
            or len(builds) != 3 or consumers['observed_native_children'] != 324
            or any(row['manifest_sha256'] != pin(work / ('selected-' + row['role']) / 'manifest.json') for row in builds)
            or not set(consumers['tests']) <= ids or consumers['test_count'] != 35
            or wheels.keys() != old.keys() or any(row['exit_codes'] != [0, 0, 0] for row in wheels.values())):
        raise ValueError('incomplete source, machine or installed acceptance')
    evidence['original'] = Path(__file__).with_name('original.json')
    print(json.dumps({'schema': 'hepta.hia.native-backend-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(ids), 'cold_checks': len(cold['checks']),
                      'artifact_children': 324, 'backend_controls': 138, 'command_cases': 487,
                      'selected_group_manifests': products, 'selected_image_count': 51, 'verified_manifests': 54,
                      'wheels': 3, 'consumer_children': 324,
                      'evidence_sha256': {name: pin(path) for name, path in evidence.items()},
                      'host_validation_and_publication': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
