"""Account for three composite owners and their installed acceptance gates."""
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
    for name, count in (('reg', 80), ('existing', 14), ('consumers', 32)):
        text = (work / (name + '.err')).read_text()
        tests = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', text, re.MULTILINE)
        if (not text.strip().endswith('OK') or len(tests) != count or len(set(tests)) != count
                or ids.intersection(tests)):
            raise ValueError('incomplete or overlapping original test set ' + name)
        ids.update(tests)
        groups[name] = {'tests': len(tests),
                        'ids_sha256': sha256(('\n'.join(sorted(tests)) + '\n').encode()).hexdigest()}
    cold = read(work / 'cold1.json')
    files = ('audit', 'controls', 'bounds', 'existing', 'consumers')
    evidence = {name: work / (name + '.json') for name in files}
    rows = {name: read(p) for name, p in evidence.items()}
    audit, other = rows['audit'], rows['existing']
    consumers = rows['consumers']
    products = {group: item['manifest_sha256'] for group, item in audit['groups'].items()}
    kernels = {name: v for item in audit['groups'].values() for name, v in item['kernels'].items()}
    if (cold['status'] != 'COLD_SELFHOST_REPLAY_PASS' or len(cold['checks']) != 11 or not all(cold['checks'].values())
            or cold['qualification_wall_limit_seconds'] != 180 or not all(v['status'] == 'PASS' for v in rows.values())
            or audit['cold_report_sha256'] != pin(work / 'cold1.json')
            or audit['source_builder_manifest_sha256'] != pin(work / 'builder/build.json')
            or len(rows['controls']['refused']) != 80 or rows['controls']['native_starts'] != 1561
            or len(rows['bounds']['cases']) != 32 or len(products) != 3 or len(kernels) != 9
            or sum(v['native_children'] for v in audit['groups'].values()) != 103
            or consumers['selected_groups'] != products or consumers['observed_native_children'] != 121
            or not set(consumers['tests']) <= ids or consumers['test_count'] != 32
            or len(consumers['other_images']) != 2
            or not set(other['tests']) <= ids or other['test_count'] != 14 or other['groups'] != products
            or other['scalar_status'] != 'ACTUAL_NATIVE_RECORD_OBJECT_AND_FIELD_REFUSAL_PASS'
            or other['packaging_exit_codes'] != [0]*4 or len(other['selected_images']) != 5
            or other['observed_native_children'] != 201 or other['selected_workspace_builds'] != 1
            or other['product_sha256'] != pin(work / 'selected/hia-workspace-compile')
            or pin(work / 'agent-slice/hia-agent-slice') != '5f9749da7473d0363d6209c31b6b51ca015e47d9f4d17d6455a7506632c05e81'):
        raise ValueError('incomplete source, owner or installed acceptance')
    print(json.dumps({'schema': 'hepta.hia.native-composite-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(ids), 'cold_checks': len(cold['checks']),
                      'artifact_children': 103, 'composite_controls': 80, 'command_cases': 32,
                      'selected_group_manifests': products, 'selected_kernel_count': len(kernels),
                      'evidence_sha256': {name: pin(path) for name, path in evidence.items()},
                      'host_validation_and_publication': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
