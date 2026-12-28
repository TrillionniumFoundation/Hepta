"""Check this development matrix and its separately recorded installation and source pins."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
HEPTA = '4a937257d1763cead7844c905743bd5203fd2ba9'
RUNTIME = 'ea03612e3814a02c0121e68dab66cd26e2eca0d1'
BINARY = '93e3a2b93181f7ecfbb97867c9b47abeca1bbce42bd510198e44e829a5a2bd95'
MATRIX_SHA256 = 'aed209365715eabacf1c053cfeca5fa279625181295bef4b4ff6d4e0065b71e5'
SUMMARIZER_SHA256 = '5d33ee264b89cdbb1986c69fe70ce6e0b88cb278d3e5d90eb9f519b7e2eccc43'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    row = dict(items)
    require(len(row) == len(items), 'duplicate JSON key')
    return row


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def pin(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


def same(left, right, message):
    require(json.dumps(left, sort_keys=True, allow_nan=False) ==
            json.dumps(right, sort_keys=True, allow_nan=False), message)


def validate(report, references):
    installed = read(references / 'module_workers.json')
    runtime = read(references / 'runtime_4a.json')
    cross = read(references / 'cross_4a.json')
    require(report['schema'] == 'hepta.audit.hia-mcp-development-summary.v1' and
            report['environment_profile'] == 'private-local-ssh-v1', 'wrong report type')
    same(report['sources'], cross['sources'], 'cross-host source pair')
    same(report['sources']['runtime'], runtime['source'], 'runtime source')
    require(report['sources']['hepta']['commit'] == installed['hepta'] == HEPTA and
            report['sources']['runtime']['commit'] == RUNTIME and
            report['runtime_binary_sha256'] == runtime['qualification_runtime_sha256'] == BINARY,
            'build identity')
    require(report['chain_sha256'] == installed['chain_sha256'] and
            pin(report['cold_report_sha256']) and installed['status'] == 'PASS', 'chain')
    same(report['objects'], installed['objects'], 'local object bytes')
    base = report['default']
    same([base['tools'], base['assembly_tools'], base['assembly_calls']],
         [11, cross['scripted_v2_tool_count'], cross['scripted_v2_calls']], 'tool coverage')
    require(set(report['modules']) == set(installed['profiles']) ==
            {'m0', 'm0core', 'm3', 'core', 'json'}, 'missing module selection')
    processors = {}
    for name, record in report['modules'].items():
        ref = installed['profiles'][name]
        for key, target in [('profile', 'profile'), ('manifest_sha256', 'manifest_sha256'),
                            ('worker_report_sha256', 'report_sha256'), ('worker_checks', 'checks'),
                            ('worker_processes', 'worker_processes'),
                            ('installation_report_sha256', 'installation_report_sha256')]:
            same(record[key], ref[target], name + ' ' + key)
        for field in ('original_jobs', 'fresh_jobs'):
            require(type(record[field]) is int and record[field] > 0, name + ' ' + field)
        processors[name] = record['original_jobs'] + record['fresh_jobs']
    execution = report['execution']
    require(execution['slot_snapshots'] == 4, 'native slot snapshots')
    for case, calls in [('shared', 76), ('leaf', 105)]:
        same(execution[case], dict(calls=calls, lease_invocations=3, released_leases=2),
             case + ' native leases')
    arm = report['arm64']
    same(arm['scenarios'], dict(hosted_arm64_objects=2, hosted_arm64_object_proofs=2,
                                native_arm64_owner_objects=4, native_core_arm64_owner_objects=4,
                                native_json_core_arm64_owner_objects=4), 'ARM64 cases')
    require(arm['target_hardware_observed'] is False and type(arm['target_native_calls']) is int
            and arm['target_native_calls'] == 0, 'ARM64 scope')
    typed = report['typed']
    require(typed['target_executed'] is False and typed['workspace_calls'] == 71 and
            set(typed['manifests']) == {'graph', 'object', 'linker'} and
            all(pin(v) for v in typed['manifests'].values()), 'typed workspace scope')
    rows = [base, *report['modules'].values(), execution, typed, arm]
    require(len({row['report_sha256'] for row in rows}) == 9, 'reused report')
    for row in rows:
        require(pin(row['report_sha256']) and pin(row['cleanup_sha256']) and
                re.fullmatch('[1-9][0-9]*', row['elapsed_ns']), 'report and cleanup pins')
        for key in ('checks', 'calls', 'transport_sessions'):
            require(type(row[key]) is int and row[key] > 0, key)
    return dict(profiles=len(rows), checks=sum(row['checks'] for row in rows),
                transport_sessions=sum(row['transport_sessions'] for row in rows),
                module_jobs=sum(processors.values()), module_calls=sum(
                    row['calls'] for row in report['modules'].values()))


def check_terminals(report, totals, evidence):
    rows = dict(default=report['default'], extended=report['execution'], arm64=report['arm64'],
                typed=report['typed'], **report['modules'])
    require(evidence['status'] == 'PASS' and evidence['matrix_sha256'] == MATRIX_SHA256 and
            set(evidence['profiles']) == set(rows), 'terminal inventory')
    jobs = 0
    for name, item in evidence['profiles'].items():
        detail = rows[name]
        require(item['report_sha256'] == detail['report_sha256'] and pin(item['retained_files_sha256']),
                name + ' original evidence')
        outcomes = item['outcomes']
        require(all(type(value) is int and value > 0 for value in outcomes.values()) and
                sum(outcomes.values()) == item['terminal_jobs'] == item['controller_records'], name + ' outcome count')
        jobs += item['terminal_jobs']
        if name in report['modules']:
            require(set(outcomes) == {'completed', 'rejected'} and
                    item['terminal_jobs'] == detail['original_jobs'] + detail['fresh_jobs'] and
                    item['controller_calls'] == detail['calls'] and
                    0 < item['distinct_call_receipts'] <= item['terminal_jobs'], name + ' owners')
            require(set(item['refusal_elapsed_ns']) == {'initial_context', 'fresh_worker'} and
                    all(type(t) is int and 0 < t < 600000000000 for t in item['refusal_elapsed_ns'].values()),
                    name + ' original context deadline')
        else:
            require(set(outcomes) == {'completed', 'rejected', 'expected_wrong_pin'} and
                    outcomes['expected_wrong_pin'] == 1, name + ' wrong-pin control')
    require(jobs == evidence['terminal_jobs'], 'terminal job total')
    totals['terminal_jobs'] = jobs


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--references', type=Path, default=ROOT)
    parser.add_argument('--summarizer', type=Path)
    for name in ['chain', 'modules', 'ssh']:
        parser.add_argument('--' + name, type=Path)
    args = parser.parse_args()
    private = [args.summarizer, args.chain, args.modules, args.ssh]
    if any(private) and not all(private):
        parser.error('private recheck requires --summarizer, --chain, --modules and --ssh')
    path = ROOT / 'matrix_4a.json'
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == MATRIX_SHA256, 'observed matrix digest')
    report = json.loads(raw, object_pairs_hook=unique)
    base = (ROOT / 'matrix_4a_base.json').read_bytes()
    require(sha256(base).hexdigest() == '0ae075007a4bae902aceb782cf8f5790cfafd1b047f5c931897231a438833959',
            'six-profile matrix digest')
    same(json.loads(base, object_pairs_hook=unique),
         {k: v for k, v in report.items() if k not in ('arm64', 'execution', 'typed')},
         'source pair or six-profile matrix changed')
    totals = validate(report, args.references)
    terminals = (ROOT / 'matrix_terminals.json').read_bytes()
    require(sha256(terminals).hexdigest() == '8934cd201824ebbc98db94dbc23ee4ada1b256570d8c09d90f9a88bb04f4e46c', 'retained ledger digest')
    check_terminals(report, totals, json.loads(terminals, object_pairs_hook=unique))
    held = read(ROOT / 'matrix_deadline.json')
    require(held['status'] == 'HOLD' and held['final_tool'] == 'hia_verify'
            and held['response'] == 'rejected' and held['cleanup_verified'] is True
            and held['original_context_limit_ms'] == 600000
            and held['report_sha256'] != report['modules']['json']['report_sha256'],
            'earlier timing failure mixed into the successful reports')
    if all(private):
        require(sha256(args.summarizer.read_bytes()).hexdigest() == SUMMARIZER_SHA256,
                'original summarizer digest')
        observed = subprocess.check_output([
            sys.executable, '-IB', str(args.summarizer), '--chain', str(args.chain),
            '--modules', str(args.modules), '--ssh', str(args.ssh),
            '--hepta', HEPTA, '--runtime', RUNTIME, '--binary', BINARY,
            '--extended', '--typed', '--arm64'])
        require(observed == raw, 'private matrix bytes')
        files = subprocess.check_output([
            sys.executable, '-IB', str(ROOT / 'matrix_terminals.py'),
            '--matrix', str(path), '--ssh', str(args.ssh)])
        require(files == terminals, 'private terminal files')
    print(json.dumps(dict(**totals, public_consistency=True,
                          private_recheck=all(private)), sort_keys=True))
