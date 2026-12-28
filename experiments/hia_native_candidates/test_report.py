"""Check independent core tests and the original checked-encoder gate."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def main(work):
    groups = {}
    seen = set()

    def add(label, names, n):
        if len(names) != n or len(set(names)) != n or seen.intersection(names):
            raise ValueError('test ID overlap or count ' + label)
        seen.update(names)
        groups[label] = {'tests': n, 'test_ids_sha256': sha256(('\n'.join(sorted(names)) + '\n').encode()).hexdigest()}

    suite = (work / 'unit2.err').read_text()
    if not suite.strip().endswith('OK'):
        raise ValueError('candidate regression failure')
    add('candidate-regressions', re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', suite, re.MULTILINE), 91)
    result = json.loads((work / 'qualified-z3/report.json').read_bytes())
    if (result['status'] != 'PASS' or result['retained_encoding_entries']
            or not result['source_stable'] or not result['manifest_image_stable']
            or result['source_builder_manifest_sha256'] != sha256((work / 'builder/build.json').read_bytes()).hexdigest()):
        raise ValueError('encoder regression failure')
    encoder = json.loads(Path(__file__).with_name('bswap_reference.json').read_bytes())
    release = result['checked_release']
    if (release['machine_encoding']['manifest_sha256'] != encoder['manifest_sha256']
            or release['machine_encoding']['image_sha256'] != encoder['image_sha256']
            or result['manifest_sha256'] != encoder['manifest_sha256']
            or release['worker_cases'] != ['repeated', 'depth4']
            or len(release['loaded_cases']) != 2 or release['runtime_mcp_qualified'] is not False):
        raise ValueError('dedicated checked-release identity')
    expected = {'component': 16, 'original-callers': 56, 'checked-release': 8}
    for group in result['groups']:
        if not group['strict_pass']:
            raise ValueError(group['label'])
        add(group['label'], group['executed_ids'], expected.pop(group['label']))
    if expected:
        raise ValueError('missing groups')
    receipts = {name: (work / (name + '.json')).read_bytes() for name in ('matrix', 'controls', 'consumers')}
    if not all(json.loads(v)['status'] == 'PASS' for v in receipts.values()):
        raise ValueError('missing candidate evidence')
    print(json.dumps({'schema': 'hepta.hia.native-candidate-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(seen),
                      'native_encoding_calls': sum(result['native_entries'].values()),
                      'checked_release': release,
                      'retained_encoder_entries': result['retained_encoding_entries'],
                      'sha256': {key: sha256(raw).hexdigest() for key, raw in receipts.items()}},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
