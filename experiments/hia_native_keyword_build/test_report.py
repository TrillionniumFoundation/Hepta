"""Account for native keyword deliveries and their original qualification gates."""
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
    for name, count in (('reg', 90), ('delivery', 23), ('producer', 5)):
        text = (work / (name + '.err')).read_text()
        tests = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', text, re.MULTILINE)
        if (not text.strip().endswith('OK') or len(tests) != count or len(set(tests)) != count
                or ids.intersection(tests)):
            raise ValueError('incomplete or overlapping original test set ' + name)
        ids.update(tests)
        groups[name] = {'tests': len(tests),
                        'ids_sha256': sha256(('\n'.join(sorted(tests)) + '\n').encode()).hexdigest()}
    cold = read(work / 'cold1.json')
    outer = read(work / 'keyword.json')
    nested_file = Path(outer['nested_report_path'])
    nested = read(nested_file)
    owner = read(work / 'keyword.evidence/process-owner.json')
    producer = read(work / 'producer/report.json')
    evidence = {name: work / (name + '.json') for name in ('audit', 'controls', 'bounds', 'successors')}
    rows = {name: read(path) for name, path in evidence.items()}
    evidence['original'] = Path(__file__).with_name('original.json')
    original = read(evidence['original'])
    audit = rows['audit']
    controls = rows['controls']
    successors = rows['successors']
    sizes = {'flat': 17, 'elf-object': 19, 'elf-executable': 19}
    products = {'flat': 'B1-bundle.image.bin', 'elf-object': 'hia-keyword-compile.o',
                'elf-executable': 'hia-keyword-compile.elf'}
    cases = rows['bounds']['cases']
    if (cold['status'] != 'COLD_SELFHOST_REPLAY_PASS' or len(cold['checks']) != 11 or not all(cold['checks'].values())
            or cold['qualification_wall_limit_seconds'] != 180 or not all(v['status'] == 'PASS' for v in rows.values())
            or audit['cold_report_sha256'] != pin(work / 'cold1.json')
            or audit['source_builder_manifest_sha256'] != pin(work / 'builder/build.json')
            or audit['hosted_frame_or_pack_fallback'] or audit['production_activated']
            or {k: v['sealed_children'] for k, v in audit['formats'].items()} != sizes
            or any(r['product_sha256'] != original[k][products[k]]['sha256']
                   or r['bundle_sha256'] != successors['selected_bundle'] for k, r in audit['formats'].items())
            or len(controls['refused']) != 81 or controls['total_starts'] != 748
            or sum(r['starts'] == 0 for r in controls['refused'].values()) != 31
            or not all(controls[k] for k in ('own_publications_withdrawn', 'competitors_preserved',
                                             'native_child_diagnostics_retained'))
            or len(cases) != 35 or len({(r['command'], r['case']) for r in cases}) != 35):
        raise ValueError('native keyword coverage')
    if (outer['status'] != 'KEYWORD_MODULE_QUALIFICATION_PASS' or not all(outer['checks'].values())
            or len(outer['checks']) != 5 or outer['nested_check_count'] != 5171
            or nested['status'] != 'KEYWORD_MODULE_SELFHOST_PASS' or not all(nested['checks'].values())
            or len(nested['checks']) != 5171 or outer['nested_report_sha256'] != pin(nested_file)
            or owner['status'] != 'OWNED_PROCESS_COMPLETED' or owner['returncode'] != 0 or owner['timed_out']
            or not owner['exit_observed_before_deadline'] or owner['qualification_seconds'] != 180
            or owner['cleanup_seconds'] != 3 or successors['qualification_sha256'] != pin(work / 'keyword.json')
            or successors['nested_qualification_sha256'] != pin(nested_file) or successors['qualification_checks'] != 5171
            or successors['delivery_calls'] != 60 or successors['production_activated']
            or set(successors['successors']) != {'E2', 'E3', 'M1', 'M2', 'M3'}
            or successors['linked_components'] != {k: original['flat']['B1-' + k + '.image.bin']['sha256']
                                                   for k in ('semantic', 'initializer', 'packer')}):
        raise ValueError('incomplete selfhost')
    processes = {p['label']: p['returncode'] for p in producer['processes']}
    if (producer['status'] != 'PASS_NATIVE_KEYWORD_COMPILER_CONSUMER' or not producer['original_inputs_preserved']
            or producer['input_sha256_before'] != producer['input_sha256_after'] or producer['production_activated']
            or len(producer['observations']) != 5 or len(producer['processes']) != 7
            or processes != dict.fromkeys(('build-keyword', 'build-classic', 'keyword-independent-caller-link',
                                           'keyword-independent-caller-execution', 'keyword-wheel-build',
                                           'keyword-wheel-install', 'keyword-installed-consumer'), 0)):
        raise ValueError('incomplete original keyword consumer')
    print(json.dumps({'schema': 'hepta.hia.native-keyword-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(ids), 'cold_checks': len(cold['checks']),
                      'sealed_children': sum(sizes.values()), 'qualification_checks': len(outer['checks']),
                      'nested_qualification_checks': len(nested['checks']), 'qualification_seconds_limit': 180,
                      'owner_sha256': pin(work / 'keyword.evidence/process-owner.json'),
                      'refusals': len(controls['refused']), 'command_cases': len(cases), 'profiles': len(sizes),
                      'delivery_calls': successors['delivery_calls'], 'linked_calls': len(successors['linked_components']),
                      'producer_processes': processes, 'producer_report_sha256': pin(work / 'producer/report.json'),
                      'evidence_sha256': {name: pin(path) for name, path in evidence.items()},
                      'host_verification_copy_and_publication': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
