"""Join an installed M3, its traced releases, the v4 publisher and both journal routes."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


HERE = Path(__file__).resolve().parent
STORE = HERE.parent / 'hia_store_current'
PINS = {
    "5765a0b/owners.json": "eba9641cbaf0bb3422b1b3a25f6c75c037b19fd21d887850179b02ec7119a577",
    "5765a0b/products.json": "9b57b51f9f78bb255a137a265641434549196a7bf42459bb2bd703c1db72577e",
    "5765a0b/sqlite.json": "b13fc5a5647b6f361b7ca80544dcbfb6a400fd795f1fe9a1506fd1ba1b141f88",
    "5765a0b/store.json": "ca14782f0d2ec0e0ce536bf07f8327d216bc5aa214402fa9c0b4fafc01883284",
    "5765a0b/trace.json": "b8cada114bbbbb6dd12305101369beab6848926d6d833f63021545d204a6b8dc",
    "67e4f77/products.json": "5aa131a6a10148b63e8d5c0bf449ab59639df7e762b7469debd1776654491821",
    "67e4f77/sqlite.json": "b14b9aac11e0a2ff981d2bec000c99997198039b62d5633085e013ae7d85bd7f",
    "67e4f77/store.json": "2614bf124cc367719ca4ca9b85dae91455505a0db6153c81fca4f9ea6060270f",
    "67e4f77/trace.json": "be7ab32df02ad0ebf32677dd38597618275151a68cb1b359545feff19069f83a",

    "codec.log": "9911641b2880e75fe85a70a912eabc0ab8717d0171d3b8aa00f63d36f7d1a3ed",
    "controls.json": "661d14352155c5ccf8a10155416e55d79667d479d822a8e526f5f798d107646f",
    "owners.json": "7c37c03e8a3051480f426624dad5a3efd135ad79906c79f9e92b5d0963159f72",
    "products.json": "68cf53f5dc68b014c959e138f751b956b93a63e1d9abd36a95634398b8535138",
    "rollback.json": "e6ac15152bfa0a5029ef743c73a7029308d4094997e11566d69991d030c9ef20",
    "sqlite.json": "44c89669460b3b1a74777467d9e9175e8c4990ba7033f7e379e39c4a909c76ac",
    "store.json": "9542f21a0b793b6ed8b6cd8e8e1082eee2f95f148c26e42f447e0c0450a04a1e",
    "suite.log": "10e4495638d72f5fde65b5ea903be8c7026b4352cfb77e6cdf411e937f05c49f",
    "trace.json": "0910de0f6833e212870b222c19c9587a1ed751911ae7cd3a6a1251b3d604aca7",
    "vectors.json": "db7955d1b06d8abf81f3dfe2b4c4103dd9f00b004b8ededb288d5a1661ad8bcb",
}
SUPPORT = 'c3c44092470b22cca50bf97e709bd76947d97232'


def need(ok, name):
    if not ok:
        raise ValueError(name)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def adapted(name, head):
    raw = (STORE / name).read_bytes()
    need(raw.count(SUPPORT.encode()) == 1, name)
    return sha256(raw.replace(SUPPORT.encode(), head.encode())).hexdigest()


def worker(path, native, bundle, fixture):
    data = read(path)
    need(data['bundle'] == bundle and data['observer'] == pin(STORE / 'worker.py')
         and data['fixture'] == fixture and data['route'] == ('store' if native else 'sqlite')
         and data['identical_replay'] and data['original_input_replaced']
         and data['production_activated'] is False and data['sqlite_used'] is not native, 'Worker selection')
    cases = 'bad describe capture replay conflict again'
    if native:
        cases += ' interrupted unknown unknown-again changed'
    rows = data['invocations']
    need([r['case'] for r in rows] == cases.split(), 'case list')
    for i, row in enumerate(rows):
        status = {0: 2, 6: 93}.get(i, 0)
        need(row['returncode'] == status and bool(row['stderr_bytes']) == (i == 0)
             and bool(row['output_bytes']) == (status == 0), 'raw Worker exit')
        counts = row['counts']
        if native and not status:
            need(counts['opens'] == 1 and counts.get('initialized', 0) == int(i == 1)
                 and counts['native_transport'] == 0 and counts['sent'] >= counts['statements'] > 0, 'Store')
        else:
            need(not counts, 'unexpected transport')
    need(len({rows[i]['output_sha256'] for i in (2, 3, 5)}) == 1, 'committed replay')
    if native:
        tail = rows[7:]
        need(len(rows[6]['effect_sha256']) == 64 and [v['error'] for v in tail] ==
             ['E_HIA_REQUEST_UNKNOWN'] * 2 + ['E_HIA_REQUEST_CONFLICT']
             and tail[0]['output_sha256'] == tail[1]['output_sha256']
             and len({v['intent_sha256'] for v in tail}) == 1, 'post-effect exit')
        for key in ('cost_rows', 'observed_generation'):
            need([v[key] for v in tail] == [tail[0][key] + i for i in range(3)], key)
    return [v['output_bytes'] for v in rows[:6]]


def managed(data, fixture):
    need(data['fixture']['fixture.py'] == fixture and len(set(data['controls'])) == 15
         and data['actual_native'] == 'test_compile_adopt_invoke_replay_release_and_restart', 'owner driver')
    counts = data['parent']
    need(counts['opens'] == counts['native_transport'] == 23
         and counts['statements'] == 1448 and counts['sent'] == 3143
         and len([k for k, v in counts.items() if k.startswith('guard_') and v > 0]) == 9, 'native guard')
    races = data['concurrent_acquisition']
    need(len(races) == 3, 'race coverage')
    for i, case in enumerate(races):
        need(case['repeat'] == i and case['processes'] == 6
             and case['lease_ids'] == [f'lease-{i+1}'] * 6
             and case['rows'] == dict(active=1, native_fixture_calls=0, official=1, owned=1, pending=0),
             'single durable acquisition')
    need([c['window'] for c in data['crash_windows']] ==
         ['before_owner_insert', 'before_commit', 'after_commit'], 'crash points')
    for c, n in zip(data['crash_windows'], (0, 0, 1), strict=True):
        need(c['exit_code'] == -9 and c['stderr'] == '' and 'pid' not in c['event']
             and c['rows_after_kill'] == dict(active=n, native_fixture_calls=0, official=n, owned=n, pending=0),
             'crash durability')
    terminal = data['terminal_replay_and_refusals']
    need(terminal['generation_mismatch_rolled_back'] and terminal['closed_session_replay_read_only']
         and terminal['threaded_replays'] == 6 and terminal['before_legacy_compatibility_check']['active'] == 0,
         'terminal state')
    busy = data['unknown_invocation']
    need(busy['rows']['pending'] == busy['rows']['active'] == busy['rows']['native_fixture_calls'] == 1
         and 'pid' not in busy['kill_event'] and busy['close']['state'] == 'closing'
         and busy['close']['closed'] is False and busy['close']['active'] == ['a']
         and busy['close']['released'] == ['safe-b'] and busy['close']['blocked'] ==
         [dict(code='E_HIA_OWNED_INVOCATION_UNKNOWN', request_id='a')], 'pending invocation')
    others = data['unknown_return_and_exception']
    need([r['mode'] for r in others] == ['raise', 'unconfirmed'] and
         all(r['rows']['pending'] == r['rows']['native_fixture_calls'] == 1 for r in others), 'unknown result')


def audit(root, short):
    agent = HERE.parent / 'hia_m3_agent' / (short + '.json')
    chain = read(HERE.parents[1] / 'docs/evidence' / ('hia-native-' + short) / 'm3.json')
    source = read(agent)
    head = source['head']
    fixture = adapted('fixture.py', head)
    trace = read(root / 'trace.json')
    products = read(root / 'products.json')
    cold = chain['steps'][0]
    need(source['status'] == 'M3_TO_PRIVATE_AGENT_PASS' and head == chain['head'] and head.startswith(short)
         and source['chain_sha256'] == chain['private_chain_sha256']
         and trace['m3_report'] == pin(agent) and trace['seed'] == source['files']['compiler-3']
         and products['cold'] == trace['cold'] == cold['sha256'] and products['compiler'] == source['flat_sha256']
         and 0 < products['wall_elapsed_ns'] == cold['wall_elapsed_ns'] < 180000000000, 'M3 chain')
    need(trace['packages'] == read(HERE / 'trace.json')['packages'], 'repack')
    for name, local, hosted in [('processes', 1252, 3751), ('compat', 40, 131), ('codec', 104, 408)]:
        census = trace['trace'][name]
        need(census['connect'] == census['execveat'] == 0
             and sum(census['local'].values()) == local and sum(census['host'].values()) == hosted, name)
    need(products['observer'] == pin(STORE / 'products.py') and products['driver'] == adapted('compose.sh', head)
         and products['runtime_files'] == 328 and products['selected'] == 'hepta.hia.native-helpers.v4'
         and products['host_verification'] and products['python_compiler_children'] == 0
         and products['request_or_report_fallback'] is False, 'v4')
    pins = products['products']
    for name in ('artifact/hia-artifact', 'request/worker-request.image.bin', 'request/manifest.json',
                 'report/manifest.json', 'report/wire/json-wire.image.bin', 'report/policy/worker-report.image.bin'):
        need(pins[name] == read(HERE / 'products.json')['products'][name], name)
    for name in ('codec.log', 'vectors.json', 'rollback.json'):
        need(pin(root / name) == pin(HERE / name), name)
    need(trace['log']['transport.log'] == pin(root / 'codec.log'), 'codec observer')
    suite = (root / 'suite.log').read_text().splitlines()
    need(suite[::2] == ['test_all_tools_and_full_u8_native_workload',
                        'test_file_capture_enforces_roots_regular_identity_and_expected_hash',
                        'test_published_version_lease_survives_rollback_and_release_is_checked'], 'Agent')
    for i, line in enumerate(suite[1::2], 1):
        counts = json.loads(line)
        need(counts['opens'] == counts['native_transport'] == counts['initialized'] == i
             and counts['observations'] == 2 and counts['statements'] == [945, 1126, 1924][i-1]
             and counts['sent'] == [2356, 2890, 4963][i-1], 'Agent opens and activity')
    controls = read(root / 'controls.json')
    need(controls['controls'] == ('managed-lease nested write unknown-query ddl sqlite sqlite-wal '
                                  'sqlite-shm sqlite-journal alias replacement').split()
         and controls['same_generation_during_observation'] and controls['writer_sent_before_second_read']
         and controls['writer_generation'] == controls['reader_generation'] + 1
         and not controls['owned_slot_leases_supported'], 'observation')
    bundle = pins['artifact-bundle.json']
    need(worker(root / 'store.json', True, bundle, fixture) ==
         worker(root / 'sqlite.json', False, bundle, fixture), 'Worker report lengths')
    managed(read(root / 'owners.json'), fixture)
    print(short, 'M3 releases, Agent, v4, both Worker journals, managed leases and crash windows passed')


if __name__ == '__main__':
    for name, digest in PINS.items():
        need(pin(HERE / name) == digest, name)
    if len(sys.argv) == 1:
        audit(HERE, '67e4f77')
        seen = set()
        for revision in ('67e4f77', '5765a0b'):
            with tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                for name in PINS:
                    if '/' in name:
                        continue
                    item = HERE / revision / name
                    data = item if str(item.relative_to(HERE)) in PINS else HERE / name
                    (base / name).write_bytes(data.read_bytes())
                audit(base, revision)
                seen.add(read(base / 'trace.json')['trace']['processes']['trace_sha256'])
        seen.add(read(HERE / 'trace.json')['trace']['processes']['trace_sha256'])
        need(len(seen) == 3, 'reused installation trace')
    elif len(sys.argv) == 3:
        audit(Path(sys.argv[1]).resolve(strict=True), sys.argv[2])
    else:
        raise SystemExit('usage: audit.py [RESULTS SHORT_REVISION]')
