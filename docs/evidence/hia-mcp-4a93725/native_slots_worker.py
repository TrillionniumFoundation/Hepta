"""Verify Linux-side slot provenance and retained jobs after the separate Mac trial."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'hepta', 'runtime', 'cold'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    d, h, r, cold = [p.resolve(strict=True) for p in (args.root, args.hepta, args.runtime, args.cold)]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from matrix_terminals import check_record, digest, require, wire
    client = r / 'tests/hia_native_helper_mcp_integration.py'
    require(sha(client) == 'b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216',
            'runtime integration source changed')
    api = runpy.run_path(str(client))
    sources = dict(hepta=api['source_identity'](h, '4a937257d1763cead7844c905743bd5203fd2ba9'),
                   runtime=api['source_identity'](r, 'ea03612e3814a02c0121e68dab66cd26e2eca0d1'))
    compiler, raw, binding = api['admit_cold_compiler'](h, cold)
    build = read(d / 'build.json')
    require(build['sources'] == sources and sha(cold) == build['cold_report_sha256'] == digest(raw)
            and binding == build['binding'] and sha(compiler) == binding['compiler_sha256'], 'cold binding')
    for identity in build['identities'].values():
        for field in ('manifest', 'image'):
            require(sha(Path(identity[field + '_path'])) == identity[field + '_sha256'],
                    'component identity')
        require(identity['compiler_sha256'] == binding['compiler_sha256'], 'wrong compiler')
    config = d / 'prepared/runtime-config.json'
    candidate = d / 'prepared/candidate.json'
    specification = read(candidate)
    profile = read(config)['hia_worker']
    pin = digest(wire(profile))
    bundle = d / 'native-slot-status/native-helpers.json'
    require(profile['native_helpers_manifest'] == str(bundle) and
            profile['native_helpers_sha256'] == build['native_helpers_sha256'] == sha(bundle) and
            specification['configuration_sha256'] == sha(config) and
            specification['worker_profile_sha256'] == pin and
            specification['production_deployed'] is False, 'selected installation')
    reports, observations, outcomes = [], [], {}
    for job in (d / 'owner/jobs').iterdir():
        info, parts, key, outcome = check_record(job)
        req, worker = read(job / 'stdin.bin'), read(job / 'stdout.log')
        require(info['exit_code'] == 0 and worker['profile_sha256'] == pin and
                all(worker[k] == profile[k] for k in ('worker_sha256', 'backend_sha256', 'catalog_sha256')),
                'Worker identity')
        reports.append(parts[2])
        outcomes[outcome] = outcomes.get(outcome, 0) + 1
        if req['tool'] == 'hia_slot_status':
            observations.append((req['arguments'], worker['response'], parts[2]))
    require(len(reports) == len(set(reports)) == 42 and len(observations) == 1 and
            outcomes == {'completed': 41, 'rejected': 1}, 'job inventory')
    arguments, response, report_pin = observations[0]
    import tempfile
    with tempfile.TemporaryDirectory(dir=d / 'temp') as scratch:
        api['prepare_source_imports']([h, r], Path(scratch) / 'imports')
        sys.path.insert(0, str(h))
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_native_helpers import native_helpers_scope
        with native_helpers_scope(str(bundle), sha(bundle)):
            service = HIAAgentService(d / 'worker', artifact_roots=[d / 'inputs'])
            try:
                snapshot = service.inspect_slot(arguments['target_slot'])
            finally:
                service.close()
    result = api['validate_native_slot_status_observation'](
        response, arguments=arguments, identities=build['identities'], expected_snapshot=snapshot)
    require(result['current'] == {'epoch': '2', 'generation': '0'} and result['present'] is True
            and result['in_flight_leases'] == 0, 'independent restored slot')
    data = result['native_observation']
    print(json.dumps(dict(
        sources=sources, cold_report_sha256=sha(cold), compiler_sha256=binding['compiler_sha256'],
        cold_elapsed_ns=read(cold)['wall_elapsed_ns'], worker_receipts_sha256=digest(wire(sorted(reports))),
        candidate_sha256=sha(candidate), config_sha256=sha(config), tool='hia_slot_status',
        source_pair_sha256=specification['source_pair_sha256'], native_helpers_sha256=sha(bundle),
        worker_profile_sha256=pin, ledger_opcode=data['slot_ledger']['opcode'],
        journal_ordinal=data['journal']['tool_ordinal'], journal_stage=data['journal']['stage'],
        journal_action=data['journal']['action'], ledger_receipt_sha256=data['slot_ledger']['receipt_sha256'],
        independent_snapshot_equal=True, restored=result['current'], outcomes=outcomes,
        production_deployed=False, authority_granted=data['execution_authority_granted'],
        native_slot_report_sha256=report_pin, verified_components={
            role: {k: item[k] for k in ('image_sha256', 'source_sha256', 'manifest_sha256')}
            for role, item in sorted(build['identities'].items())}), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
