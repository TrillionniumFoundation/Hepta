"""Exercise a private Linux consumer and a Rust controller on independent machines."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shlex
import sys
import time


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('worker_runtime', type=Path)
    p.add_argument('campaign')
    p.add_argument('binary_sha256')
    p.add_argument('config_sha256')
    p.add_argument('build_sha256')
    args = p.parse_args()
    os.umask(0o077)
    root = Path.cwd()
    config = root / 'runtime-config.json'
    binary = root / 'fast-target/debug/hepta-runtime'
    fixture = root / 'integration.py'
    build = root / 'build.json'
    tools = root / 'client/tools'
    for path, expected in (
            (binary, args.binary_sha256), (config, args.config_sha256), (build, args.build_sha256),
            (fixture, 'b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216'),
            (tools / 'hia_agent_native_transport.py',
             '86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4'),
            (tools / 'hia_agent_native_qualification.py',
             '6c3cc066fec04a9a70963c0c974c14a81af73a5dc3a21ae295cfd9dbaab05dbd')):
        if sha(path) != expected:
            raise ValueError('identity mismatch for ' + path.name)
    sys.path.insert(0, str(root))
    sys.path.insert(0, str(tools))
    from replay_private import require, report_for, digest, encode
    from hia_agent_native_transport import MCPStdio, QualificationFailure
    from hia_agent_native_qualification import ToolClient, Session, campaign_binding, scripted_loop
    api = runpy.run_path(str(fixture))
    spec, components = [json.loads(f.read_bytes()) for f in (config, build)]
    profile = spec['hia_worker']
    dev = spec['hosts'][profile['host']]
    catalog = root / 'client/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'
    target = dev['ssh_target']
    require(target and not target.startswith('-') and profile['timeout_seconds'] == 120 and
            sha(catalog) == profile['catalog_sha256'] and
            components['native_helpers_sha256'] == profile['native_helpers_sha256'], 'private profile')
    controller = root / 'controller'
    require(str(controller) == spec['state_dir'] and not any(controller.iterdir()), 'fresh authority')
    work = Path(profile['state_root']).parent
    require(dev['allowed_write_path_prefixes'] == [str(work)] and
            dev['remote_state_dir'] == str(work / 'owner') and profile['state_root'] == str(work / 'worker'),
            'private paths')
    client = [str(binary), 'mcp', '--runtime-config', str(config)]
    campaign = campaign_binding(args.campaign)
    slot = campaign['target_slot']
    action = [profile['python_executable'], '-IB',
              str(args.worker_runtime / 'tests/hia_native_helper_mcp_integration.py'), '--consumer',
              '--hepta', profile['working_directory'], '--bundle', profile['native_helpers_manifest'],
              '--bundle-sha256', profile['native_helpers_sha256'], '--state-root', profile['state_root'],
              '--artifact-root', profile['artifact_roots'][0], '--import-cache', str(work / 'observer-cache')]
    remote = 'cd ' + shlex.quote(profile['working_directory']) + ' && exec ' + shlex.join(action)
    helper = ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15',
              '-o', 'StrictHostKeyChecking=yes', '-o', 'UpdateHostKeys=no', target, remote]
    observations, leases, released_error = {}, {}, {}
    started = time.monotonic_ns()

    def inventory():
        return {f.name: sha(f) for f in (controller / 'jobs').glob('*.json')}

    with (root / 'lease-journal.jsonl').open('xb') as journal:
        def record(event):
            api['record'](journal, event)

        with MCPStdio(client) as transport:
            listed = transport.list_tools()
            observer = api['Consumer'](helper, cwd=root, env=api['clean_environment'](),
                                       output=root, journal=journal)
            try:
                probe = observer.result('probe')
                require(probe['installation']['native_helpers_sha256'] == profile['native_helpers_sha256'],
                        'consumer profile')
                status = ToolClient(transport.call, catalog_path=catalog, journal=record)

                def snapshot():
                    return observer.result('inspect', slot=slot)

                def observe(label):
                    body = dict(catalog_sha256=profile['catalog_sha256'], target_slot=slot,
                                request_key=campaign['request_prefix'] + '/probe/' + label)
                    before = snapshot()
                    response = status.call('hia_slot_status', body)
                    require(snapshot() == before, 'state changed during slot read')
                    result = api['validate_native_slot_status_observation'](
                        response, arguments=body, identities=components['identities'], expected_snapshot=before)
                    observations[label] = dict(arguments=body, response=response)
                    return result

                def replay(label):
                    original = observations[label]
                    state = inventory()
                    require(status.call('hia_slot_status', original['arguments']) == original['response']
                            and inventory() == state, 'prior slot snapshot lost')

                def invoke(lease):
                    result = observer.result('invoke', lease=lease)
                    api['invocation_matches'](result, lease)
                    return result

                def dispatch(name, body):
                    if name != 'hia_rollback':
                        return transport.call(name, body)
                    initial = observer.result('acquire', slot=slot)
                    leases['before'] = invoke(initial)
                    held = observe('held')
                    require(held['in_flight_leases'] == 1 and held['current'] == body['expected_current']
                            and initial['generation'] == '1', 'before rollback')
                    answer = transport.call(name, body)
                    require(answer['status'] == 'completed', 'rollback')
                    leases['retained'] = invoke(initial)
                    replay('held')
                    restored = observe('restored')
                    require(restored['current'] == answer['result']['current'] and
                            restored['active_artifact'] != held['active_artifact'] and
                            restored['in_flight_leases'] == 1, 'after rollback')
                    following = observer.result('acquire', slot=slot)
                    require(following['generation'] == '0' and following['artifact'] != initial['artifact'],
                            'following lease')
                    leases['following'] = invoke(following)
                    for lease in (following, initial):
                        require(observer.result('release', lease=lease)['released'] is True, 'lease release')
                    refusal = observer.call('invoke', lease=initial)
                    require(refusal['ok'] is False and refusal['error']['code'] == 'E_HIA_LEASE',
                            'released lease')
                    released_error.update(code=refusal['error']['code'])
                    final = observe('released')
                    require(final['in_flight_leases'] == 0 and final['current'] == restored['current']
                            and final['active_artifact'] == restored['active_artifact'], 'lease cleanup')
                    return answer

                require(observe('missing')['present'] is False, 'fresh slot')
                loop = ToolClient(dispatch, catalog_path=catalog, journal=record)
                scenario = scripted_loop(Session(loop, prefix=campaign['request_prefix']),
                                         target_slot=slot, source_format='hia-asm.v2')
                require(len(loop.records) == 42 and len({c['tool'] for c in loop.records}) == 12 and
                        scenario['stale_adoption']['status'] == 'rejected', 'v2 coverage')
                replay('missing')
                stable = inventory()
                require(len(stable) == 46, 'owner inventory')
                changed = dict(observations['missing']['arguments'], target_slot=slot + '/different')
                record(dict(phase='conflict', arguments=changed))
                start = len(transport.protocol_records)
                try:
                    transport.rpc('tools/call', dict(name='hia_slot_status', arguments=changed))
                except QualificationFailure:
                    rows = [r for r in transport.protocol_records[start:]
                            if r['request']['id'] == r['response'].get('id')]
                    require(len(rows) == 1, 'protocol evidence')
                    api['validate_slot_status_conflict'](rows[0], changed)
                    record(dict(phase='conflict_response', protocol=rows[0]))
                else:
                    raise ValueError('key conflict accepted')
                replay('missing')
                require(inventory() == stable, 'conflict replaced an owner')
            finally:
                observer.close()
            require(observer.process.returncode == 0, 'consumer exit')
        require(transport.process.returncode == 0, 'original controller')
        trial = dict(calls=loop.records, observations=observations, leases=leases, scenario=scenario)
        trial_path = root / 'lease-trial.json'
        with trial_path.open('xb') as stream:
            stream.write(encode(trial))
        with MCPStdio(client) as restarted:
            require(restarted.list_tools() == listed, 'tool catalog')
            for item in observations.values():
                require(restarted.call('hia_slot_status', item['arguments']) == item['response'] and
                        inventory() == stable, 'restart snapshot')
        require(restarted.process.returncode == 0, 'restart exit')
        profile_sha = digest(encode(profile))
        expected = {}
        for row in [*loop.records, *[dict(tool='hia_slot_status', **o) for o in observations.values()]]:
            packet = dict(schema='hia-agent-worker-request-v1', tool=row['tool'], arguments=row['arguments'],
                          catalog_sha256=profile['catalog_sha256'], profile_sha256=profile_sha)
            expected[digest(encode(packet))] = row
        directory = root / 'retained'
        directory.mkdir(mode=0o700)
        by_request = {}
        with MCPStdio(client) as reader:
            for name in sorted(stable):
                owner = json.loads((controller / 'jobs' / name).read_bytes())
                require(owner['host'] == profile['host'], 'wrong host')
                raw = report_for(reader, dict(host=owner['host'], job_id=owner['id']))
                report = json.loads(raw)
                sig = report['request_sha256']
                require(sig in expected and sig not in by_request and report['complete'] is True and
                        report['schema'] == 'hia-agent-worker-report-v1' and
                        report['profile_sha256'] == profile_sha and report['tool'] == expected[sig]['tool'] and
                        report['response'] == expected[sig]['response'] and
                        all(report[k] == profile[k] for k in ('worker_sha256','backend_sha256','catalog_sha256')),
                        'retained owner mismatch')
                by_request[sig] = digest(raw)
                (directory / (sig + '.json')).write_bytes(raw)
        require(reader.process.returncode == 0 and set(by_request) == set(expected) and
                len(set(by_request.values())) == 46 and inventory() == stable, 'incomplete evidence')
    states = {}
    for label, item in observations.items():
        result = item['response']['result']
        native = result['native_observation']
        states[label] = dict(present=result['present'], version=result['current'],
            held=result['in_flight_leases'], ledger=native['slot_ledger']['receipt_sha256'],
            journal=native['journal']['state_sha256'])
    result = dict(sources=components['sources'], trial_sha256=sha(trial_path),
        journal_sha256=sha(root / 'lease-journal.jsonl'), controller_sha256=sha(binary),
        config_sha256=sha(config), profile_sha256=profile_sha, native_helpers_sha256=components['native_helpers_sha256'],
        receipts_sha256=digest(encode(sorted(by_request.values()))), owner_count=len(stable),
        snapshots=states, conflict='HIA_OWNER_UNAVAILABLE', unchanged_owner_inventory=True,
        replayed_snapshots_after_restart=len(observations), release_refusal=released_error['code'],
        tool_counts=Counter(c['tool'] for c in loop.records), release_count=2, production=False,
        observed_invocations={n: dict(generation=row['generation'], values=row['values'],
            termination_confirmed=row['termination_confirmed']) for n, row in leases.items()},
        elapsed_ns=time.monotonic_ns() - started)
    with (root / 'lease-summary.json').open('x') as stream:
        json.dump(result,stream,sort_keys=True,indent=2)
        stream.write('\n')
    print(sha(root / 'lease-summary.json'))


if __name__ == '__main__':
    main()
