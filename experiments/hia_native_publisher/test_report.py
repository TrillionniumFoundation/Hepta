"""Account for original consumers, release pack regressions and encoder selection."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def read(path):
    return json.loads(path.read_bytes())


def sha(raw):
    return sha256(raw).hexdigest()


def main(work):
    groups = {}
    ids = set()
    comparison = read(work / 'report.json')
    product = comparison['product_sha256']

    def add(label, names, total, builds=0):
        if (len(set(names)) != len(names) or len(names) != total or ids.intersection(names)):
            raise ValueError('incorrect independent test accounting ' + label)
        ids.update(names)
        groups[label] = {'tests': total, 'selected_publisher_builds': builds,
                         'test_ids_sha256': sha(('\n'.join(sorted(names)) + '\n').encode())}

    for label, total in (('publisher', 63), ('worker', 17), ('wheel', 26), ('selfhost', 1)):
        result = read(work / (label + '.json'))
        if (result['status'] != 'PASS' or result['group'] != label or result['executable_sha256'] != product
                or result['selected_builds'] < 1):
            raise ValueError('consumer identity or test failure ' + label)
        add(label, result['tests'], total, result['selected_builds'])
    log = (work / 'kern.err').read_text()
    if not log.strip().endswith('OK'):
        raise ValueError('release pack tests')
    add('release-tools', re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', log, re.MULTILINE), 65)
    encoding = read(work / 'qualified-z3/report.json')
    if (encoding['status'] != 'PASS' or encoding['retained_encoding_entries']
            or not encoding['source_stable'] or not encoding['manifest_image_stable']
            or encoding['source_builder_manifest_sha256'] != comparison['source_builder_manifest_sha256']):
        raise ValueError('encoder selection')
    expected = {'component': 15, 'original-callers': 56, 'checked-release': 8}
    for group in encoding['groups']:
        if not group['strict_pass']:
            raise ValueError('encoder group failure')
        add(group['label'], group['executed_ids'], expected.pop(group['label']))
    if expected:
        raise ValueError('missing encoder groups')
    ledger = read(work / 'ledger.json')
    if (ledger['status'] != 'PASS' or ledger['publisher_sha256'] != product
            or not ledger['competing_manifest_preserved'] or not ledger['own_links_withdrawn']):
        raise ValueError('ledger integration')
    print(json.dumps({'schema': 'hepta.hia.publisher-consumer-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(ids), 'executable_sha256': product,
                      'native_encoding_calls': sum(encoding['native_entries'].values()),
                      'retained_encoder_entries': encoding['retained_encoding_entries'],
                      'ledger_sha256': sha((work / 'ledger.json').read_bytes()),
                      'report_sha256': sha((work / 'report.json').read_bytes())},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
