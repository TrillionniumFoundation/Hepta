"""Account for six native filters and independent kernel acceptance gates."""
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
    for name, count in (('reg', 74), ('consumers', 61), ('kernel', 29)):
        text = (work / (name + '.err')).read_text()
        tests = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', text, re.MULTILINE)
        if (not text.strip().endswith('OK') or len(tests) != count or len(set(tests)) != count
                or ids.intersection(tests)):
            raise ValueError('incomplete or overlapping original test set ' + name)
        ids.update(tests)
        groups[name] = {'tests': len(tests),
                        'ids_sha256': sha256(('\n'.join(sorted(tests)) + '\n').encode()).hexdigest()}
    cold = read(work / 'cold1.json')
    evidence = {name: work / (name + '.json') for name in ('audit', 'controls', 'bounds', 'consumers')}
    rows = {name: read(p) for name, p in evidence.items()}
    audit, consumer = rows['audit'], rows['consumers']
    if (cold['status'] != 'COLD_SELFHOST_REPLAY_PASS' or len(cold['checks']) != 11 or not all(cold['checks'].values())
            or not all(v['status'] == 'PASS' for v in rows.values())
            or audit['cold_report_sha256'] != pin(work / 'cold1.json')
            or audit['source_builder_manifest_sha256'] != pin(work / 'builder/build.json')
            or audit['framer_sha256'] != rows['bounds']['command_sha256']
            or len(rows['controls']['refused']) != 78 or rows['controls']['native_starts'] != 890
            or len(rows['bounds']['cases']) != 121 or len(audit['profiles']) != 6
            or sum(v['native_children'] for v in audit['profiles'].values()) != 150
            or consumer['product_sha256'] != {k: v['image_sha256'] for k, v in audit['profiles'].items()}
            or not all(consumer['direct_or_traced_starts'].values()) or consumer['selected_api_builds'] != 1
            or consumer['test_count'] != 61 or not set(consumer['tests']) <= ids):
        raise ValueError('incomplete evidence for selected filter products')
    print(json.dumps({'schema': 'hepta.hia.native-filter-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(ids), 'cold_checks': len(cold['checks']),
                      'observed_native_children': 150, 'controls': 78, 'bounds': 121,
                      'selected_consumer_starts': sum(consumer['direct_or_traced_starts'].values()),
                      'evidence_sha256': {name: pin(path) for name, path in evidence.items()},
                      'host_validation_and_publication': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
