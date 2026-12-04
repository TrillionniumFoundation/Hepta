"""Pure byte/receipt checks for one frozen Android APK; no device or socket I/O.

These functions check supplied observations. They do not mint a physical-device
capability. The actual runner owns the commands, raw streams and same-ID replay.
"""
from __future__ import annotations
from hashlib import sha256
import io
import json
import re
import zipfile
from . import hia_android_aarch64_bridge as bridge

PRODUCT = 'a0fc5746d7866b01cb0823b2e6aea02f27172a83'
BUILD_ARCHIVE_BYTES = 520826
BUILD_ARCHIVE_SHA256 = 'a7265a2f7e8c3fafb5f0ab3213f9bab71974d9696aa5d79d75e7ae4450a7c935'
APK_SHA256 = '1c3e37703218befda404e39b213a040114bc3808ca4ca39b590c66f778ad8fa0'
ELF_SHA256 = '275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0'
APP_SOURCE_SHA256 = '7f101d0d07479f6809d82632e23ce8d31a164b4fd1cef5f404d0f37b752e6d2f'
PAIRS = bridge.PAIR_INPUTS
FINITE_SCENARIO = {'bytes': 238784,
    'sha256': '00341804d12124dd8778e1ce3cdccd8fff7c5876780738673202f3c70dc22fd0'}
FINITE_PREFIX = {'bytes': 1728,
    'sha256': '041afe4a6a3caf6268b44ae4108f0cde4f8b5563fbd4fb75e3c27a97f6247d6f'}


def need(ok, why):
    if not ok:
        raise ValueError('Android device readback: ' + why)


def integer(value, low=0, high=(1 << 63) - 1):
    need(type(value) is int and low <= value <= high, 'exact bounded integer')
    return value


def pin(raw):
    need(type(raw) is bytes, 'immutable full bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def document(raw, limit=4 << 20):
    need(type(raw) is bytes and 0 < len(raw) <= limit, 'bounded complete JSON')
    def pairs(items):
        value = {}
        for k, v in items:
            need(k not in value, 'duplicate JSON member')
            value[k] = v
        return value
    def constant(_):
        raise ValueError('nonfinite JSON')
    value = json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)
    need(type(value) is dict, 'JSON object')
    return value


def build_inputs(raw, linux_raw):
    need(len(raw) == BUILD_ARCHIVE_BYTES and sha256(raw).hexdigest() == BUILD_ARCHIVE_SHA256,
         'exact original two-build archive')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        need(len(names) == len(set(names)) == 125, 'whole original inventory')
        files = {n: z.read(n) for n in names}
    manifest = document(files['COLLECTION-MANIFEST.json'])
    need(set(manifest['files']) == set(files) - {'COLLECTION-MANIFEST.json'}, 'whole member set')
    for name, row in manifest['files'].items():
        need(pin(files[name]) == {k: row[k] for k in ('bytes', 'sha256')}, 'whole member bytes')
        need('keystore' not in name, 'no private signing identity')
    need(sum(row['bytes'] for row in manifest['files'].values()) == 1964667, 'original full byte denominator')
    report = document(files['build-a0fc-v2/REPORT.json'])
    need(report['status'] == 'PASS_BUILD' and report['passed'] is True and report['built'] is True
         and report['debug_signed'] is True and report['sources_unchanged'] is True
         and report['tools_unchanged'] is True and len(report['commands']) == 13, 'actual build receipt')
    for i, command in enumerate(report['commands']):
        names = [n for n in files if n.startswith(f'build-a0fc-v2/commands/{i:03}-') and n.endswith('/RESULT.json')]
        need(len(names) == 1, 'unique original command')
        prefix = names[0][:-len('/RESULT.json')]
        need(document(files[names[0]]) == command, 'original whole command/report')
        intent = document(files[prefix + '/INTENT.json'])
        need(all(command[k] == v for k, v in intent.items()), 'original command intent')
        need(integer(command['returncode']) == 0 and command['terminal_echild'] is True
             and command['timed_out'] is False and command['cleanup_error'] is None
             and integer(command['seconds']) == 120 and integer(command['cleanup_seconds']) == 3,
             'original command terminal and limits')
        for stream in ('stdout', 'stderr'):
            need(pin(files[prefix + '/' + stream]) == command[stream], 'complete original stream')
    apk = files['build-a0fc-v2/hia-android-v9.apk']
    binary = files['build-a0fc-v2/libhia_sha_v9.so']
    need(len(apk) == 53801 and sha256(apk).hexdigest() == APK_SHA256
         and len(binary) == 67992 and sha256(binary).hexdigest() == ELF_SHA256, 'frozen APK/ELF')
    with zipfile.ZipFile(io.BytesIO(apk)) as z:
        need(len(z.namelist()) == len(set(z.namelist())) == 8, 'all eight APK members')
        members = {n: z.read(n) for n in z.namelist()}
    need(report['apk_members'] == {n: pin(b) for n, b in members.items()}, 'all APK member hashes')
    need(members['lib/arm64-v8a/libhia_sha_v9.so'] == binary, 'APK/ELF full equality')
    app_raw = members['assets/android-manifest.json']; app = document(app_raw)
    need(app['schema'] == 'hepta.hia.android-aarch64-v9-apk-input.v1'
         and app['package'] == bridge.PACKAGE and set(app['images']) == {'9'}
         and app['source_manifest_sha256'] == APP_SOURCE_SHA256, 'actual APK source identity')
    selected, parent = bridge.original_inputs(linux_raw)
    scenario_raw = selected['SCENARIO.json']; scenario = document(scenario_raw)
    need(pin(scenario_raw) == FINITE_SCENARIO and scenario['counters'] == [104, 104, 0, 0]
         and scenario['expected_returncode'] == 0 and len(scenario['rows']) == 36,
         'complete original finite scenario')
    finite_prefix = b''
    for index, row in enumerate(scenario['rows']):
        byte_value, size = PAIRS[index // 4]; word = index % 4
        need(set(row) == {'arguments', 'expected', 'failure', 'name'} and row['name'] == 'digest'
             and row['failure'] is None and row['arguments'] == [byte_value, size, word]
             and integer(row['expected'], 0, (1 << 64) - 1)
                 == int.from_bytes(sha256(bytes([byte_value]) * size).digest()[word * 8:(word + 1) * 8], 'little'),
             'all original 36 inputs, word order and independent full SHA')
        finite_prefix += f"HIA_DIRECT_AARCH64 case {index} {row['expected']}\n".encode('ascii')
    finite_prefix += b'HIA_AARCH64 resources 104 104 0 0\n'
    need(pin(finite_prefix) == FINITE_PREFIX, 'exact retained finite stdout prefix')
    image = bridge.inspect_android(binary, selected['core.o'])
    need(image == report['image'] == app['images']['9'], 'whole original object to linked APK image')
    return {'apk': apk, 'elf': binary, 'app_raw': app_raw, 'app': app, 'image': image,
            'original_core': selected['core.json'], 'original_object': selected['core.o'],
            'finite_prefix': finite_prefix,
            'binding': {'product': PRODUCT, 'build_archive': pin(raw), 'linux_archive': pin(linux_raw),
                        'apk': pin(apk), 'elf': pin(binary), 'app': pin(app_raw),
                        'original_cases': 36, 'inputs': [list(p) for p in PAIRS],
                        'original_full_members': parent['archive_members']}}


CHILD_INTS = ('pid ppid byte size page_size parent_death_signal payload_bytes payload_address entry_address '
              'load_bias payload_vaddr payload_file_offset mapping_start mapping_end mapping_file_offset device '
              'inode file_bytes mapped_address_space_bytes_before_readback').split()
CHILD_BOOLS = ('finite readback_before_entry readback_after_entry').split()
CHILD_LISTS = ('resource_before resource_after cpu_limit_seconds address_space_limit_bytes core_limit_bytes').split()
CHILD_STRINGS = ('kind machine protection payload_before_hex payload_after_hex digest').split()
OWNER_INTS = ('pid child_pid returncode wall_limit_ns work_limit_ns cleanup_reserve_ns started_ns work_deadline_ns '
              'overall_deadline_ns wall_ns wait_errno user_cpu_us system_cpu_us peak_rss_bytes').split()
OWNER_SIGNED = ('group_kill_result pid_kill_result group_probe_result').split()
OWNER_BOOLS = ('timed_out child_reaped observed_echild process_group_empty cleanup_complete '
               'cleanup_within_deadline kill_attempted pid_kill_attempted').split()


def native_records(raw, image, *, byte_value, size, finite=False):
    need(type(finite) is bool, 'explicit finite scope')
    integer(byte_value, 0, 255); integer(size, 0, 1024)
    need(type(raw) is bytes and 0 < len(raw) <= 1 << 20 and raw.endswith(b'\n'), 'complete native stdout')
    lines = raw[:-1].split(b'\n')
    if finite:
        need(len(lines) == 39 and pin(b'\n'.join(lines[:37]) + b'\n') == FINITE_PREFIX,
             'exact original 36 case lines and resource line before child and owner')
        lines = lines[37:]
    need(len(lines) == 2, 'exact child and owner records')
    child, owner = map(document, lines)
    need(set(child) == set(CHILD_INTS + CHILD_BOOLS + CHILD_LISTS + CHILD_STRINGS), 'closed child fields')
    need(set(owner) == set(OWNER_INTS + OWNER_SIGNED + OWNER_BOOLS + ['kind', 'status']), 'closed owner fields')
    for k in CHILD_INTS:
        integer(child[k])
    for k in OWNER_INTS:
        integer(owner[k])
    for k in OWNER_SIGNED:
        integer(owner[k], -(1 << 63))
    for k in CHILD_BOOLS:
        need(type(child[k]) is bool, 'child boolean type')
    for k in OWNER_BOOLS:
        need(type(owner[k]) is bool, 'owner boolean type')
    for k in CHILD_LISTS:
        need(type(child[k]) is list, 'complete limit/counter list')
        for value in child[k]:
            integer(value)
    need(child['kind'] == 'child' and child['machine'] == 'aarch64' and owner['kind'] == 'owner'
         and owner['status'] == 'PASS_CHILD' and child['pid'] > 0 and owner['pid'] > 0
         and child['pid'] == owner['child_pid'] and child['ppid'] == owner['pid']
         and child['pid'] != owner['pid'] and child['parent_death_signal'] == 9, 'actual owner/child identity')
    need(child['finite'] is finite and child['byte'] == byte_value and child['size'] == size,
         'exact selected input and finite domain')
    need(not finite or (byte_value, size) == (0, 0), 'finite invocation input')
    need(child['cpu_limit_seconds'] == [2, 2] and child['address_space_limit_bytes'] == [268435456] * 2
         and child['core_limit_bytes'] == [0, 0], 'original hard and soft limits')
    need(owner['returncode'] == 0 and owner['timed_out'] is False and owner['wait_errno'] == 0
         and owner['wall_limit_ns'] == 3000000000 and owner['work_limit_ns'] == 2750000000
         and owner['cleanup_reserve_ns'] == 250000000
         and owner['work_deadline_ns'] - owner['started_ns'] == 2750000000
         and owner['overall_deadline_ns'] - owner['started_ns'] == 3000000000
         and owner['wall_ns'] <= 3000000000 and owner['group_probe_result'] == -3,
         'original absolute native deadline and process-group closure')
    need(all(owner[k] is True for k in ['child_reaped', 'observed_echild', 'process_group_empty',
                                       'cleanup_complete', 'cleanup_within_deadline']), 'actual terminal cleanup')
    need(owner['kill_attempted'] is False and owner['pid_kill_attempted'] is False
         and owner['group_kill_result'] == owner['pid_kill_result'] == 0, 'ordinary completed native call')
    page = child['page_size']
    need(4096 <= page <= 65536 and page & (page - 1) == 0, 'actual native page size')
    need(child['readback_before_entry'] is True and child['readback_after_entry'] is True
         and child['protection'] == 'r-xp' and child['payload_bytes'] == image['payload_bytes']
         and child['payload_vaddr'] == image['payload_vaddr']
         and child['payload_file_offset'] == image['payload_file_offset']
         and child['payload_address'] == child['load_bias'] + image['payload_vaddr']
         and child['entry_address'] == child['load_bias'] + image['public_entry_vaddrs']['digest']
         and child['file_bytes'] == image['final_bytes'] and child['inode'] > 0
         and child['payload_file_offset'] == child['mapping_file_offset'] + child['payload_address'] - child['mapping_start']
         and child['mapped_address_space_bytes_before_readback'] <= 268435456
         and child['mapping_start'] <= child['payload_address']
         and child['payload_address'] + image['payload_bytes'] <= child['mapping_end'], 'complete original loaded ELF range')
    for k in ('payload_before_hex', 'payload_after_hex'):
        need(type(child[k]) is str and re.fullmatch('[0-9a-f]{' + str(image['payload_bytes'] * 2) + '}', child[k]),
             'whole canonical payload hex')
    before, after = bytes.fromhex(child['payload_before_hex']), bytes.fromhex(child['payload_after_hex'])
    need(before == after and sha256(before).hexdigest() == image['payload_sha256'], 'whole loaded bytes before/after')
    rb, ra = child['resource_before'], child['resource_after']
    need(rb == [0] * 5 and len(ra) == 5 and ra[:4] == [104 if finite else (12 if size else 8)] * 2 + [0, 0]
         and 1 <= ra[4] <= 8, 'original counters; no reset or leak compensation')
    expected = '0' * 64 if finite else sha256(bytes([byte_value]) * size).hexdigest()
    need(child['digest'] == expected, 'all finite cases or complete independent SHA')
    checked = {'native_stdout': pin(raw), 'child': child, 'owner': owner,
            'business_word_calls': 36 if finite else 4, 'finite': finite,
            'complete_loaded_bytes': pin(before), 'whole_original_deadline': True}
    if finite:
        checked['original_finite_observations'] = {'prefix': dict(FINITE_PREFIX),
            'scenario': dict(FINITE_SCENARIO), 'cases': 36, 'counters': [104, 104, 0, 0],
            'all_original_lines_retained': True}
    return checked


RECEIPT_FIELDS = set(('operation bundle_sha256 status cached request_id version generation byte size digest child owner '
                      'receipt_nonce app_wall_ns native_stdout_sha256 native_stdout_utf8').split())


def execution(raw, app_raw, *, request_id, byte_value, size):
    receipt = document(raw); app = document(app_raw)
    need(set(receipt) == RECEIPT_FIELDS and receipt['operation'] == 'run' and receipt['status'] == 'EXECUTED'
         and receipt['cached'] is False and receipt['request_id'] == request_id
         and re.fullmatch(r'[A-Za-z0-9_-]{1,64}', request_id) is not None
         and receipt['bundle_sha256'] == sha256(app_raw).hexdigest(), 'original execution receipt identity')
    need(integer(receipt['version']) == 9 and integer(receipt['generation']) == 0
         and integer(receipt['byte'], 0, 255) == byte_value and integer(receipt['size'], 0, 1024) == size,
         'registered version/generation/input')
    need(type(receipt['receipt_nonce']) is str and re.fullmatch('[0-9a-f]{32}', receipt['receipt_nonce'])
         and integer(receipt['app_wall_ns'], 1, 7000000000) > 0, 'original app execution boundary')
    need(type(receipt['native_stdout_utf8']) is str, 'original full native stream')
    stdout = receipt['native_stdout_utf8'].encode()
    need(sha256(stdout).hexdigest() == receipt['native_stdout_sha256'], 'native stream hash')
    native = native_records(stdout, app['images']['9'], byte_value=byte_value, size=size)
    need(native['child'] == receipt['child'] and native['owner'] == receipt['owner']
         and receipt['digest'] == native['child']['digest'], 'whole raw native/parsed/oracle equality')
    return {'receipt': pin(raw), 'request_id': request_id, 'byte': byte_value, 'size': size,
            'version': 9, 'generation': 0, 'digest': receipt['digest'], 'native': native}


def retained(value, app_raw, *, request_id, byte_value, size):
    need(type(value) is dict and set(value) == {'operation', 'bundle_sha256', 'status', 'request_id',
         'receipt_sha256', 'receipt_bytes', 'receipt_utf8'} and value['status'] == 'RETAINED_RECEIPT'
         and value['operation'] == 'receipt' and value['request_id'] == request_id
         and value['bundle_sha256'] == sha256(app_raw).hexdigest()
         and type(value['receipt_utf8']) is str, 'original retained receipt response')
    raw = value['receipt_utf8'].encode()
    need(pin(raw) == {'bytes': integer(value['receipt_bytes']), 'sha256': value['receipt_sha256']}, 'all original receipt bytes')
    return raw, execution(raw, app_raw, request_id=request_id, byte_value=byte_value, size=size)


def replay(value, original_raw, app_raw, *, request_id, byte_value, size):
    original = execution(original_raw, app_raw, request_id=request_id, byte_value=byte_value, size=size)
    need(type(value) is dict and set(value) == {'operation', 'bundle_sha256', 'status', 'cached',
         'request_id', 'receipt_sha256', 'digest', 'version'} and value['operation'] == 'run'
         and value['status'] == 'REPLAYED' and value['cached'] is True and value['request_id'] == request_id
         and integer(value['version']) == 9 and value['bundle_sha256'] == sha256(app_raw).hexdigest()
         and value['receipt_sha256'] == pin(original_raw)['sha256'] and value['digest'] == original['digest'],
         'replay must retain the exact original completed execution')
    return {'request_id': request_id, 'original_receipt': pin(original_raw), 'native_reexecuted': False}


def state(raw, app_raw, originals, *, generation):
    value = document(raw)
    need(set(value) == {'bundle_sha256', 'version', 'generation', 'requests'}
         and value['bundle_sha256'] == sha256(app_raw).hexdigest() and integer(value['version']) == 9
         and integer(value['generation']) == generation and type(value['requests']) is dict
         and set(value['requests']) == set(originals), 'closed persisted state; unknown pending cannot disappear')
    for request_id, receipt_raw in originals.items():
        receipt = document(receipt_raw)
        need(value['requests'][request_id] == {k: receipt[k] for k in ('byte', 'size', 'version')}
             | {'receipt_sha256': sha256(receipt_raw).hexdigest()}, 'each persisted request binds its original bytes')
        for k in ('byte', 'size', 'version'):
            integer(value['requests'][request_id][k])
    return {'state': pin(raw), 'completed_requests': len(originals), 'generation': generation}


def session_recovery(before_raw, after_raw, *, first_pid, next_pid, completed_connections):
    before, after = document(before_raw, 8192), document(after_raw, 8192)
    integer(first_pid, 1); integer(next_pid, 1); integer(completed_connections, 0, 96)
    need(first_pid != next_pid, 'actual different app process')
    fixed = ('schema enabled session key_hex address port bundle_sha256 boot_count started_elapsed_ns deadline_elapsed_ns').split()
    need(all(after.get(k) == before.get(k) for k in fixed) and before['enabled'] is True
         and before['schema'] == 'hepta.hia.android-lan-private.v1'
         and integer(before['deadline_elapsed_ns']) - integer(before['started_elapsed_ns']) == 600000000000,
         'same original session and absolute deadline across app restart')
    for d in (before, after):
        for k in ('port', 'boot_count', 'started_elapsed_ns', 'deadline_elapsed_ns', 'connections'):
            integer(d[k])
        integer(d['last_sequence'], -1, 1000000000)
    need(after['connections'] == completed_connections and after['connections'] >= before['connections']
         and after['last_sequence'] >= before['last_sequence'], 'original connection/sequence denominator')
    return {'before': pin(before_raw), 'after': pin(after_raw), 'app_restarted': True,
            'device_os_restarted': False, 'original_deadline_retained': True}


def lan_events(raw, exchanges, *, discarded_sequence, conflict_sequence):
    wrapped = document(b'{"events":' + raw + b'}')
    need(set(wrapped) == {'events'} and type(wrapped['events']) is list
         and len(wrapped['events']) == len(exchanges) == 41, 'all original LAN server events')
    for index, (event, exchange) in enumerate(zip(wrapped['events'], exchanges)):
        need(type(event) is dict and integer(event['sequence']) == index
             and event['authenticated'] is True
             and event['request_sha256'] == exchange['request']['sha256']
             and integer(event['request_bytes']) == exchange['request']['bytes'], 'same authenticated request/event')
        need(integer(event['connection_limit_ns']) == 8000000000
             and event['within_connection_deadline'] is True
             and integer(event['elapsed_ns']) <= 8000000000
             and integer(event['started_elapsed_ns']) > 0
             and event['response_delivery_claimed'] is False, 'actual server deadline; sending is not delivery')
        need(event['peer_address'] == exchange['actual_local'][0]
             and integer(event['peer_port'], 1, 65535) == exchange['actual_local'][1]
             and event['local_address'] == exchange['actual_peer'][0]
             and integer(event['local_port'], 1, 65535) == exchange['actual_peer'][1], 'actual two TCP endpoints')
        need(integer(event['accepted_bytes_written'], 1) > 0, 'accepted frame actually written')
        if index == discarded_sequence:
            need(exchange['business_outcome'] == 'UNKNOWN' and exchange['final_response_bytes_read'] == 0
                 and event.get('result_status') == 'EXECUTED', 'discarded outcome resolved only through retained receipt')
        else:
            need(exchange['stream_eof_observed'] is True
                 and event.get('result_status') == exchange['response']['result']['status']
                 and integer(event['final_bytes_written'], 1) > 0, 'complete response and actual server event')
            if index == conflict_sequence:
                need(event['result_status'] == 'FAIL', 'known old-ID conflict remains a failure')
            else:
                need('error' not in event, 'unexpected server failure is not successful recovery')
    return {'events': pin(raw), 'connections': 41, 'client_rst_unknown_preserved': True,
            'all_server_original_deadlines_retained': True}
