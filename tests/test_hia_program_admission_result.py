"""Source/VM checks for one explicit primitive-program diagnostic boundary.

No native image is executed here. The _decode input contract, including host
integer materialization, and full body/composite admission are separate
boundaries; explicit tests preserve that distinction.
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
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_program_admission_result as result
from hepta import hia_core_admission_result as function_result
from tests import test_hia_core_admission_result as function_cases

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'examples/hia_bootstrap/program_admission_result.hepta'
from hepta.hia_program_shape_native import SOURCE as OLD_SOURCE
VALID_FUNCTION = copy.deepcopy(function_cases.VALID)
VALID = {'schema': 'hepta.hia.program.v8', 'module': 'diagnostics',
         'functions': [copy.deepcopy(VALID_FUNCTION)]}

def wire(value):
    return json.dumps(value, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

def exception_tuple(error):
    if error is None:
        return None
    return (type(error), error.code, str(error),
            None if error.location is None else tuple(error.location.items()),
            error.related_values)

def reference(raw):
    from hepta.hia_program import _decode, _reference_primitive_structure
    from hepta.hia_program import _reference_function_shape, HIAProgramRejected
    try:
        value, _ = _decode(raw)
        with patch('hepta.hia_program._function_shape', side_effect=_reference_function_shape):
            _reference_primitive_structure(value)
    except HIAProgramRejected as error:
        return exception_tuple(error)
    return None

@lru_cache(maxsize=2)
def checked(path):
    from hepta.hia_agent_assembly import assemble_program
    return assemble_program(Path(path).read_bytes())

def vm_bytes(raw, *, original=False, state_delta=0, arena_delta=0):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    from hepta.hia_function_shape_native import scratch_sizes as old_sizes
    source_path = OLD_SOURCE if original else SOURCE
    program = checked(str(source_path))
    machine = _Machine(program, 3_000_000, 256 << 20, None, 256)
    state_size, arena_size = (old_sizes if original else result.scratch_sizes)(len(raw))
    state = bytearray(state_size + state_delta)
    arena = bytearray(arena_size + arena_delta)
    binding = result.InvocationBinding(
        len(raw), sha256(raw).hexdigest(), 0, bytes.fromhex('8b02ac11be3094df2ee3066c99a17720'),
        sha256(source_path.read_bytes()).hexdigest(), None, 'core-vm')
    if not original and len(state) >= result.TRAILER_BYTES:
        state[-result.TRAILER_BYTES:-result.TRAILER_BYTES + 16] = binding.challenge
    source = bytearray(raw)
    owners = [_Owner(-1, source), _Owner(-2, state), _Owner(-3, arena)]
    views = [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)]
    with (patch('json.loads', side_effect=AssertionError('host submitted JSON parser')),
          patch('hepta.hia_program._reference_primitive_structure', side_effect=AssertionError('host program policy')),
          patch('hepta.hia_program._reference_function_shape', side_effect=AssertionError('host function policy')),
          patch('hepta.hia_program.verify_program', side_effect=AssertionError('host input verifier'))):
        returned = machine.invoke(machine.functions['f0'], views)[0]
    if source != raw:
        raise AssertionError('HIA changed borrowed read-only input')
    return returned, bytes(state[-result.TRAILER_BYTES:]), bytes(arena), binding, machine.steps

def diagnose(raw):
    returned, packet, arena, binding, _ = vm_bytes(raw)
    with (patch('json.loads', side_effect=AssertionError('host diagnostic parser')),
          patch('hepta.hia_program._reference_primitive_structure', side_effect=AssertionError('host diagnostic policy')),
          patch('hepta.hia_program._reference_function_shape', side_effect=AssertionError('host function policy'))):
        return result.decode_result(packet, arena, returned, binding)

def cases():
    rows = []
    def add(label, mutate=None):
        value = copy.deepcopy(VALID)
        if mutate:
            mutate(value)
        rows.append((label, wire(value)))
    def set_root(key, value):
        return lambda p: p.__setitem__(key, value)
    add('accepted')
    add('program-fields', set_root('extra', None))
    add('program-fields-exports', lambda p: (p.__setitem__('exports', []), p.__setitem__('extra', 0)))
    add('schema', set_root('schema', 'hepta.hia.program.v10'))
    add('module', set_root('module', 'bad-name'))
    add('functions-list', set_root('functions', None))
    add('functions-empty', set_root('functions', []))
    add('duplicate-function', lambda p: p['functions'].append(copy.deepcopy(p['functions'][0])))
    add('exports-list', set_root('exports', None))
    add('exports-name', set_root('exports', ['identity', 'bad-name']))
    add('exports-duplicate', set_root('exports', ['missing', 'missing']))
    add('exports-missing', set_root('exports', ['missing']))
    add('exports-parameter-resource', lambda p: (
        p['functions'][0]['params'][0].__setitem__('type', 'buffer'),
        p['functions'][0]['blocks'][0]['params'][0].__setitem__('type', 'buffer'),
        p.__setitem__('exports', ['identity'])))
    add('exports-return-resource', lambda p: (
        p['functions'][0].__setitem__('returns', ['buffer']),
        p.__setitem__('exports', ['identity'])))
    add('exports-empty', set_root('exports', []))
    add('exports-explicit', set_root('exports', ['identity']))
    add('duplicate-with-earlier-function-fault', lambda p: (
        p['functions'].append(copy.deepcopy(p['functions'][0])),
        p['functions'][1]['blocks'][0].__setitem__('ops', None)))
    add('duplicate-with-later-function-fault', lambda p: (
        p['functions'].extend([copy.deepcopy(p['functions'][0]), None])))
    add('exports-later-invalid-before-duplicate', set_root('exports', ['identity', 'identity', 'bad-name']))
    add('exports-later-duplicate-before-missing', set_root('exports', ['missing', 'identity', 'identity']))
    add('exports-missing-before-resource', lambda p: (
        p['functions'][0].__setitem__('returns', ['buffer']),
        p.__setitem__('exports', ['missing', 'identity'])))
    add('exports-resource-before-missing', lambda p: (
        p['functions'][0].__setitem__('returns', ['buffer']),
        p.__setitem__('exports', ['identity', 'missing'])))
    add('duplicate-nonzero-previous-index', lambda p: (
        p['functions'].extend([copy.deepcopy(p['functions'][0]) for _ in range(3)]),
        p['functions'][1].__setitem__('name', 'second'),
        p['functions'][2].__setitem__('name', 'third'),
        p['functions'][3].__setitem__('name', 'second')))
    for label, raw, flags in function_cases.cases():
        fn = json.loads(raw)
        value = {'schema': 'hepta.hia.program.v8' if flags & 2 else 'hepta.hia.program.v6',
                 'module': 'function_cases', 'functions': [copy.deepcopy(VALID_FUNCTION), fn]}
        value['functions'][0]['name'] = 'prior'
        rows.append(('function-' + label, wire(value)))
    return rows

class ProgramStructureResultSourceTests(unittest.TestCase):
    def test_00_generated_source_and_complete_classic_capacity(self):
        from tools.generate_hia_program_admission_result import document, source_program
        from tools.generate_hia_core_admission_result import source_program as function_author
        from tools.generate_hia_program_shape import source_program as program_author
        from hepta.hia_agent_assembly import render_assembly
        candidate = document()
        self.assertEqual(SOURCE.read_text(), render_assembly(candidate))
        self.assertLessEqual(len(SOURCE.read_bytes()), 1 << 20)
        blocks = [b for fn in candidate['functions'] for b in fn['blocks']]
        self.assertLessEqual(len(candidate['functions']), 128)
        self.assertLessEqual(len(blocks), 1536)
        self.assertLessEqual(sum(len(b['ops']) + 1 for b in blocks), 8192)
        self.assertLessEqual(max(len(fn['blocks']) for fn in candidate['functions']), 256)
        self.assertLessEqual(max(len(fn['params']) for fn in candidate['functions']), 16)
        self.assertLessEqual(max(len(b['params']) for b in blocks), 16)
        authored = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(source_program()).body}
        old = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(function_author()).body}
        for name in old.keys() - {'admission_result', 'function_shape', 'symbol'}:
            self.assertEqual(authored[name], old[name], name)
        old_program = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(program_author()).body}
        self.assertEqual(authored['symbol'], old_program['symbol'])
        self.assertEqual(authored['schema_version'], old_program['schema_version'])
        from hepta.hia_function_shape_native import scratch_sizes as old_sizes
        for n in (0, 1, 100, 1 << 20, 8 << 20):
            state, arena = old_sizes(n)
            self.assertEqual(result.scratch_sizes(n), (state + result.TRAILER_BYTES, arena))
        self.assertEqual((result.MAX_BYTES, result.MAX_NODES, result.MAX_DEPTH,
                          result.MAX_BLOCKS, result.MAX_FUNCTIONS),
                         (8 << 20, 262144, 64, 4096, 1024))

    def test_10_full_tuples_and_retained_status_all_fixed_refusals(self):
        global_seen, function_seen = set(), set()
        for label, raw in cases():
            with self.subTest(case=label):
                expected = reference(raw)
                actual = diagnose(raw)
                self.assertEqual(exception_tuple(actual.exception()), expected)
                self.assertEqual(actual.status, vm_bytes(raw, original=True)[0])
                if actual.reason:
                    global_seen.add(actual.reason)
                if actual.reason == 'FUNCTION_SHAPE':
                    function_seen.add(actual.nested_reason)
        self.assertEqual(global_seen, set(result.REASONS) - {'JSON_SCAN'})
        self.assertEqual(function_seen, set(function_result.REASONS) - {
            'BYTE_LIMIT', 'STRUCTURAL_LIMIT', 'JSON_SYNTAX', 'JSON_DUPLICATE'})

    def test_20_original_unvalidated_function_names_and_exact_None_location(self):
        names = (None, False, 0, [], {}, '', '雪', '𝄞', '\0', 'bad-name',
                 'x' * 128, 'x' * 129, '雪' * 129, 'z' * 513)
        for name in names:
            for extra in (False, True):
                value = copy.deepcopy(VALID)
                prior = copy.deepcopy(VALID_FUNCTION)
                prior['name'] = 'prior'
                fn = value['functions'][0]
                fn['name'] = name
                if extra:
                    fn['extra'] = 0
                value['functions'] = [prior, fn]
                raw = wire(value)
                with self.subTest(name=name, earlier_fields_fault=extra):
                    diagnostic = diagnose(raw)
                    self.assertEqual(exception_tuple(diagnostic.exception()), reference(raw))
                    if diagnostic.status and isinstance(name, str):
                        self.assertEqual(dict(diagnostic.location)['function'], name)
                        self.assertEqual(dict(diagnostic.location)['function_index'], 1)
                    elif diagnostic.status:
                        self.assertIsNone(diagnostic.location)
        for fn in (None, [], False, {'name': None}, {'extra': 0}):
            value = copy.deepcopy(VALID)
            value['functions'] = [fn]
            diagnostic = diagnose(wire(value))
            self.assertEqual(exception_tuple(diagnostic.exception()), reference(wire(value)))
            self.assertIsNone(diagnostic.location)

    def test_30_schema_native_features_and_type_catalog(self):
        from tools.generate_hia_function_shape import TYPES
        for version in range(1, 10):
            value = copy.deepcopy(VALID)
            value['schema'] = 'hepta.hia.program.v' + str(version)
            self.assertEqual(exception_tuple(diagnose(wire(value)).exception()), reference(wire(value)))
        for version in (6, 7, 8):
            for typ in TYPES:
                value = copy.deepcopy(VALID)
                value['schema'] = 'hepta.hia.program.v' + str(version)
                fn = value['functions'][0]
                fn['params'][0]['type'] = fn['blocks'][0]['params'][0]['type'] = typ
                fn['returns'] = [typ]
                if version >= 8:
                    fn['return_loans'] = ['x' if typ in ('readbuf', 'mutbuf') else None]
                with self.subTest(version=version, type=typ):
                    self.assertEqual(exception_tuple(diagnose(wire(value)).exception()), reference(wire(value)))

    def test_35_original_JSON_escape_and_nonBMP_name_spellings(self):
        value = copy.deepcopy(VALID)
        value['functions'][0]['name'] = 'NAME_TOKEN'
        for spelling, decoded in ((b'"\\u96ea"', '雪'),
                                  (b'"\\ud834\\udd1e"', '𝄞'),
                                  (b'"\\u0000"', '\0'),
                                  (b'"a\\\\b"', 'a\\b'),
                                  (b'"a\\\"b"', 'a"b')):
            raw = wire(value).replace(b'"NAME_TOKEN"', spelling)
            actual = diagnose(raw)
            self.assertEqual(exception_tuple(actual.exception()), reference(raw))
            self.assertEqual(dict(actual.location)['function'], decoded)

    def test_40_json_first_refusal_and_full_original_tuple(self):
        rows = (b'', b'{', b'\xff', b'"\x00"', b'"\\x"', b'"\\ud800"',
                b'[0 0]', b'{"x":0,"x":"\\x"}', b'{"x" 0}', b'0 0', b'1.5',
                b'[' * 64 + b'0' + b']' * 64,
                b'[' * 65 + b'0' + b']' * 65)
        for raw in rows:
            with self.subTest(wire=raw):
                actual = diagnose(raw)
                self.assertEqual(exception_tuple(actual.exception()), reference(raw))
                self.assertEqual(actual.status, vm_bytes(raw, original=True)[0])
        self.assertEqual(diagnose(b'{"x":0,"x":"\\x"}').nested_reason, 'JSON_DUPLICATE')
        self.assertEqual(diagnose(b'"\\x"').json_reason, 4)
        self.assertEqual(diagnose(b'[' * 65 + b'0' + b']' * 65).nested_reason, 'STRUCTURAL_LIMIT')

    def test_45_all_outer_stage_first_errors_are_preserved(self):
        value = {'extra': 0, 'schema': 'bad', 'module': 'bad-name',
                 'functions': [], 'exports': None}
        stages = (('PROGRAM_FIELDS', None), ('PROGRAM_SCHEMA', 'extra'),
                  ('MODULE_IDENTIFIER', 'schema'), ('FUNCTION_INVENTORY', 'module'),
                  ('EXPORTS_LIST', 'functions'))
        for expected_reason, repair in stages:
            if repair == 'extra':
                del value['extra']
            elif repair == 'schema':
                value['schema'] = VALID['schema']
            elif repair == 'module':
                value['module'] = VALID['module']
            elif repair == 'functions':
                value['functions'] = copy.deepcopy(VALID['functions'])
            actual = diagnose(wire(value))
            self.assertEqual(actual.reason, expected_reason)
            self.assertEqual(exception_tuple(actual.exception()), reference(wire(value)))

    def test_50_deterministic_multi_fault_refusal_order(self):
        rng = random.Random(28773)
        values = (None, False, 0, 'bad-name', [], {}, ['missing', 'missing'])
        for _ in range(40):
            value = copy.deepcopy(VALID)
            value['exports'] = ['identity']
            for _ in range(rng.randrange(2, 5)):
                targets = [value]
                functions = value.get('functions')
                if type(functions) is list and functions and type(functions[0]) is dict and functions[0]:
                    targets.append(functions[0])
                    blocks = functions[0].get('blocks')
                    if type(blocks) is list and blocks and type(blocks[0]) is dict and blocks[0]:
                        targets.append(blocks[0])
                target = rng.choice(targets)
                target[rng.choice(tuple(target))] = copy.deepcopy(rng.choice(values))
            raw = wire(value)
            self.assertEqual(exception_tuple(diagnose(raw).exception()), reference(raw))

    def test_60_body_and_outer_host_bridge_are_separate_boundaries(self):
        from hepta.hia_program import HIAProgramRejected, verify_program
        value = copy.deepcopy(VALID)
        value['functions'][0]['blocks'][0]['ops'] = [
            {'op': 'not_an_opcode', 'args': [], 'out': [], 'attrs': {}}]
        self.assertTrue(diagnose(wire(value)).structure_accepted)
        with self.assertRaisesRegex(HIAProgramRejected, 'E_HIA_OPCODE'):
            verify_program(value)
        # Raw scanner retains integer lexemes. The Python decimal-conversion
        # limit belongs to _decode, not this primitive structure pass.
        value['functions'][0]['blocks'][0]['ops'][0]['attrs'] = {'n': 'INTEGER_TOKEN'}
        raw = wire(value).replace(b'"INTEGER_TOKEN"', b'1' * 4301)
        self.assertTrue(diagnose(raw).structure_accepted)
        self.assertEqual(vm_bytes(raw, original=True)[0], 0)
        limit = sys.get_int_max_str_digits()
        expected = reference(raw)
        if limit and limit < 4301:
            self.assertEqual(expected[1:3], ('E_HIA_FORMAT', 'E_HIA_FORMAT: invalid/deep UTF-8 JSON'))
        else:
            self.assertIsNone(expected)

    def test_65_raw_core_numbers_keep_the_existing_integer_only_wire_contract(self):
        # These are valid JSON number spellings, but not Core wire integers.
        # Even opaque instruction attrs pass through this scanner boundary.
        # Keep parity with both the retained raw image and ordinary _decode;
        # the separate full-JSON Agent data decoder has a different domain.
        value = copy.deepcopy(VALID)
        value['functions'][0]['blocks'][0]['ops'] = [
            {'op': 'not_an_opcode', 'args': [], 'out': [],
             'attrs': {'n': 'NUMBER_TOKEN'}}]
        template = wire(value)
        self.assertEqual(template.count(b'"NUMBER_TOKEN"'), 1)
        for number in (b'1.0', b'1e0', b'-0.0', b'1e999'):
            raw = template.replace(b'"NUMBER_TOKEN"', number)
            with self.subTest(number=number):
                expected = reference(raw)
                self.assertEqual(expected[1:3], (
                    'E_HIA_FORMAT', 'E_HIA_FORMAT: invalid/deep UTF-8 JSON'))
                actual = diagnose(raw)
                self.assertEqual(actual.status, 0xffffffff)
                self.assertEqual(actual.status, vm_bytes(raw, original=True)[0])
                self.assertEqual(actual.reason, 'JSON_SCAN')
                self.assertEqual(exception_tuple(actual.exception()), expected)

    def test_70_public_VM_owner_witness(self):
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
        text = ('hia-asm.v1 hepta.hia.program.v8 program_result_owner_observer\n'
                'fn observe() -> (u32) effects(alloc,read,write,trap) entry(b0)\nblock b0()\n'
                + body.text() + '  ret(' + returned + ')\nend\n'
                + SOURCE.read_text().split('\n', 1)[1])
        observation = execute_program(assemble_program(text), 'observe', [], max_steps=3_000_000)
        self.assertEqual((observation['status'], observation['result']), ('returned', 0))
        self.assertEqual(observation['resources']['live_owners'], 0)
        self.assertEqual(observation['resources']['live_local_loans'], 0)

class ProgramStructureResultProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = copy.deepcopy(VALID)
        value['functions'].insert(0, copy.deepcopy(VALID_FUNCTION))
        value['functions'][0]['name'] = 'prior'
        value['functions'][1]['params'] *= 2
        cls.observation = vm_bytes(wire(value))
        value = copy.deepcopy(VALID)
        value['functions'][0]['name'] = '雪𝄞' * 65
        cls.raw_name_observation = vm_bytes(wire(value))

    def test_10_exact_outer_location_and_ordered_related_values(self):
        returned, packet, arena, binding, _ = self.observation
        actual = result.decode_result(packet, arena, returned, binding)
        self.assertEqual(actual.location, (
            ('function', 'identity'), ('definition_list', '/params'),
            ('kind', 'duplicate_definition'), ('value', 'x'),
            ('definition_index', 1), ('previous_definition_index', 0), ('function_index', 1)))
        self.assertEqual(actual.related_values, ('x',))
        self.assertEqual(actual.message_parameters, (('where', 'function parameters'), ('name', 'x')))
        self.assertEqual(actual.reason, 'FUNCTION_SHAPE')
        self.assertEqual(actual.nested_reason, 'PARAMETER_DUPLICATE')
        self.assertEqual(actual.binding.flags, 0)
        self.assertEqual(struct.unpack_from('<Q', packet, result.OUTER_BYTES + 64)[0], 3)

    def test_20_outer_and_embedded_corruption_never_becomes_language_refusal(self):
        returned, packet, arena, binding, _ = self.observation
        changes = {
            0: 0, 1: 0, 2: 0, 3: 2, 4: 1, 5: 0, 6: 999,
            7: binding.input_bytes + 1, 8: 1, 9: 0, 10: 0, 11: 0,
            12: 1024, 13: 1, 14: 1, 15: 1, 16: 1, 17: 0, 18: 0, 19: 1, 23: 1,
        }
        for index, value in changes.items():
            corrupt = bytearray(packet)
            struct.pack_into('<Q', corrupt, index * 8, value)
            with self.subTest(outer_word=index), self.assertRaises(result.ResultProtocolError):
                result.decode_result(bytes(corrupt), arena, returned, binding)
        for index, value in {2: 0, 3: 2, 4: 2, 5: 0, 6: 999, 7: 0, 8: 0,
                             9: 0, 11: 0, 12: len(arena), 13: 129, 16: 0,
                             18: 4, 19: 1, 21: 0, 33: 1, 39: 1}.items():
            corrupt = bytearray(packet)
            struct.pack_into('<Q', corrupt, result.OUTER_BYTES + index * 8, value)
            with self.subTest(embedded_word=index), self.assertRaises(result.ResultProtocolError):
                result.decode_result(bytes(corrupt), arena, returned, binding)
        for other in (replace(binding, challenge=b'Z' * 16), replace(binding, flags=1),
                      replace(binding, input_bytes=binding.input_bytes + 1)):
            with self.assertRaises(result.ResultProtocolError):
                result.decode_result(packet, arena, returned, other)
        for other in (packet[:-1], packet + b'\0', bytearray(packet)):
            with self.assertRaises(result.ResultProtocolError):
                result.decode_result(other, arena, returned, binding)
        for other in (0, result.ABI, True, float(returned)):
            with self.assertRaises(result.ResultProtocolError):
                result.decode_result(packet, arena, other, binding)

    def test_30_outer_frame_is_checked_before_embedded_projection(self):
        returned, packet, arena, binding, _ = self.observation
        with patch.object(function_result, 'decode_result', side_effect=AssertionError('projection before frame validation')):
            for index, value in ((2, 0), (4, 1), (5, 0), (6, 999), (12, 1024),
                                 (14, 1), (17, 0), (19, 1)):
                corrupt = bytearray(packet)
                struct.pack_into('<Q', corrupt, index * 8, value)
                with self.subTest(word=index), self.assertRaises(result.ResultProtocolError):
                    result.decode_result(bytes(corrupt), arena, returned, binding)
            with self.assertRaises(result.ResultProtocolError):
                result.decode_result(packet[:-1], arena, returned, binding)

    def test_40_raw_UTF8_spans_do_not_alias_arena_header_or_escape_bounds(self):
        returned, packet, arena, binding, _ = self.raw_name_observation
        actual = result.decode_result(packet, arena, returned, binding)
        self.assertEqual(dict(actual.location)['function'], '雪𝄞' * 65)
        for index, value in ((14, 0), (14, len(arena)), (15, result.MAX_BYTES + 1)):
            corrupt = bytearray(packet)
            struct.pack_into('<Q', corrupt, index * 8, value)
            with self.subTest(word=index, value=value), self.assertRaises(result.ResultProtocolError):
                result.decode_result(bytes(corrupt), arena, returned, binding)
        for index, value in ((0, 0), (8, 0), (16, len(arena) + 1), (24, len(arena) + 1),
                             (32, 0), (40, 0), (48, 0), (56, 1)):
            corrupt = bytearray(arena)
            struct.pack_into('<Q', corrupt, index, value)
            with self.subTest(arena_offset=index), self.assertRaises(result.ResultProtocolError):
                result.decode_result(packet, bytes(corrupt), returned, binding)
        corrupt = bytearray(arena)
        start = struct.unpack_from('<Q', packet, 14 * 8)[0]
        corrupt[start] = 255
        with self.assertRaises(result.ResultProtocolError):
            result.decode_result(packet, bytes(corrupt), returned, binding)

    def test_50_short_scratch_never_projects_a_language_error(self):
        for state_delta, arena_delta in ((-1, 0), (0, -1)):
            returned, packet, arena, binding, _ = vm_bytes(
                wire(VALID), state_delta=state_delta, arena_delta=arena_delta)
            self.assertEqual(returned, result.ABI)
            with self.assertRaises(result.ResultProtocolError):
                result.decode_result(packet, arena, returned, binding)

    def test_60_explicit_selection_rechecks_each_real_file_after_call(self):
        # The loader is mocked. These are real file-drift refusal controls,
        # never native loaded-byte, owner, execution or mapping witnesses.
        for target in ('manifest', 'source', 'image'):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                source = root / 'source.hepta'
                source.write_bytes(SOURCE.read_bytes())
                image = root / 'image.bin'
                image.write_bytes(b'not executed')
                manifest = root / 'manifest.json'
                value = {
                    'schema': result.IMAGE_SCHEMA, 'source_sha256': sha256(source.read_bytes()).hexdigest(),
                    'image_path': image.name, 'image_sha256': sha256(image.read_bytes()).hexdigest(),
                    'compiler_sha256': 'a' * 64}
                manifest.write_text(json.dumps(value))
                manifest_sha = sha256(manifest.read_bytes()).hexdigest()
                fake = object.__new__(result.NativeProgramStructureResult)
                fake.image_sha256 = value['image_sha256']
                fake.admitted_source_sha256 = value['source_sha256']
                fake.admitted_manifest_sha256 = manifest_sha
                with (patch.object(result, 'source_path', return_value=source),
                      patch('hepta.hia_json_preflight_native._installed_json_image', return_value=fake)):
                    selected = result.ProgramStructureResultSelection(str(manifest), manifest_sha)
                    changed = {'manifest': manifest, 'source': source, 'image': image}[target]
                    with patch.object(result.NativeProgramStructureResult, 'diagnose',
                                      side_effect=lambda *a: changed.write_bytes(b'changed')):
                        with self.assertRaisesRegex(ValueError, 'selected file changed'):
                            selected.diagnose(wire(VALID))
                    with self.assertRaisesRegex(ValueError, 'selected file changed'):
                        selected.check()

    def test_70_public_API_exact_bytes_and_out_of_profile_refusal(self):
        image = object.__new__(result.NativeProgramStructureResult)
        for value in (None, 'text', bytearray(b'{}'), {}, True):
            with self.assertRaises(TypeError):
                image.diagnose(value)
        with self.assertRaises(ValueError):
            image.diagnose(b' ' * (result.MAX_BYTES + 1))
        with self.assertRaises(TypeError):
            image.diagnose(b'{}', recursive_chain=True)

if __name__ == '__main__':
    unittest.main()

