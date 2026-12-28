"""Offline consistency and scope checks for the public managed-process records."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from client import INSTALLATION, PIN, PROGRAM_SHA, WORKLOAD_SHA, WORD_SHA, require, Hold, wire


def digest(raw):
    return sha256(raw).hexdigest()


def records(directory):
    return [json.loads((directory/file).read_bytes())
            for file in ('checked.json', 'native.json', 'pairs.json')]


def verify(report, observations, pairs, case, client_bytes):
    ledger = report['ledger']
    controls = report['controls']
    tools = report['tools']
    jobs = pairs['commands']
    require(case in ('word', 'complete') and observations['case'] == case, 'case')
    full = case == 'complete'
    n = 11 if full else 9
    require(report['schema'] == 'hepta.audit.hia-managed-' + case + '-replay.v1'
            and observations['schema'] == 'hepta.audit.managed-owner-observations.v1'
            and ledger['schema'] == 'hepta.audit.hia-private-store-check.v1'
            and pairs['schema'] == 'hepta.audit.hia-managed-process-pairs.v1', 'schemas')
    require(report['source'] == PIN and report['installation'] == INSTALLATION
            and report['observer_sha256'] == digest(client_bytes)
            and observations['helper_sha256'] == INSTALLATION['native_helpers_sha256']
            and observations['manifest_sha256'] == PIN['manifest'], 'installation')
    require(ledger['database_sha256'] == observations['database_sha256']
            and ledger['requests'] == report['keys'] == n
            and ledger['costs'] == len(tools) - 1 and ledger['emit_charges'] == 1
            and ledger['candidate_attempts'] == (2 if full else 1)
            and ledger['leases'] == ledger['versions'] == ledger['published_slots'] == 0
            and ledger['verified_hashes'] >= observations['artifact_contents'] >= 7,
            'durable accounting')
    require(report['original_job_reread'] is True and report['keyed_response_equal'] is True
            and report['process_transport_only'] is True
            and all(report[k] is False for k in ('controller_restart', 'target_executed', 'registered_route'))
            and observations['target_executions'] == 0, 'scope')
    require(report['controller']['platform'] == 'darwin' and report['controller']['arch'] == 'arm64'
            and ledger['os'] == 'Linux' and ledger['arch'] == 'x86_64'
            and pairs['controller_platform'] == 'macos' and pairs['producer_platform'] == 'linux'
            and pairs['operator'] is True and pairs['publication_protocol'] == 1
            and pairs['policy'] == 'hepta-effective-config-v1'
            and pairs['registered_contract'] == 'default' and pairs['registered_native_helpers'] is True
            and all(pairs[key] is False for key in (
                'registered_worker_probe', 'target_probe', 'registered_selfhost_compiler',
                'registered_selfhost_delivery', 'registered_selfhost_execution')), 'route')
    require(observations['verified_core_observations'] == 2
            and observations['verified_json_intakes'] == 3 and report['sealed_memfd'] is True
            and report['core_admission'] == report['encoding_check'] == 'proved', 'proofs')
    if full:
        require(report['borrowed_export_error'] == 'E_HIA_TYPE' and ledger['expected_refusals'] == 1
                and observations['canonical_bytes'] == 1170914, 'compiler')
    else:
        require(report['word_sha256'] == observations['canonical_sha256'] == PROGRAM_SHA
                and observations['canonical_bytes'] == 12092 and report['workload_sha256'] == WORKLOAD_SHA
                and report['object_bytes'] == 7496 and report['object_sha256'] == WORD_SHA, 'word')
    require(report['object_sha256'] == observations['object_sha256'], 'object')
    require(len(controls) == len(set(controls)) == (29 if full else 27)
            and {'duplicate_job', 'proof', 'keyed_response', 'page_content', 'trailing_job'} <= set(controls),
            'controls')
    for component in (ledger, report, observations):
        for key, value in component.items():
            if key.endswith('_sha256'):
                require(re.fullmatch('[0-9a-f]{64}', value), key)
    require(pairs['raw_pages_max'] == 16384 and pairs['producer_timeout_s'] == 45
            and pairs['client_timeout_s'] == 40, 'transport limits')
    require(len(jobs) == report['controller_jobs'] == report['worker_processes'] == len(tools)+1
            and 2*len(jobs) == report['unique_jobs'] == pairs['unique_jobs'], 'jobs')
    require(tools[:4] == ['hia_describe', 'hia_read', 'hia_read', 'hia_read']
            and [t for t in tools[4:] if t != 'hia_read'] ==
            ['hia_artifact']*(5 if full else 4) +
            ['hia_context', 'hia_candidate', 'hia_verify', 'hia_emit', 'hia_verify', 'hia_emit']
            + (['hia_candidate'] if full else []), 'order')
    for tool, count in ledger['mutations'].items():
        require(count == tools.count(tool) - int(tool == 'hia_emit'), 'tool count')
    require(sum(ledger['mutations'].values()) == n, 'total requests')
    elapsed = []
    for i, command in enumerate(jobs):
        require(command['step'] == i and command['tool'] == (
            tools[i-1] if i else 'installation-manifest'), 'step')
        require(command['producer']['stdin'] == (jobs[i-1]['client']['stdout'] if i else 0),
                'next byte length')
        for role in ('producer', 'client'):
            d = command[role]
            require(all(type(d[k]) is int and d[k] > 0 for k in ('pages', 'stdout', 'elapsed_ms'))
                    and 0 <= d['stdin'] <= 1048576 and d['pages'] == (d['stdout']+16383)//16384,
                    'process log')
            elapsed.append(d['elapsed_ms'])
    for stream in ('stdin', 'stdout'):
        require(report['producer_'+stream+'_bytes'] == sum(job['producer'][stream] for job in jobs),
                'producer ' + stream)
    require(max(elapsed) == report['max_job_elapsed_ms'], 'elapsed')
    require(jobs[-1]['client']['stdout'] == len(wire({k: v for k, v in report.items()
            if k not in ('controller_jobs', 'unique_jobs', 'producer_stdin_bytes',
                         'producer_stdout_bytes', 'controller', 'ledger', 'original_job_reread',
                         'metadata_sha256', 'max_job_elapsed_ms', 'observer_sha256', 'controls')})),
            'summary size')
    return {'steps': len(jobs), 'jobs': len(jobs)*2, 'controls': len(controls),
            'producer_pages': sum(job['producer']['pages'] for job in jobs),
            'client_pages': sum(job['client']['pages'] for job in jobs)}


def test(data, case, client_bytes):
    checked = verify(*data, case, client_bytes)
    changes = [
        lambda r, n, p: r.update(registered_route=True),
        lambda r, n, p: r.update(controller_restart=True),
        lambda r, n, p: r.update(core_admission='unknown'),
        lambda r, n, p: r['ledger'].update(emit_charges=2),
        lambda r, n, p: n.update(database_sha256='0'*64),
        lambda r, n, p: n.update(verified_json_intakes=2),
        lambda r, n, p: p['commands'][1]['producer'].update(stdin=0),
        lambda r, n, p: p['commands'][-1]['client'].update(stdout=5),
        lambda r, n, p: p.update(registered_selfhost_compiler=True),
        lambda r, n, p: p.update(publication_protocol=0),
    ]
    for change in changes:
        broken = deepcopy(data)
        change(*broken)
        try:
            verify(*broken, case, client_bytes)
        except Hold:
            continue
        raise AssertionError('changed record passed')
    return dict(checked, offline_controls=len(changes))


if __name__ == '__main__':
    print(json.dumps(test(records(HERE), 'word', (HERE/'client.py').read_bytes()), sort_keys=True))
