"""Account for five continuation families and their installed acceptance gates."""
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
    for name, count in (('reg', 87), ('consumers', 39)):
        text = (work / (name + '.err')).read_text()
        tests = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', text, re.MULTILINE)
        if (not text.strip().endswith('OK') or len(tests) != count or len(set(tests)) != count
                or ids.intersection(tests)):
            raise ValueError('incomplete or overlapping original test set ' + name)
        ids.update(tests)
        groups[name] = {'tests': len(tests),
                        'ids_sha256': sha256(('\n'.join(sorted(tests)) + '\n').encode()).hexdigest()}
    cold = read(work / 'cold1.json')
    evidence = {name: work / (name + '.json') for name in ('consumers', 'controls', 'bounds')}
    rows = {name: read(path) for name, path in evidence.items()}
    evidence['original'] = Path(__file__).with_name('original.json')
    original = read(evidence['original'])
    consumers = rows['consumers']
    families = consumers['families']
    controls = rows['controls']['refused']
    if (cold['status'] != 'COLD_SELFHOST_REPLAY_PASS' or len(cold['checks']) != 11 or not all(cold['checks'].values())
            or cold['qualification_wall_limit_seconds'] != 180 or not all(v['status'] == 'PASS' for v in rows.values())
            or consumers['cold_report_sha256'] != pin(work / 'cold1.json')
            or consumers['source_builder_manifest_sha256'] != pin(work / 'builder/build.json')
            or len(controls) != 71 or sum(row['starts'] == 0 for row in controls.values()) != 43
            or len(set(case['label'] for case in rows['bounds']['cases'])) != 284
            or families.keys() != original.keys() or len(families) != 5
            or any(row['identities'] != {k: v['sha256'] for k, v in original[kind].items() if '/' not in k}
                   for kind, row in families.items())
            or sum(row['sealed_children'] for row in families.values()) != 548
            or sum(row['guard_children'] for row in families.values()) != 6
            or sum(row['native_stream_calls'] for row in families.values()) != 61
            or len(consumers['original_callers']) != 2
            or any(row['returncode'] != 0 for row in consumers['original_callers'])
            or len(consumers['combined_native_counts']) != 4
            or any(min(row.values()) < 1 for row in consumers['combined_native_counts'].values())
            or not set(consumers['tests']) <= ids or consumers['test_count'] != 39
            or len(consumers['wheel_sha256']) != 2 or consumers['direct_wheel_exit_codes'] != [0]*4):
        raise ValueError('incomplete continuation coverage')
    print(json.dumps({'schema': 'hepta.hia.native-continuation-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(ids), 'cold_checks': len(cold['checks']),
                      'sealed_children': 548, 'bounded_packer_guard_children': 6, 'native_stream_calls': 61,
                      'refusals': len(controls), 'command_cases': 284, 'transport_images': 6,
                      'direct_wheel_replays': 2, 'original_no_child_callers': 2,
                      'evidence_sha256': {name: pin(path) for name, path in evidence.items()},
                      'host_verification_copy_and_publication': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
