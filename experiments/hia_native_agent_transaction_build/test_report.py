"""Account for Agent transaction tools product identity, CLI roles, tests and refusal accounting."""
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
    cold = read(work / 'cold1.json')
    identity = pin(work / 'cold1.json')
    need(cold['status'] == 'COLD_SELFHOST_REPLAY_PASS' and len(cold['checks']) == 11
         and all(cold['checks'].values()) and cold['qualification_wall_limit_seconds'] == 180,
         'cold gate')
    reg, retained = [tests(work / (label + '.err')) for label in ('reg', 'consumer')]
    need(len(reg) == 121 and len(retained) == 11 and reg.isdisjoint(retained), 'regression IDs')
    loan = read(work / 'loan/qualification.json')
    need(loan['status'] == 'CORE_LOAN_MODULES_POST_COLD_PASS' and len(loan['checks']) == 10
         and all(loan['checks'].values()) and loan['test_summary']['tests'] == 31, 'loan regression')
    loan_ids = {name for group in loan['test_summary']['required_test_ids'].values() for name in group}
    controls = {}
    for route in ('ordinary', 'selected'):
        root = work / ('gate-' + route)
        record = read(root / 'qualification.json')
        need(record['status'] == 'NATIVE_STORE_DIRECT_PASS' and record['tests_expected'] == record['tests_run'] == 3
             and not any(record[key] for key in ('failures', 'errors', 'skipped', 'expected_failures',
                                                 'unexpected_successes', 'release_promoted', 'default_sqlite_replaced',
                                                 'current_v4_artifact_replaced', 'public_agent_backend_qualified'))
             and record['cold_report_sha256'] == identity and record['native_store_engine_qualified']
             and record['engine_compiler_profile'] == 'historical-v95-source'
             and record['historical_compiler_binary_used'] is False and len(record['artifacts']) == 8, route)
        calls = {}
        for p in sorted((root / 'runtime/original-calls').glob('*.json')):
            info = read(p)
            need(pin(p.with_suffix('.input.bin')) == info['input_sha256']
                 and pin(p.with_suffix('.stdout.bin')) == info['output_sha256']
                 and info['original_runner_completed'] and info['original_returncode_and_empty_stderr_checked'], p.name)
            calls[p.stem] = [info['expected_returncode'], p.with_suffix('.input.bin').stat().st_size,
                             p.with_suffix('.stdout.bin').stat().st_size]
        need(calls, 'missing Store calls')
        controls[route] = {'companion_ids': record.get('native_transaction_receipts', {}),
                           'test_names': record['required_test_names'], 'artifacts': record['artifacts'],
                           'engine_compiler_sha256': record['engine_compiler_sha256'], 'calls': calls}
    ordinary, selected = controls['ordinary'], controls['selected']
    need(not ordinary.pop('companion_ids') and set(selected.pop('companion_ids')) == {'initialize', 'batch'}
         and ordinary == selected, 'direct native Store parity')
    exp = Path(__file__).resolve().parent
    evidence = {name: work / (name + '.json') for name in ('audit', 'controls', 'bounds', 'sealed')}
    audit, refusal, bounds, sealed = [read(path) for path in evidence.values()]
    evidence['original'] = exp / 'original.json'
    evidence['controller'] = exp / 'controller.json'
    reference = read(evidence['original'])
    for path, row in read(evidence['controller']).items():
        need(pin(work / 'controller' / path) == row['sha256'], 'controller drift')
    need(all(item['status'] == 'PASS' for item in (audit, refusal, bounds, sealed))
         and identity == audit['cold_report_sha256'] == refusal['cold_report_sha256'], 'identity')
    for kind, row in audit['results'].items():
        need(row['files'] == reference[kind] and len(row['ordered_sealed_commands']) == (21 if kind == 'batch' else 17)
             and row['unused_tail_intact'] and row['unchanged_source'], kind)
    need(len(refusal['refused']) == 190 and refusal['total_starts'] == 1608
         and sum(v['starts'] == 0 for v in refusal['refused'].values()) == 72
         and refusal['competitors_preserved'] and refusal['own_publications_withdrawn']
         and refusal['native_child_diagnostics_retained'], 'refusals')
    need(Counter(row['returncode'] for row in bounds['cases']) == {0: 3, 2: 824, 3: 3, 64: 3}, 'bounds')
    need(sealed['results']['ordinary'] == sealed['results']['selected']
         and sealed['results']['selected']['wal_delta_bytes'] == 656, 'sealed writer')
    ids = reg | retained | loan_ids | set(ordinary['test_names'])
    need(len(ids) == 166, 'duplicate tests')
    print(json.dumps({'schema': 'hepta.hia.native-agent-transaction-evidence.v1', 'status': 'PASS',
                      'cold_report_sha256': identity, 'cold_wall_ns': cold['wall_elapsed_ns'], 'cold_checks': 11,
                      'tests': len(ids), 'tests_sha256': fingerprint(ids), 'selected_replays': 3,
                      'caller_audit_sealed_processes': 55, 'identity_files': 14,
                      'controller_files_replayed': 12, 'rejections': 190, 'boundary_cases': 833,
                      'store_inputs': ordinary['artifacts'], 'store_cases': ordinary['test_names'],
                      'store_retained_calls_per_route': len(ordinary['calls']),
                      'store_call_status_and_size_sha256': sha256(json.dumps(ordinary['calls'], sort_keys=True).encode()).hexdigest(),
                      'engine_compiler_sha256': ordinary['engine_compiler_sha256'],
                      'hosted_admission_and_publication': True, 'production_activated': False,
                      'whole_toolchain_native': False,
                      'reports': {name: pin(path) for name, path in evidence.items()}}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
