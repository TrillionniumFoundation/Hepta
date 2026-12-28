"""Produce a path-free inventory from the unmodified unittest and qualification logs."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def require(test, why):
    if not test:
        raise ValueError(why)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def main(work):
    report = read(work / 'report.json')
    qualification = work / 'qualified-z3'
    selected = read(qualification / 'report.json')
    groups = {}
    seen = set()
    for label, log, count in (
            ('source-builder', 'bs.err', 25), ('cli', 'cli.err', 29),
            ('release-and-envelopes', 'kern.err', 62),
            ('component', 'qualified-z3/component.unittest.log', 15),
            ('original-callers', 'qualified-z3/original-callers.unittest.log', 56),
            ('checked-release', 'qualified-z3/checked-release.unittest.log', 8)):
        source = work / log
        raw = source.read_text()
        tests = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', raw, flags=re.MULTILINE)
        require(len(set(tests)) == len(tests) == count and not seen.intersection(tests)
                and 'Ran ' + str(count) + ' tests in' in raw and raw.strip().endswith('OK'), label)
        seen.update(tests)
        groups[label] = {'tests': len(tests), 'log_sha256': digest(source),
                         'sorted_ids_sha256': sha256(('\n'.join(sorted(tests)) + '\n').encode()).hexdigest()}
    for group in selected['groups']:
        recorded = groups[group['label']]
        require(group['strict_pass'] and group['tests_run'] == recorded['tests']
                and recorded['sorted_ids_sha256'] ==
                sha256(('\n'.join(sorted(group['executed_ids'])) + '\n').encode()).hexdigest(), 'strict pass')
    need = report['products']['machine_encoding']
    require(selected['status'] == 'PASS' and selected['source_stable'] and selected['manifest_image_stable']
            and not selected['retained_encoding_entries']
            and selected['source_builder_manifest_sha256'] == report['builder_record_sha256']
            and selected['manifest_sha256'] == need['sha256']
            and selected['native_image_sha256'] == need['members']['machine-encoding.image.bin']
            and selected['python_compiler_children_started'] == 0
            and read(qualification / 'build/native-source-builder/receipt.json')['source_envelope'][
                'wire_sha256'] == need['envelopes'][0]['wire_sha256'], 'encoder qualification')
    for root, count in ((qualification / 'build', 4), (work / 'cli-sealed/qualified', 10)):
        receipt = read(root / 'native-runtime-manifest/receipt.json')
        require(read(root / 'build.json')['runtime_manifest_receipt'] == receipt
                and receipt['status'] == 'VERIFIED_BEFORE_PUBLICATION'
                and len(receipt['commands']) == count
                and receipt['commands'][-1]['stdout']['sha256'] == digest(root / 'manifest.json'),
                'native runtime manifest omitted in selected suite')
    evidence = {}
    for pattern in ('inst-tests/observations.json', 'sel-tests/*/observations.json',
                    'builder-tests/observations.json', 'cli-sealed/observations.json'):
        for path in sorted(work.glob(pattern)):
            value = read(path)
            evidence[str(path.relative_to(work))] = {'sha256': digest(path),
                                                     'records': len(value['observations'])}
    require(len(evidence) == 6, 'missing observations')
    print(json.dumps({'schema': 'hepta.hia.runtime-manifest-checks.v1', 'status': 'PASS',
                      'unique_tests': len(seen), 'groups': groups, 'observations': evidence,
                      'encoder_qualification_sha256': digest(qualification / 'report.json'),
                      'encoder_manifest_sha256': selected['manifest_sha256'],
                      'native_entries': sum(selected['native_entries'].values()),
                      'native_entries_by_operation': selected['native_entries'],
                      'retained_encoder_entries': selected['retained_encoding_entries'],
                      'comparison_sha256': digest(work / 'report.json')}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
