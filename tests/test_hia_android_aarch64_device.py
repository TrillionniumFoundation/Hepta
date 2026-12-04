"""Pure controls over real APK bytes and explicitly synthetic observation rows.

No test invokes ADB, executes an ELF, opens a socket or certifies a device.
"""
from copy import deepcopy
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
        checked = reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=0, size=0, finite=True)
        self.assertEqual(checked['business_word_calls'], 36)
        with self.assertRaises(ValueError):
            reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=0, size=0)
        c['digest'] = sha256(b'').hexdigest()
        with self.assertRaises(ValueError):
            reader.native_records(raw(c) + raw(o), self.built['image'], byte_value=0, size=0, finite=True)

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


if __name__ == '__main__':
    unittest.main()
