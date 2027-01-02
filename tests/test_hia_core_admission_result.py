"""Source/VM qualification of one complete diagnostic unit, never native proof.

The private VM adapter below is the retained test convention for observing
borrowed-buffer kernel bytes.  A separate public VM witness creates and drops
real HIA owners.  Neither is a native image/ABI or whole-Core qualification.
"""
from __future__ import annotations

import ast
import copy
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import random
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_core_admission_result as result

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'examples/hia_bootstrap/core_admission_result.hepta'
OLD_SOURCE = ROOT / 'examples/hia_bootstrap/function_shape.hepta'
VALID = {'name': 'identity', 'params': [{'name': 'x', 'type': 'u32'}],
         'returns': ['u32'], 'effects': [], 'entry': 'entry', 'blocks': [
             {'id': 'entry', 'params': [{'name': 'x', 'type': 'u32'}], 'ops': [],
              'term': {'op': 'ret', 'values': ['x']}}]}


def wire(value):
    return json.dumps(value, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def exception_tuple(error):
    return None if error is None else (type(error), error.code, str(error), error.location, error.related_values)


def reference(raw, flags=0):
    from hepta.hia_program import _decode, _reference_function_shape, HIAProgramRejected
    try:
        value, _ = _decode(raw)
        _reference_function_shape(value, recursive_chain=bool(flags & 1),
                                  parameter_loan_returns=bool(flags & 2))
    except HIAProgramRejected as error:
        return exception_tuple(error)
    return None


@lru_cache(maxsize=2)
def checked(path):
    from hepta.hia_agent_assembly import assemble_program
    return assemble_program(Path(path).read_bytes())


def vm_bytes(raw, flags=0, *, original=False, state_delta=0, arena_delta=0,
             forbidden_host=True):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    from hepta.hia_function_shape_native import scratch_sizes as original_sizes
    source = OLD_SOURCE if original else SOURCE
    program = checked(str(source))
    # The VM uses real u64 wrap/bounds/trap semantics.  These externally
    # supplied test views are not claimed as a native owner/cleanup witness.
    machine = _Machine(program, 3_000_000, 256 << 20, None, 256)
    state_size, arena_size = (original_sizes if original else result.scratch_sizes)(len(raw))
    state = bytearray(state_size + state_delta)
    arena = bytearray(arena_size + arena_delta)
    flags_at = 40
    struct.pack_into('<Q', arena, flags_at, flags)
    binding = result.InvocationBinding(len(raw), sha256(raw).hexdigest(), flags,
                                       bytes.fromhex('aa017203c405e60718092a0b3c0d4e0f'),
                                       sha256(source.read_bytes()).hexdigest(), None, 'core-vm')
    if not original and len(state) >= result.TRAILER_BYTES:
        state[-result.TRAILER_BYTES:-result.TRAILER_BYTES + 16] = binding.challenge
    owners = [_Owner(-1, bytearray(raw)), _Owner(-2, state), _Owner(-3, arena)]
    views = [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)]
    entry = machine.functions['f0']
    if forbidden_host:
        with (patch('json.loads', side_effect=AssertionError('submitted bytes parsed by host')),
              patch('hepta.hia_program._reference_function_shape', side_effect=AssertionError('host diagnostic policy')),
              patch('hepta.hia_program.verify_program', side_effect=AssertionError('host input verification'))):
            returned = machine.invoke(entry, views)[0]
    else:
        returned = machine.invoke(entry, views)[0]
    return returned, bytes(state[-result.TRAILER_BYTES:]), bytes(arena), binding, machine.steps


def diagnose(raw, flags=0):
    returned, packet, arena, binding, _ = vm_bytes(raw, flags)
    with (patch('json.loads', side_effect=AssertionError('host diagnostic parser')),
          patch('hepta.hia_program._reference_function_shape', side_effect=AssertionError('host diagnostic policy'))):
        return result.decode_result(packet, arena, returned, binding)


def cases():
    """Fixed original refusal positions, including competing later faults."""
    rows = []

    def add(label, mutate=None, flags=0):
        value = copy.deepcopy(VALID)
        if mutate is not None:
            mutate(value)
        rows.append((label, wire(value), flags))

    def fn(key, value):
        return lambda v: v.__setitem__(key, value)

    def block(key, value):
        return lambda v: v['blocks'][0].__setitem__(key, value)

    def instruction(value):
        return block('ops', [value])

    ins = {'op': 'opaque', 'args': [], 'out': [], 'attrs': {}}
    add('accepted')
    add('fields', fn('extra', 0))
    add('fields-return-loans', lambda v: (v.__setitem__('extra', 0), v.__setitem__('return_loans', [None])), 2)
    add('identifier', fn('name', '__hia_reserved'))
    add('runtime', fn('name', 'malloc'))
    add('params-list', fn('params', None))
    add('params-fields', fn('params', [{'name': 'x', 'type': 'u32', 'extra': 0}]))
    add('params-name', fn('params', [{'name': 'bad-name', 'type': 'bad'}]))
    add('params-type', fn('params', [{'name': 'x', 'type': 'bad'}]))
    add('params-duplicate-before-returns', lambda v: (v.__setitem__('params', v['params'] * 2), v.__setitem__('returns', False)))
    add('returns-list', fn('returns', None))
    add('returns-type', fn('returns', ['bad']))
    add('returns-loan-version', fn('returns', ['readbuf']))
    add('return-loans-arity', fn('return_loans', []), 2)
    add('return-loans-nonloan', fn('return_loans', ['x']), 2)
    add('return-loans-permission', lambda v: (v.__setitem__('returns', ['readbuf']), v.__setitem__('return_loans', ['x'])), 2)
    add('effects', fn('effects', ['read', 'read']))
    add('entry-name', fn('entry', 'bad-name'))
    add('blocks-inventory', fn('blocks', []))
    add('block-fields', block('extra', 0))
    add('block-name', block('id', 'bad-name'))
    add('block-duplicate', lambda v: v['blocks'].append(copy.deepcopy(v['blocks'][0])))
    add('block-params-duplicate', block('params', [{'name': 'x', 'type': 'u32'}] * 2))
    add('ops-list', block('ops', None))
    add('instruction-fields', instruction({**ins, 'extra': 0}))
    add('opcode-text', instruction({**ins, 'op': 1}))
    add('args-list', instruction({**ins, 'args': None}))
    add('args-name', instruction({**ins, 'args': ['bad-name']}))
    add('outputs-duplicate', instruction({**ins, 'out': [{'name': 'y', 'type': 'u32'}] * 2}))
    add('attrs-before-ssa', instruction({**ins, 'out': [{'name': 'x', 'type': 'u32'}], 'attrs': False}))
    add('ssa-duplicate', instruction({**ins, 'out': [{'name': 'x', 'type': 'u32'}]}))
    add('term-missing', block('term', None))
    add('term-missing-op', block('term', {'op': 0}))
    add('term-unknown', block('term', {'op': 'not_known'}))
    for label, term in [('ret', {'op': 'ret', 'values': []}), ('jump', {'op': 'jump', 'target': 'next', 'args': []}),
                        ('branch', {'op': 'branch', 'cond': 'x', 'then': {'target': 'next', 'args': []},
                                    'else': {'target': 'next', 'args': []}}), ('trap', {'op': 'trap', 'code': 'user'})]:
        add('term-fields-' + label, block('term', {**term, 'extra': 0}))
    add('jump-identifier', block('term', {'op': 'jump', 'target': 'bad-name', 'args': []}))
    add('branch-identifier', block('term', {'op': 'branch', 'cond': 'bad-name', 'then': {}, 'else': {}}))
    add('edge-fields', block('term', {'op': 'branch', 'cond': 'x', 'then': {}, 'else': {}}))
    add('edge-identifier', block('term', {'op': 'branch', 'cond': 'x', 'then': {'target': 'bad-name', 'args': []}, 'else': {}}))
    add('edge-args', block('term', {'op': 'jump', 'target': 'next', 'args': None}))
    add('return-values', block('term', {'op': 'ret', 'values': ['bad-name']}))
    add('trap-code', block('term', {'op': 'trap', 'code': 'bad'}))
    add('entry-signature', block('params', []))
    add('missing-entry', fn('entry', 'other'))
    add('missing-target', block('term', {'op': 'jump', 'target': 'missing', 'args': []}))
    add('entry-incoming', block('term', {'op': 'jump', 'target': 'entry', 'args': ['x']}))
    add('edge-arity', lambda v: (v['blocks'][0].__setitem__('term', {'op': 'jump', 'target': 'next', 'args': ['x']}),
                               v['blocks'].append({'id': 'next', 'params': [], 'ops': [], 'term': {'op': 'ret', 'values': []}})))
    add('unreachable', lambda v: v['blocks'].append({'id': 'next', 'params': [], 'ops': [], 'term': {'op': 'ret', 'values': []}}))
    add('chain-version', lambda v: (v['params'][0].__setitem__('type', 'chain'), v['blocks'][0]['params'][0].__setitem__('type', 'chain')))
    # The original source positions are not inferred from duplicate spelling.
    long_name = 'z' * 128
    add('late-full-name-duplicate', lambda v: v.__setitem__('params', [
        {'name': 'x', 'type': 'u32'}, {'name': long_name, 'type': 'readbuf'},
        {'name': 'middle', 'type': 'u8'}, {'name': long_name, 'type': 'mutbuf'}]))
    add('second-block-second-output', lambda v: (
        v['blocks'][0].__setitem__('term', {'op': 'jump', 'target': 'second', 'args': []}),
        v['blocks'].append({'id': 'second', 'params': [], 'ops': [copy.deepcopy(ins),
            {**ins, 'out': [{'name': 'other', 'type': 'u8'}, {'name': 'repeat', 'type': 'u64'},
                           {'name': 'repeat', 'type': 'u64'}]}], 'term': {'op': 'ret', 'values': []}})))
    add('second-block-cross-ssa', lambda v: (
        v['blocks'][0].__setitem__('term', {'op': 'jump', 'target': 'second', 'args': ['x']}),
        v['blocks'].append({'id': 'second', 'params': [{'name': 'x', 'type': 'u32'}],
                           'ops': [], 'term': {'op': 'ret', 'values': []}})))
    return rows


class FunctionShapeResultSourceTests(unittest.TestCase):
    def test_generated_source_and_complete_classic_budget_counts(self):
        from tools.generate_hia_core_admission_result import document
        from tools.generate_hia_function_shape import document as old_document
        from hepta.hia_agent_assembly import render_assembly
        candidate = document()
        self.assertEqual(SOURCE.read_text(), render_assembly(candidate))
        self.assertEqual(OLD_SOURCE.read_text(), render_assembly(old_document()))
        self.assertLessEqual(len(SOURCE.read_bytes()), 1 << 20)
        self.assertLessEqual(len(candidate['functions']), 128)
        blocks = [b for f in candidate['functions'] for b in f['blocks']]
        self.assertLessEqual(len(blocks), 1536)
        self.assertLessEqual(sum(len(b['ops']) + 1 for b in blocks), 8192)
        self.assertLessEqual(max(len(f['blocks']) for f in candidate['functions']), 256)
        for fn in candidate['functions']:
            self.assertLessEqual(len(fn['params']), 16)
            for block in fn['blocks']:
                self.assertLessEqual(len(block['params']), 16)
        # Extra result bytes are additive.  No original language/input bound
        # or allocation component is silently replaced by compiler limits.
        from hepta.hia_function_shape_native import scratch_sizes as old_sizes
        for n in (0, 1, 100, 1 << 20, 8 << 20):
            state, arena = old_sizes(n)
            self.assertEqual(result.scratch_sizes(n), (state + result.TRAILER_BYTES, arena))

    def test_vm_full_exception_tuple_and_original_status_for_fixed_refusals(self):
        seen = set()
        for label, raw, flags in cases():
            with self.subTest(case=label):
                expected = reference(raw, flags)
                actual = diagnose(raw, flags)
                self.assertEqual(exception_tuple(actual.exception()), expected)
                self.assertEqual(actual.status, vm_bytes(raw, flags, original=True)[0])
                if actual.reason is not None:
                    seen.add(actual.reason)
        self.assertEqual(seen, set(result.REASONS) - {
            'BYTE_LIMIT', 'STRUCTURAL_LIMIT', 'JSON_SYNTAX', 'JSON_DUPLICATE'})

    def test_json_reason_first_refusal_and_original_decode_exception(self):
        rows = (b'', b'{', b'\xff', b'"\\x"', b'"\\ud800"', b'[0 0]',
                b'{"x":0,"x":"\\x"}', b'{"x" 0}', b'0 0',
                b'[' * 65 + b'0' + b']' * 65)
        for raw in rows:
            with self.subTest(raw=raw):
                actual = diagnose(raw)
                self.assertEqual(exception_tuple(actual.exception()), reference(raw))
                self.assertEqual(actual.status, vm_bytes(raw, original=True)[0])
        duplicate = diagnose(b'{"x":0,"x":"\\x"}')
        self.assertEqual(duplicate.reason, 'JSON_DUPLICATE')
        self.assertEqual(diagnose(b'"\\x"').json_reason, 4)
        self.assertEqual(diagnose(b'[' * 65 + b'0' + b']' * 65).reason, 'STRUCTURAL_LIMIT')

    def test_schema_feature_combinations_and_multi_fault_order(self):
        from tools.generate_hia_function_shape import TYPES
        for typ in TYPES:
            for flags in range(4):
                fn = copy.deepcopy(VALID)
                fn['params'][0]['type'] = fn['blocks'][0]['params'][0]['type'] = typ
                fn['returns'] = [typ]
                if flags & 2:
                    fn['return_loans'] = ['x' if typ in ('readbuf', 'mutbuf') else None]
                raw = wire(fn)
                with self.subTest(type=typ, flags=flags):
                    self.assertEqual(exception_tuple(diagnose(raw, flags).exception()), reference(raw, flags))
        rng = random.Random(495900)
        for _ in range(40):
            fn = copy.deepcopy(VALID)
            for _ in range(rng.randint(2, 4)):
                candidates = [fn]
                blocks = fn.get('blocks')
                if type(blocks) is list and blocks and type(blocks[0]) is dict and blocks[0]:
                    candidates.append(blocks[0])
                target = rng.choice(candidates)
                target[rng.choice(tuple(target))] = rng.choice((None, False, 0, 'bad-name', [], {}))
            raw = wire(fn)
            self.assertEqual(exception_tuple(diagnose(raw).exception()), reference(raw))

    def test_public_vm_owner_witness(self):
        from tools.hia_selfhost_bulk import Body
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import execute_program
        raw = wire(VALID)
        state_size, arena_size = result.scratch_sizes(len(raw))
        body = Body(0)
        owners, views = [], []
        for size, initial in ((len(raw), raw), (state_size, b''), (arena_size, b'')):
            owner = body.value('buffer', 'buffer.new', [body.const('usize', size)])
            view = body.value('mutbuf', 'borrow.mut', [owner])
            for index, value in enumerate(initial):
                if value:
                    body.effect('buffer.store', [view, body.const('usize', index), body.const('u8', value)])
            owners.append(owner)
            views.append(view)
        body.effect('loan.end', [views[0]])
        views[0] = body.value('readbuf', 'borrow.read', [owners[0]])
        returned = body.value('u32', 'call', views, {'function': 'f0'})
        for view in views:
            body.effect('loan.end', [view])
        for owner in owners:
            body.effect('owner.drop', [owner])
        text = ('hia-asm.v1 hepta.hia.program.v8 result_owner_observer\n'
                'fn observe() -> (u32) effects(alloc,read,write,trap) entry(b0)\nblock b0()\n'
                + body.text() + '  ret(' + returned + ')\nend\n' + SOURCE.read_text().split('\n', 1)[1])
        observation = execute_program(assemble_program(text), 'observe', [], max_steps=3_000_000)
        self.assertEqual((observation['status'], observation['result']), ('returned', 0))
        self.assertEqual(observation['resources']['live_owners'], 0)
        self.assertEqual(observation['resources']['live_local_loans'], 0)

    def test_declaration_acceptance_does_not_admit_body_or_exports(self):
        from hepta.hia_program import HIAProgramRejected, verify_program
        fn = copy.deepcopy(VALID)
        fn['blocks'][0]['ops'] = [{'op': 'not_an_opcode', 'args': [], 'out': [], 'attrs': {}}]
        self.assertTrue(diagnose(wire(fn)).declaration_accepted)
        with self.assertRaisesRegex(HIAProgramRejected, 'E_HIA_OPCODE'):
            verify_program({'schema': 'hepta.hia.program.v8', 'module': 'scope', 'functions': [fn]})
        fn = copy.deepcopy(VALID)
        self.assertTrue(diagnose(wire(fn)).declaration_accepted)
        with self.assertRaisesRegex(HIAProgramRejected, 'E_HIA_CALL'):
            verify_program({'schema': 'hepta.hia.program.v8', 'module': 'scope',
                            'functions': [fn], 'exports': ['missing']})


class FunctionShapeResultProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fn = copy.deepcopy(VALID)
        fn['params'] *= 2
        cls.observation = vm_bytes(wire(fn))

    def test_exact_location_None_fields_and_related_values(self):
        returned, packet, arena, binding, _ = self.observation
        actual = result.decode_result(packet, arena, returned, binding)
        self.assertEqual(dict(actual.location), {
            'function': 'identity', 'definition_list': '/params', 'kind': 'duplicate_definition',
            'value': 'x', 'definition_index': 1, 'previous_definition_index': 0})
        self.assertEqual(actual.related_values, ('x',))
        self.assertEqual(actual.message_parameters, (('where', 'function parameters'), ('name', 'x')))
        self.assertNotIn('function_index', dict(actual.location))
        self.assertIsNone(diagnose(wire({**VALID, 'returns': None})).exception().location)

    def test_malformed_packet_or_cross_invocation_never_falls_back(self):
        returned, packet, arena, binding, _ = self.observation
        changes = {2: 0, 3: 2, 4: 2, 5: 0, 6: 999, 7: binding.input_bytes + 1,
                   8: 3, 9: 7, 10: 8, 11: 0, 12: len(arena), 13: 129,
                   14: 1, 15: 1, 16: len(arena), 17: 129, 18: 4,
                   19: 1, 20: 1, 21: 0, 22: 1, 23: 1, 24: 1, 33: 1, 39: 1}
        for index, value in changes.items():
            corrupt = bytearray(packet)
            struct.pack_into('<Q', corrupt, index * 8, value)
            with self.subTest(word=index), self.assertRaises(result.ResultProtocolError):
                result.decode_result(bytes(corrupt), arena, returned, binding)
        for other in (replace(binding, challenge=b'Z' * 16), replace(binding, flags=1),
                      replace(binding, input_bytes=binding.input_bytes + 1)):
            with self.assertRaises(result.ResultProtocolError):
                result.decode_result(packet, arena, returned, other)
        for other in (packet[:-1], packet + b'\0', bytearray(packet)):
            with self.assertRaises(result.ResultProtocolError):
                result.decode_result(other, arena, returned, binding)

    def test_arena_tampering_or_short_scratch_is_protocol_failure(self):
        returned, packet, arena, binding, _ = self.observation
        for index, value in ((0, 0), (8, 0), (16, len(arena) + 1), (24, len(arena) + 1),
                             (32, 0), (40, 0), (48, 0), (56, 1)):
            corrupted = bytearray(arena)
            struct.pack_into('<Q', corrupted, index, value)
            with self.subTest(offset=index), self.assertRaises(result.ResultProtocolError):
                result.decode_result(packet, bytes(corrupted), returned, binding)
        for state_delta, arena_delta in ((-1, 0), (0, -1)):
            returned, packet, arena, binding, _ = vm_bytes(wire(VALID), state_delta=state_delta,
                                                         arena_delta=arena_delta)
            self.assertEqual(returned, result.ABI)
            with self.assertRaises(result.ResultProtocolError):
                result.decode_result(packet, arena, returned, binding)

    def test_current_shape_reserve_shortfall_is_rejected_before_policy(self):
        from hepta.hia_core_diagnostic_protocol import diagnostic_scratch_bytes
        # The result ABI keeps the complete current shape allocation, even
        # though its own separate protocol does not write the structural table.
        # Removing that reserve recreated the accepted legacy-sized call.
        raw = wire(VALID)
        missing = diagnostic_scratch_bytes(len(raw))
        self.assertGreater(missing, 0)
        for state_delta in (-1, -missing, -missing - 1):
            with self.subTest(state_delta=state_delta):
                returned, packet, arena, binding, _ = vm_bytes(raw, state_delta=state_delta)
                self.assertEqual(returned, result.ABI)
                with self.assertRaises(result.ResultProtocolError):
                    result.decode_result(packet, arena, returned, binding)

    def test_short_scratch_rejection_tracks_current_capacity_boundaries(self):
        # Empty, odd/even, power-of-two slot transitions, and the node-cap
        # transition are actual VM calls. No JSON policy runs for these
        # insufficient buffers; the host allocator supplies the oracle.
        for size in (0, 1, 2, 62, 63, 254, 255, 524284, 524285, 524287):
            for state_delta, arena_delta in ((-1, 0), (0, -1)):
                with self.subTest(source_bytes=size, state_delta=state_delta, arena_delta=arena_delta):
                    returned, packet, arena, binding, _ = vm_bytes(
                        b' ' * size, state_delta=state_delta, arena_delta=arena_delta)
                    self.assertEqual(returned, result.ABI)
                    with self.assertRaises(result.ResultProtocolError):
                        result.decode_result(packet, arena, returned, binding)

    def test_complete_and_surplus_scratch_preserve_the_full_diagnostic(self):
        duplicate = copy.deepcopy(VALID)
        duplicate['params'] *= 2
        for raw in (wire(VALID), wire(duplicate)):
            expected = reference(raw)
            for state_delta, arena_delta in ((0, 0), (8, 0), (0, 8), (8, 8)):
                with self.subTest(source=raw, state_delta=state_delta, arena_delta=arena_delta):
                    returned, packet, arena, binding, _ = vm_bytes(
                        raw, state_delta=state_delta, arena_delta=arena_delta)
                    actual = result.decode_result(packet, arena, returned, binding)
                    self.assertEqual(exception_tuple(actual.exception()), expected)

    def test_explicit_selection_rechecks_actual_files_after_the_call(self):
        # Loader is mocked: this checks real file-custody rejection, not a
        # native mapping or executable proof.  No candidate native code runs.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'source.hepta'
            source.write_bytes(SOURCE.read_bytes())
            image = root / 'image.bin'
            image.write_bytes(b'not executed')
            manifest = root / 'manifest.json'
            value = {'schema': result.IMAGE_SCHEMA, 'source_sha256': sha256(source.read_bytes()).hexdigest(),
                     'image_path': image.name, 'image_sha256': sha256(image.read_bytes()).hexdigest(),
                     'compiler_sha256': 'a' * 64}
            manifest.write_text(json.dumps(value))
            manifest_sha = sha256(manifest.read_bytes()).hexdigest()
            fake = object.__new__(result.NativeFunctionShapeResult)
            fake.image_sha256 = value['image_sha256']
            fake.admitted_source_sha256 = value['source_sha256']
            fake.admitted_manifest_sha256 = manifest_sha
            with (patch.object(result, 'source_path', return_value=source),
                  patch('hepta.hia_json_preflight_native._installed_json_image', return_value=fake)):
                selected = result.FunctionShapeResultSelection(str(manifest), manifest_sha)
                with patch.object(result.NativeFunctionShapeResult, 'diagnose', side_effect=lambda *a, **k: image.write_bytes(b'changed')):
                    with self.assertRaisesRegex(ValueError, 'selected file changed'):
                        selected.diagnose(wire(VALID))
                with self.assertRaisesRegex(ValueError, 'selected file changed'):
                    selected.check()


if __name__ == '__main__':
    unittest.main()
