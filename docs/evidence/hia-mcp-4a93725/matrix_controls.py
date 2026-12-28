"""Run negative controls against the semantic checks, without the top-level digest shortcut."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from check_matrix_4a import validate, check_terminals, read


def main():
    matrix = read(ROOT / 'matrix_4a.json')
    ledger = read(ROOT / 'matrix_terminals.json')
    check_terminals(matrix, validate(matrix, ROOT), ledger)
    counts = {}

    def reject(name, mutate):
        report, jobs = deepcopy(matrix), deepcopy(ledger)
        mutate(report, jobs)
        try:
            check_terminals(report, validate(report, ROOT), jobs)
        except ValueError:
            counts[name] = counts.get(name, 0) + 1
        else:
            raise AssertionError(name)

    for name in ledger['profiles']:
        reject('missing_job_inventory', lambda m, e: e['profiles'].pop(name))
        for key in ['terminal_jobs', 'controller_records', 'report_sha256']:
            reject('changed_jobs', lambda m, e: e['profiles'][name].update({key: 0}))
    for name in matrix['modules']:
        reject('missing_profile', lambda m, e: m['modules'].pop(name))
        for key in ['worker_report_sha256', 'installation_report_sha256',
                    'manifest_sha256', 'profile', 'worker_checks', 'worker_processes']:
            reject('changed_installation', lambda m, e: m['modules'][name].update({key: 'unknown'}))
        for phase in ['initial_context', 'fresh_worker']:
            reject('expired_context', lambda m, e: e['profiles'][name]['refusal_elapsed_ns'].update({
                phase: 600000000000}))
    for name in matrix['objects']:
        reject('changed_object', lambda m, e: m['objects'][name].update(bytes=0))
    for key in ['runtime_binary_sha256', 'chain_sha256', 'environment_profile']:
        reject('changed_source', lambda m, e: m.update({key: 'unknown'}))
    for key in ['hepta', 'runtime']:
        reject('changed_source', lambda m, e: m['sources'][key].update(commit='0' * 40))
    reject('scope', lambda m, e: m['arm64'].update(target_hardware_observed=True))
    reject('scope', lambda m, e: m['arm64'].update(target_native_calls=1))
    reject('scope', lambda m, e: m['typed'].update(target_executed=True))
    reject('scope', lambda m, e: m['execution'].update(slot_snapshots=3))
    for item in ('leaf', 'shared'):
        reject('scope', lambda m, e: m['execution'][item].update(released_leases=1))
    print(json.dumps(dict(rejected=sum(counts.values()), controls=counts), sort_keys=True))


if __name__ == '__main__':
    main()
