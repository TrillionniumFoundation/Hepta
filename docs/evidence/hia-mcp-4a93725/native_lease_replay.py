"""Read the original private trial and replay the same four keyed status requests."""
import json
from pathlib import Path
import runpy
import sys


def main():
    root = Path.cwd()
    sys.path.insert(0, str(root))
    sys.path.insert(0, str(root / 'client/tools'))
    from replay_private import digest, encode, require, report_for
    from hia_agent_native_transport import MCPStdio

    def sha(file):
        return digest(file.read_bytes())

    def read(file):
        return json.loads(file.read_bytes())

    fixture = root / 'integration.py'
    binary, config = root / 'fast-target/debug/hepta-runtime', root / 'runtime-config.json'
    trial_path, journal = root / 'lease-trial.json', root / 'lease-journal.jsonl'
    build = root / 'build.json'
    for file, expected in [
            (fixture, 'b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216'),
            (binary, '1ca7e5b8deb30d0883dc4529caf9fa18c8249e443150cb841deff90cad1f753c'),
            (build, '91fafc26b7ce21f4a813c03951a444cc9bebe824d6efce5e57fdf1bbb1586630'),
            (config, 'a2bf0b6428cf8ebdc718b253fd2a1a3d9dedfaf9ac627f1b7b2194bf69e1674d'),
            (trial_path, '87a5efc349bc50d87f9e7ae6f71b9eccde9a6b0e522d5a51c653e66ba53cbef2'),
            (journal, '5a9d52d3647a7005ba9c5a9ceec81ee9d64d22993392bce6f1dd3bf991b82c10')]:
        require(sha(file) == expected, 'wrong private evidence')
    api = runpy.run_path(str(fixture))
    trial = read(trial_path)
    profile = read(config)['hia_worker']
    profile_sha = digest(encode(profile))
    components = read(build)
    observations, leases = trial['observations'], trial['leases']
    events = [json.loads(s) for s in journal.read_bytes().splitlines()]
    consumer = [e for e in events if e['phase'] == 'consumer_response']
    require([e['request'] for e in events if e['phase'] == 'consumer_intent'] ==
            [e['request'] for e in consumer] and len(consumer) == 17, 'consumer observations')
    conflict, = [x['protocol'] for x in events if x['phase'] == 'conflict_response']
    changed, = [x['arguments'] for x in events if x['phase'] == 'conflict']
    api['validate_slot_status_conflict'](conflict, changed)
    snapshots = [r['response']['result'] for r in consumer if r['request']['action'] == 'inspect']
    require(len(snapshots) == 8, 'independent snapshots')
    for i, label in enumerate(('missing', 'held', 'restored', 'released')):
        item = observations[label]
        require(snapshots[2*i] == snapshots[2*i+1], 'inspection changed state')
        api['validate_native_slot_status_observation'](item['response'], arguments=item['arguments'],
            identities=components['identities'], expected_snapshot=snapshots[2*i])
    invocations = [r for r in consumer if r['request']['action'] == 'invoke']
    require(len(invocations) == 4, 'invocation count')
    for name, item in zip(('before','retained','following'), invocations):
        require(item['response']['result'] == leases[name], 'invocation')
        api['invocation_matches'](leases[name], item['request']['lease'])
    releases = [r for r in consumer if r['request']['action'] == 'release']
    require(len(releases) == 2 and all(r['response']['result']['released'] is True for r in releases)
            and releases[0]['request']['lease'] == invocations[2]['request']['lease']
            and releases[1]['request']['lease'] == invocations[0]['request']['lease']
            == invocations[1]['request']['lease'] == invocations[3]['request']['lease'], 'lease binding')
    refusal = invocations[-1]['response']
    require(refusal['ok'] is False and refusal['error']['code'] == 'E_HIA_LEASE', 'released lease')
    controller = root / 'controller'
    inventory = lambda: {f.name: sha(f) for f in (controller / 'jobs').glob('*.json')}
    stable = inventory()
    require(len(stable) == 46, 'expected original owners')
    client = [str(binary), 'mcp', '--runtime-config', str(config)]
    with MCPStdio(client) as restarted:
        for item in observations.values():
            require(restarted.call('hia_slot_status', item['arguments']) == item['response'] and
                    inventory() == stable, 'restart snapshot')
    require(restarted.process.returncode == 0, 'restart exit')
    from collections import Counter
    expected = {}
    for row in [*trial['calls'], *[dict(tool='hia_slot_status', **s) for s in observations.values()]]:
        packet = dict(schema='hia-agent-worker-request-v1', tool=row['tool'], arguments=row['arguments'],
                      catalog_sha256=profile['catalog_sha256'], profile_sha256=profile_sha)
        expected[digest(encode(packet))] = row
    by_request = {}
    with MCPStdio(client) as reader:
        for name in stable:
            owner = read(controller / 'jobs' / name)
            require(owner['host'] == profile['host'], 'wrong host')
            raw = report_for(reader, dict(host=owner['host'], job_id=owner['id']))
            wr = json.loads(raw)
            sig = wr['request_sha256']
            require(sig in expected and sig not in by_request and wr['profile_sha256'] == profile_sha
                    and wr['tool'] == expected[sig]['tool'] and wr['response'] == expected[sig]['response']
                    and raw == (root / 'retained' / (sig + '.json')).read_bytes(), 'retained bytes')
            by_request[sig] = digest(raw)
    require(reader.process.returncode == 0 and set(by_request) == set(expected) and
            len(set(by_request.values())) == 46 and inventory() == stable, 'owner inventory')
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
        replayed_snapshots_after_restart=len(observations), release_refusal=refusal['error']['code'],
        tool_counts=Counter(c['tool'] for c in trial['calls']), release_count=2, production=False,
        observed_invocations={n: dict(generation=row['generation'], values=row['values'],
            termination_confirmed=row['termination_confirmed']) for n, row in leases.items()},
        summary_reconstructed_from_original_records=True)
    with (root / 'lease-summary.json').open('x') as stream:
        json.dump(result,stream,sort_keys=True,indent=2)
        stream.write('\n')
    print(sha(root / 'lease-summary.json'))


if __name__ == '__main__':
    main()
