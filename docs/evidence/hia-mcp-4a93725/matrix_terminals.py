"""Recompute the retained Linux SSH Worker ledger without launching any jobs."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


MODULES = ('m0', 'm0core', 'm3', 'core', 'json')


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def wire(row):
    return json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(',', ':'),
                      allow_nan=False).encode()


def signature(tool, arguments, response):
    return digest(wire([tool, arguments, response]))


def check_record(directory):
    require(not directory.is_symlink() and directory.is_dir(), 'job directory')

    def read(name):
        file = directory / name
        require(not file.is_symlink() and file.is_file(), 'retained regular file')
        return file.read_bytes()

    terminal = read('exit.json')
    info = json.loads(terminal)
    require(info['job_id'] == directory.name and info['output_complete'] is True and
            info['output_durable'] is True and info['cancelled'] is False and
            info['timed_out'] is False and info['terminal_publication_protocol'] == 1, 'terminal')
    request, stdout, stderr = read('stdin.bin'), read('stdout.log'), read('stderr.log')
    for stream, content in [('stdout', stdout), ('stderr', stderr)]:
        require(info['log_errors'][stream] is None and info['log_synced'][stream] is True and
                info['log_truncated'][stream] is False and
                info['log_bytes'][stream] == {'seen': len(content), 'stored': len(content)},
                'incomplete or truncated log')
    fingerprints = [digest(data) for data in [terminal, request, stdout, stderr]]
    if info['exit_code'] == 2:
        require(not stdout and stderr, 'wrong-pin output')
        return info, fingerprints, None, None
    require(info['exit_code'] == 0 and not stderr, 'process result')
    req, worker = json.loads(request), json.loads(stdout)
    pin = req.pop('request_sha256')
    require(pin == digest(wire(req)) == worker['request_sha256'] and
            req['schema'] == 'hia-agent-worker-request-v1' and
            worker['schema'] == 'hia-agent-worker-report-v1' and worker['complete'] is True and
            all(req[k] == worker[k] for k in ('tool', 'profile_sha256', 'catalog_sha256')),
            'Worker request binding')
    outcome = worker['response']['status']
    require(outcome in {'completed', 'rejected'}, 'typed result')
    return info, fingerprints, signature(worker['tool'], req['arguments'], worker['response']), outcome


def check_module(report, expected_jobs, actual, observed):
    require(set(expected_jobs) == set(actual) and len(expected_jobs) ==
            len(report['original_controller_terminal_jobs']) + len(report['final_owned_jobs']),
            'module controller inventories')
    for key, entry in actual.items():
        approved = expected_jobs[key]
        require(entry.items() <= approved.items() and approved['state'] == 'succeeded' and
                approved['terminal_publication_confirmed'] is True and approved['automatic_retry'] is False,
                'terminal confirmation')
    calls = Counter(signature(c['tool'], c['arguments'], c['response']) for c in report['calls'])
    require(set(calls) == set(observed) and not (observed - calls), 'raw calls and receipts')
    require(set(report['refusal_phases']) == {'initial_context', 'fresh_worker'}, 'refusal phases')
    durations = {}
    for label, phase in report['refusal_phases'].items():
        limits = phase['context_budget']
        require(limits['max_native_wall_ms'] == 10000 and limits['max_total_wall_ms'] == 600000
                and phase['generated_object_invocations'] == 0 and phase['old_context_renewed'] is False
                and len(phase['rejections']) == 7
                and all(r['status'] == 'rejected' for r in phase['rejections'].values()),
                'refusal boundaries')
        durations[label] = int(phase['context_elapsed_ns'])
        require(0 < durations[label] < 600000 * 1000000, 'refusal observation deadline')
    return dict(distinct_call_receipts=len(calls), refusal_elapsed_ns=durations,
                controller_calls=sum(calls.values()))


def profile(root, name, identity):
    module = name in MODULES
    base = root / (name + '-mcp' if module else name)
    raw = (base / 'report.json').read_bytes()
    require(digest(raw) == identity['report_sha256'] and
            digest((base / 'private-local-ssh-cleanup.json').read_bytes()) == identity['cleanup_sha256'],
            'matrix and private report pins')
    report = json.loads(raw)
    require(report['status'] == 'PASS' and not report['cleanup_errors'], 'profile did not close')
    actual, receipts, stats, fingerprints = {}, Counter(), Counter(), []
    private = root / (base.name + '.private')
    for job in sorted(private.glob('*owner-state/jobs/*')):
        entry, parts, key, outcome = check_record(job)
        job_id = entry['job_id']
        require(job_id not in actual, 'duplicate owner')
        fingerprints.append(parts)
        actual[job_id] = entry
        if key is None:
            require(not module and job_id == report['wrong_pin_original_failure']['owner_status']['job_id'],
                    'unknown failed process')
            stats['expected_wrong_pin'] += 1
        else:
            stats[outcome] += 1
            receipts[key] += 1
    require(actual and stats['expected_wrong_pin'] == int(not module), 'expected control missing')
    # Several ARM64 controller names also contain "owner". Their JSON journals
    # describe the same jobs, separately from the Worker's terminal directories.
    mirrored = set()
    for path in private.glob('*controller-state/jobs/*.json'):
        require(not path.is_symlink(), 'controller receipt')
        owner = json.loads(path.read_bytes())
        require(owner['id'] in actual and path.stem == owner['id'], 'unbound controller receipt')
        mirrored.add(owner['id'])
    require(mirrored == set(actual), 'missing controller records')
    extra = dict(controller_records=len(mirrored))
    if module:
        expected = {r['job_id']: r for group in ('original_controller_terminal_jobs', 'final_owned_jobs')
                    for r in report[group]}
        extra.update(check_module(report, expected, actual, receipts))
        require(identity['original_jobs'] + identity['fresh_jobs'] == len(actual), 'module count')
    return dict(report_sha256=digest(raw), terminal_jobs=len(actual), outcomes=dict(stats),
                retained_files_sha256=digest(wire(sorted(fingerprints))), **extra)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ssh', type=Path, required=True)
    p.add_argument('--matrix', type=Path, required=True)
    args = p.parse_args()
    raw = args.matrix.read_bytes()
    matrix = json.loads(raw)
    rows = dict(default=matrix['default'], extended=matrix['execution'],
                typed=matrix['typed'], arm64=matrix['arm64'], **matrix['modules'])
    require(set(rows) == {'default', 'extended', 'typed', 'arm64', *MODULES}, 'nine profiles')
    result = {name: profile(args.ssh, name, row) for name, row in rows.items()}
    print(json.dumps(dict(matrix_sha256=digest(raw), profiles=result, status='PASS',
                          terminal_jobs=sum(r['terminal_jobs'] for r in result.values())),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
