#!/usr/bin/env python3
"""One fresh current-direct APK on the named physical Android reference device.

PRIVATE output contains device identity and LAN session material. Original Gate
owns every command/connection and preserves 600+3 seconds, no-fork ADB clients,
UNKNOWN receipts and all native/loaded-byte checks. Only a new package is used.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha256
import ipaddress
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
import traceback
ENTRY_NS = time.monotonic_ns()
ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.hia_android_aarch64_current import (
    PACKAGE, PROFILE, build_inputs, canonical, installed_package_paths,
    load_helpers, need, pin, read_file, selected_package, source_admission)


def current_gate_type(old, file_observation, *, package=PACKAGE):
    class CurrentGate(old.Gate):
        def file(self, name, *, missing=False, seconds=15):
            file_observation.missing_diagnostic(name)
            out, err, record = self.adb('read-' + name,
                ['exec-out', 'run-as', package, 'cat', 'files/' + name],
                seconds=seconds, allowed=(0, 1) if missing else (0,))
            return file_observation.app_file_output(name, out, err, record['returncode'], missing=missing)

        def activity(self, operation, extra=()):
            self.adb('activity-' + operation, ['exec-out', 'am', 'start', '-W', '-n', package + '/.MainActivity',
                '--es', 'operation', operation, *extra], mutation=True)
    return CurrentGate


def visible_session(gate, reader, session, *, active, process_id, process_uid, package=PACKAGE):
    raw = gate.file('activity-visibility.json'); row = reader.document(raw, 8192)
    need(set(row) == set(('schema process_id process_uid session_sha256 original_deadline_elapsed_ns '
         'observed_elapsed_ns active keep_screen_on show_when_locked_requested turn_screen_on_requested '
         'keyguard_dismissed reason').split()) and row['schema'] == 'hepta.hia.android-visible-session.v1',
         'closed visible-session owner record')
    need(reader.integer(row['process_id'], 1) == process_id and reader.integer(row['process_uid'], 1) == process_uid
         and row['session_sha256'] == sha256(session['session'].encode('ascii')).hexdigest()
         and reader.integer(row['original_deadline_elapsed_ns']) == session['deadline_elapsed_ns']
         and all(type(row[key]) is bool and row[key] is active for key in
                 ('active', 'keep_screen_on', 'show_when_locked_requested', 'turn_screen_on_requested'))
         and row['keyguard_dismissed'] is False, 'same process, original session interval and actual flags')
    actual_uid, err, _ = gate.adb('visible-own-package-uid', ['exec-out', 'run-as', package, 'id', '-u'], seconds=3)
    need(err == b'' and actual_uid == (str(process_uid) + '\n').encode(), 'same package UID independently observed')
    actual_pid, err, _ = gate.adb('visible-own-package-pid', ['exec-out', 'pidof', package], seconds=3)
    need(err == b'' and actual_pid == (str(process_id) + '\n').encode(), 'same package PID independently observed')
    if active:
        need(session['started_elapsed_ns'] <= reader.integer(row['observed_elapsed_ns']) < session['deadline_elapsed_ns'],
             'active flags observed inside the original interval')
        # Android ActivityManager PROCESS_STATE_TOP is 2. Bind its actual shell
        # observation to the UID returned by this same application process.
        deadline = min(gate.deadline, time.monotonic_ns() + 3000000000)
        top = False
        while time.monotonic_ns() < deadline:
            seconds = min(3, (deadline-time.monotonic_ns())/1000000000)
            out, err, _ = gate.adb('visible-own-uid-state', ['exec-out', 'am', 'get-uid-state', str(process_uid)], seconds=seconds)
            need(err == b'', 'complete same-UID process-state observation')
            if out == b'2 (TOP)\n':
                top = True;break
            time.sleep(0.05)
        need(top, 'actual same-UID foreground TOP state before LAN')
    else:
        need(row['reason'] == 'stop', 'actual own-session flags cleared')
    return {'record': pin(raw), 'process_id': process_id, 'process_uid': process_uid,
            'active': active, 'original_deadline_retained': True, 'keyguard_dismissed': False,
            'process_state_top': active}


def run(args):
    need(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0, 'isolated -I -B source')
    need(re.fullmatch('[a-z0-9][a-z0-9_-]{0,35}', args.episode), 'finite immutable episode identity')
    root = ROOT
    package = selected_package(native_workspace=args.native_workspace, suffix=args.package_suffix)
    os.umask(0o077); args.output.mkdir(mode=0o700, parents=False, exist_ok=False)
    libc = ctypes.CDLL(None, use_errno=True)
    need(libc.prctl(36, 1, 0, 0, 0) == 0, 'whole observer child subreaper')
    gate = None; old = None
    try:
        manifest, source, texts = source_admission(root, args.source_manifest, args.source_manifest_sha256)
        helpers = load_helpers(root, texts)
        old = helpers['qualify_hia_android_aarch64_device']
        bridge = helpers['hia_android_aarch64_bridge']; reader = helpers['hia_android_aarch64_device_receipts']
        lan = helpers['hia_android_lan_client']; save_new = old.save_new
        Gate = current_gate_type(old, helpers['hia_android_app_file_observation'], package=package)
        gate = Gate(args.output, ENTRY_NS + old.WORK_NS, args.adb_server_pid, args.adb_server_start)
        gate.report['entry_ns'] = ENTRY_NS; gate.report['schema'] = PROFILE + '.device'
        gate.report['package'] = package; gate.report['source'] = source
        gate.report['claims']['current_direct_object_emitted'] = False
        gate.report['claims']['native_three_module_workspace_linked'] = False
        gate.report['claims']['bounded_foreground_activity_verified'] = False
        gate.report['claims']['background_android_platform_qualified'] = False
        archive, archive_pin = read_file(args.build_archive, 8 << 20)
        linux, linux_pin = read_file(args.linux_artifact, 2 << 20)
        built = build_inputs(archive, linux, archive_sha256=args.build_archive_sha256,
            manifest_sha256=args.source_manifest_sha256, manifest=manifest, bridge=bridge, reader=reader,
            workspace_helper=helpers['hia_android_workspace_input'], package=package)
        gate.report['input_files'] = {'build_archive': archive_pin, 'linux_artifact': linux_pin}
        gate.report['build_binding'] = built['binding']; gate.save()
        serial_raw, serial_pin = read_file(args.device_inventory, 8192)
        parent = args.device_inventory.parent.stat()
        need(parent.st_uid == os.geteuid() and stat.S_IMODE(parent.st_mode) == 0o700,
             'private original inventory directory')
        rows = json.loads(serial_raw)
        need(type(rows) is list and len(rows) == 1 and type(rows[0]) is list and len(rows[0]) >= 2
             and rows[0][1] == 'device' and not rows[0][0].startswith('emulator-')
             and 'model:XT2551_3' in rows[0] and 'device:leap' in rows[0], 'one selected physical-device candidate')
        gate.serial = rows[0][0]
        need(type(gate.serial) is str and re.fullmatch('[A-Za-z0-9._:-]{1,128}', gate.serial), 'ordinary ADB serial')
        live, err, _ = gate.adb('existing-devices', ['devices', '-l'], selected=False)
        need(err == b'', 'existing ADB stdout only')
        live_rows = [x.split() for x in live.decode().splitlines()[1:] if x.strip()]
        need(live_rows == rows, 'same exact original selected device inventory')
        gate.report['device_inventory'] = serial_pin
        meta = {}
        for prop in ['ro.product.cpu.abi', 'ro.product.model', 'ro.product.device', 'ro.build.version.sdk', 'ro.kernel.qemu']:
            out, err, _ = gate.adb('property-' + prop.replace('.', '-'), ['exec-out', 'getprop', prop])
            need(err == b'', 'device property output'); meta[prop] = out.decode().strip()
        enforcing, err, _ = gate.adb('selinux', ['exec-out', 'getenforce'])
        need(err == b'' and enforcing.strip() == b'Enforcing', 'existing SELinux state retained')
        need(meta['ro.product.cpu.abi'] == 'arm64-v8a' and meta['ro.product.device'] == 'leap'
             and meta['ro.kernel.qemu'] in ('', '0') and re.fullmatch('[0-9]{2,3}', meta['ro.build.version.sdk'])
             and int(meta['ro.build.version.sdk']) >= 26, 'actual AArch64 Android device ABI')
        gate.report['device'] = meta
        absent, err, _ = gate.adb('package-absence', ['exec-out', 'pm', 'path', package], allowed=(0, 1))
        need(not absent.strip() and not err.strip(), 'separate current package must be absent; never replace an installation')
        apk_path = args.output / 'exact-current.apk'; save_new(apk_path, built['apk'])
        installed, _, _ = gate.adb('install-current-apk', ['install', str(apk_path)], seconds=60, mutation=True)
        need(installed.splitlines()[-1:] == [b'Success'], 'actual current install success')
        installed_path, err, _ = gate.adb('installed-package-path', ['exec-out', 'pm', 'path', package])
        need(err == b'' and len(installed_path.splitlines()) == 1, 'one installed base APK')
        apk_remote, binary_remote = installed_package_paths(installed_path, package=package)
        installed_apk, err, _ = gate.adb('read-installed-apk', ['exec-out', 'cat', apk_remote])
        need(err == b'' and installed_apk == built['apk'], 'complete installed APK bytes')
        installed_elf, err, _ = gate.adb('read-installed-elf', ['exec-out', 'run-as', package, 'cat', binary_remote])
        need(err == b'' and installed_elf == built['elf'], 'complete installed ELF bytes')
        gate.report['installed'] = {'apk_path': apk_remote, 'elf_path': binary_remote,
            'apk': pin(installed_apk), 'elf': pin(installed_elf)}; gate.save()
        finite, err, _ = gate.adb('original-36-finite-cases', ['exec-out', 'run-as', package, binary_remote, '--finite'], mutation=True)
        need(err == b'', 'finite native stderr')
        gate.report['checks']['finite'] = reader.native_records(finite, built['image'], byte_value=0, size=0, finite=True)
        gate.activity('status'); latest, _ = gate.latest('status', 'READY', reader)
        need(reader.integer(latest['version']) == 9 and reader.integer(latest['generation']) == 0
             and reader.integer(latest['completed_requests']) == 0,
             'fresh app state')
        initial_state = gate.file('state.json'); reader.state(initial_state, built['app_raw'], {}, generation=0)
        address_raw, err, _ = gate.adb('existing-wlan-address', ['exec-out', 'ip', '-4', '-o', 'addr', 'show', 'dev', 'wlan0', 'scope', 'global'])
        addresses = re.findall(rb'\binet ([0-9.]+)/[0-9]+', address_raw)
        need(err == b'' and len(addresses) == 1, 'one existing Wi-Fi address; no settings changes')
        address = str(ipaddress.ip_address(addresses[0].decode()))
        need(ipaddress.ip_address(address).is_private and not ipaddress.ip_address(address).is_loopback, 'actual private LAN interface')
        gate.activity('lan_start', ['--es', 'bind_address', address, '--ei', 'port', '0'])
        lan_started, _ = gate.latest('lan_start', 'LAN_READY', reader)
        first_pid = reader.integer(lan_started['lan']['process_id'], 1)
        own_uid = reader.integer(lan_started['lan']['process_uid'], 1)
        private_raw = gate.file('lan-session-private.json'); session_file = args.output / 'lan-session-private.json'
        save_new(session_file, private_raw); session, session_pin = lan.load_session(session_file)
        need(session['address'] == address and session['bundle_sha256'] == sha256(built['app_raw']).hexdigest(), 'same actual LAN session')
        gate.report['checks']['visible_initial'] = visible_session(gate, reader, session,
            active=True, process_id=first_pid, process_uid=own_uid, package=package)
        status = gate.exchange(lan, session, session_pin, ['status'])
        need(status['status'] == 'READY' and status['completed_requests'] == 0, 'actual LAN initial state')
        originals = {}; checks = []; ids = [args.episode + f'-{i}' for i in range(9)]
        for index, (byte, size) in enumerate(reader.PAIRS):
            request_id = ids[index]; command = ['run', request_id, str(byte), str(size)]
            executed = gate.exchange(lan, session, session_pin, command, drop=index == 8)
            if index != 8:
                need(executed['status'] == 'EXECUTED' and executed['cached'] is False, 'first actual request execution')
            response = gate.exchange(lan, session, session_pin, ['receipt', request_id])
            original, check = reader.retained(response, built['app_raw'], request_id=request_id, byte_value=byte, size=size)
            if index != 8:need(reader.document(original) == executed, 'delivered result equals original persisted receipt')
            disk = gate.file('request-' + request_id + '.json')
            need(disk == original, 'LAN original bytes equal full device file')
            save_new(args.output / ('original-' + request_id + '.json'), original)
            originals[request_id] = original; checks.append(check)
            gate.report['checks']['originals'] = checks; gate.save()
        state_before = gate.file('state.json'); reader.state(state_before, built['app_raw'], originals, generation=0)
        selected = gate.exchange(lan, session, session_pin, ['select', '9', '0'])
        need(selected['status'] == 'SELECTED' and selected['version'] == 9 and selected['generation'] == 1,
             'same packaged image generation selection')
        stable = gate.file('state.json'); reader.state(stable, built['app_raw'], originals, generation=1)
        gate.exchange(lan, session, session_pin, ['run', ids[0], '1', '0'], known_conflict=True)
        need(gate.file('state.json') == stable, 'old-ID conflicting body does not mutate original state')
        config_before = gate.file('lan-session-private.json')
        gate.adb('stop-own-app', ['exec-out', 'am', 'force-stop', package], mutation=True)
        stopped, err, _ = gate.adb('stopped-own-pid', ['exec-out', 'pidof', package], allowed=(0, 1))
        need(not stopped.strip() and not err, 'old app process actually stopped')
        gate.activity('status'); gate.latest('status', 'READY', reader)
        resumed = reader.document(gate.file('lan-session.json'), 8192)
        next_pid = reader.integer(resumed['process_id'], 1)
        need(resumed.get('resumed_without_extending_deadline') is True and next_pid != first_pid,
             'new app process resumes the original session')
        actual_pid, err, _ = gate.adb('restarted-own-pid', ['exec-out', 'pidof', package])
        need(err == b'' and actual_pid.strip() == str(next_pid).encode(), 'actual new app PID')
        need(reader.integer(resumed['process_uid'], 1) == own_uid, 'same application UID after restart')
        gate.report['checks']['visible_restarted'] = visible_session(gate, reader, session,
            active=True, process_id=next_pid, process_uid=own_uid, package=package)
        reader.session_recovery(config_before, gate.file('lan-session-private.json'), first_pid=first_pid,
                                next_pid=next_pid, completed_connections=gate.sequence)
        status = gate.exchange(lan, session, session_pin, ['status'])
        need(status['completed_requests'] == 9 and status['generation'] == 1, 'same nine requests after app restart')
        replayed = []
        for request_id, (byte, size) in zip(ids, reader.PAIRS):
            response = gate.exchange(lan, session, session_pin, ['run', request_id, str(byte), str(size)])
            replayed.append(reader.replay(response, originals[request_id], built['app_raw'],
                                          request_id=request_id, byte_value=byte, size=size))
            retained = gate.exchange(lan, session, session_pin, ['receipt', request_id])
            same, _ = reader.retained(retained, built['app_raw'], request_id=request_id, byte_value=byte, size=size)
            need(same == originals[request_id] == gate.file('request-' + request_id + '.json'),
                 'all exact original receipt bytes persist across restart')
        final_status = gate.exchange(lan, session, session_pin, ['status'])
        need(final_status['completed_requests'] == 9 and final_status['generation'] == 1, 'complete final request denominator')
        reader.state(gate.file('state.json'), built['app_raw'], originals, generation=1)
        final_private = gate.file('lan-session-private.json')
        recovery = reader.session_recovery(config_before, final_private, first_pid=first_pid, next_pid=next_pid,
                                           completed_connections=gate.sequence)
        need(gate.sequence == 41, 'complete fixed 41-connection observation denominator')
        event_raw = gate.file('lan-events-' + session['session'] + '.json')
        exchanges = [reader.document((Path(row['path']) / 'report.json').read_bytes()) for row in gate.report['lan_exchanges']]
        events = reader.lan_events(event_raw, exchanges, discarded_sequence=17, conflict_sequence=20)
        gate.report['checks'].update(replayed=replayed, recovery=recovery,
            server_events=events,
            same_image_generation_selection=True, alternative_image_adoption=False,
            original_native_word_calls=36 + 9 * 4, original_native_children=10, replay_native_calls=0,
            native_word_calls_this_observation=36 + 9 * 4,
            native_children_this_observation=10)
        gate.activity('lan_stop'); gate.latest('lan_stop', 'LAN_STOPPED', reader)
        final_config = reader.document(gate.file('lan-session-private.json'), 8192)
        need(final_config['enabled'] is False and final_config['deadline_elapsed_ns'] == session['deadline_elapsed_ns'],
             'own LAN session closed without resetting original deadline')
        gate.report['checks']['visible_stopped'] = visible_session(gate, reader, session,
            active=False, process_id=next_pid, process_uid=own_uid, package=package)
        final_apk, err, _ = gate.adb('terminal-installed-apk', ['exec-out', 'cat', apk_remote])
        need(err == b'' and final_apk == built['apk'], 'terminal complete APK equality')
        final_elf, err, _ = gate.adb('terminal-installed-elf', ['exec-out', 'run-as', package, 'cat', binary_remote])
        need(err == b'' and final_elf == built['elf'], 'terminal complete ELF equality')
        need(source_admission(root, args.source_manifest, args.source_manifest_sha256)[1] == source,
             'terminal current source closure')
        need(read_file(args.build_archive, 8 << 20)[1] == archive_pin
             and read_file(args.linux_artifact, 2 << 20)[1] == linux_pin, 'terminal original artifact identities')
        need(old.server_identity(args.adb_server_pid, args.adb_server_start) == gate.server
             and read_file(Path(gate.server['executable']), 128 << 20, retain=False)[1] == gate.adb_binary,
             'terminal existing ADB owner and executable')
        gate.remaining()
        gate.report['status'] = 'PASS_CURRENT_DIRECT_ANDROID_FINITE_LAN_APP_RESTART'
        for key in ['physical_android_execution', 'installed_same_apk', 'original_36_cases', 'all_nine_input_sha',
                    'lan_disconnect_same_id_recovered', 'app_restart_same_id_recovered']:
            gate.report['claims'][key] = True
        gate.report['claims']['current_direct_object_emitted'] = True
        gate.report['claims']['bounded_foreground_activity_verified'] = True
        gate.report['claims']['native_three_module_workspace_linked'] = args.native_workspace
    except BaseException as failure:
        if gate is not None:
            unknown = old is not None and isinstance(failure, old.UnknownOutcome)
            gate.report.update(status='UNKNOWN' if unknown else 'FAIL',
                error=type(failure).__name__ + ': ' + str(failure), traceback=traceback.format_exc())
        else:
            (args.output / 'ADMISSION-FAILURE.json').write_bytes(canonical({'status': 'FAIL',
                'error': type(failure).__name__ + ': ' + str(failure), 'traceback': traceback.format_exc()}))
        raise
    finally:
        if gate is not None:
            gate.report['ended_ns'] = time.monotonic_ns(); gate.save()
            print(json.dumps({'status': gate.report['status'], 'report': str(args.output / 'RESULT.json'),
                'claims': gate.report['claims'], 'command_count': len(gate.report['commands']),
                'lan_connection_count': len(gate.report['lan_exchanges'])}, sort_keys=True))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--source-manifest-sha256', required=True)
    parser.add_argument('--build-archive', type=Path, required=True)
    parser.add_argument('--build-archive-sha256', required=True)
    parser.add_argument('--linux-artifact', type=Path, required=True)
    parser.add_argument('--native-workspace', action='store_true')
    parser.add_argument('--package-suffix')
    parser.add_argument('--device-inventory', type=Path, required=True)
    parser.add_argument('--adb-server-pid', type=int, required=True)
    parser.add_argument('--adb-server-start', type=int, required=True)
    parser.add_argument('--episode', required=True)
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args(argv))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
