"""Finite A64 encoding ownership controls, without executing A64 target code.

Source controls execute the independent Core VM. Native controls require an
explicit matching cold or development selection and execute the actual Linux
x86-64 HIA encoder. Retained hosted encoding is forbidden during native object
production. Container/byte equality is not a machine-refinement proof.
"""
from __future__ import annotations

from collections import Counter
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

from hepta import hia_arm64_encoding_native as bridge
from hepta import hia_arm64_scalar as retained
from hepta import hia_android_arm64_scalar as retained_android
from hepta import hia_arm64_scalar_native as candidate
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View

DEVELOPMENT = 'HEPTA_HIA_ARM64_ENCODING_DEVELOPMENT_SELECTION'
COLD = 'HEPTA_HIA_ARM64_ENCODING_COLD_REPORT'
EVIDENCE = 'HEPTA_HIA_ARM64_ENCODING_FIXTURE_EVIDENCE'
TARGETS = ('arm64-apple-macos13', 'aarch64-linux-android')
U64_MAX = (1 << 64) - 1


def command_cases():
    rows = [('prologue', {'value': value}) for value in (0, 16, 560)]
    rows += [('move', {'destination': reg, 'left': 29})
             for reg in (0, 1, 2, 3, 4, 5, 9, 10, 16, 29)]
    rows += [('constant', {'destination': 9, 'value': value}) for value in
             (0, 255, 1 << 32, 1 << 63, 0x1122334455667788, U64_MAX)]
    rows += [('normalize', {'destination': 29, 'width': width}) for width in (8, 32, 64)]
    rows += [('load', {'destination': 0, 'value': 8}),
             ('load', {'destination': 16, 'value': 560}),
             ('store', {'left': 9, 'value': 8}),
             ('store', {'left': 29, 'value': 560})]
    rows += [(name, {'destination': 9, 'left': 29, 'right': 5}) for name in ('add', 'sub', 'mul')]
    return rows + [('epilogue', {})]


def retained_bytes(command, operands):
    """Existing independently maintained hosted owner, used before forbidding it."""
    code = retained._ScalarA64()
    d, left, right = (operands.get(key, 0) for key in ('destination', 'left', 'right'))
    value = operands.get('value', 0)
    if command == 'prologue':
        code.word(0xa9bf7bfd)
        code.word(0x910003fd)
        if value:
            code.word(0xd10003ff | (value << 10))
    elif command == 'move':
        code.move(d, left)
    elif command == 'constant':
        code.constant(d, value)
    elif command == 'normalize':
        code.normalize(d, 'u' + str(operands['width']))
    elif command == 'load':
        code.load(d, value)
    elif command == 'store':
        code.store(value, left)
    elif command in ('add', 'sub', 'mul'):
        opcode = {'add': 0xab000000, 'sub': 0xeb000000, 'mul': 0x9b007c00}[command]
        code.word(opcode | (right << 16) | (left << 5) | d)
    elif command == 'epilogue':
        code.word(0x910003bf)
        code.word(0xa8c17bfd)
        code.word(0xd65f03c0)
    else:
        raise AssertionError('test reference does not accept an unknown command')
    return bytes(code.data)


def packet_words(command, **operands):
    return [bridge.MAGIC, bridge.COMMAND_IDS[command],
            *(operands.get(key, 0) for key in ('destination', 'left', 'right', 'value', 'width')), 0]


def forbid_retained():
    stack = ExitStack()
    for module, name in [(retained, '_ScalarA64'), (retained, '_lower_checked_scalar_a64'),
                         (retained_android, '_lower_checked_scalar_a64'),
                         (retained, 'emit_macos_arm64_scalar_object'),
                         (retained_android, 'emit_android_arm64_scalar_object')]:
        stack.enter_context(patch.object(module, name,
            side_effect=AssertionError('retained A64 byte owner entered: ' + name)))
    return stack


def hosted_object(program, target):
    if target == TARGETS[0]:
        return retained.emit_macos_arm64_scalar_object(program)
    return retained_android.emit_android_arm64_scalar_object(program)


class Arm64EncodingSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(bridge.SOURCE.read_bytes())
        cls.function = cls.program.as_dict()['functions'][0]

    def vm_packet(self, packet, *, output_size=40, workspace_size=8):
        owners = [_Owner(-1, bytearray(packet)), _Owner(-2, bytearray(b'\xa5' * output_size)),
                  _Owner(-3, bytearray(b'\x5a' * workspace_size))]
        machine = _Machine(self.program, 4_000_000, 16 << 20, None, 128)
        status = machine.invoke(self.function, [_View(owners[0], False),
            _View(owners[1], True), _View(owners[2], True)])[0]
        self.assertEqual(bytes(owners[0].data), packet)
        resources = machine.resources()
        self.assertEqual(resources['live_owners'], 0)
        self.assertEqual(resources['live_local_loans'], 0)
        return status, bytes(owners[1].data), bytes(owners[2].data)

    def test_generated_source_and_all_ten_commands_through_independent_Core_VM(self):
        from tools.generate_hia_arm64_encoding import document
        self.assertEqual(render_assembly(document()).encode(), bridge.SOURCE.read_bytes())
        self.assertEqual(bridge.MAGIC, int.from_bytes(b'HIAA6401', 'little'))
        self.assertEqual(set(name for name, _ in command_cases()), set(bridge.COMMANDS))
        for command, operands in command_cases():
            with self.subTest(command=command, operands=operands):
                expected = retained_bytes(command, operands)
                packet = struct.pack('<8Q', *packet_words(command, **operands))
                status, output, cursor = self.vm_packet(packet)
                self.assertEqual(status, 0)
                self.assertEqual(output, struct.pack('<Q', len(expected)) + expected + b'\xa5' * (32 - len(expected)))
                self.assertEqual(cursor, struct.pack('<Q', 8 + len(expected)))
                self.assertLessEqual(len(expected), 16)

    def test_bridge_accepts_actual_VM_zero_length_and_constant_zero(self):
        def entry(source, size, output, output_size, workspace, workspace_size):
            status, data, cursor = self.vm_packet(ctypes.string_at(source, size),
                output_size=output_size, workspace_size=workspace_size)
            ctypes.memmove(output, data, len(data))
            ctypes.memmove(workspace, cursor, len(cursor))
            return status
        owner = bridge.NativeArm64Encoding.__new__(bridge.NativeArm64Encoding)
        owner._entry = entry
        self.assertEqual(owner.encode('normalize', destination=29, width=64), b'')
        self.assertEqual(owner.encode('constant', destination=9, value=0), bytes.fromhex('090080d2'))
        with self.assertRaisesRegex(ValueError, 'closed profile'):
            owner.encode('store', left=16, value=8)

    def test_full_u64_bad_packets_refuse_without_any_output_or_cursor_write(self):
        rows = []
        def bad(label, command, index, replacement, **operands):
            words = packet_words(command, **operands)
            words[index] = replacement
            rows.append((label, struct.pack('<8Q', *words)))
        bad('magic', 'epilogue', 0, bridge.MAGIC ^ (1 << 63))
        for command in (0, 11, (1 << 32) + 1, U64_MAX):
            bad('command-' + str(command), 'epilogue', 1, command)
        for value in (6, 8, 11, 28, 30, 31, 32, 1 << 32, U64_MAX):
            bad('destination-' + str(value), 'move', 2, value, left=29)
            bad('left-' + str(value), 'move', 3, value, destination=9)
        for value in (1, 8, 15, 561, 576, 1 << 32, U64_MAX):
            bad('frame-' + str(value), 'prologue', 5, value)
        for value in (0, 1, 7, 9, 559, 568, (1 << 32) + 8, U64_MAX):
            bad('load-slot-' + str(value), 'load', 5, value, destination=9)
            bad('store-slot-' + str(value), 'store', 5, value, left=9)
        for value in (0, 1, 7, 16, 31, 63, 65, (1 << 32) + 8, U64_MAX):
            bad('width-' + str(value), 'normalize', 6, value, destination=9)
        bad('store-scratch-alias', 'store', 3, 16, value=8)
        unused = {'prologue': (2, 3, 4, 6, 7), 'move': (4, 5, 6, 7),
                  'constant': (3, 4, 6, 7), 'normalize': (3, 4, 5, 7),
                  'load': (3, 4, 6, 7), 'store': (2, 4, 6, 7),
                  'add': (5, 6, 7), 'sub': (5, 6, 7), 'mul': (5, 6, 7),
                  'epilogue': (2, 3, 4, 5, 6, 7)}
        valid = {name: operands for name, operands in command_cases()}
        for command, indices in unused.items():
            for index in indices:
                bad(command + '-unused-' + str(index), command, index, 1 << 63, **valid[command])
        for label, packet in rows:
            with self.subTest(case=label):
                status, output, cursor = self.vm_packet(packet)
                self.assertEqual(status, 0xfffffffd)
                self.assertEqual(output, b'\xa5' * 40)
                self.assertEqual(cursor, b'\x5a' * 8)

    def test_wrong_packet_and_capacity_lengths_refuse_before_effects(self):
        good = struct.pack('<8Q', *packet_words('epilogue'))
        rows = [(good[:-1], 40, 8), (good + b'\0', 40, 8), (b'', 40, 8),
                (good, 39, 8), (good, 41, 8), (good, 0, 8),
                (good, 40, 7), (good, 40, 9), (good, 40, 0)]
        for packet, out_size, cursor_size in rows:
            with self.subTest(lengths=(len(packet), out_size, cursor_size)):
                status, output, cursor = self.vm_packet(packet, output_size=out_size, workspace_size=cursor_size)
                self.assertEqual(status, 0xfffffffd)
                self.assertEqual(output, b'\xa5' * out_size)
                self.assertEqual(cursor, b'\x5a' * cursor_size)

    def test_bridge_rejects_foreign_types_and_raw_words_before_image_entry(self):
        owner = bridge.NativeArm64Encoding.__new__(bridge.NativeArm64Encoding)
        owner._entry = Mock(side_effect=AssertionError('invalid typed arguments entered image'))
        for command in (None, False, 1, 'word', 'raw', 'unknown'):
            with self.subTest(command=command), self.assertRaises(ValueError):
                owner.encode(command)
        for key in ('destination', 'left', 'right', 'value', 'width'):
            for value in (None, True, False, 1.0, '1', -1, 1 << 64):
                with self.subTest(operand=key, value=value), self.assertRaises(ValueError):
                    owner.encode('move', **{key: value})
        self.assertFalse(hasattr(owner, 'word'))
        owner._entry.assert_not_called()

    def test_bridge_rejects_malformed_command_lengths_and_sentinels(self):
        # Faulty replies test only the bridge; they do not qualify native code.
        def broken_entry(length, *, cursor_delta=0, suffix=False, status=0):
            def entry(source, size, output, output_size, workspace, workspace_size):
                data = bytearray(b'\xa5' * output_size)
                struct.pack_into('<Q', data, 0, length)
                data[8:8 + length] = b'\0' * length
                if suffix:
                    data[-1] ^= 1
                ctypes.memmove(output, bytes(data), output_size)
                ctypes.memmove(workspace, struct.pack('<Q', 8 + length + cursor_delta), 8)
                return status
            return entry
        rows = [('move', {'destination': 9, 'left': 0}, 0),
                ('move', {'destination': 9, 'left': 0}, 8),
                ('prologue', {'value': 0}, 4), ('prologue', {'value': 16}, 8),
                ('normalize', {'destination': 9, 'width': 8}, 4),
                ('normalize', {'destination': 9, 'width': 64}, 4),
                ('load', {'destination': 9, 'value': 8}, 4),
                ('store', {'left': 9, 'value': 8}, 4),
                ('constant', {'destination': 9, 'value': 0}, 0),
                ('constant', {'destination': 9, 'value': 0}, 20),
                ('epilogue', {}, 0), ('epilogue', {}, 16)]
        rows += [(name, {'destination': 9, 'left': 9, 'right': 10}, 8)
                 for name in ('add', 'sub', 'mul')]
        for command, operands, length in rows:
            with self.subTest(command=command, length=length):
                owner = bridge.NativeArm64Encoding.__new__(bridge.NativeArm64Encoding)
                owner._entry = broken_entry(length)
                with self.assertRaises(RuntimeError):
                    owner.encode(command, **operands)
        for options in ({'cursor_delta': 4}, {'suffix': True}, {'status': bridge.ABI_REFUSAL}):
            with self.subTest(malformed=options):
                owner = bridge.NativeArm64Encoding.__new__(bridge.NativeArm64Encoding)
                owner._entry = broken_entry(4, **options)
                with self.assertRaises(RuntimeError):
                    owner.encode('move', destination=9, left=0)

    def test_cold_admission_precedes_any_build_output(self):
        from tools.build_hia_arm64_encoding import build
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            compiler, cold = directory / 'compiler', directory / 'cold.json'
            compiler.write_bytes(b'explicitly-unqualified')
            cold.write_text('{"status":"DEVELOPMENT_ONLY"}')
            with self.assertRaisesRegex(ValueError, 'completed matching native cold'):
                build(directory / 'new-parent' / 'image', compiler, cold)
            self.assertFalse((directory / 'new-parent').exists())

    def test_finite_profile_and_ambient_selections_refuse_before_native_owner(self):
        from tests.test_hia_arm64_scalar import scalar_document
        for document in (scalar_document(count=7), scalar_document(operations=65)):
            program = verify_program(document)
            with patch.object(candidate, 'Arm64EncodingSelection',
                    side_effect=AssertionError('out-of-profile Core entered native owner')):
                with self.assertRaises(candidate.Arm64NativeEncodingRejected):
                    candidate.emit_arm64_scalar_object_with_native_encoding(program, target=TARGETS[0],
                        encoding_manifest='/unopened', encoding_manifest_sha256='0' * 64)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / 'refused.o'
            with patch.dict(os.environ, {'HEPTA_HIA_CORE_ADMISSION_MANIFEST': '/selected/not-cleared'}):
                with patch.object(candidate, 'verify_program', side_effect=AssertionError('ambient selection was bypassed')):
                    with self.assertRaisesRegex(candidate.Arm64NativeEncodingRejected, 'native helper'):
                        candidate.build_arm64_scalar_object_with_native_encoding(scalar_document(), output,
                            target=TARGETS[0], encoding_manifest='/unopened', encoding_manifest_sha256='0' * 64)
                self.assertEqual(os.environ['HEPTA_HIA_CORE_ADMISSION_MANIFEST'], '/selected/not-cleared')
            self.assertFalse(output.exists())

    def test_discovery_keeps_host_target_and_component_boundaries_explicit(self):
        for target in TARGETS:
            profile = candidate.arm64_scalar_native_encoding_profile(target)
            self.assertEqual(profile['host'], 'linux-x86_64-lp64')
            self.assertEqual(profile['target'], target)
            self.assertEqual(profile['instruction_encoding_owner'], 'HIA')
            self.assertEqual(profile['object_container_owner'], 'hosted-python')
            self.assertEqual(profile['kind'], 'object')
            for key in ('whole_backend_self_hosted', 'arm_hosted_compiler', 'mcp_producer_available',
                        'backend_refinement_proved', 'target_execution_established', 'whole_native_delivery_qualified'):
                self.assertFalse(profile[key])
        for target in ('aarch64-linux-android21', 'arm64-apple-ios16', 'x86_64-linux-gnu', None):
            with self.subTest(target=target), self.assertRaises(candidate.Arm64NativeEncodingRejected):
                candidate.arm64_scalar_native_encoding_profile(target)


class Arm64EncodingNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        development, cold = os.environ.get(DEVELOPMENT), os.environ.get(COLD)
        if development and cold:
            raise AssertionError('development image cannot override a requested cold report')
        if not development and not cold:
            raise unittest.SkipTest('requires explicit current cold report or development selection')
        retained._require_hosted_selection()
        evidence = os.environ.get(EVIDENCE)
        if evidence:
            cls.folder = Path(evidence).resolve()
            cls.folder.mkdir(parents=True, exist_ok=False)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix='hia-arm64-encoding-native-')
            cls.addClassCleanup(cls.temporary.cleanup)
            cls.folder = Path(cls.temporary.name)
        if cold:
            from tools.build_hia_arm64_encoding import build
            report = json.loads(Path(cold).read_bytes())
            nested = json.loads(Path(report['nested_report']).read_bytes())
            compiler = Path(nested['generations'][-1]['produced_image'])
            cls.manifest = build(cls.folder / 'qualified', compiler, Path(cold))
            cls.scope = 'MATCHING_SOURCE_COLD_BUILD'
        else:
            cls.manifest = Path(development).resolve(strict=True)
            cls.scope = 'EXPLICIT_DEVELOPMENT_ONLY'
        cls.manifest_sha256 = sha256(cls.manifest.read_bytes()).hexdigest()
        cls.native = bridge.installed_arm64_encoding(str(cls.manifest))
        if type(cls.native) is not bridge.NativeArm64Encoding:
            raise AssertionError('selected image has the wrong native owner type')
        cls.selection = bridge.Arm64EncodingSelection(str(cls.manifest), cls.manifest_sha256)
        cls.write_record('selection.json', {'scope': cls.scope, 'identity': dict(cls.selection.identity),
            'target_native_calls': 0, 'host_native_image': 'linux-x86_64-lp64',
            'whole_backend_self_hosted': False, 'arm_machine_refinement_proved': False})

    @classmethod
    def write_record(cls, name, value):
        (cls.folder / name).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')

    def options(self, target):
        return {'target': target, 'encoding_manifest': str(self.manifest),
                'encoding_manifest_sha256': self.manifest_sha256}

    def test_actual_installed_image_owns_all_ten_commands(self):
        self.assertIsInstance(self.native._entry, ctypes._CFuncPtr)
        expected = [(name, operands, retained_bytes(name, operands)) for name, operands in command_cases()]
        observations = []
        with forbid_retained():
            for name, operands, wanted in expected:
                with self.subTest(command=name, operands=operands):
                    actual = self.native.encode(name, **operands)
                    observations.append({'command': name, 'operands': operands,
                        'actual_hex': actual.hex(), 'expected_hex': wanted.hex()})
                    self.write_record('native-command-observations.json',
                        {'scope': self.scope, 'observations': observations, 'target_native_calls': 0})
                    self.assertEqual(actual, wanted)
        self.assertEqual({row['command'] for row in observations}, set(bridge.COMMANDS))
        self.assertEqual(self.native.admitted_source_sha256, sha256(bridge.SOURCE.read_bytes()).hexdigest())
        self.assertEqual(self.native.image_sha256, dict(self.selection.identity)['image_sha256'])
        # Real compiled-image refusals, distinct from the VM and source-only
        # malformed-reply controls. Each pointer names a complete private buffer.
        refused = [
            ('magic', 'epilogue', {}, 0, bridge.MAGIC ^ (1 << 63)),
            ('command-high-word', 'epilogue', {}, 1, (1 << 32) + 1),
            ('register-high-word', 'move', {'left': 29}, 2, 1 << 32),
            ('frame', 'prologue', {}, 5, 561),
            ('unaligned-slot', 'load', {'destination': 9}, 5, 9),
            ('store-address-scratch', 'store', {'value': 8}, 3, 16),
            ('width-high-word', 'normalize', {'destination': 9}, 6, (1 << 32) + 8),
            ('unused', 'add', {'destination': 9, 'left': 9, 'right': 10}, 5, 1),
            ('reserved', 'epilogue', {}, 7, 1 << 63),
        ]
        refusals = []
        for label, command, operands, field, value in refused:
            with self.subTest(native_refusal=label):
                words = packet_words(command, **operands)
                words[field] = value
                packet = struct.pack('<8Q', *words)
                source = ctypes.create_string_buffer(packet, 64)
                output = ctypes.create_string_buffer(b'\xa5' * 40, 40)
                cursor = ctypes.create_string_buffer(b'\x5a' * 8, 8)
                status = self.native._entry(source, 64, output, 40, cursor, 8)
                observation = {'case': label, 'packet_hex': packet.hex(), 'status': status,
                    'source_unchanged': source.raw == packet,
                    'output_unchanged': output.raw == b'\xa5' * 40,
                    'cursor_unchanged': cursor.raw == b'\x5a' * 8}
                refusals.append(observation)
                self.write_record('native-packet-refusals.json', {'scope': self.scope,
                    'observations': refusals, 'target_native_calls': 0})
                self.assertEqual(status, 0xfffffffd)
                self.assertTrue(observation['source_unchanged'])
                self.assertTrue(observation['output_unchanged'])
                self.assertTrue(observation['cursor_unchanged'])

    def test_original_eleven_programs_emit_twenty_two_exact_objects_without_retained_encoding(self):
        from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files
        workload, frozen = fixtures(), fixture_files()
        self.assertEqual(len(workload), 11)
        self.assertEqual(len(frozen), 22)
        directory = self.folder / 'fixture-objects'
        directory.mkdir()
        inputs = self.folder / 'original-fixtures'
        inputs.mkdir()
        for name, raw in frozen.items():
            (inputs / name).write_bytes(raw)
        expected = {(row['name'], target): hosted_object(verify_program(row['document']), target)
                    for row in workload for target in TARGETS}
        original_encode = bridge.NativeArm64Encoding.encode
        actual_calls, declared_calls = Counter(), Counter()
        def observed_encode(owner, command, **operands):
            result = original_encode(owner, command, **operands)
            actual_calls[command] += 1
            return result
        observations = []
        with forbid_retained(), patch.object(bridge.NativeArm64Encoding, 'encode', observed_encode):
            for row in workload:
                for index, target in enumerate(TARGETS):
                    with self.subTest(program=row['name'], target=target):
                        path = directory / (row['name'] + '-' + str(index) + '.o')
                        receipt = candidate.build_arm64_scalar_object_with_native_encoding(
                            row['document'], path, **self.options(target))
                        wanted = expected[row['name'], target]
                        raw = path.read_bytes()
                        self.assertEqual(raw, wanted.object_bytes)
                        self.assertEqual(receipt['artifact_sha256'], sha256(raw).hexdigest())
                        self.assertEqual(receipt['text_sha256'], sha256(wanted.text_bytes).hexdigest())
                        self.assertEqual(receipt['text_bytes'], len(wanted.text_bytes))
                        self.assertEqual(receipt['frame_bytes'], wanted.frame_bytes)
                        self.assertEqual(receipt['core_sha256'], wanted.core_sha256)
                        self.assertEqual(receipt['encoding_identity'], dict(self.selection.identity))
                        self.assertEqual(receipt['instruction_encoding_owner'], 'HIA')
                        self.assertEqual(receipt['target'], target)
                        self.assertFalse(receipt['whole_backend_self_hosted'])
                        self.assertFalse(receipt['target_execution_established'])
                        self.assertFalse(receipt['fallback_used'])
                        declared_calls.update(receipt['encoding_commands'])
                        observations.append({'program': row['name'], 'target': target,
                            'artifact_sha256': sha256(raw).hexdigest(), 'receipt': receipt})
                        self.write_record('twenty-two-objects.json', {'scope': self.scope,
                            'observations': observations, 'actual_encoding_calls': dict(actual_calls),
                            'fixture_sha256': {name: sha256(raw).hexdigest() for name, raw in frozen.items()},
                            'target_native_calls': 0, 'retained_encoding_forbidden': True})
        self.assertEqual(len(observations), 22)
        self.assertEqual(actual_calls, declared_calls)
        self.assertEqual(set(actual_calls), set(bridge.COMMANDS))
        self.selection.check()

    def test_maximum_seventy_slots_frame_matches_both_original_containers(self):
        from tests.test_hia_arm64_scalar import scalar_document
        program = verify_program(scalar_document('u8', count=6, operations=64))
        expected = {target: hosted_object(program, target) for target in TARGETS}
        observations = []
        with forbid_retained():
            for index, target in enumerate(TARGETS):
                image = candidate.emit_arm64_scalar_object_with_native_encoding(program, **self.options(target))
                self.assertEqual(image.object_bytes, expected[target].object_bytes)
                self.assertEqual(image.text_bytes, expected[target].text_bytes)
                self.assertEqual(image.frame_bytes, 560)
                self.assertLessEqual(len(image.text_bytes), 2464)
                (self.folder / ('maximum-frame-' + str(index) + '.o')).write_bytes(image.object_bytes)
                observations.append({'target': target, 'frame_bytes': image.frame_bytes,
                    'object_sha256': image.sha256, 'text_sha256': sha256(image.text_bytes).hexdigest()})
        self.write_record('maximum-frame.json', {'scope': self.scope, 'observations': observations,
            'additional_boundary_objects': 2, 'target_native_calls': 0})

    def test_manifest_source_and_image_drift_are_refused_after_warm_selection(self):
        with self.assertRaisesRegex(ValueError, 'manifest identity mismatch'):
            bridge.Arm64EncodingSelection(str(self.manifest), '0' * 64)
        directory = self.folder / 'private-drift-controls'
        directory.mkdir()
        original_source = bridge.SOURCE.read_bytes()
        source = directory / 'arm64_encoding.hepta'
        source.write_bytes(original_source)
        with patch.object(bridge, 'SOURCE', source):
            selected = bridge.Arm64EncodingSelection(str(self.manifest), self.manifest_sha256)
            source.write_bytes(original_source + b'\n')
            with self.assertRaisesRegex(ValueError, 'selected file changed'):
                selected.check()
            with self.assertRaisesRegex(ValueError, 'source identity mismatch'):
                bridge.installed_arm64_encoding(str(self.manifest))
            source.unlink()
            with self.assertRaises(FileNotFoundError):
                bridge.installed_arm64_encoding(str(self.manifest))
            source.write_bytes(original_source)
        value = json.loads(self.manifest.read_bytes())
        original_image = (self.manifest.parent / value['image_path']).read_bytes()
        image = directory / 'private.image.bin'
        image.write_bytes(original_image)
        manifest = directory / 'private-manifest.json'
        value['image_path'] = str(image)
        manifest.write_text(json.dumps(value, sort_keys=True))
        pin = sha256(manifest.read_bytes()).hexdigest()
        selected = bridge.Arm64EncodingSelection(str(manifest), pin)
        image.write_bytes(original_image + b'\0')
        with self.assertRaisesRegex(ValueError, 'selected file changed'):
            selected.check()
        with self.assertRaisesRegex(ValueError, 'image identity mismatch'):
            bridge.Arm64EncodingSelection(str(manifest), pin)
        image.write_bytes(original_image)
        selected = bridge.Arm64EncodingSelection(str(manifest), pin)
        manifest.write_bytes(manifest.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'selected file changed'):
            selected.check()
        with self.assertRaisesRegex(ValueError, 'manifest identity mismatch'):
            bridge.Arm64EncodingSelection(str(manifest), pin)
        self.selection.check()

    def test_publication_does_not_replace_an_existing_path(self):
        from tests.test_hia_arm64_scalar import scalar_document
        directory = self.folder / 'publication-control'
        directory.mkdir()
        output = directory / 'already-present.o'
        output.write_bytes(b'preexisting-owned-test-content')
        with forbid_retained(), self.assertRaisesRegex(candidate.Arm64NativeEncodingRejected, 'new path'):
            candidate.build_arm64_scalar_object_with_native_encoding(
                scalar_document(), output, **self.options(TARGETS[0]))
        self.assertEqual(output.read_bytes(), b'preexisting-owned-test-content')
        fresh = directory / 'new.o'
        with forbid_retained():
            receipt = candidate.build_arm64_scalar_object_with_native_encoding(
                scalar_document(), fresh, **self.options(TARGETS[0]))
        self.assertEqual(receipt['artifact_sha256'], sha256(fresh.read_bytes()).hexdigest())
        self.assertEqual(receipt['encoding_identity'], dict(self.selection.identity))
        self.assertTrue(receipt['source_files_stable'])
        self.write_record('publication-control.json', {'scope': self.scope, 'receipt': receipt,
            'existing_bytes_preserved': output.read_bytes().hex(), 'target_native_calls': 0})

    def test_actual_sdist_wheel_install_uses_encoder_without_authoring_fallback(self):
        from hepta import hia_agent_contract as contract
        from tools.qualify_hia_macos_arm64_scalar import fixtures
        root = Path(__file__).resolve().parents[1]
        case = self.folder / 'installed-control'
        case.mkdir()
        source = case / 'source'
        source.mkdir()
        shutil.copytree(root / 'hepta', source / 'hepta', ignore=shutil.ignore_patterns('__pycache__'))
        resources = {'docs/' + name for name in contract.DISCOVERY_FILES}
        for group in (
            contract.NATIVE_SOURCE_FILES,
            contract.SOURCE_BUILD_FILES,
            contract.COMPILER_BUILD_FILES,
            contract.SCALAR_LEAF_BUILD_FILES,
            contract.BACKEND_BUILD_FILES,
            contract.PUBLICATION_BUILD_FILES,
            contract.EMITTER_BUILD_FILES,
            contract.BYTE_WRAPPER_BUILD_FILES,
            contract.MACHINE_OBJECT_BUILD_FILES,
            contract.EXECUTION_OBSERVATION_BUILD_FILES,
            contract.CONTINUATION_BUILD_FILES,
            contract.OBJECT_VALIDATION_FILES,
        ):
            resources.update(group)
        for line in (root / 'MANIFEST.in').read_text().splitlines():
            if line.startswith('include '):
                resources.add(line.removeprefix('include ').strip())
        for name in sorted(resources | {'setup.py', 'pyproject.toml', 'MANIFEST.in'}):
            destination = source / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, destination)
        sdists, wheels, installed = case / 'sdists', case / 'wheels', case / 'installed'
        records = []
        def command(argv, label, *, env=None, cwd=case):
            try:
                result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=120)
            except subprocess.TimeoutExpired as error:
                (case / (label + '.stdout')).write_bytes(error.stdout or b'')
                (case / (label + '.stderr')).write_bytes(error.stderr or b'')
                records.append({'argv': argv, 'status': 'TIMEOUT', 'timeout_seconds': 120})
                (case / 'processes.json').write_text(json.dumps(records, indent=2) + '\n')
                raise
            (case / (label + '.stdout')).write_bytes(result.stdout)
            (case / (label + '.stderr')).write_bytes(result.stderr)
            records.append({'argv': argv, 'returncode': result.returncode,
                'stdout_sha256': sha256(result.stdout).hexdigest(),
                'stderr_sha256': sha256(result.stderr).hexdigest()})
            (case / 'processes.json').write_text(json.dumps(records, indent=2, sort_keys=True) + '\n')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result
        command([sys.executable, '-B', 'setup.py', 'sdist', '--dist-dir', str(sdists)], 'sdist', cwd=source)
        sdist, = sdists.glob('*.tar.gz')
        with tarfile.open(sdist, 'r:gz') as archive:
            members = archive.getmembers()
            prefix, = {m.name.split('/', 1)[0] for m in members}
            item = archive.extractfile(prefix + '/examples/hia_bootstrap/arm64_encoding.hepta')
            self.assertIsNotNone(item)
            with item:
                self.assertEqual(item.read(), bridge.SOURCE.read_bytes())
        command([sys.executable, '-B', '-m', 'pip', 'wheel', '--no-cache-dir', '--no-deps',
                 '--no-index', '--no-build-isolation', '--wheel-dir', str(wheels), str(sdist)], 'wheel')
        wheel, = wheels.glob('*.whl')
        command([sys.executable, '-B', '-m', 'pip', 'install', '--no-cache-dir', '--no-deps',
                 '--no-index', '--target', str(installed), str(wheel)], 'install')
        document = fixtures()[0]['document']
        expected = {target: hosted_object(verify_program(document), target).sha256 for target in TARGETS}
        inputs = case / 'inputs.json'
        inputs.write_text(json.dumps({'document': document, 'expected': expected}, sort_keys=True))
        child = r'''import importlib.abc,json,os,sys
from hashlib import sha256
from pathlib import Path
sys.path.insert(0,sys.argv[1])
class NoTools(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='tools' or fullname.startswith('tools.'):
            raise AssertionError('installed encoder imported authoring tools')
sys.meta_path.insert(0,NoTools())
from hepta import hia_arm64_scalar as retained
from hepta import hia_android_arm64_scalar as retained_android
from hepta.hia_arm64_encoding_native import SOURCE,installed_arm64_encoding
from hepta.hia_arm64_scalar_native import build_arm64_scalar_object_with_native_encoding
assert Path(sys.argv[1]) in SOURCE.parents
def forbidden(*args,**kwargs):
    raise AssertionError('installed object called retained A64 byte owner')
retained._ScalarA64=forbidden
retained._lower_checked_scalar_a64=forbidden
retained_android._lower_checked_scalar_a64=forbidden
retained.emit_macos_arm64_scalar_object=forbidden
retained_android.emit_android_arm64_scalar_object=forbidden
inputs=json.loads(Path(sys.argv[4]).read_bytes())
rows=[]
for i,(target,expected) in enumerate(inputs['expected'].items()):
    output=Path(sys.argv[5])/('installed-'+str(i)+'.o')
    result=build_arm64_scalar_object_with_native_encoding(inputs['document'],output,
        target=target,encoding_manifest=sys.argv[2],encoding_manifest_sha256=sys.argv[3])
    assert sha256(output.read_bytes()).hexdigest()==expected==result['artifact_sha256']
    assert result['instruction_encoding_owner']=='HIA'
    assert not result['target_execution_established'] and not result['whole_backend_self_hosted']
    rows.append(result)
native=installed_arm64_encoding(sys.argv[2])
original_source=SOURCE.read_bytes()
try:
    SOURCE.write_bytes(original_source+b'\n')
    try:
        installed_arm64_encoding(sys.argv[2])
    except ValueError:
        pass
    else:
        raise AssertionError('warm installed cache accepted source drift')
    SOURCE.write_bytes(original_source)
    SOURCE.unlink()
    try:
        installed_arm64_encoding(sys.argv[2])
    except FileNotFoundError:
        pass
    else:
        raise AssertionError('warm installed cache accepted missing source')
finally:
    SOURCE.write_bytes(original_source)
assert installed_arm64_encoding(sys.argv[2]).image_sha256==native.image_sha256
print(json.dumps({'status':'INSTALLED_NATIVE_ARM64_ENCODING_PASS','objects':rows,
    'image_sha256':native.image_sha256,'source_sha256':sha256(original_source).hexdigest(),
    'isolated':sys.flags.isolated,'no_site':sys.flags.no_site,'path':os.environ.get('PATH'),
    'authoring_tools_forbidden':True,'retained_encoding_forbidden':True,
    'source_drift_and_missing_rejected':True,'target_native_calls':0},sort_keys=True))
'''
        script = case / 'installed_check.py'
        script.write_text(child)
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith('HEPTA_HIA_')}
        environment.update(PATH='', PYTHONPATH='')
        result = command([sys.executable, '-I', '-S', '-B', str(script), str(installed),
                          str(self.manifest), self.manifest_sha256, str(inputs), str(case)],
                         'installed-check', env=environment)
        observation = json.loads(result.stdout)
        self.assertEqual(observation['status'], 'INSTALLED_NATIVE_ARM64_ENCODING_PASS')
        self.assertEqual(len(observation['objects']), 2)
        self.assertEqual(observation['isolated'], 1)
        self.assertEqual(observation['no_site'], 1)
        self.assertEqual(observation['path'], '')
        self.assertEqual(observation['source_sha256'], sha256(bridge.SOURCE.read_bytes()).hexdigest())
        self.assertEqual(observation['image_sha256'], self.native.image_sha256)
        self.assertTrue(observation['authoring_tools_forbidden'])
        self.assertTrue(observation['retained_encoding_forbidden'])
        self.assertTrue(observation['source_drift_and_missing_rejected'])
        self.assertEqual(observation['target_native_calls'], 0)
        self.write_record('installed-control.json', {'scope': self.scope,
            'sdist_sha256': sha256(sdist.read_bytes()).hexdigest(),
            'wheel_sha256': sha256(wheel.read_bytes()).hexdigest(),
            'observation': observation, 'target_native_calls': 0})


if __name__ == '__main__':
    unittest.main()
