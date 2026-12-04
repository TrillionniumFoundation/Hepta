#!/usr/bin/env python3
"""Pure readback of one failed LAN observation and completed physical prefixes.

No network, subprocess, ADB, compiler or target dispatch. Private archives must
not be published: they contain original session material and device addresses.
"""
from pathlib import Path
import hashlib
import hmac
import json
import os
import stat
import struct
import time
import zipfile

BASE = Path('/home/qq/HeptaRuntimeTasks/hia-android-a64-observed-ready-lan-20261204-b1359-v4')
EFFECT = Path('/home/qq/HeptaRuntimeTasks/hia-android-original-lan-effect-20261204-b1359-v1')
CUSTODY = Path('/home/qq/HeptaRuntimeTasks/hia-android-original-nine-receipt-custody-20261204-b1359-v1')
OUTPUT = Path('/home/qq/HeptaRuntimeTasks/hia-android-original-lan-prefix-audit-20261204-b1359-v1')
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
START = time.monotonic_ns()
END = START + 55000000000
DATA = {}
META = {}
DIRS = {}


def pin(b):
    return {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def deadline():
    assert time.monotonic_ns() < END, 'original read-only bound'


def stamp(st):
    return {k: getattr(st, k) for k in FIELDS}


def read(path, limit=4 << 20):
    deadline()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        first = os.fstat(fd)
        assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1 and first.st_size <= limit
        blocks = []
        while True:
            b = os.read(fd, 65536)
            if not b:
                break
            blocks.append(b)
        raw = b''.join(blocks)
        assert len(raw) == first.st_size and stamp(first) == stamp(os.fstat(fd)) == stamp(path.lstat())
        return raw, stamp(first)
    finally:
        os.close(fd)


def capture(path, label, expected=None):
    b, physical = read(path)
    if expected is not None:
        assert pin(b) == expected
    row = {'original_path': str(path), **pin(b), 'physical': physical}
    if label in DATA:
        assert DATA[label] == b and META[label] == row
    else:
        DATA[label] = b
        META[label] = row
    assert len(DATA) <= 1024 and sum(v['bytes'] for v in META.values()) <= 67108864
    return b


def directory(path):
    st = path.lstat()
    assert stat.S_ISDIR(st.st_mode)
    names = sorted(os.listdir(path))
    value = {'physical': stamp(st), 'names': names}
    if str(path) in DIRS:
        assert DIRS[str(path)] == value
    DIRS[str(path)] = value
    assert len(DIRS) <= 256
    return names


def tree(path, prefix):
    for name in directory(path):
        child = path / name
        st = child.lstat()
        assert not stat.S_ISLNK(st.st_mode)
        if stat.S_ISDIR(st.st_mode):
            tree(child, prefix + '/' + name)
        else:
            capture(child, prefix + '/' + name)


def doc(label):
    return json.loads(DATA[label])


def canonical(d):
    return (json.dumps(d, sort_keys=True, separators=(',', ':')) + '\n').encode()


def owner(root, label, expected_exit):
    names = ('request.json', 'owner-intent.json', 'child.json', 'started.json', 'exit.json',
             'exit.witness.json', 'launch.json', 'stdout.log', 'stderr.log')
    for name in names:
        capture(root / name, label + '/' + name)
    req, start, end, witness = [doc(label + '/' + n) for n in
        ('request.json', 'started.json', 'exit.json', 'exit.witness.json')]
    assert start == doc(label + '/owner-intent.json')
    for k in ('job_id', 'launch_nonce'):
        assert req[k] == start[k] == end[k] == witness[k]
    assert type(end['exit_code']) is int and end['exit_code'] == expected_exit
    assert end['output_complete'] is True and end['output_durable'] is True
    assert end['timed_out'] is False and end['cancelled'] is False
    assert witness['exit_sha256'] == pin(DATA[label + '/exit.json'])['sha256']
    for stream in ('stdout', 'stderr'):
        n = len(DATA[label + '/' + stream + '.log'])
        assert end['log_bytes'][stream] == {'seen': n, 'stored': n}
        assert end['log_errors'][stream] is None and end['log_synced'][stream] is True
        assert end['log_truncated'][stream] is False
    return req


def command_rows(report, prefix):
    names = DIRS[META[prefix + '/RESULT.json']['original_path'].rsplit('/', 1)[0] + '/commands']['names']
    assert len(names) == len(report['commands'])
    outputs = []
    for i, (name, row) in enumerate(zip(names, report['commands'])):
        assert name.startswith(f'{i:03}-')
        sub = prefix + '/commands/' + name
        assert DATA[sub + '/RESULT.json'] == canonical(row)
        intent_fields = ('argv', 'cwd', 'started_ns', 'deadline_ns', 'max_seconds',
                         'cleanup_seconds', 'mutation', 'client_fork_limit')
        assert DATA[sub + '/INTENT.json'] == canonical({k: row[k] for k in intent_fields})
        assert row['terminal_echild'] is True and row['process_group_empty'] is True
        assert row['timed_out'] is False and row['error'] is None
        assert type(row['returncode']) is int and row['returncode'] == 0
        assert row['client_fork_limit'] == 0 and row['cleanup_seconds'] == 3
        for stream in ('stdout', 'stderr'):
            assert {k: META[sub + '/' + stream][k] for k in ('bytes', 'sha256', 'physical')} == {
                k: row[stream][k] for k in ('bytes', 'sha256', 'physical')}
        assert DATA[sub + '/stderr'] == b''
        assert row['elapsed_ns'] == row['ended_ns'] - row['started_ns']
        assert report['entry_ns'] <= row['started_ns'] <= row['ended_ns'] <= row['deadline_ns'] <= report['original_deadline_ns']
        outputs.append(DATA[sub + '/stdout'])
    return outputs


def response(raw, session, sequence, request_sha):
    assert len(raw) >= 44
    magic, size = struct.unpack('!8sI', raw[:12])
    assert magic == b'HIADLAR1' and 0 < size <= 4194304 and len(raw) == 12 + size + 32
    payload = raw[12:-32]
    mac = hmac.new(bytes.fromhex(session['key_hex']), b'hepta.hia.android-lan.response.v1\0' + raw[:12] + payload,
                   hashlib.sha256).digest()
    assert hmac.compare_digest(mac, raw[-32:])
    d = json.loads(payload)
    assert d['schema'] == 'hepta.hia.android-lan-response.v1' and d['session'] == session['session']
    assert type(d['sequence']) is int and d['sequence'] == sequence and d['request_sha256'] == request_sha
    return d


def main():
    os.umask(0o077)
    OUTPUT.mkdir(mode=0o700, exist_ok=False)
    tree(BASE / 'qualification-v1', 'gate')
    tree(EFFECT, 'effect')
    tree(CUSTODY, 'nine-custody')
    gate = doc('gate/RESULT.json')
    assert pin(DATA['gate/RESULT.json']) == {'bytes': 1998532, 'sha256': 'ecb3f011bef54697dbf9aed3a5645d3d65becad3a986d06248919fa91d9e5be7'}
    assert gate['status'] == 'UNKNOWN' and len(gate['commands']) == 41 and len(gate['lan_exchanges']) == 25
    assert gate['original_work_ns'] == 600000000000 and gate['cleanup_ns'] == 3000000000
    req = owner(Path('/home/qq/.local/state/hepta-runtime-mac-worker/jobs/1a2427aa05f-e37d-b0af'), 'gate-owner', 1)
    owner(Path('/home/qq/.local/state/hepta-runtime-mac-worker/jobs/1a24282124e-e37d-b100'), 'effect-owner', 0)
    owner(Path('/home/qq/.local/state/hepta-runtime-mac-worker/jobs/1a24288f026-e37d-b157'), 'nine-custody-owner', 0)
    source = BASE / 'source'
    manifest_raw = capture(source / 'examples/hia_android_aarch64/DEVICE_SOURCE_PINS.json', 'source/DEVICE_SOURCE_PINS.json',
        {'bytes': 923, 'sha256': '0bfb6dcc26fc7a971d7286d14809af1ed46509dee80566a8ca059a7322f0f004'})
    manifest = json.loads(manifest_raw)
    texts = {}
    for name, expected in manifest['files'].items():
        texts[name] = capture(source / name, 'source/' + name)
        assert pin(texts[name]) == {k: expected[k] for k in ('bytes', 'sha256')}
        assert hashlib.sha1(b'blob ' + str(len(texts[name])).encode() + b'\0' + texts[name]).hexdigest() == expected['git_blob']
    runner = texts['tools/qualify_hia_android_aarch64_device.py']
    assert hashlib.sha256(runner).hexdigest() == '056193e26c344190b9a5434bb65665280c3a5a3cbbb65ee281451b28cd4f40eb'
    namespace = {'__name__': 'original_lan_prefix_reader', '__file__': str(source / 'tools/qualify_hia_android_aarch64_device.py')}
    exec(compile(runner, namespace['__file__'], 'exec'), namespace)
    _, lan, reader = namespace['load_helpers'](texts)
    argv = req['args']
    def arg(name):
        assert argv.count(name) == 1
        return argv[argv.index(name) + 1]
    archive = capture(Path(arg('--build-archive')), 'inputs/original-builds-a0fc.zip')
    linux = capture(Path(arg('--linux-artifact')), 'inputs/original-linux-7c8.zip')
    assert pin(archive) == {k: gate['input_files']['build_archive'][k] for k in ('bytes', 'sha256')}
    assert pin(linux) == {k: gate['input_files']['linux_artifact'][k] for k in ('bytes', 'sha256')}
    built = reader.build_inputs(archive, linux)
    original_outputs = command_rows(gate, 'gate')
    effect = doc('effect/RESULT.json')
    assert pin(DATA['effect/RESULT.json']) == {'bytes': 12818, 'sha256': '66b9ab19e8f9d4c7b4f887525e136b45955598dcdcfffd8ac575253d21c52fc4'}
    assert effect['status'] == 'PASS_READ_ONLY_EFFECT_CAPTURE' and effect['mutation_calls'] == effect['lan_calls'] == effect['finite_calls'] == 0
    effect_outputs = command_rows(effect, 'effect')
    custody = doc('nine-custody/RESULT.json')
    assert pin(DATA['nine-custody/RESULT.json']) == {'bytes': 13912, 'sha256': 'f40ee1463cf91ac26b0c78e9890b1efae65e2b3e020991e7e14abe667b56a572'}
    assert custody['status'] == 'PASS_READ_ONLY_NINE_RECEIPTS' and custody['mutation_calls'] == custody['lan_calls'] == custody['finite_calls'] == 0
    custody_outputs = command_rows(custody, 'nine-custody')
    session = doc('gate/lan-session-private.json')
    assert pin(DATA['gate/lan-session-private.json']) == {'bytes': 431, 'sha256': '15e9c36503862703a3cd68a5bd10cea0e22be7ef6518b91b5559f6b801bd5bd2'}
    events = json.loads(effect_outputs[5])
    assert len(events) == 24
    exchange_rows = []
    responses = {}
    for index, row in enumerate(gate['lan_exchanges']):
        folder = 'gate/lan/' + f'{index:03}-' + row['command'][0]
        q = doc(folder + '/report.json')
        assert pin(DATA[folder + '/report.json']) == row['report']
        assert q['sequence'] == index and q['command'] == row['command'] and q['session'] == session['session']
        payload = lan.request_payload(session, index, row['command'])
        assert DATA[folder + '/request.frame'] == lan.request_frame(session, payload)
        assert q['request'] == pin(payload) and q['request_frame'] == pin(DATA[folder + '/request.frame'])
        assert q['received_stream'] == pin(DATA[folder + '/response-stream.bin'])
        assert q['client_connection_limit_seconds'] == 10
        if index == 24:
            assert q['status'] == 'FAIL' and q['error'] == 'TimeoutError: timed out'
            assert all(k not in q for k in ('actual_peer', 'actual_local', 'accepted', 'response'))
            assert DATA[folder + '/response-stream.bin'] == b''
            assert folder + '/accepted.frame' not in DATA and folder + '/result.frame' not in DATA
            continue
        event = events[index]
        assert event['sequence'] == index and event['authenticated'] is True
        assert event['request_sha256'] == pin(payload)['sha256'] and event['request_bytes'] == len(payload)
        assert [event['peer_address'], event['peer_port']] == q['actual_local']
        assert [event['local_address'], event['local_port']] == q['actual_peer']
        assert event['connection_limit_ns'] == 8000000000 and event['elapsed_ns'] <= 8000000000
        assert event['within_connection_deadline'] is True and event['response_delivery_claimed'] is False
        accepted_raw = DATA[folder + '/accepted.frame']
        accepted = response(accepted_raw, session, index, pin(payload)['sha256'])
        assert accepted == q['accepted'] and accepted['phase'] == 'TRANSPORT_ACCEPTED'
        assert event['accepted_bytes_written'] == len(accepted_raw)
        if index == 17:
            assert q['status'] == 'PASS_DISCARDED_AFTER_AUTHENTICATED_ACCEPT'
            assert q['business_outcome'] == 'UNKNOWN' and q['final_response_bytes_read'] == 0
            assert event['result_status'] == 'EXECUTED' and event['error'] == 'SocketException: Broken pipe'
            assert DATA[folder + '/response-stream.bin'] == accepted_raw
        else:
            result_raw = DATA[folder + '/result.frame']
            result = response(result_raw, session, index, pin(payload)['sha256'])
            assert result == q['response'] and result['phase'] == 'RESULT'
            assert DATA[folder + '/response-stream.bin'] == accepted_raw + result_raw
            assert q['stream_eof_observed'] is True and event['final_bytes_written'] == len(result_raw)
            assert result['result']['status'] == event['result_status']
            if index == 20:
                assert q['status'] == 'FAIL' and result['result']['status'] == 'FAIL'
                assert result['result']['error'] == 'IOException: old request conflict'
            else:
                assert q['status'] == 'PASS_AUTHENTICATED_LAN_EXCHANGE' and 'error' not in event
            responses[index] = result['result']
        exchange_rows.append({'sequence': index, 'request': pin(payload),
            'actual_client_server_endpoints_equal': True, 'hmac_and_full_stream_equal': True,
            'server_result_status': event['result_status'], 'server_elapsed_ns': event['elapsed_ns']})
    originals = {}
    checks = []
    episode = arg('--episode')
    for i, (byte, size) in enumerate(reader.PAIRS):
        request_id = episode + '-' + str(i)
        raw, check = reader.retained(responses[2 + 2 * i], built['app_raw'], request_id=request_id, byte_value=byte, size=size)
        assert raw == DATA['gate/original-' + request_id + '.json']
        if i < 8:
            assert json.loads(raw) == responses[1 + 2 * i]
        originals[request_id] = raw
        checks.append({'ordinal': i, 'byte': byte, 'size': size, 'receipt': pin(raw),
            'digest': check['digest'], 'complete_loaded_bytes_unchanged': True,
            'original_native_owner_checked': True})
    assert custody_outputs[0] == b''.join(originals.values())
    state_check = reader.state(effect_outputs[2], built['app_raw'], originals, generation=1)
    replay_check = reader.replay(responses[22], next(iter(originals.values())), built['app_raw'],
                                request_id=next(iter(originals)), byte_value=0, size=0)
    retained_again, _ = reader.retained(responses[23], built['app_raw'], request_id=next(iter(originals)), byte_value=0, size=0)
    assert retained_again == next(iter(originals.values()))
    first_pid = json.loads(original_outputs[18])['lan']['process_id']
    next_pid = json.loads(original_outputs[37])['process_id']
    assert original_outputs[38] == effect_outputs[0] == custody_outputs[2] == (str(next_pid) + '\n').encode()
    recovery = reader.session_recovery(original_outputs[32], effect_outputs[4], first_pid=first_pid,
                                       next_pid=next_pid, completed_connections=24)
    assert pin(original_outputs[8]) == pin(built['apk']) and pin(original_outputs[9]) == pin(built['elf'])
    for label, meta in META.items():
        again, physical = read(Path(meta['original_path']))
        assert again == DATA[label] and physical == meta['physical']
    for path, value in DIRS.items():
        assert stamp(Path(path).lstat()) == value['physical'] and sorted(os.listdir(path)) == value['names']
    deadline()
    inventory = canonical({'schema': 'hepta.android.private-original-inventory.v1', 'files': META, 'directories': DIRS})
    (OUTPUT / 'PRIVATE-INVENTORY.json').write_bytes(inventory)
    archive_path = OUTPUT / 'PRIVATE-ORIGINALS.zip'
    with zipfile.ZipFile(archive_path, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for label in sorted(DATA):
            z.writestr(label, DATA[label])
        z.writestr('PRIVATE-INVENTORY.json', inventory)
    archive_bytes = archive_path.read_bytes()
    with zipfile.ZipFile(archive_path) as z:
        assert z.testzip() is None
        assert set(z.namelist()) == set(DATA) | {'PRIVATE-INVENTORY.json'}
        for label in DATA:
            assert z.read(label) == DATA[label]
    deadline()
    report = {'schema': 'hepta.android.original-lan-prefix-physical-readback.v1',
        'status': 'PASS_READ_ONLY_ORIGINAL_PREFIX', 'whole_original_gate_status': 'UNKNOWN',
        'source_commit': '9ff5abc56614b7b12e81bf90bcd05a7806463a7e',
        'original_reports': {'gate': pin(DATA['gate/RESULT.json']), 'effect': pin(DATA['effect/RESULT.json']),
                             'nine_receipts': pin(DATA['nine-custody/RESULT.json'])},
        'full_original_files': len(DATA), 'full_original_bytes': sum(len(b) for b in DATA.values()),
        'all_original_bytes_and_physical_stable': True, 'private_archive': pin(archive_bytes),
        'private_inventory': pin(inventory), 'client_connections_attempted': 25,
        'server_connections_recorded': 24, 'complete_client_server_join': exchange_rows,
        'same_nine_receipts_after_app_restart': checks, 'same_nine_receipts_concatenated': pin(custody_outputs[0]),
        'state': state_check, 'app_process_recovery': recovery,
        'one_old_id_full_lan_replay': {'original_receipt': replay_check['original_receipt'], 'native_reexecuted': False},
        'unsettled_connection': {'sequence': 24, 'client_connect_timeout': True, 'received_bytes': 0,
            'server_event_present': False, 'original_unknown_retained': True, 'reissued': False},
        'limits': {'original_gate_ns': 600000000000, 'original_cleanup_ns': 3000000000,
            'client_connection_seconds': 10, 'server_connection_ns': 8000000000,
            'server_session_ns': 600000000000},
        'claims': {'complete_41_connection_gate': False, 'all_nine_lan_replays': False,
            'device_os_reboot': False, 'whole_runtime_pair': False, 'deadline_extended': False},
        'observer': {'started_ns': START, 'ended_ns': time.monotonic_ns(), 'deadline_ns': END,
                     'network_calls': 0, 'adb_calls': 0, 'native_calls': 0, 'model_calls': 0}}
    (OUTPUT / 'READBACK.json').write_bytes((json.dumps(report, indent=2, sort_keys=True) + '\n').encode())
    print(json.dumps({'status': report['status'], 'report': pin((OUTPUT / 'READBACK.json').read_bytes()),
        'private_archive': pin(archive_bytes), 'source_files': len(DATA), 'native_calls': 0}, sort_keys=True))


if __name__ == '__main__':
    main()
