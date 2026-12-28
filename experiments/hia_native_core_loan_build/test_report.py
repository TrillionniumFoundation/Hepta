"""Account for Core loan tools product identity, CLI roles, tests and refusal accounting."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def need(predicate, description):
    if not predicate:
        raise ValueError(description)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def tests(path):
    text = path.read_text()
    ids = re.findall(r'^test_\w+ \((tests\..+?)\) \.\.\. ok$', text, re.MULTILINE)
    need(text.strip().endswith('OK') and len(ids) == len(set(ids))
         and re.search(r'Ran ' + str(len(ids)) + r' tests in ', text), path.name)
    return set(ids)


def fingerprint(ids):
    return sha256(('\n'.join(sorted(ids))+'\n').encode()).hexdigest()


def main(work):
    cold = read(work / 'cold2.json')
    identity = pin(work / 'cold2.json')
    need(cold['status'] == 'COLD_SELFHOST_REPLAY_PASS' and len(cold['checks']) == 11
         and all(cold['checks'].values()) and cold['qualification_wall_limit_seconds'] == 180,
         'cold gate')
    reg, retained = [tests(work / (label + '.err')) for label in ('reg', 'consumer')]
    need(len(reg) == 109 and len(retained) == 11 and reg.isdisjoint(retained), 'regression IDs')
    reports = [read(work / ('gate-' + route) / 'qualification.json') for route in ('ordinary', 'selected')]
    for route, record, count in zip(('ordinary', 'selected'), reports, (9, 10), strict=True):
        need(record['status'] == 'CORE_LOAN_MODULES_POST_COLD_PASS' and len(record['checks']) == count
             and all(record['checks'].values()) and record['cold_report_sha256'] == identity
             and record['qualification_wall_limit_seconds'] == 180 and record['cleanup_wall_limit_seconds'] == 3
             and record['original_nested_checks'] >= 5149 and record['prototype_environment_used'] is False
             and record['production_activated'] is False and record['compiler_limits_changed'] is False,
             route + ' post-cold')
    ordinary, selected = reports
    need(all(selected['checks'][key] is True for key in ordinary['checks']), 'original checks')
    summary = selected['test_summary']
    need(summary['status'] == 'PASS' and summary['tests'] == 31 and summary == ordinary['test_summary'],
         'original observations')
    ids = {name for group in summary['required_test_ids'].values() for name in group}
    need(len(ids) == 31 and ids.isdisjoint(reg | retained), 'test family IDs')
    native = selected['native_fixture_manifest_sha256']
    need(set(native) == {'object/object', 'linker/object', 'linker/linker'}
         and native['object/object'] == native['linker/object'], 'fixture scope')
    exp = Path(__file__).resolve().parent
    evidence = {name: work / (name + '.json') for name in ('audit', 'controls', 'bounds')}
    audit, controls, bounds = [read(path) for path in evidence.values()]
    evidence['original'] = exp / 'original.json'
    evidence['controller'] = exp / 'controller.json'
    reference = read(evidence['original'])
    for path, row in read(evidence['controller']).items():
        need(pin(work / 'controller' / path) == row['sha256'], 'controller drift')
    need(all(item['status'] == 'PASS' for item in (audit, controls, bounds))
         and identity == audit['cold_report_sha256'] == controls['cold_report_sha256']
         and selected['source_builder_manifest_sha256'] == audit['source_builder_manifest_sha256'], 'identity')
    for role, row in audit['results'].items():
        need(row['files'] == reference[role] and len(row['ordered_sealed_commands']) == 17
             and row['unused_tail_intact'] and row['unchanged_source']
             and reference[role]['manifest.json']['sha256'] == native['linker/' + role], role)
    need(len(controls['refused']) == 125 and controls['total_starts'] == 800
         and sum(v['starts'] == 0 for v in controls['refused'].values()) == 57
         and controls['competitors_preserved'] and controls['own_publications_withdrawn']
         and controls['native_child_diagnostics_retained'], 'refusals')
    need(Counter(row['returncode'] for row in bounds['cases']) == {0: 10, 2: 275, 3: 2, 64: 2}, 'bounds')
    detail = {'original_gate_checks': 9, 'selected_gate_checks': 10, 'post_cold_checks_retained': True,
              'original_cold_checks': selected['original_nested_checks'], 'native_fixture_manifest_sha256': native,
              'matching_full_test_summaries': True, 'fixture_test_count': len(ids),
              'fixture_test_ids_sha256': fingerprint(ids), 'hosted_admission_and_publication': True,
              'production_activated': False, 'whole_toolchain_native': False}
    for key in ('object_native_observations', 'linker_native_observations', 'linked_executions'):
        detail[key] = len(summary[key])
        detail[key + '_sha256'] = sha256(json.dumps(summary[key], sort_keys=True).encode()).hexdigest()
    print(json.dumps({'schema': 'hepta.hia.native-core-loan-evidence.v1', 'status': 'PASS',
                      'cold_report_sha256': identity, 'cold_wall_ns': cold['wall_elapsed_ns'], 'cold_checks': 11,
                      'tests': len(reg | retained | ids), 'tests_sha256': fingerprint(reg | retained | ids),
                      'selected_replays': len(ids), 'caller_audit_sealed_processes': 34, 'identity_files': 4,
                      'controller_files_replayed': 12, 'rejections': 125, 'boundary_cases': 289, **detail,
                      'reports': {name: pin(path) for name, path in evidence.items()}}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
