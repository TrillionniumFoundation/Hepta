"""Pure controls over real APK bytes and explicitly synthetic observation rows.

No test invokes ADB, executes an ELF, opens a socket or certifies a device.
"""
from copy import deepcopy
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import time
import types
import unittest
import subprocess
from unittest import mock
from tools import hia_android_aarch64_device_receipts as reader
from tools import qualify_hia_android_aarch64_device as runner

ROOT = Path(__file__).resolve().parents[1]


def raw(value):
    return (json.dumps(value, separators=(',', ':'), sort_keys=True) + '\n').encode()


class DeviceReceiptControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures = ROOT / 'tests/fixtures/hia_android_aarch64'
        cls.archive = (fixtures / 'original-builds-a0fc.zip').read_bytes()
        cls.linux = (fixtures / 'original-linux-7c8.zip').read_bytes()
        cls.built = reader.build_inputs(cls.archive, cls.linux)

    def observations(self, byte=97, size=64, finite=False):
        # These owner/clock/PID records are neutral fixtures, never authentic
        # executions. The payload bytes are the actual original built ELF.
        image = self.built['image']; bias = 0x10000000
        payload = self.built['elf'][image['payload_file_offset']:image['payload_file_offset'] + image['payload_bytes']]
        child = {k: 0 for k in reader.CHILD_INTS}
        child.update(kind='child', machine='aarch64', pid=41, ppid=40, byte=byte, size=size, page_size=16384,
            parent_death_signal=9, payload_bytes=len(payload), payload_address=bias + image['payload_vaddr'],
            entry_address=bias + image['public_entry_vaddrs']['digest'], load_bias=bias,
            payload_vaddr=image['payload_vaddr'], payload_file_offset=image['payload_file_offset'],
            mapping_start=bias + 16384, mapping_end=bias + 81920, mapping_file_offset=0,
            device=7, inode=1234, file_bytes=len(self.built['elf']), mapped_address_space_bytes_before_readback=1 << 20,
            protection='r-xp', readback_before_entry=True, readback_after_entry=True, finite=finite,
            resource_before=[0] * 5, resource_after=[104 if finite else (12 if size else 8)] * 2 + [0, 0, 3],
            cpu_limit_seconds=[2, 2], address_space_limit_bytes=[268435456] * 2, core_limit_bytes=[0, 0],
            payload_before_hex=payload.hex(), payload_after_hex=payload.hex(),
            digest='0' * 64 if finite else sha256(bytes([byte]) * size).hexdigest())
        owner = {k: 0 for k in reader.OWNER_INTS + reader.OWNER_SIGNED}
        owner.update({k: False for k in reader.OWNER_BOOLS})
        owner.update(kind='owner', status='PASS_CHILD', pid=40, child_pid=41, returncode=0,
            wall_limit_ns=3000000000, work_limit_ns=2750000000, cleanup_reserve_ns=250000000,
            started_ns=10000000000, work_deadline_ns=12750000000, overall_deadline_ns=13000000000,
            wall_ns=1000000, group_probe_result=-3, child_reaped=True, observed_echild=True,
            process_group_empty=True, cleanup_complete=True, cleanup_within_deadline=True)
        return child, owner

    def receipt(self, byte=97, size=64, request_id='neutral-0'):
        child, owner = self.observations(byte, size)
        stdout = raw(child) + raw(owner)
        return dict(operation='run', bundle_sha256=sha256(self.built['app_raw']).hexdigest(),
            status='EXECUTED', cached=False, request_id=request_id, version=9, generation=0, byte=byte, size=size,
            digest=child['digest'], child=child, owner=owner, receipt_nonce='0' * 32,
            app_wall_ns=2000000, native_stdout_sha256=sha256(stdout).hexdigest(), native_stdout_utf8=stdout.decode())

    def validate(self, receipt):
        return reader.execution(raw(receipt), self.built['app_raw'], request_id='neutral-0', byte_value=97, size=64)

    def test_actual_original_archive_apk_and_all_131_calls(self):
        self.assertEqual(self.built['binding']['original_cases'], 36)
        self.assertEqual(len(self.built['binding']['inputs']), 9)
        self.assertEqual(self.built['binding']['original_full_members'], 904)
        self.assertEqual(len(self.built['image']['relocations']), 131)
        self.assertEqual(self.built['image']['payload_bytes'], 40472)
        self.assertEqual(sha256(self.built['apk']).hexdigest(), reader.APK_SHA256)

    def test_actual_build_and_linux_tail_mutation_refused(self):
        for which in ('build', 'linux'):
            b = bytearray(self.archive if which == 'build' else self.linux); b[-1] ^= 1
            with self.subTest(which=which), self.assertRaises(ValueError):
                reader.build_inputs(bytes(b) if which == 'build' else self.archive,
                                    bytes(b) if which == 'linux' else self.linux)

    def test_neutral_complete_row_has_original_four_word_scope(self):
        checked = self.validate(self.receipt())
        self.assertEqual(checked['native']['business_word_calls'], 4)
        self.assertFalse(checked['native']['finite'])

    def test_finite_36_is_distinct_from_empty_input_sha(self):
        c, o = self.observations(0, 0, finite=True)
        prefix = self.built['finite_prefix']
        checked = reader.native_records(prefix + raw(c) + raw(o), self.built['image'], byte_value=0, size=0, finite=True)
        self.assertEqual(checked['business_word_calls'], 36)
        with self.assertRaises(ValueError):
            reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=0, size=0)
        c['digest'] = sha256(b'').hexdigest()
        with self.assertRaises(ValueError):
            reader.native_records(prefix + raw(c) + raw(o), self.built['image'], byte_value=0, size=0, finite=True)

    def test_finite_all_37_original_lines_are_required_in_original_order(self):
        c, o = self.observations(0, 0, finite=True); suffix = raw(c) + raw(o)
        prefix = self.built['finite_prefix']; lines = prefix.splitlines(keepends=True)
        self.assertEqual(len(lines), 37)
        self.assertEqual(reader.pin(prefix), reader.FINITE_PREFIX)
        for changed in (b'', b''.join(lines[1:]), b''.join(lines[:-1]),
                        b''.join([lines[1], lines[0], *lines[2:]]), prefix + b'\n',
                        prefix.replace(b'\n', b'\r\n'), prefix + lines[0],
                        prefix.replace(b'resources 104 104', b'resources 105 104')):
            with self.subTest(prefix_sha=sha256(changed).hexdigest()), self.assertRaises(ValueError):
                reader.native_records(changed + suffix, self.built['image'], byte_value=0, size=0, finite=True)
        for index, line in enumerate(lines[:36]):
            fields = line.split(); fields[-1] = str(int(fields[-1]) ^ 1).encode()
            changed = b''.join(lines[:index]) + b' '.join(fields) + b'\n' + b''.join(lines[index + 1:])
            with self.subTest(case=index), self.assertRaises(ValueError):
                reader.native_records(changed + suffix, self.built['image'], byte_value=0, size=0, finite=True)

    def test_ordinary_sha_cannot_accept_finite_lines_or_extra_json(self):
        c, o = self.observations(); ordinary = raw(c) + raw(o)
        for changed in (self.built['finite_prefix'] + ordinary, ordinary + b'{}\n', b'log\n' + ordinary):
            with self.subTest(stdout_sha=sha256(changed).hexdigest()), self.assertRaises(ValueError):
                reader.native_records(changed, self.built['image'], byte_value=97, size=64)

    def test_all_nine_registered_inputs_and_full_sha(self):
        for byte, size in reader.PAIRS:
            receipt = self.receipt(byte, size)
            checked = reader.execution(raw(receipt), self.built['app_raw'], request_id='neutral-0', byte_value=byte, size=size)
            self.assertEqual(checked['digest'], sha256(bytes([byte]) * size).hexdigest())

    def test_boolean_integer_coercion_refused(self):
        for field in ('version', 'generation', 'byte', 'size', 'app_wall_ns'):
            r = self.receipt(); r[field] = True
            with self.subTest(field=field), self.assertRaises(ValueError):self.validate(r)
        for group, fields in [('child', reader.CHILD_INTS), ('owner', reader.OWNER_INTS)]:
            for field in fields:
                c, o = self.observations(); (c if group == 'child' else o)[field] = True
                with self.subTest(group=group, field=field), self.assertRaises(ValueError):
                    reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=97, size=64)

    def test_cleanup_boolean_and_unknown_status_refused(self):
        for field in reader.OWNER_BOOLS:
            c, o = self.observations(); o[field] = int(o[field])
            with self.subTest(field=field), self.assertRaises(ValueError):
                reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=97, size=64)
        for status in ('UNKNOWN', 'FAIL', 'accepted'):
            r = self.receipt(); r['status'] = status
            with self.subTest(status=status), self.assertRaises(ValueError):self.validate(r)

    def test_deadline_cannot_renew_or_exclude_cleanup(self):
        for key, change in [('overall_deadline_ns', 1), ('work_deadline_ns', 1), ('cleanup_reserve_ns', -1),
                            ('wall_limit_ns', 1), ('wall_ns', 3000000001)]:
            c, o = self.observations(); o[key] = change if key == 'wall_ns' else o[key] + change
            with self.subTest(key=key), self.assertRaises(ValueError):
                reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=97, size=64)

    def test_full_loaded_bytes_entry_or_abi_changes_refused(self):
        for field in ('payload_before_hex', 'payload_after_hex', 'entry_address', 'mapping_file_offset', 'file_bytes', 'machine'):
            c, o = self.observations()
            if field.endswith('_hex'):c[field] = ('ff' if c[field][:2] != 'ff' else '00') + c[field][2:]
            elif field == 'machine':c[field] = 'x86_64'
            else:c[field] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=97, size=64)

    def test_counter_reset_leak_wrong_denominator_refused(self):
        for field, value in [('resource_before', [1, 1, 0, 0, 0]), ('resource_after', [12, 11, 1, 0, 3]),
                             ('resource_after', [8, 8, 0, 0, 3]), ('resource_after', [12, 12, 0, 1, 3]),
                             ('resource_after', [12, 12, 0, 0, 0]), ('resource_before', [False] * 5)]:
            c, o = self.observations(); c[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=97, size=64)

    def test_missing_or_extra_native_fields_refused(self):
        c, o = self.observations(); c.pop('resource_after')
        with self.assertRaises(ValueError):reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=97, size=64)
        c, o = self.observations(); o['settled'] = True
        with self.assertRaises(ValueError):reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=97, size=64)

    def test_duplicate_or_incomplete_json_refused(self):
        for data in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{', b'[]'):
            with self.subTest(data=data), self.assertRaises(ValueError):reader.document(data)
        c, o = self.observations()
        for data in (raw(c), raw(c) + raw(o)[:-1], raw(c) + raw(o) + b'{}\n'):
            with self.assertRaises(ValueError):reader.native_records(data, self.built['image'], byte_value=97, size=64)

    def test_retained_bytes_cannot_be_reserialized_or_wrong_id(self):
        original = raw(self.receipt())
        value = dict(operation='receipt', bundle_sha256=sha256(self.built['app_raw']).hexdigest(),
            status='RETAINED_RECEIPT', request_id='neutral-0', receipt_sha256=sha256(original).hexdigest(),
            receipt_bytes=len(original), receipt_utf8=original.decode())
        got, _ = reader.retained(value, self.built['app_raw'], request_id='neutral-0', byte_value=97, size=64)
        self.assertEqual(got, original)
        for field, new in [('receipt_utf8', json.dumps(self.receipt())), ('request_id', 'neutral-other'), ('receipt_bytes', True)]:
            changed = deepcopy(value); changed[field] = new
            with self.subTest(field=field), self.assertRaises(ValueError):
                reader.retained(changed, self.built['app_raw'], request_id='neutral-0', byte_value=97, size=64)

    def test_replay_binds_old_native_receipt_without_new_execution(self):
        original = raw(self.receipt()); r = self.receipt()
        value = {k: r[k] for k in ('operation', 'bundle_sha256', 'request_id', 'digest', 'version')}
        value.update(status='REPLAYED', cached=True, receipt_sha256=sha256(original).hexdigest())
        self.assertFalse(reader.replay(value, original, self.built['app_raw'], request_id='neutral-0', byte_value=97, size=64)['native_reexecuted'])
        for field, new in [('status', 'EXECUTED'), ('cached', 1), ('receipt_sha256', '0' * 64), ('version', True)]:
            changed = deepcopy(value); changed[field] = new
            with self.subTest(field=field), self.assertRaises(ValueError):
                reader.replay(changed, original, self.built['app_raw'], request_id='neutral-0', byte_value=97, size=64)

    def test_pending_or_missing_state_member_refused(self):
        original = raw(self.receipt()); r = self.receipt()
        s = dict(bundle_sha256=sha256(self.built['app_raw']).hexdigest(), version=9, generation=1,
                 requests={'neutral-0': {k: r[k] for k in ('byte', 'size', 'version')} | {'receipt_sha256': sha256(original).hexdigest()}})
        full = raw(s)
        self.assertEqual(reader.state(full, self.built['app_raw'], {'neutral-0': original}, generation=1)['state'], reader.pin(full))
        for change in ('pending', 'missing', 'changed'):
            x = deepcopy(s)
            if change == 'pending':x['pending'] = {'request_id': 'unsettled'}
            if change == 'missing':x['requests'] = {}
            if change == 'changed':x['requests']['neutral-0']['receipt_sha256'] = '0' * 64
            with self.subTest(change=change), self.assertRaises(ValueError):reader.state(raw(x), self.built['app_raw'], {'neutral-0': original}, generation=1)

    def test_restart_retains_key_identity_and_original_absolute_deadline(self):
        before = dict(schema='hepta.hia.android-lan-private.v1', enabled=True, session='0' * 32, key_hex='1' * 64,
            address='192.168.1.2', port=50000, bundle_sha256='2' * 64, boot_count=5,
            started_elapsed_ns=1000000000, deadline_elapsed_ns=601000000000, connections=20, last_sequence=19)
        after = deepcopy(before); after.update(connections=38, last_sequence=37)
        self.assertFalse(reader.session_recovery(raw(before), raw(after), first_pid=12, next_pid=13,
                         completed_connections=38)['device_os_restarted'])
        for field, change in [('key_hex', '3' * 64), ('boot_count', 6), ('deadline_elapsed_ns', 602000000000),
                              ('started_elapsed_ns', 2000000000), ('connections', True)]:
            x = deepcopy(after); x[field] = change
            with self.subTest(field=field), self.assertRaises(ValueError):
                reader.session_recovery(raw(before), raw(x), first_pid=12, next_pid=13, completed_connections=38)
        with self.assertRaises(ValueError):reader.session_recovery(raw(before), raw(after), first_pid=12, next_pid=12, completed_connections=38)

    def test_complete_server_events_do_not_turn_rst_unknown_into_delivery(self):
        exchanges = []; events = []
        for index in range(41):
            status = 'FAIL' if index == 20 else 'EXECUTED'
            x = dict(request={'bytes': 20, 'sha256': str(index).zfill(64)}, actual_local=['192.168.1.1', 40000 + index],
                     actual_peer=['192.168.1.2', 50000], stream_eof_observed=True,
                     response={'result': {'status': status}})
            if index == 17:x.update(business_outcome='UNKNOWN', final_response_bytes_read=0, stream_eof_observed=False)
            e = dict(sequence=index, authenticated=True, request_sha256=x['request']['sha256'], request_bytes=20,
                connection_limit_ns=8000000000, within_connection_deadline=True, elapsed_ns=1000000,
                started_elapsed_ns=1000000000 + index * 1000000, response_delivery_claimed=False,
                peer_address='192.168.1.1', peer_port=40000 + index, local_address='192.168.1.2', local_port=50000,
                accepted_bytes_written=300, final_bytes_written=400, result_status=status)
            exchanges.append(x); events.append(e)
        encoded = (json.dumps(events) + '\n').encode()
        self.assertEqual(reader.lan_events(encoded, exchanges, discarded_sequence=17, conflict_sequence=20)['connections'], 41)
        for field, value in [('authenticated', 1), ('elapsed_ns', 8000000001), ('peer_port', 40001),
                             ('response_delivery_claimed', True), ('sequence', True)]:
            changed = deepcopy(events); changed[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                reader.lan_events(json.dumps(changed).encode(), exchanges, discarded_sequence=17, conflict_sequence=20)
        for count in (40, 42):
            with self.assertRaises(ValueError):
                reader.lan_events(json.dumps((events + events)[:count]).encode(), exchanges, discarded_sequence=17, conflict_sequence=20)
        changed = deepcopy(exchanges); changed[17]['business_outcome'] = 'PASS'
        with self.assertRaises(ValueError):reader.lan_events(encoded, changed, discarded_sequence=17, conflict_sequence=20)


class RunnerBoundaryControls(unittest.TestCase):
    def make_sources(self, directory):
        root = Path(directory) / 'source'; root.mkdir(); (root / 'tools').mkdir()
        files = {}
        for name in runner.SOURCE_PATHS:
            data = (ROOT / name).read_bytes(); p = root / name; p.write_bytes(data); p.chmod(0o644)
            _, metadata = runner.read_file(p, 1 << 20)
            files[name] = {k: metadata[k] for k in ('bytes', 'sha256', 'git_blob', 'mode')}
        manifest = {'schema': 'hepta.hia.android-aarch64-device-source.v1', 'apk_product_source': reader.PRODUCT, 'files': files}
        path = Path(directory) / 'MANIFEST.json'; data = raw(manifest); path.write_bytes(data)
        return root, path, sha256(data).hexdigest()

    def test_complete_source_bytes_modes_and_real_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            root, manifest, digest = self.make_sources(directory)
            first, texts = runner.source_inputs(root, manifest, digest)
            self.assertEqual(set(texts), set(runner.SOURCE_PATHS))
            p = root / runner.SOURCE_PATHS[2]; same = p.read_bytes(); new = p.with_suffix('.new'); new.write_bytes(same); new.chmod(0o644); new.replace(p)
            second, _ = runner.source_inputs(root, manifest, digest)
            self.assertNotEqual(first, second)  # Whole caller terminal equality rejects even same-byte replacement.
            p.write_bytes(same + b'\n')
            with self.assertRaises(ValueError):runner.source_inputs(root, manifest, digest)

    def test_source_missing_symlink_wrong_mode_and_typed_manifest_refused(self):
        for change in ('missing', 'symlink', 'mode', 'bool'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                root, manifest, digest = self.make_sources(directory); p = root / runner.SOURCE_PATHS[2]
                if change == 'missing':p.unlink()
                elif change == 'symlink':
                    target = Path(directory) / 'target'; p.rename(target); p.symlink_to(target)
                elif change == 'mode':p.chmod(0o600)
                else:
                    data = json.loads(manifest.read_bytes()); data['files'][runner.SOURCE_PATHS[2]]['mode'] = True
                    manifest.write_bytes(raw(data)); digest = sha256(manifest.read_bytes()).hexdigest()
                with self.assertRaises((ValueError, OSError)):runner.source_inputs(root, manifest, digest)

    def test_original_deadline_refuses_before_any_exchange(self):
        gate = runner.Gate.__new__(runner.Gate); gate.deadline = time.monotonic_ns() - 1
        lan = types.SimpleNamespace(exchange=mock.Mock(side_effect=AssertionError('must not dispatch')))
        with self.assertRaises(runner.UnknownOutcome):gate.exchange(lan, {}, {}, ['status'])
        lan.exchange.assert_not_called()
        gate.deadline = time.monotonic_ns() + 9000000000
        with self.assertRaises(ValueError):gate.exchange(lan, {}, {}, ['status'])
        lan.exchange.assert_not_called()

    def test_transport_unknown_is_never_conflict_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            gate = runner.Gate.__new__(runner.Gate); gate.output = Path(directory); gate.deadline = time.monotonic_ns() + 20000000000
            gate.sequence = 0; gate.report = {'lan_exchanges': []}; gate.save = lambda: None
            def exchange(_session, _pin, _sequence, _command, output, **_kwargs):
                output.mkdir(parents=True); value = {'status': 'FAIL', 'error': 'timeout', 'stream_eof_observed': False}
                (output / 'report.json').write_bytes(raw(value)); return value
            lan = types.SimpleNamespace(exchange=exchange)
            with self.assertRaises(runner.UnknownOutcome):gate.exchange(lan, {}, {}, ['status'])
            with self.assertRaises(ValueError):gate.exchange(lan, {}, {}, ['run', 'neutral', '1', '0'], known_conflict=True)
            self.assertEqual(len(gate.report['lan_exchanges']), 2)

    def test_only_complete_known_old_id_conflict_matches(self):
        with tempfile.TemporaryDirectory() as directory:
            gate = runner.Gate.__new__(runner.Gate); gate.output = Path(directory); gate.deadline = time.monotonic_ns() + 20000000000
            gate.sequence = 0; gate.report = {'lan_exchanges': []}; gate.save = lambda: None
            def exchange(_session, _pin, _sequence, _command, output, **_kwargs):
                output.mkdir(parents=True); value = {'status': 'FAIL', 'stream_eof_observed': True,
                    'response': {'phase': 'RESULT', 'result': {'status': 'FAIL', 'error': 'IOException: old request conflict'}}}
                (output / 'report.json').write_bytes(raw(value)); return value
            value = gate.exchange(types.SimpleNamespace(exchange=exchange), {}, {}, ['run', 'neutral', '1', '0'], known_conflict=True)
            self.assertEqual(value['status'], 'FAIL')

    def test_second_cleanup_exception_cannot_get_another_three_seconds(self):
        # Fake direct child only: no ADB process, signal, device or socket.
        with tempfile.TemporaryDirectory() as directory:
            gate = runner.Gate.__new__(runner.Gate); gate.output = Path(directory)
            gate.deadline = 700000000000; gate.server_pid = 123456; gate.server_start = 1
            gate.server = {}; gate.serial = 'neutral'; gate.report = {'commands': []}
            clock = [100000000000]; waits = []
            process = mock.Mock(pid=345678, returncode=None)
            process.poll.return_value = None
            def wait(*, timeout):
                waits.append(timeout); clock[0] += int(timeout * 1000000000)
                raise subprocess.TimeoutExpired('neutral', timeout)
            process.wait.side_effect = wait
            with mock.patch.object(runner, 'server_identity', return_value={}), \
                 mock.patch.object(runner.subprocess, 'Popen', return_value=process), \
                 mock.patch.object(runner.time, 'monotonic_ns', side_effect=lambda: clock[0]), \
                 mock.patch.object(runner.os, 'killpg'):
                with self.assertRaises(runner.UnknownOutcome):gate.adb('neutral', ['unused'])
            self.assertEqual(waits, [15.0, 3.0])
            result = gate.report['commands'][0]
            self.assertEqual(result['cleanup_started_ns'], 115000000000)
            self.assertEqual(result['cleanup_deadline_ns'], 118000000000)
            self.assertEqual(result['ended_ns'], 118000000000)
            self.assertFalse(result['terminal_echild'])
            self.assertTrue(result['timed_out'])

    def test_cleanup_remaining_never_resets_after_partial_failure(self):
        process = mock.Mock(); process.wait.side_effect = subprocess.TimeoutExpired('neutral', 2)
        with mock.patch.object(runner.time, 'monotonic_ns', side_effect=[1000000000, 2500000000, 3000000000]):
            with self.assertRaises(subprocess.TimeoutExpired):runner.wait_cleanup(process, 3000000000)
            with self.assertRaises(subprocess.TimeoutExpired):runner.wait_cleanup(process, 3000000000)
            with self.assertRaises(subprocess.TimeoutExpired):runner.wait_cleanup(process, 3000000000)
        self.assertEqual(process.wait.call_args_list, [mock.call(timeout=2.0), mock.call(timeout=0.5)])


class RetainedInstallationControls(unittest.TestCase):
    """Neutral complete file fixtures; fixed real pins are mocked only here.

    These tests never create a device or installation claim. The production
    constants accept only the already observed original failed installation.
    """
    make_sources = RunnerBoundaryControls.make_sources

    def fixture(self, directory, change=None, owner_change=None, request_change=None):
        base = Path(directory); source, manifest, source_sha = self.make_sources(directory)
        output = base / 'qualification'; output.mkdir(); (output / 'commands').mkdir()
        owner = base / 'owner'; owner.mkdir()
        built = {'apk': b'neutral APK bytes, never installed', 'binding': {'fixture': 'no qualification'}}
        (output / 'exact-original.apk').write_bytes(built['apk'])
        args = types.SimpleNamespace(retained_installation=output, retained_installation_owner=owner,
            episode='neutral-not-executed', adb_server_pid=123456, adb_server_start=345,
            device_inventory=base / 'private-inventory.json', build_archive=base / 'build.zip',
            linux_artifact=base / 'linux.zip')
        claims = {'physical_android_execution': False, 'installed_same_apk': False}
        gate = types.SimpleNamespace(server={'fixture': 'existing server'}, adb_binary={'fixture': 'complete binary'},
            serial='neutral', report={'claims': claims, 'device': {'fixture': 'physical metadata'}})
        inventory_pin = {'fixture': 'same inventory'}; artifacts = {'fixture': 'same full archives'}
        old_source, _ = runner.source_inputs(source, manifest, source_sha)
        previous = dict(schema='hepta.hia.android-aarch64-device-observation.v1', status='FAIL',
            error='ValueError: installed package path', lan_exchanges=[], checks={}, claims=deepcopy(claims),
            entry_ns=100, ended_ns=5000, original_deadline_ns=100 + runner.WORK_NS,
            original_work_ns=runner.WORK_NS, cleanup_ns=runner.CLEANUP_NS,
            adb_server=deepcopy(gate.server), adb_binary=deepcopy(gate.adb_binary),
            device_inventory=deepcopy(inventory_pin), device=deepcopy(gate.report['device']),
            input_files=deepcopy(artifacts), build_binding=deepcopy(built['binding']), source=old_source, commands=[])
        prefix = ['/proc/123456/exe', '-H', 'localhost', '-P', '5037']; selected = prefix + ['-s', 'neutral']
        argvs = [prefix + ['devices', '-l']]
        for prop in ('ro.product.cpu.abi', 'ro.product.model', 'ro.product.device', 'ro.build.version.sdk', 'ro.kernel.qemu'):
            argvs.append(selected + ['exec-out', 'getprop', prop])
        argvs += [selected + ['exec-out', 'getenforce'], selected + ['exec-out', 'pm', 'path', runner.PACKAGE],
                  selected + ['install', str(output / 'exact-original.apk')], selected + ['exec-out', 'pm', 'path', runner.PACKAGE]]
        path = b'package:/data/app/~~neutral_0==/org.hepta.directarm64.v9-neutral_1==/base.apk\n'
        stdout = [b'neutral inventory\n', b'arm64-v8a\n', b'neutral\n', b'leap\n', b'36\n', b'\n',
                  b'Enforcing\n', b'', b'Performing Streamed Install\nSuccess\n', path]
        for index, (label, argv, data) in enumerate(zip(runner.INSTALL_LABELS, argvs, stdout)):
            folder = output / 'commands' / f'{index:03}-{label}'; folder.mkdir()
            (folder / 'stdout').write_bytes(data); (folder / 'stderr').write_bytes(b'')
            start = 200 + index * 100; seconds = 60 if index == 8 else 15
            record = dict(argv=argv, cwd=str(output), started_ns=start, ended_ns=start + 10,
                deadline_ns=start + seconds * 1000000000, elapsed_ns=10, max_seconds=seconds,
                cleanup_seconds=3, mutation=index == 8, client_fork_limit=0, returncode=0, pid=1000 + index,
                timed_out=False, terminal_echild=True, process_group_empty=True, error=None,
                cleanup_started_ns=None, cleanup_deadline_ns=None,
                stdout=runner.read_file(folder / 'stdout', 8192)[1], stderr=runner.read_file(folder / 'stderr', 8192)[1])
            previous['commands'].append(record)
        if change:change(previous)
        for index, (label, record) in enumerate(zip(runner.INSTALL_LABELS, previous['commands'])):
            folder = output / 'commands' / f'{index:03}-{label}'
            (folder / 'INTENT.json').write_bytes(raw({k: record[k] for k in runner.INTENT_FIELDS}))
            (folder / 'RESULT.json').write_bytes(raw(record))
        (output / 'RESULT.json').write_bytes(raw(previous))
        request = dict(job_id='neutral-never-run', launch_nonce='neutral', cwd=str(source),
            args=['-I', '-B', '-c', 'never executed', '--output', str(output), '--episode', args.episode,
                  '--adb-server-pid', str(args.adb_server_pid), '--adb-server-start', str(args.adb_server_start),
                  '--device-inventory', str(args.device_inventory), '--build-archive', str(args.build_archive),
                  '--linux-artifact', str(args.linux_artifact), '--source-manifest', str(manifest),
                  '--source-manifest-sha256', source_sha])
        if request_change:request_change(request)
        public = dict(status='FAIL', claims=claims, command_count=10, lan_connection_count=0,
                      report=str(output / 'RESULT.json'))
        outer_stdout = raw(public); outer_stderr = b'neutral old refusal, not an execution\n'
        ended = dict(job_id='neutral-never-run', launch_nonce='neutral', exit_code=1, cancelled=False, timed_out=False,
                     output_complete=True, output_durable=True,
                     log_bytes={s: {'seen': len(data), 'stored': len(data)} for s, data in [('stdout', outer_stdout), ('stderr', outer_stderr)]},
                     log_errors={'stdout': None, 'stderr': None}, log_synced={'stdout': True, 'stderr': True},
                     log_truncated={'stdout': False, 'stderr': False})
        if owner_change:owner_change(ended)
        started = dict(job_id='neutral-never-run', launch_nonce='neutral')
        owner_rows = {'request.json': raw(request), 'owner-intent.json': raw(started), 'started.json': raw(started),
            'child.json': raw({'fixture': 'not started'}), 'launch.json': raw({'fixture': 'not launched'}),
            'exit.json': raw(ended), 'exit.witness.json': raw(dict(job_id='neutral-never-run', launch_nonce='neutral',
                exit_sha256=sha256(raw(ended)).hexdigest())), 'stdout.log': outer_stdout, 'stderr.log': outer_stderr}
        for name, data in owner_rows.items():(owner / name).write_bytes(data)
        return dict(args=args, gate=gate, built=built, inventory_pin=inventory_pin, artifact_pins=artifacts,
                    result_pin=runner.pin(raw(previous)), owner_pins={n: (len(d), sha256(d).hexdigest()) for n, d in owner_rows.items()})

    def admit(self, fixture):
        # Neutral source controls explicitly substitute their own file pins;
        # they do not pass the fixed original production admission contract.
        with mock.patch.object(runner, 'RETAINED_INSTALL_RESULT', fixture['result_pin']), \
             mock.patch.object(runner, 'RETAINED_OWNER_FILES', fixture['owner_pins']), \
             mock.patch.object(runner.subprocess, 'Popen', side_effect=AssertionError('zero dispatch')):
            return runner.retained_installation(**{k: fixture[k] for k in ('args', 'gate', 'built', 'inventory_pin', 'artifact_pins')})

    def test_exact_two_android_components_with_tilde(self):
        original = b'package:/data/app/~~aB_-0123==/org.hepta.directarm64.v9-cD_-4567==/base.apk\n'
        apk, elf = runner.installed_package_paths(original)
        self.assertEqual(apk, original[8:-1].decode())
        self.assertEqual(elf, apk[:-8] + 'lib/arm64/libhia_sha_v9.so')

    def test_path_traversal_shell_control_wrong_package_and_extra_components_refused(self):
        good = b'package:/data/app/~~abc==/org.hepta.directarm64.v9-def==/base.apk\n'
        values = [good.replace(b'~~abc==', x) for x in (b'..', b'.', b'~~../x', b'~~a;id', b'~~a$(id)', b'~~a b', b'~~a\x00', b'~~a\r')]
        values += [good.replace(b'/base.apk', b'/extra/base.apk'), good.replace(b'org.hepta.directarm64.v9', b'other.app'),
                   good[:-1], good + good, good.replace(b'/data/app/', b'/data/local/tmp/'), good.decode(), True]
        for value in values:
            with self.subTest(value=value), self.assertRaises(ValueError):runner.installed_package_paths(value)

    def test_neutral_full_prefix_repeats_exactly_without_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = self.fixture(directory); first = self.admit(fixture); second = self.admit(fixture)
            self.assertEqual(first, second)
            self.assertEqual(len(first['files']), 56)
            self.assertEqual(len(first['directories']), 12)
            self.assertFalse(first['installation_reissued'])
            self.assertFalse(first['prior_business_execution'])

    def test_neutral_records_do_not_satisfy_fixed_real_pins(self):
        with tempfile.TemporaryDirectory() as directory:
            f = self.fixture(directory)
            with self.assertRaisesRegex(ValueError, 'fixed complete'):
                runner.retained_installation(**{k: f[k] for k in ('args', 'gate', 'built', 'inventory_pin', 'artifact_pins')})

    def test_unknown_or_unclosed_original_owner_cannot_continue(self):
        cases = [('exit_code', 0), ('exit_code', True), ('timed_out', True), ('cancelled', True),
                 ('output_complete', False), ('output_durable', False)]
        for key, value in cases:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as directory:
                f = self.fixture(directory, owner_change=lambda r, k=key, v=value: r.update({k: v}))
                with self.assertRaises(ValueError):self.admit(f)

    def test_missing_or_changed_original_owner_is_refused(self):
        for mode in ('missing', 'changed'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                f = self.fixture(directory); path = f['args'].retained_installation_owner / 'exit.witness.json'
                if mode == 'missing':path.unlink()
                else:path.write_bytes(path.read_bytes() + b'\n')
                with self.assertRaises((ValueError, OSError)):self.admit(f)

    def test_unknown_command_or_changed_original_budget_is_refused(self):
        changes = [('terminal_echild', False), ('process_group_empty', False), ('timed_out', True),
                   ('returncode', True), ('max_seconds', 61), ('client_fork_limit', 1), ('mutation', False)]
        for key, value in changes:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as directory:
                f = self.fixture(directory, change=lambda r, k=key, v=value: r['commands'][8].update({k: v}))
                with self.assertRaises(ValueError):self.admit(f)

    def test_changed_stream_bytes_or_same_byte_replacement_is_refused(self):
        for mode in ('byte', 'replace', 'symlink'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                f = self.fixture(directory); path = f['args'].retained_installation / 'commands/008-install-original-apk/stdout'
                if mode == 'byte':path.write_bytes(path.read_bytes() + b'!')
                else:
                    replacement = Path(directory) / 'changed'; replacement.write_bytes(path.read_bytes())
                    if mode == 'replace':replacement.replace(path)
                    else:path.unlink(); path.symlink_to(replacement)
                with self.assertRaises((ValueError, OSError)):self.admit(f)

    def test_source_replacement_and_unrecorded_command_are_refused(self):
        for mode in ('source', 'extra'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                f = self.fixture(directory)
                if mode == 'source':
                    path = Path(directory) / 'source' / runner.SOURCE_PATHS[0]
                    replacement = Path(directory) / 'replacement'; replacement.write_bytes(path.read_bytes()); replacement.chmod(0o644); replacement.replace(path)
                else:(f['args'].retained_installation / 'commands/010-unrecorded').mkdir()
                with self.assertRaises(ValueError):self.admit(f)

    def test_other_failure_or_previously_started_business_cannot_continue(self):
        changes = [lambda r: r.update(status='UNKNOWN'), lambda r: r.update(error='ValueError: another error'),
                   lambda r: r.update(lan_exchanges=[{'fixture': 'already started'}]),
                   lambda r: r.update(checks={'finite': {'fixture': 'already executed'}}),
                   lambda r: r.update(ended_ns=r['original_deadline_ns'] + 1)]
        for index, change in enumerate(changes):
            with self.subTest(index=index), tempfile.TemporaryDirectory() as directory:
                f = self.fixture(directory, change=change)
                with self.assertRaises(ValueError):self.admit(f)

    def test_wrong_device_artifact_or_original_episode_is_refused(self):
        for mode in ('device', 'artifact', 'episode'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                f = self.fixture(directory)
                if mode == 'device':f['gate'].serial = 'other'
                elif mode == 'artifact':f['artifact_pins'] = {'fixture': 'other artifact'}
                else:f['args'].episode = 'other-episode'
                with self.assertRaises(ValueError):self.admit(f)


class ContinuationTerminalWiringControls(unittest.TestCase):
    def actual_source_statements(self, continuation):
        # Execute the actual installation-binding assignment/then branch, the
        # original LAN receipt assignment, and the actual final comparison.
        # All device-producing statements are excluded; this is wiring only.
        tree = ast.parse(Path(runner.__file__).read_bytes())
        run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
        body = next(n.body for n in run.body if isinstance(n, ast.Try))
        initial = next(n for n in body if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)
                       and n.value.value is None and n.targets[0].id.startswith('retained'))
        name = initial.targets[0].id
        capture = next(n for n in body if isinstance(n, ast.If) and isinstance(n.test, ast.Compare)
                       and isinstance(n.test.left, ast.Attribute) and n.test.left.attr == 'retained_installation')
        lan = next(n for n in ast.walk(run) if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                   and n.targets[0].id == 'retained' and isinstance(n.value, ast.Call)
                   and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == 'exchange')
        terminal = [n for n in body if isinstance(n, ast.If) and isinstance(n.test, ast.Compare)
                    and isinstance(n.test.left, ast.Name) and n.test.left.id == name][-1]
        statements = ast.Module(body=[deepcopy(initial),
            ast.If(test=deepcopy(capture.test), body=deepcopy(capture.body), orelse=[]),
            deepcopy(lan), deepcopy(terminal)], type_ignores=[])
        bound = {'fixture': 'installation prefix only'}; response = {'fixture': 'later LAN original receipt'}
        reader_call = mock.Mock(return_value=bound)
        gate = types.SimpleNamespace(report={'input_files': {}}, save=lambda: None,
                                     exchange=mock.Mock(return_value=response))
        namespace = dict(args=types.SimpleNamespace(retained_installation=Path('/neutral') if continuation else None),
            gate=gate, built={}, serial_pin={}, retained_installation=reader_call, need=runner.need,
            lan=None, session=None, session_pin=None, request_id='neutral')
        exec(compile(ast.fix_missing_locations(statements), '<actual-source-wiring-only>', 'exec'), namespace)
        self.assertEqual(reader_call.call_count, 2 if continuation else 0)
        self.assertEqual(gate.exchange.call_count, 1)
        self.assertEqual(namespace['retained'], response)
        if continuation:self.assertEqual(namespace[name], bound)

    def test_default_final_selection_is_not_changed_by_lan_receipt(self):
        self.actual_source_statements(False)

    def test_continuation_final_selection_keeps_original_installation(self):
        self.actual_source_statements(True)


class RetainedFiniteControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        DeviceReceiptControls.setUpClass.__func__(cls)

    def fixture(self, directory, *, change=None, owner_change=None):
        # Real ordinary files and full original APK bytes, but explicitly
        # synthetic ownership records. No fixture satisfies the fixed pins.
        top = Path(directory); output = top / 'finite-prefix'; output.mkdir()
        (output / 'commands').mkdir(); owner = top / 'owner'; owner.mkdir()
        source, manifest, source_sha = RunnerBoundaryControls().make_sources(directory)
        old_source, _ = runner.source_inputs(source, manifest, source_sha)
        args = types.SimpleNamespace(retained_finite=output, retained_finite_owner=owner,
            retained_installation=top / 'original-installation',
            retained_installation_owner=top / 'original-installation-owner', episode='neutral',
            adb_server_pid=123456, adb_server_start=222, device_inventory=top / 'inventory.json',
            build_archive=top / 'build.zip', linux_artifact=top / 'linux.zip')
        path = b'package:/data/app/~~neutral_0==/org.hepta.directarm64.v9-neutral_1==/base.apk\n'
        apk, elf = runner.installed_package_paths(path)
        installation = {'installed_path_stdout_hex': path.hex(), 'fixture': 'synthetic prior source control'}
        claims = {'physical_android_execution': False, 'installed_same_apk': False}
        gate = types.SimpleNamespace(serial='neutral', server={'fixture': 'ADB identity'},
            adb_binary={'fixture': 'ADB bytes'}, report={'claims': claims, 'device': {'fixture': 'device'},
            'installed': {'apk_path': apk, 'elf_path': elf, 'apk': reader.pin(self.built['apk']),
                          'elf': reader.pin(self.built['elf'])}})
        inventory_pin = {'fixture': 'same original inventory'}; artifacts = {'fixture': 'same original archives'}
        previous = dict(schema='hepta.hia.android-aarch64-device-observation.v1', status='FAIL',
            error='ValueError: Android device readback: exact child and owner records',
            lan_exchanges=[], checks={}, claims=deepcopy(claims),
            entry_ns=100, ended_ns=5000, original_deadline_ns=100 + runner.WORK_NS,
            original_work_ns=runner.WORK_NS, cleanup_ns=runner.CLEANUP_NS,
            adb_server=deepcopy(gate.server), adb_binary=deepcopy(gate.adb_binary),
            device_inventory=deepcopy(inventory_pin), device=deepcopy(gate.report['device']),
            input_files=deepcopy(artifacts), build_binding=deepcopy(self.built['binding']),
            installed=deepcopy(gate.report['installed']), retained_installation=deepcopy(installation),
            source=old_source, commands=[])
        prefix = ['/proc/123456/exe', '-H', 'localhost', '-P', '5037']; selected = prefix + ['-s', 'neutral']
        argvs = [prefix + ['devices', '-l']]
        for prop in ('ro.product.cpu.abi', 'ro.product.model', 'ro.product.device', 'ro.build.version.sdk', 'ro.kernel.qemu'):
            argvs.append(selected + ['exec-out', 'getprop', prop])
        argvs += [selected + ['exec-out', 'getenforce'], selected + ['exec-out', 'pm', 'path', runner.PACKAGE],
            selected + ['exec-out', 'cat', apk], selected + ['exec-out', 'run-as', runner.PACKAGE, 'cat', elf],
            selected + ['exec-out', 'run-as', runner.PACKAGE, elf, '--finite']]
        child, native_owner = DeviceReceiptControls.observations(self, 0, 0, finite=True)
        finite = self.built['finite_prefix'] + raw(child) + raw(native_owner)
        stdout = [b'neutral inventory\n', b'arm64-v8a\n', b'neutral\n', b'leap\n', b'36\n', b'\n',
                  b'Enforcing\n', path, self.built['apk'], self.built['elf'], finite]
        for index, (label, argv, data) in enumerate(zip(runner.FINITE_LABELS, argvs, stdout)):
            folder = output / 'commands' / f'{index:03}-{label}'; folder.mkdir()
            (folder / 'stdout').write_bytes(data); (folder / 'stderr').write_bytes(b'')
            start = 200 + index * 100
            previous['commands'].append(dict(argv=argv, cwd=str(output), started_ns=start, ended_ns=start + 10,
                deadline_ns=start + 15000000000, elapsed_ns=10, max_seconds=15, cleanup_seconds=3,
                mutation=index == 10, client_fork_limit=0, returncode=0, pid=1000 + index,
                timed_out=False, terminal_echild=True, process_group_empty=True, error=None,
                cleanup_started_ns=None, cleanup_deadline_ns=None,
                stdout=runner.read_file(folder / 'stdout', 2 << 20)[1], stderr=runner.read_file(folder / 'stderr', 2 << 20)[1]))
        if change:change(previous)
        for index, (label, record) in enumerate(zip(runner.FINITE_LABELS, previous['commands'])):
            folder = output / 'commands' / f'{index:03}-{label}'
            (folder / 'INTENT.json').write_bytes(raw({k: record[k] for k in runner.INTENT_FIELDS}))
            (folder / 'RESULT.json').write_bytes(raw(record))
        (output / 'RESULT.json').write_bytes(raw(previous))
        request = dict(job_id='neutral-never-executed', launch_nonce='neutral', cwd=str(source), args=[
            '--output', str(output), '--episode', args.episode, '--adb-server-pid', str(args.adb_server_pid),
            '--adb-server-start', str(args.adb_server_start), '--device-inventory', str(args.device_inventory),
            '--build-archive', str(args.build_archive), '--linux-artifact', str(args.linux_artifact),
            '--source-manifest', str(manifest), '--source-manifest-sha256', source_sha,
            '--retained-installation', str(args.retained_installation),
            '--retained-installation-owner', str(args.retained_installation_owner)])
        out = raw(dict(status='FAIL', claims=claims, command_count=11, lan_connection_count=0, report=str(output / 'RESULT.json')))
        err = b'neutral old framing refusal, not a native execution\n'
        ended = dict(job_id=request['job_id'], launch_nonce='neutral', exit_code=1, cancelled=False, timed_out=False,
            output_complete=True, output_durable=True, log_errors={'stdout': None, 'stderr': None},
            log_synced={'stdout': True, 'stderr': True}, log_truncated={'stdout': False, 'stderr': False},
            log_bytes={s: {'seen': len(b), 'stored': len(b)} for s, b in [('stdout', out), ('stderr', err)]})
        if owner_change:owner_change(ended)
        started = dict(job_id=request['job_id'], launch_nonce='neutral')
        owners = {'request.json': raw(request), 'owner-intent.json': raw(started), 'started.json': raw(started),
            'child.json': raw({'fixture': 'never started'}), 'launch.json': raw({'fixture': 'never launched'}),
            'exit.json': raw(ended), 'exit.witness.json': raw(dict(job_id=request['job_id'], launch_nonce='neutral',
                exit_sha256=sha256(raw(ended)).hexdigest())), 'stdout.log': out, 'stderr.log': err}
        for name, data in owners.items():(owner / name).write_bytes(data)
        return dict(args=args, gate=gate, built=self.built, reader=reader, installation=installation,
            inventory_pin=inventory_pin, artifact_pins=artifacts, result_pin=runner.pin(raw(previous)),
            owner_pins={n: (len(d), sha256(d).hexdigest()) for n, d in owners.items()})

    def admit(self, f):
        with mock.patch.object(runner, 'RETAINED_FINITE_RESULT', f['result_pin']), \
             mock.patch.object(runner, 'RETAINED_FINITE_OWNER_FILES', f['owner_pins']), \
             mock.patch.object(runner.subprocess, 'Popen', side_effect=AssertionError('zero dispatch')):
            return runner.retained_finite(**{k: f[k] for k in ('args', 'gate', 'built', 'reader',
                'installation', 'inventory_pin', 'artifact_pins')})

    def test_complete_neutral_prefix_is_repeatable_without_finite_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            f = self.fixture(d); first = self.admit(f); self.assertEqual(first, self.admit(f))
            self.assertEqual(len(first['files']), 59); self.assertEqual(len(first['directories']), 13)
            self.assertFalse(first['finite_reexecuted']); self.assertTrue(first['original_failure_preserved'])
            self.assertEqual(first['finite']['business_word_calls'], 36)

    def test_neutral_files_never_satisfy_fixed_original_production_pins(self):
        with tempfile.TemporaryDirectory() as d:
            f = self.fixture(d)
            with self.assertRaises(ValueError):
                runner.retained_finite(**{k: f[k] for k in ('args', 'gate', 'built', 'reader',
                    'installation', 'inventory_pin', 'artifact_pins')})

    def test_unknown_other_failure_or_lan_started_prefix_is_refused(self):
        changes = [lambda r: r.update(status='UNKNOWN'), lambda r: r.update(error='other failure'),
            lambda r: r.update(checks={'finite': {}}), lambda r: r.update(lan_exchanges=[{}]),
            lambda r: r.update(ended_ns=r['original_deadline_ns'] + 1)]
        for change in changes:
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError):self.admit(self.fixture(d, change=change))

    def test_original_owner_or_finite_command_unknown_cannot_continue(self):
        for field, value in [('exit_code', True), ('exit_code', 0), ('timed_out', True),
                             ('output_complete', False), ('output_durable', False)]:
            with self.subTest(owner_field=field), tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError):
                    self.admit(self.fixture(d, owner_change=lambda r, k=field, v=value: r.update({k: v})))
        for field, value in [('returncode', True), ('terminal_echild', False), ('process_group_empty', False),
                             ('timed_out', True), ('max_seconds', 16), ('mutation', False), ('client_fork_limit', 1)]:
            with self.subTest(command_field=field), tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError):
                    self.admit(self.fixture(d, change=lambda r, k=field, v=value: r['commands'][10].update({k: v})))

    def test_full_finite_stream_and_physical_replacement_are_refused(self):
        for mode in ('byte', 'replace', 'missing', 'symlink'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                f = self.fixture(d); p = f['args'].retained_finite / 'commands/010-original-36-finite-cases/stdout'
                if mode == 'byte':p.write_bytes(p.read_bytes()[:-1] + b'!')
                elif mode == 'missing':p.unlink()
                else:
                    new = Path(d) / 'substitute'; new.write_bytes(p.read_bytes())
                    if mode == 'replace':new.replace(p)
                    else:p.unlink(); p.symlink_to(new)
                with self.assertRaises((ValueError, OSError)):self.admit(f)

    def test_different_installation_or_device_or_package_is_refused(self):
        for mode in ('installation', 'device', 'apk', 'episode', 'extra'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                f = self.fixture(d)
                if mode == 'installation':f['installation'] = {**f['installation'], 'changed': True}
                elif mode == 'device':f['gate'].serial = 'different'
                elif mode == 'apk':f['gate'].report['installed']['apk']['sha256'] = '0' * 64
                elif mode == 'episode':f['args'].episode = 'different'
                else:(f['args'].retained_finite / 'commands/011-unrecorded').mkdir()
                with self.assertRaises(ValueError):self.admit(f)

    def actual_wiring(self, continuation):
        tree = ast.parse(Path(runner.__file__).read_bytes())
        run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
        body = next(n.body for n in run.body if isinstance(n, ast.Try))
        initial = next(n for n in body if isinstance(n, ast.Assign)
                       and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'retained_finite_receipt')
        branch = next(n for n in body if isinstance(n, ast.If) and isinstance(n.test, ast.Compare)
                      and isinstance(n.test.left, ast.Attribute) and n.test.left.attr == 'retained_finite')
        terminal = next(n for n in body if isinstance(n, ast.If) and isinstance(n.test, ast.Compare)
                        and isinstance(n.test.left, ast.Name) and n.test.left.id == 'retained_finite_receipt')
        bound = {'finite': {'fixture': 'retained exact result'}}; checker = mock.Mock(return_value=bound)
        native = mock.Mock(return_value={'fixture': 'new finite result'})
        gate = types.SimpleNamespace(report={'checks': {}, 'input_files': {}}, save=lambda: None,
            adb=mock.Mock(return_value=(b'new native stdout', b'', {})))
        namespace = dict(args=types.SimpleNamespace(retained_finite=Path('/neutral') if continuation else None),
            gate=gate, built={'image': {}}, reader=types.SimpleNamespace(native_records=native),
            retained_finite=checker, retained_installation_receipt={}, serial_pin={}, need=runner.need,
            binary_remote='/neutral/elf', PACKAGE=runner.PACKAGE)
        module = ast.Module(body=deepcopy([initial, branch, terminal]), type_ignores=[])
        exec(compile(ast.fix_missing_locations(module), '<actual-finite-wiring-only>', 'exec'), namespace)
        self.assertEqual(gate.adb.call_count, 0 if continuation else 1)
        self.assertEqual(native.call_count, 0 if continuation else 1)
        self.assertEqual(checker.call_count, 2 if continuation else 0)

    def test_retained_finite_actual_branch_never_dispatches_again(self):
        self.actual_wiring(True)

    def test_fresh_finite_actual_branch_dispatches_once(self):
        self.actual_wiring(False)


class RetainedActivityControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        DeviceReceiptControls.setUpClass.__func__(cls)

    def fixture(self, directory, *, old_change=None, effect_change=None, latest_change=None,
                old_owner_change=None, effect_owner_change=None):
        # Full ordinary file relationships with explicitly synthetic owner
        # records. These cannot satisfy the immutable real production pins.
        f = RetainedFiniteControls.fixture(self, directory)
        args = f['args']; root = args.retained_finite; owner = args.retained_finite_owner
        old = reader.document((root / 'RESULT.json').read_bytes())
        last = root / 'commands/010-original-36-finite-cases'
        finite_raw = (last / 'stdout').read_bytes()
        checked = reader.native_records(finite_raw, self.built['image'], byte_value=0, size=0, finite=True)
        finite = {'fixture': 'closed neutral finite source control', 'finite': checked}
        last.rename(root / 'commands/010-activity-status'); last = root / 'commands/010-activity-status'
        (last / 'stdout').write_bytes(b'')
        (last / 'stderr').write_bytes(b"terminate called after throwing an instance of 'std::system_error'\n  what():  Resource temporarily unavailable\n")
        prefix = ['/proc/123456/exe', '-H', 'localhost', '-P', '5037']; selected = prefix + ['-s', 'neutral']
        old['commands'][10].update(argv=selected + ['shell', 'am', 'start', '-W', '-n', runner.PACKAGE + '/.MainActivity',
            '--es', 'operation', 'status'], returncode=-6,
            stdout=runner.read_file(last / 'stdout', 2 << 20)[1], stderr=runner.read_file(last / 'stderr', 2 << 20)[1])
        old.update(status='UNKNOWN', error='UnknownOutcome: original mutating ADB result unconfirmed: activity-status',
                   checks={'finite': checked}, retained_finite=deepcopy(finite))
        if old_change:old_change(old)
        for i, (name, record) in enumerate(zip(runner.ACTIVITY_LABELS, old['commands'])):
            p = root / 'commands' / f'{i:03}-{name}'
            (p / 'INTENT.json').write_bytes(raw({k: record[k] for k in runner.INTENT_FIELDS}))
            (p / 'RESULT.json').write_bytes(raw(record))
        (root / 'RESULT.json').write_bytes(raw(old))
        args.retained_activity = root; args.retained_activity_owner = owner
        args.retained_finite = Path(directory) / 'completed-finite'; args.retained_finite_owner = Path(directory) / 'completed-finite-owner'
        request = reader.document((owner / 'request.json').read_bytes())
        request['args'] += ['--retained-finite', str(args.retained_finite), '--retained-finite-owner', str(args.retained_finite_owner)]

        def write_owner(folder, req, outer, code, change):
            started = dict(job_id=req['job_id'], launch_nonce=req['launch_nonce'])
            out = raw(outer); err = b'neutral original failure\n' if code else b''
            ended = dict(job_id=req['job_id'], launch_nonce=req['launch_nonce'], exit_code=code, cancelled=False,
                timed_out=False, output_complete=True, output_durable=True,
                log_errors={'stdout':None,'stderr':None}, log_synced={'stdout':True,'stderr':True},
                log_truncated={'stdout':False,'stderr':False},
                log_bytes={s:{'seen':len(b),'stored':len(b)} for s,b in [('stdout',out),('stderr',err)]})
            if change:change(ended)
            rows={'request.json':raw(req),'owner-intent.json':raw(started),'started.json':raw(started),
                'child.json':raw({'fixture':'never started'}),'launch.json':raw({'fixture':'never launched'}),
                'exit.json':raw(ended),'exit.witness.json':raw(dict(job_id=req['job_id'],launch_nonce=req['launch_nonce'],
                    exit_sha256=sha256(raw(ended)).hexdigest())),'stdout.log':out,'stderr.log':err}
            for name,data in rows.items():(folder/name).write_bytes(data)
            return {n:(len(d),sha256(d).hexdigest()) for n,d in rows.items()}
        owner_pins = write_owner(owner,request,dict(status='UNKNOWN',claims=old['claims'],command_count=11,
            lan_connection_count=0,report=str(root/'RESULT.json')),1,old_owner_change)
        effect_root=Path(directory)/'effect';effect_root.mkdir();(effect_root/'commands').mkdir()
        effect_owner=Path(directory)/'effect-owner';effect_owner.mkdir()
        args.activity_effect=effect_root;args.activity_effect_owner=effect_owner
        latest=dict(operation='status',status='READY',bundle_sha256=sha256(self.built['app_raw']).hexdigest(),
            version=9,generation=0,completed_requests=0)
        if latest_change:latest_change(latest)
        state=dict(bundle_sha256=sha256(self.built['app_raw']).hexdigest(),version=9,generation=0,requests={})
        data=[b'neutral version\n',b'333\n',raw(latest),raw(state),b'cat: files/lan-session.json: No such file or directory\n',
            b'cat: files/lan-session-private.json: No such file or directory\n']
        argvs=[prefix+['version'],selected+['exec-out','pidof',runner.PACKAGE]]
        argvs += [selected+['exec-out','run-as',runner.PACKAGE,'cat','files/'+n] for n in
            ('latest.json','state.json','lan-session.json','lan-session-private.json')]
        effect=dict(schema='hepta.android.original-activity-effect-readback.v1',scope='read_only_original_effect_no_business_replay',
            status='PASS_READ_ONLY_EFFECT_CAPTURE',entry_ns=6000,ended_ns=9000,original_work_ns=12000000000,
            original_deadline_ns=6000+12000000000,cleanup_ns=runner.CLEANUP_NS,original_unknown_job=request['job_id'],
            original_unknown_report=runner.read_file(root/'RESULT.json',2<<20)[1],prior_original_deadline_ns=old['original_deadline_ns'],
            source_before=deepcopy(old['source']),adb_server=deepcopy(f['gate'].server),adb_binary=deepcopy(f['gate'].adb_binary),
            claims=deepcopy(old['claims']),checks={},lan_exchanges=[],mutation_calls=0,finite_calls=0,lan_calls=0,commands=[])
        for i,(name,argv,out) in enumerate(zip(runner.EFFECT_LABELS,argvs,data)):
            p=effect_root/'commands'/f'{i:03}-{name}';p.mkdir();(p/'stdout').write_bytes(out);(p/'stderr').write_bytes(b'')
            start=6100+i*100
            effect['commands'].append(dict(argv=argv,cwd=str(effect_root),started_ns=start,ended_ns=start+10,
                deadline_ns=start+3000000000,elapsed_ns=10,max_seconds=3,cleanup_seconds=3,mutation=False,client_fork_limit=0,
                returncode=0,pid=2000+i,timed_out=False,terminal_echild=True,process_group_empty=True,error=None,
                cleanup_started_ns=None,cleanup_deadline_ns=None,stdout=runner.read_file(p/'stdout',2<<20)[1],
                stderr=runner.read_file(p/'stderr',2<<20)[1]))
        if effect_change:effect_change(effect)
        for i,(name,record) in enumerate(zip(runner.EFFECT_LABELS,effect['commands'])):
            p=effect_root/'commands'/f'{i:03}-{name}'
            (p/'INTENT.json').write_bytes(raw({k:record[k] for k in runner.INTENT_FIELDS}));(p/'RESULT.json').write_bytes(raw(record))
        encoded=raw(effect);(effect_root/'RESULT.json').write_bytes(encoded)
        effect_pins=write_owner(effect_owner,dict(job_id='neutral-read-only',launch_nonce='neutral-effect',args=['neutral-not-executed']),
            dict(status=effect['status'],commands=6,mutations=0,report_bytes=len(encoded),report_sha256=sha256(encoded).hexdigest()),
            0,effect_owner_change)
        f.update(finite=finite,activity_pin=runner.pin(raw(old)),activity_owner_pins=owner_pins,
                 effect_pin=runner.pin(encoded),effect_owner_pins=effect_pins)
        return f

    def admit(self,f):
        with mock.patch.object(runner,'RETAINED_ACTIVITY_RESULT',f['activity_pin']), \
             mock.patch.object(runner,'RETAINED_ACTIVITY_OWNER_FILES',f['activity_owner_pins']), \
             mock.patch.object(runner,'ACTIVITY_EFFECT_RESULT',f['effect_pin']), \
             mock.patch.object(runner,'ACTIVITY_EFFECT_OWNER_FILES',f['effect_owner_pins']), \
             mock.patch.object(runner.subprocess,'Popen',side_effect=AssertionError('zero device dispatch')):
            return runner.retained_activity(**{k:f[k] for k in ('args','gate','built','reader','installation','finite','inventory_pin','artifact_pins')})

    def test_neutral_complete_effect_retains_unknown_without_business_or_new_deadline(self):
        with tempfile.TemporaryDirectory() as d:
            f=self.fixture(d);r=self.admit(f);self.assertEqual(r,self.admit(f))
            self.assertTrue(r['original_unknown_preserved']);self.assertFalse(r['activity_reissued'])
            self.assertTrue(r['lan_session_previously_absent']);self.assertGreater(len(r['files']),80)
            self.assertEqual(r['original_deadline_ns'],100+runner.WORK_NS)
            self.assertEqual(r['observed_pid_stdout_hex'],b'333\n'.hex())

    def test_neutral_activity_never_satisfies_fixed_production_pins(self):
        with tempfile.TemporaryDirectory() as d:
            f=self.fixture(d)
            with self.assertRaises(ValueError):runner.retained_activity(**{k:f[k] for k in
                ('args','gate','built','reader','installation','finite','inventory_pin','artifact_pins')})

    def test_wrong_unknown_or_started_lan_or_changed_finite_is_refused(self):
        for change in (lambda r:r.update(status='PASS'),lambda r:r.update(error='different unknown'),
                       lambda r:r.update(lan_exchanges=[{}]),lambda r:r.update(checks={}),
                       lambda r:r.update(retained_finite={}),lambda r:r.update(original_deadline_ns=runner.WORK_NS)):
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError):self.admit(self.fixture(d,old_change=change))

    def test_original_and_effect_owner_must_both_be_terminal_not_boolean_success(self):
        for which,fields in [('old_owner_change',[('exit_code',0),('exit_code',True),('output_durable',False)]),
                             ('effect_owner_change',[('exit_code',False),('timed_out',True),('output_complete',False)])]:
            for field,value in fields:
                with self.subTest(which=which,field=field),tempfile.TemporaryDirectory() as d:
                    with self.assertRaises(ValueError):self.admit(self.fixture(d,**{which:lambda r,k=field,v=value:r.update({k:v})}))

    def test_effect_clock_source_identity_and_zero_mutation_are_strict(self):
        changes=[lambda r:r.update(original_unknown_job='other'),lambda r:r.update(original_unknown_report={}),
            lambda r:r.update(source_before={}),lambda r:r.update(prior_original_deadline_ns=1),
            lambda r:r.update(original_work_ns=12000000000.0),lambda r:r.update(mutation_calls=False),
            lambda r:r.update(lan_calls=1),lambda r:r.update(finite_calls=1),
            lambda r:r.update(ended_ns=r['original_deadline_ns']+1)]
        for change in changes:
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError):self.admit(self.fixture(d,effect_change=change))

    def test_effect_ready_is_not_unknown_pending_or_boolean_generation(self):
        for field,value in [('status','UNKNOWN'),('operation','lan_start'),('generation',False),
                            ('completed_requests',1),('completed_requests',False),('bundle_sha256','0'*64)]:
            with self.subTest(field=field),tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError):self.admit(self.fixture(d,latest_change=lambda r,k=field,v=value:r.update({k:v})))

    def test_effect_command_cannot_hide_shell_thread_mutation_or_incomplete_cleanup(self):
        for field,value in [('returncode',False),('returncode',-6),('mutation',True),('client_fork_limit',1),
                            ('terminal_echild',False),('process_group_empty',False),('max_seconds',4),('elapsed_ns',10.0)]:
            with self.subTest(field=field),tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError):self.admit(self.fixture(d,effect_change=
                    lambda r,k=field,v=value:r['commands'][1].update({k:v})))

    def test_effect_full_bytes_inode_missing_and_extra_directory_members_are_refused(self):
        for mode in ('byte','inode','missing','symlink','extra'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as d:
                f=self.fixture(d);p=f['args'].activity_effect/'commands/002-original-effect-latest.json/stdout'
                if mode=='byte':p.write_bytes(p.read_bytes()+b' ')
                elif mode=='missing':p.unlink()
                elif mode=='extra':(p.parent/'unrecorded').write_bytes(b'')
                else:
                    q=Path(d)/'same';q.write_bytes(p.read_bytes())
                    if mode=='inode':q.replace(p)
                    else:p.unlink();p.symlink_to(q)
                with self.assertRaises((ValueError,OSError)):self.admit(f)

    def wiring(self,continuation):
        tree=ast.parse(Path(runner.__file__).read_bytes());run=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run')
        body=next(n.body for n in run.body if isinstance(n,ast.Try))
        initial=next(n for n in body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
                     and n.targets[0].id=='retained_activity_receipt')
        branch=next(n for n in body if isinstance(n,ast.If) and isinstance(n.test,ast.Compare)
                    and isinstance(n.test.left,ast.Attribute) and n.test.left.attr=='retained_activity')
        terminal=next(n for n in body if isinstance(n,ast.If) and isinstance(n.test,ast.Compare)
                      and isinstance(n.test.left,ast.Name) and n.test.left.id=='retained_activity_receipt')
        retained={'fixture':'closed prior READY'};readback=mock.Mock(return_value=retained)
        current=mock.Mock(return_value={'fixture':'current readonly READY'})
        gate=types.SimpleNamespace(report={'input_files':{}},save=lambda:None,activity=mock.Mock(),latest=mock.Mock(return_value=({},b'')))
        ns=dict(args=types.SimpleNamespace(retained_activity=Path('/neutral') if continuation else None),
            gate=gate,built={},reader=object(),retained_installation_receipt={},retained_finite_receipt={},serial_pin={},
            retained_activity=readback,current_retained_activity=current,need=runner.need)
        exec(compile(ast.fix_missing_locations(ast.Module(body=deepcopy([initial,branch,terminal]),type_ignores=[])),
                     '<actual startup branch>', 'exec'),ns)
        self.assertEqual(gate.activity.call_count,0 if continuation else 1)
        self.assertEqual(readback.call_count,2 if continuation else 0)
        self.assertEqual(current.call_count,1 if continuation else 0)

    def test_retained_startup_actual_wiring_never_reissues_activity(self):self.wiring(True)
    def test_fresh_startup_actual_wiring_issues_exactly_one_activity(self):self.wiring(False)

    def test_current_ready_requires_same_pid_full_state_and_both_session_absences(self):
        retained={'observed_pid_stdout_hex':b'333\n'.hex(),'latest_stdout_hex':b'{}\n'.hex(),'state_stdout_hex':b'{"neutral":true}\n'.hex()}
        for mode in ('good','pid','latest','state','session'):
            with self.subTest(mode=mode):
                def adb(label,argv,**kw):
                    if label=='retained-ready-pid':return (b'444\n' if mode=='pid' else b'333\n',b'',{})
                    name=argv[-1]
                    return (b'{}\n' if mode=='session' else ('cat: '+name+': No such file or directory\n').encode(),b'',{})
                gate=types.SimpleNamespace(adb=mock.Mock(side_effect=adb),file=lambda name:
                    (b'{"changed":1}\n' if mode==name.split('.')[0] else bytes.fromhex(retained[name.split('.')[0]+'_stdout_hex'])))
                if mode=='good':self.assertEqual(runner.current_retained_activity(gate,retained,reader),{})
                else:
                    with self.assertRaises(ValueError):runner.current_retained_activity(gate,retained,reader)
                for call in gate.adb.call_args_list:
                    self.assertEqual(call.args[1][0],'exec-out');self.assertFalse(call.kwargs.get('mutation',False))

    def test_activity_and_stop_use_exec_out_without_relaxing_client_limits(self):
        fake=types.SimpleNamespace(adb=mock.Mock())
        runner.Gate.activity(fake,'lan_start',['--ei','port','0'])
        self.assertEqual(fake.adb.call_args.args[1][:3],['exec-out','am','start'])
        self.assertTrue(fake.adb.call_args.kwargs['mutation'])
        with mock.patch.object(runner.resource,'setrlimit') as limits:
            runner.client_limits()
        self.assertIn(mock.call(runner.resource.RLIMIT_NPROC,(0,0)),limits.call_args_list)
        self.assertEqual(limits.call_count,4)
        tree=ast.parse(Path(runner.__file__).read_bytes())
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and n.args and isinstance(n.args[0],ast.Constant)
               and n.args[0].value=='stop-own-app']
        self.assertEqual(len(calls),1)
        ns={'gate':fake,'PACKAGE':runner.PACKAGE}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.Expr(value=deepcopy(calls[0]))],type_ignores=[])),
                     '<actual stop argv>','exec'),ns)
        self.assertEqual(fake.adb.call_args.args[1],['exec-out','am','force-stop',runner.PACKAGE])


if __name__ == '__main__':
    unittest.main()
