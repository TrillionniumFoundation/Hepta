"""Exact retained v8 file-capture words and current HIA v9 word paths.

Every comparison uses a fresh independent VM and fresh buffers at the original
entry limits. These controls supplement the complete original 5,101-case VM
and native gates; they do not replace them. Defined word operations cost one
tick, so arbitrary smaller step-budget interruption equality is not claimed.
"""
from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import HIAProgramRejected
from hepta.hia_program_runtime import HIAProgramTrap, _Owner, _View
from hepta.hia_program_runtime_prepared import prepare_runtime_program
from tests.hia_independent_vm import IndependentMachine
from tools import generate_hia_store_file_capture as generator

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_SOURCE = {
    'bytes': 142717,
    'sha256': '11c0ac52a127444aab94ca481b1bb66ac63ea399419f1ce37aa603090b51735e',
}
ORIGINAL_PROTOCOL_SHA256 = '8eb202c817ce4d8a99cb5360baceee79056049e868e3bff017bc5cf758616998'
ORIGINAL_COMMON_SHA256 = 'c257e6566c475e8fa5cf7a97eea21bdc3bfa94d17a06bcdeb5ff6899adf5001b'
FUNCTIONS = (
    'store_file_capture', 'initialize', 'valid_state', 'leave_exception',
    'succeeded', 'succeeded_0', 'succeeded_1', 'succeeded_2', 'succeeded_3',
    'succeeded_4', 'succeeded_5', 'succeeded_6',
    'raised', 'raised_0', 'raised_1', 'raised_2', 'raised_3', 'raised_4',
    'raised_5', 'raised_6', 'advance', 'refuse', 'answer', 'checksum', 'seal',
    'read_word', 'get', 'set',
)
MASK = (1 << 64) - 1
LENGTHS = (*range(10), 15, 16, 17, 23, 24, 31, 32, 80, 128)
WORD_INDICES = (0, 1, 2, 3, 11, 23, (1 << 32) + 1, 1 << 61, (1 << 61) + 1, MASK)
VALUES = (0, 0x0123456789ABCDEF, MASK)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class StoreFileCaptureWordMemorySourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_path = ROOT / generator.SOURCE_NAME
        cls.generator_path = Path(generator.__file__)
        cls.source_before = cls.source_path.read_bytes()
        cls.generator_before = cls.generator_path.read_bytes()
        cls.documents = (generator.document(word_memory=False), generator.document())
        raw = tuple(render_assembly(document).encode() for document in cls.documents)
        if pin(raw[0]) != ORIGINAL_SOURCE:
            raise AssertionError('retained v8 authoring no longer restores the complete original file-capture source')
        if raw[1] != cls.source_before:
            raise AssertionError('current file-capture source differs from its v9 authoring')
        cls.programs = tuple(prepare_runtime_program(assemble_program(value)) for value in raw)
        names = tuple(node.name for node in ast.parse(generator.source_program(word_memory=False)).body)
        if names != FUNCTIONS:
            raise AssertionError('complete original file-capture function inventory changed')
        cls.names = {name: 'f' + str(index) for index, name in enumerate(names)}

    @classmethod
    def tearDownClass(cls):
        if (cls.source_path.read_bytes() != cls.source_before
                or cls.generator_path.read_bytes() != cls.generator_before):
            raise AssertionError('file-capture source or authoring changed during word controls')

    def invoke(self, program, name, buffers, scalars=(), view_state=None):
        owners = [_Owner(index + 1, bytearray(raw)) for index, (raw, _) in enumerate(buffers)]
        arguments = [_View(owner, mutable) for owner, (_, mutable) in zip(owners, buffers)]
        if view_state == 'read_only':
            arguments[0].mutable = False
        elif view_state == 'expired_view':
            arguments[0].active = False
        elif view_state == 'expired_owner':
            owners[0].active = False
        elif view_state == 'nested_expired':
            arguments[0] = _View(_View(owners[0], True, False), True)
        elif view_state == 'cyclic_view':
            arguments[0].parent = arguments[0]
        arguments.extend(scalars)
        machine = IndependentMachine(program, 2_000_000, 16 << 20, None, 128)
        try:
            result = machine.invoke(machine.functions[self.names[name]], arguments)
            outcome = ('returned', tuple(result))
        except (HIAProgramTrap, HIAProgramRejected) as error:
            outcome = ('rejected', type(error), error.code, str(error))
        return (outcome, tuple(bytes(owner.data) for owner in owners), machine.resources()), machine.steps

    def compare(self, name, buffers, scalars=(), view_state=None):
        old, old_steps = self.invoke(self.programs[0], name, buffers, scalars, view_state)
        new, new_steps = self.invoke(self.programs[1], name, buffers, scalars, view_state)
        self.assertEqual(new, old)
        return new, old_steps, new_steps

    def test_00_exact_original_and_only_three_helpers_change(self):
        self.assertEqual(sha256(generator.PROTOCOL.encode()).hexdigest(), ORIGINAL_PROTOCOL_SHA256)
        self.assertEqual(sha256(generator.COMMON.encode()).hexdigest(), ORIGINAL_COMMON_SHA256)
        old, new = self.documents
        self.assertEqual(old['schema'], 'hepta.hia.program.v8')
        self.assertEqual(new['schema'], 'hepta.hia.program.v9')
        self.assertEqual(old['module'], new['module'])
        self.assertEqual(len(old['functions']), 28)
        self.assertEqual(len(new['functions']), 28)
        changed = {self.names[name] for name in ('read_word', 'get', 'set')}
        for before, after in zip(old['functions'], new['functions']):
            self.assertEqual(before['name'], after['name'])
            if before['name'] not in changed:
                self.assertEqual(before, after)
                continue
            for field in ('name', 'params', 'returns', 'effects', 'entry'):
                self.assertEqual(before[field], after[field])
            words = [op['op'] for block in after['blocks'] for op in block['ops']
                     if op['op'].startswith(('buffer.load.u64.', 'buffer.store.u64.'))]
            self.assertEqual(words, ['buffer.store.u64.le'] if after['name'] == self.names['set']
                             else ['buffer.load.u64.le'])
            byte_ops = lambda function: [op['op'] for block in function['blocks'] for op in block['ops']
                                         if op['op'] in ('buffer.load', 'buffer.store')]
            self.assertEqual(byte_ops(after), byte_ops(before))
            self.assertEqual(len(byte_ops(before)), 8)
        for value in (None, 0, 1, 'v9', (), []):
            with self.subTest(selection=repr(value)), self.assertRaises(ValueError):
                generator.document(word_memory=value)

    def test_01_words_short_tails_wrapped_offsets_and_partial_writes(self):
        count = 0
        for length in LENGTHS:
            raw = bytes((index * 29 + 17) & 255 for index in range(length))
            indices = sorted({0, 1, max(0, length - 8), max(0, length - 7),
                              length, length + 1, (1 << 32) + 1, MASK})
            for name, positions in (('read_word', indices), ('get', WORD_INDICES), ('set', WORD_INDICES)):
                for index in positions:
                    for value in (VALUES if name == 'set' else (None,)):
                        with self.subTest(name=name, length=length, index=index, value=value):
                            scalars = (index, value) if name == 'set' else (index,)
                            observed, old_steps, new_steps = self.compare(
                                name, ((raw, name != 'read_word'),), scalars)
                            offset = index if name == 'read_word' else (index * 8) & MASK
                            fits = offset <= length and length - offset >= 8
                            expected = bytearray(raw)
                            if name == 'set' and offset < length:
                                available = min(8, length - offset)
                                expected[offset:offset + available] = value.to_bytes(8, 'little')[:available]
                            self.assertEqual(observed[1], (bytes(expected),))
                            if fits:
                                result = value if name == 'set' else int.from_bytes(raw[offset:offset + 8], 'little')
                                self.assertEqual(observed[0], ('returned', (result,)))
                                self.assertLess(new_steps, old_steps)
                            else:
                                self.assertEqual(observed[0][0], 'rejected')
                                self.assertEqual(observed[0][2], 'bounds')
                            count += 1
        self.assertEqual(count, 890)

    def test_02_read_only_expired_nested_and_cyclic_views_keep_first_failure(self):
        count = 0
        for state in ('read_only', 'expired_view', 'expired_owner', 'nested_expired', 'cyclic_view'):
            for length in (0, 16):
                raw = bytes(range(length))
                for name in ('read_word', 'get', 'set'):
                    scalars = (0, 0x0123456789ABCDEF) if name == 'set' else (0,)
                    with self.subTest(state=state, length=length, name=name):
                        self.compare(name, ((raw, name != 'read_word'),), scalars, state)
                    count += 1
        self.assertEqual(count, 30)

    def test_03_complete_packet_buffers_transitions_and_refusals(self):
        def request(event=0, sequence=0, port=0, observation=0, mode=1):
            return struct.pack('<10Q', generator.REQUEST_MAGIC, event, sequence, port,
                               observation, mode, 0x0123456789ABCDEF, MASK, 0, 0)

        count = 0
        def entry(source, output, state):
            nonlocal count
            value = self.compare('store_file_capture',
                                 ((source, False), (output, True), (state, True)))
            count += 1
            return value

        for mode in (1, 2):
            initialized, old_steps, new_steps = entry(request(mode=mode), b'\xa5' * 96, bytes(128))
            self.assertEqual(initialized[0], ('returned', (96,)))
            self.assertLess(new_steps, old_steps)
            words = struct.unpack('<16Q', initialized[1][2])
            claimed, old_steps, new_steps = entry(
                request(1, words[4], words[3], mode=mode), b'\xa5' * 96, initialized[1][2])
            self.assertEqual(claimed[0], ('returned', (96,)))
            self.assertLess(new_steps, old_steps)
            words = struct.unpack('<16Q', claimed[1][2])
            for event, observation in ((2, 0), (2, 1), (2, 2), (3, 0), (3, 1), (4, 0), (5, 0)):
                entry(request(event, words[4], words[3], observation, mode), b'\xa5' * 96, claimed[1][2])
            if mode == 1:
                saved_state = claimed[1][2]
                saved_request = request(2, words[4], words[3], mode=mode)
        for mode in (0, 3, MASK):
            observed, _, _ = entry(request(mode=mode), b'\xa5' * 96, bytes(128))
            self.assertEqual(observed[0], ('returned', (0xfffffffd,)))
            self.assertEqual(observed[1][1:], (b'\xa5' * 96, bytes(128)))
        for offset in range(64, 80):
            source = bytearray(request())
            source[offset] = 1
            observed, _, _ = entry(bytes(source), b'\xa5' * 96, bytes(128))
            self.assertEqual(observed[0], ('returned', (0xfffffffd,)))
            self.assertEqual(observed[1][1:], (b'\xa5' * 96, bytes(128)))
        for dimension, extent in enumerate((80, 96, 128)):
            for length in (0, extent - 1, extent + 1):
                buffers = [request(), b'\xa5' * 96, bytes(128)]
                buffers[dimension] = buffers[dimension][:length].ljust(length, b'\x11')
                observed, _, _ = entry(*buffers)
                self.assertEqual(observed[0], ('returned', (0xfffffffd,)))
                self.assertEqual(observed[1], tuple(buffers))
        for offset in range(128):
            state = bytearray(saved_state)
            state[offset] ^= 1
            observed, _, _ = entry(saved_request, b'\xa5' * 96, bytes(state))
            self.assertEqual(observed[0], ('returned', (0xfffffffd,)))
            self.assertEqual(observed[1][1:], (b'\xa5' * 96, bytes(state)))
        for index, value in ((0, 0), (1, 6), (2, 0), (3, MASK), (4, 1), (5, 2), (6, 0), (7, 0)):
            words = list(struct.unpack('<10Q', saved_request))
            words[index] = value
            entry(struct.pack('<10Q', *words), b'\xa5' * 96, saved_state)
        self.assertEqual(count, 182)

    def test_04_all_41_internal_borrow_and_argument_shape_outcomes(self):
        shapes = ('active-default', 'active-read', 'active-mut', 'expired-view',
                  'expired-owner', 'expired-parent', 'cyclic-view', 'bare-owner',
                  'invalid-buffer', 'missing-buffer', 'missing-index', 'bad-index',
                  'extra-argument')

        def invoke(program, name, shape):
            owner = _Owner(-1, bytearray((19 + index * 37) % 256 for index in range(24)))
            view = _View(owner, name != 'read_word')
            views = [view]
            if shape == 'active-read':
                view.mutable = False
            elif shape == 'active-mut':
                view.mutable = True
            elif shape == 'expired-view':
                view.active = False
            elif shape == 'expired-owner':
                owner.active = False
            elif shape == 'expired-parent':
                parent = _View(owner, True, False)
                view.parent = parent
                views.append(parent)
            elif shape == 'cyclic-view':
                view.parent = view
            buffer = owner if shape == 'bare-owner' else object() if shape == 'invalid-buffer' else view
            index = 'invalid-index' if shape == 'bad-index' else 0
            arguments = [buffer, index]
            if name == 'set':
                arguments.append('invalid-value' if shape == 'bad-value' else 9327626991827298072)
            if shape == 'missing-buffer':
                arguments = []
            elif shape == 'missing-index':
                arguments = [buffer]
            elif shape == 'missing-value':
                arguments = arguments[:2]
            elif shape == 'extra-argument':
                arguments.append(91)
            machine = IndependentMachine(program, 2_000_000, 16 << 20, None, 128)
            try:
                result = machine.invoke(machine.functions[self.names[name]], arguments)
                outcome = ('returned', tuple(result))
            except Exception as error:
                outcome = ('exception', type(error), getattr(error, 'code', None), str(error))
            return (outcome, bytes(owner.data), owner.active,
                    tuple(item.active for item in views), tuple(item.mutable for item in views),
                    tuple('owner' if item.parent is owner else 'self' if item.parent is item
                          else views.index(item.parent) for item in views), machine.resources())

        count = 0
        for name in ('read_word', 'get', 'set'):
            for shape in shapes + (('missing-value', 'bad-value') if name == 'set' else ()):
                with self.subTest(name=name, shape=shape):
                    original = invoke(self.programs[0], name, shape)
                    current = invoke(self.programs[1], name, shape)
                    self.assertEqual(current, original)
                count += 1
        self.assertEqual(count, 41)


if __name__ == '__main__':
    unittest.main()
