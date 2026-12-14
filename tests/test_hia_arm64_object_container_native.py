"""Finite HIA ARM64 container controls, without executing ARM target code.

Source controls use the independent Core VM. Native controls require explicit
matching-cold or development inputs and execute the actual Linux x86-64 HIA
encoder/container. Byte equality is not a semantic proof or production adoption.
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

from hepta import hia_arm64_encoding_native as encoding
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar as retained
from hepta import hia_android_arm64_scalar as retained_android
from hepta import hia_arm64_scalar_native as encoding_api
from hepta import hia_arm64_scalar_native_object as candidate
from hepta import hia_machine_aarch64_elf as elf
from hepta import hia_machine_aarch64_macho as macho
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.object_symbols import inspect_object_symbols

DEVELOPMENT = 'HEPTA_HIA_ARM64_OBJECT_CONTAINER_DEVELOPMENT_SELECTION'
COLD = 'HEPTA_HIA_ARM64_OBJECT_CONTAINER_COLD_REPORT'
EVIDENCE = 'HEPTA_HIA_ARM64_OBJECT_CONTAINER_FIXTURE_EVIDENCE'
TARGETS = ('arm64-apple-macos13', 'aarch64-linux-android')
COMMANDS = {'arm64-apple-macos13': 2, 'aarch64-linux-android': 1}
MAGIC = int.from_bytes(b'HIAA64O1', 'little')
U64_MAX = (1 << 64) - 1
OUTPUT_BYTES = 4104
WORKSPACE_BYTES = 8


def packet(target, symbol, text):
    name = symbol.encode('ascii') if type(symbol) is str else symbol
    return struct.pack('<8Q', MAGIC, COMMANDS[target], len(name), len(text), 0, 0, 0, 0) + name + text


def retained_container(target, symbol, text):
    """Capture an independently maintained hosted container before forbidding it."""
    symbols = [{'name': symbol, 'offset': 0, 'size': len(text), 'global': True}]
    if target == TARGETS[0]:
        return macho.write_macho_object(text, symbols, [], platform='macos')
    return elf.write_elf_object(text, symbols, [])


def hosted_object(program, target):
    if target == TARGETS[0]:
        return retained.emit_macos_arm64_scalar_object(program)
    return retained_android.emit_android_arm64_scalar_object(program)


def forbid_retained():
    stack = ExitStack()
    for module, name in [
        (retained, '_ScalarA64'), (retained, '_lower_checked_scalar_a64'),
        (retained_android, '_lower_checked_scalar_a64'),
        (retained, 'emit_macos_arm64_scalar_object'),
        (retained_android, 'emit_android_arm64_scalar_object'),
        (retained, 'write_macho_object'), (retained_android, 'write_elf_object'),
        (encoding_api, 'write_macho_object'), (encoding_api, 'write_elf_object'),
        (macho, 'write_macho_object'), (elf, 'write_elf_object'),
    ]:
        stack.enter_context(patch.object(module, name,
            side_effect=AssertionError('retained byte owner entered: ' + name)))
    return stack


class Arm64ObjectContainerSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(container.SOURCE.read_bytes())
        cls.function = cls.program.as_dict()['functions'][0]

    def vm_packet(self, data, *, output_size=OUTPUT_BYTES, workspace_size=WORKSPACE_BYTES):
        owners = [_Owner(-1, bytearray(data)),
                  _Owner(-2, bytearray(b'\xa5' * output_size)),
                  _Owner(-3, bytearray(b'\x5a' * workspace_size))]
        machine = _Machine(self.program, 4_000_000, 16 << 20, None, 128)
        status = machine.invoke(self.function, [_View(owners[0], False),
            _View(owners[1], True), _View(owners[2], True)])[0]
        self.assertEqual(bytes(owners[0].data), data)
        self.assertEqual(machine.resources()['live_owners'], 0)
        self.assertEqual(machine.resources()['live_local_loans'], 0)
        return status, bytes(owners[1].data), bytes(owners[2].data)

    def test_generated_source_and_two_formats_match_independent_containers(self):
        from tools.generate_hia_arm64_object_container import document
        self.assertEqual(render_assembly(document()).encode(), container.SOURCE.read_bytes())
        self.assertEqual(container.MAGIC, MAGIC)
        rows = [('a', bytes.fromhex('c0035fd6')),
                ('_entry9', bytes(range(32))),
                ('n' * 192, bytes(range(256)) * 9 + bytes(range(160)))]
        for target in TARGETS:
            for symbol, text in rows:
                with self.subTest(target=target, symbol_bytes=len(symbol), text_bytes=len(text)):
                    expected = retained_container(target, symbol, text)
                    status, output, workspace = self.vm_packet(packet(target, symbol, text))
                    self.assertEqual(status, 0)
                    self.assertLessEqual(len(expected), 4096)
                    self.assertEqual(output, struct.pack('<Q', len(expected)) + expected
                                     + b'\xa5' * (4096 - len(expected)))
                    self.assertEqual(workspace, struct.pack('<Q', 8 + len(expected)))
                    inventory = inspect_object_symbols(expected,
                        'MACHO64' if target == TARGETS[0] else 'ELF64',
                        0x0100000c if target == TARGETS[0] else 183)
                    self.assertEqual(inventory['defined'], frozenset({symbol}))
                    self.assertFalse(inventory['undefined'])
                    if len(text) == 2464:
                        self.assertEqual(len(expected), 2995 if target == TARGETS[0] else 3336)

    def test_complete_u64_headers_and_late_invalid_names_refuse_without_writes(self):
        valid = packet(TARGETS[1], b'normal_symbol', bytes.fromhex('c0035fd6'))
        rows = []
        for index, replacements in [
            (0, [MAGIC ^ (1 << 63)]),
            (1, [0, 3, (1 << 32) + 1, U64_MAX]),
            (2, [0, 193, (1 << 32) + 13, U64_MAX]),
            (3, [0, 1, 2, 2468, (1 << 32) + 4, U64_MAX]),
            (4, [1, 1 << 63]), (5, [1 << 63]),
            (6, [1 << 63]), (7, [1 << 63]),
        ]:
            for value in replacements:
                changed = bytearray(valid)
                struct.pack_into('<Q', changed, index * 8, value)
                rows.append((f'word-{index}-{value}', bytes(changed)))
        for name in [b'0bad', b'bad/name', b'bad.name', b'bad-name',
                     b'bad\0name', b'bad\xff', b'bad\n', b'x' * 191 + b'\x80']:
            rows.append(('invalid-name-' + name.hex(), packet(TARGETS[1], name, b'\0' * 4)))
        rows += [('truncated', valid[:-1]), ('trailing-byte', valid + b'\0'),
                 ('empty', b''), ('short-header', b'\0' * 63),
                 ('over-text-cap', packet(TARGETS[1], b'a', b'\0' * 2468)),
                 ('over-name-cap', packet(TARGETS[0], b'a' * 193, b'\0' * 4))]
        for label, data in rows:
            with self.subTest(case=label):
                status, output, workspace = self.vm_packet(data)
                self.assertEqual(status, 0xfffffffd)
                self.assertEqual(output, b'\xa5' * OUTPUT_BYTES)
                self.assertEqual(workspace, b'\x5a' * WORKSPACE_BYTES)

    def test_exact_output_and_workspace_capacities_refuse_before_effects(self):
        data = packet(TARGETS[1], 'entry', b'\0' * 4)
        for out_size, workspace_size in [
            (0, 8), (4103, 8), (4105, 8), (4104, 0), (4104, 7), (4104, 9),
        ]:
            with self.subTest(sizes=(out_size, workspace_size)):
                status, output, workspace = self.vm_packet(data,
                    output_size=out_size, workspace_size=workspace_size)
                self.assertEqual(status, 0xfffffffd)
                self.assertEqual(output, b'\xa5' * out_size)
                self.assertEqual(workspace, b'\x5a' * workspace_size)

    def test_typed_bridge_accepts_actual_VM_and_refuses_foreign_inputs_before_entry(self):
        def entry(source, size, output, output_size, workspace, workspace_size):
            status, data, cursor = self.vm_packet(ctypes.string_at(source, size),
                output_size=output_size, workspace_size=workspace_size)
            ctypes.memmove(output, data, len(data))
            ctypes.memmove(workspace, cursor, len(cursor))
            return status
        owner = container.NativeArm64ObjectContainer.__new__(container.NativeArm64ObjectContainer)
        owner._entry = entry
        for target in TARGETS:
            self.assertEqual(owner.wrap(target, 'entry', b'\0' * 4),
                             retained_container(target, 'entry', b'\0' * 4))
        owner._entry = Mock(side_effect=AssertionError('invalid arguments entered image'))
        for target in [None, True, 1, 'x86_64-linux-gnu', 'raw', 'ELF64']:
            with self.assertRaises((ValueError, TypeError)):
                owner.wrap(target, 'entry', b'\0' * 4)
        for name in [None, True, 1, b'entry', '', '0bad', 'a/b', 'a\0b', 'é', 'a' * 193]:
            with self.assertRaises((ValueError, TypeError)):
                owner.wrap(TARGETS[1], name, b'\0' * 4)
        for text in [None, True, 1, 'text', bytearray(b'\0' * 4), b'', b'\0' * 3, b'\0' * 2468]:
            with self.assertRaises((ValueError, TypeError)):
                owner.wrap(TARGETS[1], 'entry', text)
        owner._entry.assert_not_called()
        self.assertFalse(hasattr(owner, 'word'))

    def test_malformed_image_reply_length_cursor_suffix_source_and_status_are_rejected(self):
        # These are bridge faults only. Every positive native observation below
        # comes from a compiled image, not from this injected callable.
        expected_length = len(retained_container(TARGETS[1], 'entry', b'\0' * 4))
        def broken(length, *, delta=0, suffix=False, status=0, change_source=False):
            def entry(source, size, output, output_size, workspace, workspace_size):
                data = bytearray(b'\xa5' * output_size)
                struct.pack_into('<Q', data, 0, length)
                count = min(length, 4096)
                data[8:8 + count] = b'\0' * count
                if suffix:
                    data[-1] ^= 1
                if change_source:
                    original = ctypes.string_at(source, size)
                    ctypes.memmove(source, bytes([original[0] ^ 1]) + original[1:], size)
                ctypes.memmove(output, bytes(data), len(data))
                ctypes.memmove(workspace, struct.pack('<Q', 8 + length + delta), 8)
                return status
            return entry
        cases = [(0, {}), (4097, {}), (expected_length + 1, {}),
                 (expected_length, {'delta': 1}), (expected_length, {'suffix': True}),
                 (expected_length, {'status': 0xfffffffd}),
                 (expected_length, {'status': 1}), (expected_length, {'change_source': True})]
        for length, options in cases:
            owner = container.NativeArm64ObjectContainer.__new__(container.NativeArm64ObjectContainer)
            owner._entry = broken(length, **options)
            with self.subTest(length=length, options=options), self.assertRaises(RuntimeError):
                owner.wrap(TARGETS[1], 'entry', b'\0' * 4)

    def test_cold_admission_precedes_container_build_output_creation(self):
        from tools.build_hia_arm64_object_container import build
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, cold = root / 'compiler', root / 'cold.json'
            compiler.write_bytes(b'explicitly-unqualified')
            cold.write_text('{"status":"DEVELOPMENT_ONLY"}')
            with self.assertRaisesRegex(ValueError, 'completed matching native cold'):
                build(root / 'not-created' / 'image', compiler, cold)
            self.assertFalse((root / 'not-created').exists())

    def test_unsupported_public_scope_is_refused_before_either_native_owner(self):
        from tests.test_hia_arm64_scalar import scalar_document
        options = {'target': TARGETS[1], 'encoding_manifest': '/not-selected/encoding',
                   'encoding_manifest_sha256': 'a' * 64, 'container_manifest': '/not-selected/container',
                   'container_manifest_sha256': 'b' * 64}
        program = verify_program(scalar_document())
        with patch.object(candidate, 'Arm64EncodingSelection',
                side_effect=AssertionError('invalid scope entered encoder selection')) as encoder, \
             patch.object(candidate, 'Arm64ObjectContainerSelection',
                side_effect=AssertionError('invalid scope entered container selection')) as wrapper:
            for document in [scalar_document(count=7), scalar_document(operations=65)]:
                with self.assertRaises(candidate.Arm64NativeObjectRejected):
                    candidate.emit_arm64_scalar_object_with_native_owners(verify_program(document), **options)
            for change in [{'target': 'aarch64-linux-gnu'}, {'machine_plan': {}},
                           {'foreign_buffer_exports': [('identity', 8)]}]:
                with self.assertRaises(candidate.Arm64NativeObjectRejected):
                    candidate.emit_arm64_scalar_object_with_native_owners(
                        program, **dict(options, **change))
            with patch.dict(os.environ, {'HEPTA_HIA_CORE_PARSER_MANIFEST': '/explicit-unselected'}):
                with self.assertRaises(candidate.Arm64NativeObjectRejected):
                    candidate.emit_arm64_scalar_object_with_native_owners(program, **options)
            encoder.assert_not_called()
            wrapper.assert_not_called()

    def test_discovery_distinguishes_both_HIA_owners_from_the_hosted_rest(self):
        for target in TARGETS:
            profile = candidate.arm64_scalar_native_object_profile(target)
            self.assertEqual(profile['target'], target)
            self.assertEqual(profile['host'], encoding.HOST)
            self.assertEqual(profile['instruction_encoding_owner'], 'HIA')
            self.assertEqual(profile['object_container_owner'], 'HIA')
            self.assertEqual(profile['core_admission_and_ssa_traversal_owner'], 'hosted-python')
            self.assertTrue(profile['same_compiler_required'])
            self.assertEqual(profile['native_host_image_mapping'], 'anonymous-immutable-RX')
            for field in ['native_host_image_sealed', 'whole_backend_self_hosted',
                          'arm_hosted_compiler', 'mcp_producer_available',
                          'backend_refinement_proved', 'target_execution_established',
                          'whole_native_delivery_qualified', 'loaded_python_correspondence_proved']:
                self.assertIs(profile[field], False, field)

    def test_publication_rejects_symlink_ancestor_before_mkdir_or_native_selection(self):
        from tests.test_hia_arm64_scalar import scalar_document
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            outside = root / 'outside'
            outside.mkdir()
            alias = root / 'alias'
            alias.symlink_to(outside, target_is_directory=True)
            target = alias / 'must-not-exist' / 'image.o'
            with patch.object(candidate, 'Arm64EncodingSelection',
                    side_effect=AssertionError('invalid parent entered encoder')), \
                 patch.object(candidate, 'Arm64ObjectContainerSelection',
                    side_effect=AssertionError('invalid parent entered container')), \
                 self.assertRaisesRegex(candidate.Arm64NativeObjectRejected, 'symlink'):
                candidate.build_arm64_scalar_object_with_native_owners(
                    scalar_document(), target, target=TARGETS[1],
                    encoding_manifest='/unselected/encoding', encoding_manifest_sha256='a' * 64,
                    container_manifest='/unselected/container', container_manifest_sha256='b' * 64)
            self.assertFalse((outside / 'must-not-exist').exists())


class Arm64ObjectContainerNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        development, cold = os.environ.get(DEVELOPMENT), os.environ.get(COLD)
        if development and cold:
            raise AssertionError('development inputs cannot override a requested matching cold report')
        if not development and not cold:
            raise unittest.SkipTest('requires explicit current cold report or development owner pair')
        retained._require_hosted_selection()
        evidence = os.environ.get(EVIDENCE)
        if evidence:
            cls.folder = Path(evidence).resolve()
            cls.folder.mkdir(parents=True, exist_ok=False)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix='hia-arm64-container-native-')
            cls.addClassCleanup(cls.temporary.cleanup)
            cls.folder = Path(cls.temporary.name)
        if cold:
            from tools.build_hia_arm64_encoding import build as build_encoding
            from tools.build_hia_arm64_object_container import build as build_container
            report = json.loads(Path(cold).read_bytes())
            nested = json.loads(Path(report['nested_report']).read_bytes())
            compiler = Path(nested['generations'][-1]['produced_image'])
            cls.encoding_manifest = build_encoding(cls.folder / 'qualified-encoding', compiler, Path(cold))
            cls.container_manifest = build_container(cls.folder / 'qualified-container', compiler, Path(cold))
            cls.scope = 'MATCHING_SOURCE_COLD_BUILD'
        else:
            selection = json.loads(Path(development).read_bytes())
            if (type(selection) is not dict or set(selection) != {'encoding_manifest', 'container_manifest'}
                    or any(type(path) is not str for path in selection.values())):
                raise AssertionError('development selection requires exactly two explicit manifest paths')
            cls.encoding_manifest = Path(selection['encoding_manifest']).resolve(strict=True)
            cls.container_manifest = Path(selection['container_manifest']).resolve(strict=True)
            cls.scope = 'EXPLICIT_DEVELOPMENT_ONLY'
        cls.encoding_pin = sha256(cls.encoding_manifest.read_bytes()).hexdigest()
        cls.container_pin = sha256(cls.container_manifest.read_bytes()).hexdigest()
        cls.encoding_selection = encoding.Arm64EncodingSelection(str(cls.encoding_manifest), cls.encoding_pin)
        cls.container_selection = container.Arm64ObjectContainerSelection(str(cls.container_manifest), cls.container_pin)
        cls.encoding_native = cls.encoding_selection.encoding
        cls.container_native = cls.container_selection.container
        if type(cls.encoding_native) is not encoding.NativeArm64Encoding:
            raise AssertionError('selected encoding image has the wrong actual native owner type')
        if type(cls.container_native) is not container.NativeArm64ObjectContainer:
            raise AssertionError('selected container image has the wrong actual native owner type')
        if dict(cls.encoding_selection.identity)['compiler_sha256'] != dict(cls.container_selection.identity)['compiler_sha256']:
            raise AssertionError('both native owners must originate from identical compiler bytes')
        cls.write_record('selection.json', {'scope': cls.scope,
            'encoding_identity': dict(cls.encoding_selection.identity),
            'container_identity': dict(cls.container_selection.identity),
            'host_native_image': 'linux-x86_64-lp64', 'target_native_calls': 0,
            'whole_backend_self_hosted': False, 'arm_machine_refinement_proved': False})

    @classmethod
    def write_record(cls, name, value):
        (cls.folder / name).write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')

    def options(self, target):
        return {'target': target,
                'encoding_manifest': str(self.encoding_manifest), 'encoding_manifest_sha256': self.encoding_pin,
                'container_manifest': str(self.container_manifest), 'container_manifest_sha256': self.container_pin}

    def test_actual_native_container_wraps_two_formats_and_refuses_full_private_packets(self):
        self.assertIsInstance(self.container_native._entry, ctypes._CFuncPtr)
        self.assertIsInstance(self.encoding_native._entry, ctypes._CFuncPtr)
        rows = [('a', bytes.fromhex('c0035fd6')), ('_entry9', bytes(range(32))),
                ('n' * 192, bytes(range(256)) * 9 + bytes(range(160)))]
        expected = {(target, name): retained_container(target, name, text)
                    for target in TARGETS for name, text in rows}
        directory = self.folder / 'primitive-objects'
        directory.mkdir()
        observations = []
        with forbid_retained():
            for target in TARGETS:
                for name, text in rows:
                    actual = self.container_native.wrap(target, name, text)
                    wanted = expected[target, name]
                    observation = {'target': target, 'symbol': name, 'text_hex': text.hex(),
                        'actual_sha256': sha256(actual).hexdigest(),
                        'expected_sha256': sha256(wanted).hexdigest(), 'bytes': len(actual)}
                    (directory / (str(len(observations)) + '.o')).write_bytes(actual)
                    observations.append(observation)
                    self.write_record('native-container-observations.json',
                        {'scope': self.scope, 'observations': observations, 'target_native_calls': 0})
                    self.assertEqual(actual, wanted)
        base = packet(TARGETS[1], 'entry', b'\0' * 4)
        invalid = []
        for label, index, value in [
            ('magic', 0, MAGIC ^ (1 << 63)), ('command-high-word', 1, (1 << 32) + 1),
            ('name-high-word', 2, (1 << 32) + 5), ('text-high-word', 3, (1 << 32) + 4),
            ('reserved', 7, 1 << 63),
        ]:
            changed = bytearray(base)
            struct.pack_into('<Q', changed, index * 8, value)
            invalid.append((label, bytes(changed)))
        invalid += [('late-name', packet(TARGETS[1], b'a' * 191 + b'\xff', b'\0' * 4)),
                    ('short-packet', base[:-1]), ('trailing-packet', base + b'\0'),
                    ('over-text-cap', packet(TARGETS[1], 'entry', b'\0' * 2468))]
        refusals = []
        for label, data in invalid:
            source = ctypes.create_string_buffer(data, len(data))
            output = ctypes.create_string_buffer(b'\xa5' * OUTPUT_BYTES, OUTPUT_BYTES)
            workspace = ctypes.create_string_buffer(b'\x5a' * WORKSPACE_BYTES, WORKSPACE_BYTES)
            status = self.container_native._entry(source, len(data), output, OUTPUT_BYTES, workspace, WORKSPACE_BYTES)
            observation = {'case': label, 'packet_hex': data.hex(), 'status': status,
                'source_unchanged': source.raw == data,
                'output_hex': output.raw.hex(), 'workspace_hex': workspace.raw.hex()}
            refusals.append(observation)
            self.write_record('native-container-refusals.json',
                {'scope': self.scope, 'observations': refusals, 'target_native_calls': 0})
            self.assertEqual(status, 0xfffffffd)
            self.assertTrue(observation['source_unchanged'])
            self.assertEqual(output.raw, b'\xa5' * OUTPUT_BYTES)
            self.assertEqual(workspace.raw, b'\x5a' * WORKSPACE_BYTES)
        self.container_selection.check()
        self.encoding_selection.check()

    def test_eleven_programs_make_twenty_two_exact_objects_with_both_retained_owners_forbidden(self):
        from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files
        workload, frozen = fixtures(), fixture_files()
        self.assertEqual(len(workload), 11)
        self.assertEqual(len(frozen), 22)
        expected = {(row['name'], target): hosted_object(verify_program(row['document']), target)
                    for row in workload for target in TARGETS}
        directory, inputs = self.folder / 'fixture-objects', self.folder / 'original-fixtures'
        directory.mkdir()
        inputs.mkdir()
        for name, raw in frozen.items():
            (inputs / name).write_bytes(raw)
        actual_encoding, declared_encoding, actual_containers = Counter(), Counter(), Counter()
        encode, wrap = encoding.NativeArm64Encoding.encode, container.NativeArm64ObjectContainer.wrap
        def observed_encode(owner, command, **operands):
            result = encode(owner, command, **operands)
            actual_encoding[command] += 1
            return result
        def observed_wrap(owner, target, symbol, text):
            result = wrap(owner, target, symbol, text)
            actual_containers[target] += 1
            return result
        observations = []
        with forbid_retained(), patch.object(encoding.NativeArm64Encoding, 'encode', observed_encode), \
             patch.object(container.NativeArm64ObjectContainer, 'wrap', observed_wrap):
            for row in workload:
                for index, target in enumerate(TARGETS):
                    path = directory / (row['name'] + '-' + str(index) + '.o')
                    receipt = candidate.build_arm64_scalar_object_with_native_owners(
                        row['document'], path, **self.options(target))
                    actual, wanted = path.read_bytes(), expected[row['name'], target]
                    self.assertEqual(actual, wanted.object_bytes)
                    self.assertEqual(receipt['artifact_sha256'], sha256(actual).hexdigest())
                    self.assertEqual(receipt['text_sha256'], sha256(wanted.text_bytes).hexdigest())
                    self.assertEqual(receipt['core_sha256'], wanted.core_sha256)
                    self.assertEqual(receipt['frame_bytes'], wanted.frame_bytes)
                    self.assertEqual(receipt['encoding_identity'], dict(self.encoding_selection.identity))
                    self.assertEqual(receipt['container_identity'], dict(self.container_selection.identity))
                    self.assertEqual(receipt['compiler_sha256'], dict(self.encoding_selection.identity)['compiler_sha256'])
                    self.assertTrue(receipt['native_owners_share_compiler_sha256'])
                    self.assertEqual(receipt['instruction_encoding_owner'], 'HIA')
                    self.assertEqual(receipt['object_container_owner'], 'HIA')
                    for field in ['whole_backend_self_hosted', 'target_execution_established', 'fallback_used']:
                        self.assertIs(receipt[field], False, field)
                    declared_encoding.update(receipt['encoding_commands'])
                    observations.append({'program': row['name'], 'target': target,
                        'artifact_sha256': sha256(actual).hexdigest(), 'receipt': receipt})
                    self.write_record('twenty-two-native-owned-objects.json', {'scope': self.scope,
                        'observations': observations, 'encoding_calls': dict(actual_encoding),
                        'container_calls': dict(actual_containers),
                        'fixture_sha256': {name: sha256(raw).hexdigest() for name, raw in frozen.items()},
                        'retained_encoding_and_containers_forbidden': True, 'target_native_calls': 0})
        self.assertEqual(len(observations), 22)
        self.assertEqual(actual_encoding, declared_encoding)
        self.assertEqual(set(actual_encoding), set(encoding.COMMANDS))
        self.assertEqual(actual_containers, Counter({target: 11 for target in TARGETS}))
        self.container_selection.check()
        self.encoding_selection.check()

    def test_maximum_seventy_slot_program_matches_both_native_containers(self):
        from tests.test_hia_arm64_scalar import scalar_document
        program = verify_program(scalar_document('u8', count=6, operations=64))
        expected = {target: hosted_object(program, target) for target in TARGETS}
        observations = []
        with forbid_retained():
            for index, target in enumerate(TARGETS):
                image = candidate.emit_arm64_scalar_object_with_native_owners(program, **self.options(target))
                self.assertEqual(image.object_bytes, expected[target].object_bytes)
                self.assertEqual(image.text_bytes, expected[target].text_bytes)
                self.assertEqual(image.frame_bytes, 560)
                self.assertLessEqual(len(image.text_bytes), 2464)
                self.assertLessEqual(len(image.object_bytes), 4096)
                self.assertEqual(dict(image.encoding_identity), dict(self.encoding_selection.identity))
                self.assertEqual(dict(image.container_identity), dict(self.container_selection.identity))
                (self.folder / ('maximum-frame-' + str(index) + '.o')).write_bytes(image.object_bytes)
                observations.append({'target': target, 'frame_bytes': image.frame_bytes,
                    'object_sha256': image.sha256, 'text_sha256': sha256(image.text_bytes).hexdigest()})
        self.write_record('maximum-frame.json', {'scope': self.scope,
            'observations': observations, 'additional_boundary_objects': 2, 'target_native_calls': 0})

    def test_manifest_source_image_drift_and_cross_compiler_pairs_are_refused(self):
        from tests.test_hia_arm64_scalar import scalar_document
        program = verify_program(scalar_document())
        with self.assertRaisesRegex(ValueError, 'manifest identity mismatch'):
            container.Arm64ObjectContainerSelection(str(self.container_manifest), '0' * 64)
        with self.assertRaisesRegex(ValueError, 'manifest identity mismatch'):
            candidate.emit_arm64_scalar_object_with_native_owners(
                program, **dict(self.options(TARGETS[1]), encoding_manifest_sha256='0' * 64))
        directory = self.folder / 'private-drift-controls'
        directory.mkdir()
        raw_source = container.SOURCE.read_bytes()
        source = directory / 'container.hepta'
        source.write_bytes(raw_source)
        with patch.object(container, 'SOURCE', source):
            selected = container.Arm64ObjectContainerSelection(str(self.container_manifest), self.container_pin)
            source.write_bytes(raw_source + b'\n')
            with self.assertRaisesRegex(ValueError, 'selected file changed'):
                selected.check()
            with self.assertRaisesRegex(ValueError, 'source identity mismatch'):
                container.installed_arm64_object_container(str(self.container_manifest))
            source.unlink()
            with self.assertRaises(FileNotFoundError):
                container.installed_arm64_object_container(str(self.container_manifest))
            source.write_bytes(raw_source)
        value = json.loads(self.container_manifest.read_bytes())
        original_image = (self.container_manifest.parent / value['image_path']).read_bytes()
        image = directory / 'container.image.bin'
        image.write_bytes(original_image)
        value['image_path'] = str(image)
        manifest = directory / 'container-manifest.json'
        manifest.write_text(json.dumps(value, sort_keys=True))
        pin = sha256(manifest.read_bytes()).hexdigest()
        selected = container.Arm64ObjectContainerSelection(str(manifest), pin)
        image.write_bytes(original_image + b'\0')
        with self.assertRaisesRegex(ValueError, 'selected file changed'):
            selected.check()
        with self.assertRaisesRegex(ValueError, 'image identity mismatch'):
            container.Arm64ObjectContainerSelection(str(manifest), pin)
        image.write_bytes(original_image)
        selected = container.Arm64ObjectContainerSelection(str(manifest), pin)
        manifest.write_bytes(manifest.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'selected file changed'):
            selected.check()
        with self.assertRaisesRegex(ValueError, 'manifest identity mismatch'):
            container.Arm64ObjectContainerSelection(str(manifest), pin)
        value['compiler_sha256'] = ('0' if value['compiler_sha256'] != '0' * 64 else '1') * 64
        mismatch = directory / 'different-compiler.json'
        mismatch.write_text(json.dumps(value, sort_keys=True))
        with patch.object(encoding.NativeArm64Encoding, 'encode',
                side_effect=AssertionError('mismatched compiler entered encoder')) as encode, \
             patch.object(container.NativeArm64ObjectContainer, 'wrap',
                side_effect=AssertionError('mismatched compiler entered container')) as wrap, \
             self.assertRaisesRegex(candidate.Arm64NativeObjectRejected, 'same compiler'):
            candidate.emit_arm64_scalar_object_with_native_owners(program,
                **dict(self.options(TARGETS[1]), container_manifest=str(mismatch),
                       container_manifest_sha256=sha256(mismatch.read_bytes()).hexdigest()))
        encode.assert_not_called()
        wrap.assert_not_called()
        self.container_selection.check()
        self.encoding_selection.check()
        self.write_record('custody-and-compiler-controls.json', {'scope': self.scope,
            'manifest_pin_source_image_and_warm_custody_refused': True,
            'cross_compiler_refused_before_either_entry': True, 'target_native_calls': 0})

    def test_new_path_publication_keeps_existing_bytes_and_binds_both_owners(self):
        from tests.test_hia_arm64_scalar import scalar_document
        directory = self.folder / 'publication-control'
        directory.mkdir()
        existing = directory / 'existing.o'
        existing.write_bytes(b'preserve-existing-owned-by-test')
        with forbid_retained(), self.assertRaisesRegex(candidate.Arm64NativeObjectRejected, 'new path'):
            candidate.build_arm64_scalar_object_with_native_owners(
                scalar_document(), existing, **self.options(TARGETS[1]))
        self.assertEqual(existing.read_bytes(), b'preserve-existing-owned-by-test')
        fresh = directory / 'new.o'
        with forbid_retained():
            receipt = candidate.build_arm64_scalar_object_with_native_owners(
                scalar_document(), fresh, **self.options(TARGETS[1]))
        self.assertEqual(receipt['artifact_sha256'], sha256(fresh.read_bytes()).hexdigest())
        self.assertEqual(receipt['encoding_identity'], dict(self.encoding_selection.identity))
        self.assertEqual(receipt['container_identity'], dict(self.container_selection.identity))
        self.assertTrue(receipt['source_files_stable'])
        self.assertTrue(receipt['native_owners_share_compiler_sha256'])
        self.write_record('publication-control.json', {'scope': self.scope, 'receipt': receipt,
            'existing_bytes_preserved': existing.read_bytes().hex(), 'target_native_calls': 0})

    def test_actual_sdist_wheel_install_uses_both_owners_without_authoring_fallback(self):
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
        ):
            resources.update(group)
        if hasattr(contract, 'OBJECT_VALIDATION_FILES'):
            resources.update(contract.OBJECT_VALIDATION_FILES)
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
                self.assertEqual(item.read(), encoding.SOURCE.read_bytes())
            item = archive.extractfile(prefix + '/examples/hia_bootstrap/arm64_object_container.hepta')
            self.assertIsNotNone(item)
            with item:
                self.assertEqual(item.read(), container.SOURCE.read_bytes())
        command([sys.executable, '-B', '-m', 'pip', 'wheel', '--no-cache-dir', '--no-deps',
                 '--no-index', '--no-build-isolation', '--wheel-dir', str(wheels), str(sdist)], 'wheel')
        wheel, = wheels.glob('*.whl')
        command([sys.executable, '-B', '-m', 'pip', 'install', '--no-cache-dir', '--no-deps',
                 '--no-index', '--target', str(installed), str(wheel)], 'install')
        document = fixtures()[0]['document']
        expected = {target: hosted_object(verify_program(document), target).sha256 for target in TARGETS}
        inputs = case / 'inputs.json'
        inputs.write_text(json.dumps({'document': document, 'expected': expected}, sort_keys=True))
        child = r'''import ctypes,importlib.abc,json,os,sys
from hashlib import sha256
from pathlib import Path
installed=Path(sys.argv[1])
sys.path.insert(0,str(installed))
class NoTools(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='tools' or fullname.startswith('tools.'):
            raise AssertionError('installed owners imported authoring tools')
sys.meta_path.insert(0,NoTools())
from hepta import hia_arm64_encoding_native as encoding
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar_native_object as candidate
from hepta import hia_arm64_scalar_native as encoding_api
from hepta import hia_arm64_scalar as retained
from hepta import hia_android_arm64_scalar as retained_android
from hepta import hia_machine_aarch64_elf as elf
from hepta import hia_machine_aarch64_macho as macho
modules=(encoding,container,candidate,encoding_api,retained,retained_android,elf,macho)
locations={module.__name__:str(Path(module.__file__).resolve()) for module in modules}
assert all(installed in Path(location).parents for location in locations.values())
assert installed in encoding.SOURCE.parents and installed in container.SOURCE.parents
def forbidden(*args,**kwargs):
    raise AssertionError('installed object called retained encoding/container')
for module,name in [
    (retained,'_ScalarA64'),(retained,'_lower_checked_scalar_a64'),
    (retained_android,'_lower_checked_scalar_a64'),
    (retained,'emit_macos_arm64_scalar_object'),(retained_android,'emit_android_arm64_scalar_object'),
    (retained,'write_macho_object'),(retained_android,'write_elf_object'),
    (encoding_api,'write_macho_object'),(encoding_api,'write_elf_object'),
    (elf,'write_elf_object'),(macho,'write_macho_object'),
]:
    setattr(module,name,forbidden)
encoding_native=encoding.installed_arm64_encoding(sys.argv[2])
container_native=container.installed_arm64_object_container(sys.argv[4])
assert isinstance(encoding_native._entry,ctypes._CFuncPtr)
assert isinstance(container_native._entry,ctypes._CFuncPtr)
inputs=json.loads(Path(sys.argv[6]).read_bytes())
rows=[]
for i,(target,expected) in enumerate(inputs['expected'].items()):
    output=Path(sys.argv[7])/('installed-'+str(i)+'.o')
    result=candidate.build_arm64_scalar_object_with_native_owners(
        inputs['document'],output,target=target,
        encoding_manifest=sys.argv[2],encoding_manifest_sha256=sys.argv[3],
        container_manifest=sys.argv[4],container_manifest_sha256=sys.argv[5])
    assert sha256(output.read_bytes()).hexdigest()==expected==result['artifact_sha256']
    assert result['instruction_encoding_owner']==result['object_container_owner']=='HIA'
    assert result['native_owners_share_compiler_sha256']
    assert result['encoding_identity']['compiler_sha256']==result['container_identity']['compiler_sha256']
    assert not result['target_execution_established'] and not result['whole_backend_self_hosted']
    rows.append(result)
custody=[]
for module,loader,manifest,native in [
    (encoding,encoding.installed_arm64_encoding,sys.argv[2],encoding_native),
    (container,container.installed_arm64_object_container,sys.argv[4],container_native),
]:
    source=module.SOURCE
    original=source.read_bytes()
    try:
        source.write_bytes(original+b'\n')
        try:
            loader(manifest)
        except ValueError:
            pass
        else:
            raise AssertionError('warm installed owner accepted source drift')
        source.write_bytes(original)
        source.unlink()
        try:
            loader(manifest)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError('warm installed owner accepted missing source')
    finally:
        source.write_bytes(original)
    assert loader(manifest).image_sha256==native.image_sha256
    custody.append({'module':module.__name__,'source_sha256':sha256(original).hexdigest(),
                    'image_sha256':native.image_sha256,'source_drift_and_missing_rejected':True})
print(json.dumps({'status':'INSTALLED_NATIVE_ARM64_OBJECT_OWNERS_PASS','objects':rows,
    'custody':custody,'module_locations':locations,'isolated':sys.flags.isolated,
    'no_site':sys.flags.no_site,'path':os.environ.get('PATH'),
    'authoring_tools_forbidden':True,'retained_byte_owners_forbidden':True,
    'target_native_calls':0},sort_keys=True))
'''
        script = case / 'installed_check.py'
        script.write_text(child)
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith('HEPTA_HIA_')}
        environment.update(PATH='', PYTHONPATH='')
        result = command([sys.executable, '-I', '-S', '-B', str(script), str(installed),
                          str(self.encoding_manifest), self.encoding_pin,
                          str(self.container_manifest), self.container_pin, str(inputs), str(case)],
                         'installed-check', env=environment)
        observation = json.loads(result.stdout)
        self.assertEqual(observation['status'], 'INSTALLED_NATIVE_ARM64_OBJECT_OWNERS_PASS')
        self.assertEqual(len(observation['objects']), 2)
        self.assertEqual(observation['isolated'], 1)
        self.assertEqual(observation['no_site'], 1)
        self.assertEqual(observation['path'], '')
        self.assertTrue(observation['authoring_tools_forbidden'])
        self.assertTrue(observation['retained_byte_owners_forbidden'])
        self.assertEqual(observation['target_native_calls'], 0)
        self.assertEqual({row['source_sha256'] for row in observation['custody']},
                         {sha256(encoding.SOURCE.read_bytes()).hexdigest(), sha256(container.SOURCE.read_bytes()).hexdigest()})
        self.assertTrue(all(row['source_drift_and_missing_rejected'] for row in observation['custody']))
        self.write_record('installed-control.json', {'scope': self.scope,
            'sdist_sha256': sha256(sdist.read_bytes()).hexdigest(),
            'wheel_sha256': sha256(wheel.read_bytes()).hexdigest(),
            'observation': observation, 'target_native_calls': 0})


if __name__ == '__main__':
    unittest.main()
