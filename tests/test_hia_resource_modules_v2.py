"""Source-only controls for the independent resource v2 companions.

These tests execute Python admission and the unchanged bounded reference VM.
The descriptor fixture is deliberately synthetic and wraps a real reference-
emitted object. It does not assert that a native linker, loaded image, owned
target or full compiler bootstrap ran. Native ownership remains a separate gate.
"""
from __future__ import annotations

import copy
from hashlib import sha256
import struct
from types import SimpleNamespace
import unittest
from unittest import mock

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from hepta.hia_program_tools import bounded_json_wire
from hepta import hia_resource_module_native as original_bridge
from hepta import hia_resource_module_native_v2 as bridge
from hepta.hia_resource_modules_v2 import _resource_profile_source
from tools import generate_hia_resource_module_object_v2 as object_generator
from tools import generate_hia_resource_module_frontend_v2 as frontend_generator
from tools import generate_hia_resource_module_linker_v2 as linker_generator
from tools import hia_compiler_resource_workspace_v2 as full_workspace
from tools.hia_compiler_resource_workspace_v2 import compiler_resource_workspace
from tools.hia_selfhost_capacity import count_nodes
from tests.test_hia_resource_module_kernel_v2 import (
    ROOT, ORIGINAL_SHA256, HEADER, INVALID, NO_SPACE,
    frame, object_symbols, BOOL_U32, THREE_RESOURCES, TAIL,
)

CONST_U32 = HEADER + '''exports(entry)
fn entry(v0:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u32 = const() {"value":4294967295}
  ret(v1)
end
'''


def _private(source):
    return assemble_program(source.replace('exports(entry)\n', '', 1))


def _compile_reference(checked, packet):
    """The compiler producer is interpreted; its emitted machine code is not run."""
    machine = _Machine(checked, 2_000_000, 0, None, 128)
    source = _Owner(-1, bytearray(packet))
    output = _Owner(-2, bytearray([0xA5]) * (1 << 20))
    workspace = _Owner(-3, bytearray([0xD3]) * (1 << 20))
    result = machine.invoke(machine.functions['f0'],
        [_View(source, False), _View(output, True), _View(workspace, True)])
    if bytes(source.data) != packet or len(result) != 1:
        raise AssertionError('reference producer input/result differs')
    code = result[0]
    if code in (INVALID, NO_SPACE):
        if output.data != bytearray([0xA5]) * (1 << 20):
            raise AssertionError('reference producer refusal changed output')
        return code, b''
    if not 64 <= code <= 1 << 20 or output.data[code:] != bytearray([0xA5]) * ((1 << 20) - code):
        raise AssertionError('reference producer output extent differs')
    return code, bytes(output.data[:code])


def _reference_regions(checked, arguments):
    machine = _Machine(checked, 2_000_000, 16 << 20, None, 128)
    fn = next(fn for fn in checked.as_dict()['functions'] if fn['name'] == 'entry')
    if [kind for kind, _ in arguments] != [row['type'] for row in fn['params']]:
        raise ValueError('reference uses the complete ordered actual signature')
    owners, values = {}, []
    for index, (kind, data) in enumerate(arguments):
        if kind in ('readbuf', 'mutbuf'):
            owner = _Owner(-index - 1, bytearray(data))
            owners[index] = owner
            values.append(_View(owner, kind == 'mutbuf'))
        else:
            values.append(data)
    try:
        result = machine.invoke(fn, values)
        trap = None
    except HIAProgramTrap as exc:
        result, trap = None, exc.code
    return result, trap, {index: bytes(owner.data) for index, owner in owners.items()}


def _synthetic_link_envelope(obj, symbol, parameter_types, return_type, effect_mask):
    """Construct bounded test representation around actual reference object text.

    This independently supplies descriptor word10 from the requested result
    type. The production bridge must join that word to the complete actual
    object symbol. It cannot be treated as an observed native linker output.
    """
    table = struct.unpack_from('<Q', obj, 40)[0]
    sections = [struct.unpack_from('<IIQQQQIIQQ', obj, table + 64 * i) for i in range(7)]
    text_row, symbols, strings = sections[1], sections[2], sections[3]
    text = obj[text_row[4]:text_row[4] + text_row[5]]
    symbol_index, value, size = None, None, None
    for index in range(symbols[5] // 24):
        name, info, other, section, offset, length = struct.unpack_from(
            '<IBBHQQ', obj, symbols[4] + index * 24)
        begin = strings[4] + name
        end = obj.find(b'\0', begin, strings[4] + strings[5])
        if end >= 0 and obj[begin:end] == symbol:
            if symbol_index is not None or (info, other, section, length) != (0x12, 0, 1, 13):
                raise AssertionError('reference object public symbol is not unique/complete')
            symbol_index, value, size = index, offset, length
    if symbol_index is None:
        raise AssertionError('reference object public symbol is absent')
    end = 256 + len(text)
    image_size = (end + 4095) & -4096
    image = bytearray(image_size)
    image[:16] = b'\x7fELF\x02\x01\x01' + b'\0' * 9
    struct.pack_into('<HHI', image, 16, 2, 62, 1)
    struct.pack_into('<QQQ', image, 24, 4194304 + 232, 64, 0)
    struct.pack_into('<I6H', image, 48, int.from_bytes(b'HRK2', 'little'), 64, 56, 3, 0, 0, 0)
    struct.pack_into('<II6Q', image, 64, 1, 5, 0, 4194304, 4194304, end, end, 4096)
    struct.pack_into('<II6Q', image, 120, 1, 6, image_size,
                     4194304 + image_size, 4194304 + image_size, 0, 0, 4096)
    struct.pack_into('<II6Q', image, 176, 1685382481, 6, 0, 0, 0, 0, 0, 16)
    image[232:234] = b'\x0f\x0b'
    image[256:end] = text
    codes = [{'u64': 1, 'readbuf': 6, 'mutbuf': 7}[name] for name in parameter_types]
    words = [int.from_bytes(b'HIARABI2', 'little'), 2, image_size, 232,
             256 + value, size, 256, end, len(codes), 16,
             {'u64': 1, 'u32': 3}[return_type], effect_mask,
             *codes, *([0] * (16 - len(codes))),
             int.from_bytes(b'HRK2', 'little'), 0, 256, symbol_index]
    if len(words) != 32:
        raise AssertionError('test descriptor width differs')
    return bytes(image) + struct.pack('<32Q', *words)


class ResourceModuleV2CompanionSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.object_document = object_generator.document()
        cls.object_checked = verify_program(cls.object_document)

    def test_exact_full_f0_workspace_keeps_original_bodies_types_and_order(self):
        workspace, provenance = compiler_resource_workspace()
        original_raw = (ROOT / 'tests/fixtures/hia_selfhost_original_afe63724.hepta').read_bytes()
        original = assemble_program(original_raw)
        self.assertEqual(sha256(original_raw).hexdigest(), ORIGINAL_SHA256)
        self.assertEqual(len(workspace['modules']), 1)
        module = workspace['modules'][0]
        self.assertEqual(module['exports'], ['f0'])
        self.assertEqual(module['imports'], [])
        self.assertEqual(module['core'], original.as_dict())
        self.assertNotIn('exports', module['core'])
        self.assertEqual(verify_program(module['core']).canonical_bytes, original.canonical_bytes)
        self.assertEqual([p['type'] for p in module['core']['functions'][0]['params']],
                         ['readbuf', 'mutbuf', 'mutbuf'])
        self.assertEqual(module['core']['functions'][0]['returns'], ['u32'])
        self.assertEqual((provenance['functions'], provenance['blocks'], provenance['operations']),
                         (125, 1470, 8136))
        self.assertEqual(len(provenance['original_functions']), 125)
        self.assertEqual(len(provenance['calls']), 1849)
        self.assertEqual(provenance['direct_self_tail_calls'],
                         [{'caller': 'f45', 'block': 'b10', 'target': 'f45'}])
        for name, span in provenance['original_functions'].items():
            body = span['source_text'].encode('ascii')
            self.assertEqual(len(body), span['source_bytes'], name)
            self.assertEqual(sha256(body).hexdigest(), span['source_sha256'], name)
        workspace_wire = bounded_json_wire(workspace, 8 << 20)
        provenance_wire = bounded_json_wire(provenance, 2 << 20)
        # The byte API performs this call's complete reconstruction, including
        # the independent second admission, and exposes its existing encoding.
        with mock.patch.object(full_workspace, '_original',
                               wraps=full_workspace._original) as recapture, \
                mock.patch.object(full_workspace, 'verify_program',
                                  wraps=full_workspace.verify_program) as second_admission, \
                mock.patch.object(full_workspace, 'bounded_json_wire',
                                  wraps=full_workspace.bounded_json_wire) as encode:
            wire_snapshot, wire_provenance = full_workspace.compiler_resource_workspace_wire()
        recapture.assert_called_once()
        second_admission.assert_called_once()
        encode.assert_called_once()
        self.assertEqual(encode.call_args.args[1], 8 << 20)
        self.assertIs(type(wire_snapshot), bytes)
        self.assertEqual(wire_snapshot, workspace_wire)
        self.assertEqual(bounded_json_wire(wire_provenance, 2 << 20), provenance_wire)
        # The encoder's private input is deliberately retained only by this
        # test's spy. Mutating it cannot mutate the returned immutable bytes.
        encoded_workspace = encode.call_args.args[0]
        encoded_workspace['modules'][0]['core']['functions'][0]['params'][0]['type'] = 'u64'
        self.assertEqual(wire_snapshot, workspace_wire)
        self.assertEqual(sha256(workspace_wire).hexdigest(), provenance['workspace_sha256'])
        self.assertEqual((len(workspace_wire), sha256(workspace_wire).hexdigest()),
                         (1161321, '835f346379a6f49b0b438dc41360c8aa2036e469f28c49647d47cc3fe73d1240'))
        self.assertEqual(provenance['compiler_source_path'],
                         'tests/fixtures/hia_selfhost_original_afe63724.hepta')
        self.assertEqual(provenance['compiler_origin_revision'],
                         '1f42d962952a9ab76ac9d09be453d074e587b7fb')
        self.assertEqual(provenance['compiler_origin_path'],
                         'examples/hia_bootstrap/selfhost.hepta')
        # Only explicit source-location metadata changes. Undo those three
        # fields for the retained full original-receipt digest, preserving
        # every other byte-level expectation and rejecting unexpected keys.
        original_receipt = dict(provenance)
        original_receipt['compiler_source_path'] = original_receipt.pop('compiler_origin_path')
        original_receipt.pop('compiler_origin_revision')
        original_receipt_wire = bounded_json_wire(original_receipt, 2 << 20)
        self.assertEqual((len(original_receipt_wire), sha256(original_receipt_wire).hexdigest()),
                         (599129, '53eb9c13bee7be67f8598866ad1255950e97430ecb77894bea8509dc58cc1fa0'))
        for key in ('public_boolean_input_qualified', 'pointer_ownership_established',
                    'executed', 'whole_f0_execution_or_bootstrap_qualified',
                    'general_call_recursion_admitted'):
            self.assertIs(provenance[key], False, key)

        def mutable_ids(*values):
            pending, seen = list(values), set()
            while pending:
                value = pending.pop()
                if type(value) not in (dict, list) or id(value) in seen:
                    continue
                seen.add(id(value))
                pending.extend(value.values() if type(value) is dict else value)
            return seen

        first_ids = mutable_ids(workspace, provenance)
        self.assertTrue(first_ids.isdisjoint(mutable_ids(wire_provenance, encoded_workspace)))
        wire_provenance['calls'][0]['caller'] = 'mutated-wire-result'
        module['core']['functions'][0]['params'][0]['type'] = 'u64'
        provenance['calls'][0]['caller'] = 'mutated-first-result'
        second, second_provenance = compiler_resource_workspace()
        self.assertTrue(first_ids.isdisjoint(mutable_ids(second, second_provenance)))
        self.assertEqual(bounded_json_wire(second, 8 << 20), workspace_wire)
        self.assertEqual(bounded_json_wire(second_provenance, 2 << 20), provenance_wire)
        self.assertEqual(module['core']['functions'][0]['params'][0]['type'], 'u64')
        self.assertEqual(provenance['calls'][0]['caller'], 'mutated-first-result')

    def test_full_f0_second_admission_preserves_refusal_order(self):
        error = HIAProgramRejected('second-admission-source-control', 'E_HIA_EFFECT')
        for constructor in (full_workspace.compiler_resource_workspace,
                            full_workspace.compiler_resource_workspace_wire):
            for refused in (True, False):
                with self.subTest(api=constructor.__name__, second_admission_raises=refused):
                    verifier = (mock.Mock(side_effect=error) if refused else
                                mock.Mock(return_value=SimpleNamespace(canonical_bytes=b'changed')))
                    with mock.patch.object(full_workspace, 'verify_program', verifier), \
                            mock.patch.object(full_workspace, 'bounded_json_wire') as encode:
                        if refused:
                            with self.assertRaises(HIAProgramRejected) as caught:
                                constructor()
                            self.assertIs(caught.exception, error)
                        else:
                            with self.assertRaisesRegex(
                                    ValueError, '^whole private Core changed during workspace construction$'):
                                constructor()
                        verifier.assert_called_once()
                        self.assertEqual(verifier.call_args.args[0]['module'], 'selfhost')
                        self.assertEqual(len(verifier.call_args.args[0]['functions']), 125)
                        encode.assert_not_called()

    def test_tail_pending_state_resets_before_next_ordinary_block(self):
        # In the first kernel test the self-tail block is physically last.
        # Here it precedes done(), so a stale pending-result marker would
        # incorrectly constrain the later ordinary return of v4.
        done = 'block done(v4:u64)\n  ret(v4)\n'
        self.assertEqual(TAIL.count(done), 1)
        source = TAIL.replace(done, '', 1).replace(
            '  ret(v13)\nend\n', '  ret(v13)\n' + done + 'end\n', 1)
        checked = _private(source)
        blocks = checked.as_dict()['functions'][0]['blocks']
        self.assertEqual([block['id'] for block in blocks], ['start', 'again', 'done'])
        self.assertEqual(blocks[1]['term'], {'op': 'ret', 'values': ['v13']})
        self.assertEqual(blocks[2]['term'], {'op': 'ret', 'values': ['v4']})
        code, raw = _compile_reference(self.object_checked, frame(source, ('entry',)))
        self.assertNotIn(code, (INVALID, NO_SPACE))
        self.assertIn('.hia_resource_entry_v2.p0407070101r01e0e.entry', object_symbols(raw))
        # Distinct resource extents survive two tail swaps and the final exit.
        result, trap, regions = _reference_regions(checked,
            [('mutbuf', b'ab'), ('mutbuf', b'XYZ'), ('u64', 2), ('u64', 0x8000000000000001)])
        self.assertIsNone(trap)
        self.assertEqual(result, [0x8000000000000001])
        self.assertEqual(regions, {0: b'ab', 1: b'XYZ'})

    def test_public_symbol_has_complete_result_order_and_canonical_bool_boundary(self):
        parameters = ('readbuf', 'mutbuf', 'mutbuf')
        symbol = bridge.public_entry_symbol('f0', parameters, 'u32', 14)
        self.assertEqual(symbol, b'.hia_resource_entry_v2.p03060707r03e0e.f0')
        self.assertNotEqual(symbol, bridge.public_entry_symbol('f0', parameters, 'u64', 14))
        self.assertNotEqual(symbol, bridge.public_entry_symbol(
            'f0', ('mutbuf', 'readbuf', 'mutbuf'), 'u32', 14))
        self.assertEqual(bridge.public_entry_symbol('scalar', (), 'u64', 14),
                         b'.hia_resource_entry_v2.p00r01e0e.scalar')
        with self.assertRaises(ValueError):
            bridge.public_entry_symbol('internal_bool', ('bool',), 'u32', 14)
        for parameter, returned in (('u32', 'u32'), ('u64', 'bool'), ('u64', 'mutbuf')):
            with self.subTest(parameter=parameter, returned=returned), self.assertRaises(ValueError):
                bridge.public_entry_symbol('entry', (parameter,), returned, 14)
        self.assertEqual(len(bridge.public_entry_symbol('x' * 64, ('u64',) * 15, 'u32', 14)), 127)
        with self.assertRaises(ValueError):
            bridge.public_entry_symbol('x' * 64, ('u64',) * 16, 'u32', 14)
        old = original_bridge.public_entry_symbol('entry', ('u64',), 14)
        with self.assertRaises(ValueError):
            bridge._check_public_symbol(old, ('u64',), 'u64', 14)

    def test_descriptor_result_joins_actual_reference_object_symbol_without_mapping(self):
        code, obj = _compile_reference(self.object_checked, frame(CONST_U32, ('entry',)))
        self.assertNotIn(code, (INVALID, NO_SPACE))
        symbol = bridge.public_entry_symbol('entry', ('u64',), 'u32', 14)
        payload = _synthetic_link_envelope(obj, symbol, ('u64',), 'u32', 14)
        image, descriptor, record = bridge.unpack_linked(
            payload, (obj,), symbol, ('u64',), 'u32', 14)
        self.assertEqual(len(descriptor), 256)
        self.assertEqual(struct.unpack_from('<Q', descriptor, 80)[0], 3)
        self.assertEqual(record['returns'], ['u32'])
        self.assertEqual(record['parameters'], ['u64'])
        self.assertEqual(record['object_sha256'], sha256(obj).hexdigest())
        self.assertEqual(record['image_sha256'], sha256(image).hexdigest())
        self.assertIs(record['pointer_ownership_established'], False)
        for word, value in ((1, 1), (10, 1), (12, 6), (29, 1), (31, 32768)):
            changed = bytearray(payload)
            struct.pack_into('<Q', changed, len(changed) - 256 + 8 * word, value)
            with self.subTest(word=word), self.assertRaises(ValueError):
                bridge.unpack_linked(bytes(changed), (obj,), symbol, ('u64',), 'u32', 14)
        with self.assertRaises(ValueError):
            bridge.unpack_linked(payload, (obj,), symbol, ('u64',), 'u64', 14)
        changed = bytearray(payload)
        changed[record['callable_offset']] ^= 1
        with self.assertRaises(ValueError):
            bridge.unpack_linked(bytes(changed), (obj,), symbol, ('u64',), 'u32', 14)

    def test_private_core_bool_u32_tail_and_effect_layers_remain_distinct(self):
        checked = _private(BOOL_U32)
        actual = _resource_profile_source(checked)
        self.assertEqual(actual, checked.as_dict())
        self.assertEqual(actual['functions'][1]['params'][0]['type'], 'bool')
        for value, expected in ((0, 0x80000000), (1, 0xFFFFFFFF), ((1 << 64) - 1, 0xFFFFFFFF)):
            machine = _Machine(checked, 2_000_000, 0, None, 128)
            self.assertEqual(machine.invoke(machine.functions['entry'], [value]), [expected])
        invalid = copy.deepcopy(actual)
        invalid['functions'][0]['effects'].append('read')
        with self.assertRaises(HIAProgramRejected):
            verify_program(invalid)
        # No assertion that the representation frontend must reject the
        # duplicate. The semantic object independently rejects the same text.
        duplicate = BOOL_U32.replace('effects(read,write,trap)',
                                    'effects(read,write,trap,read)', 1)
        self.assertEqual(_compile_reference(self.object_checked,
                         frame(duplicate, ('entry',)))[0], INVALID)
        continuation = TAIL.replace('  ret(v13)\n',
            '  v14:u64 = int.add.wrap(v13,v11)\n  ret(v14)\n')
        with self.assertRaises(ValueError):
            _resource_profile_source(_private(continuation))

    def test_three_region_reference_fill_and_first_fault_keep_exact_prefix(self):
        checked = _private(THREE_RESOURCES)
        _resource_profile_source(checked)
        arguments = [('readbuf', b'core'), ('mutbuf', b'\x11' * 5), ('mutbuf', b'\x22' * 9)]
        result, trap, regions = _reference_regions(checked, arguments)
        self.assertIsNone(trap)
        self.assertEqual(result, [4])
        self.assertEqual(regions, {0: b'core', 1: b'\xa5' * 5, 2: b'\xa5' * 9})
        # The first fill completes; the second is rejected before its first
        # write. A later trap cannot roll back the already completed prefix.
        source = THREE_RESOURCES.replace(
            '  _ = buffer.fill_range(v2,v6,v5,v7)\n',
            '  v9:usize = const() {"value":1}\n'
            '  v10:usize = int.add.wrap(v5,v9)\n'
            '  _ = buffer.fill_range(v2,v6,v10,v7)\n', 1)
        result, trap, regions = _reference_regions(_private(source), arguments)
        self.assertIsNone(result)
        self.assertEqual(trap, 'bounds')
        self.assertEqual(regions, {0: b'core', 1: b'\xa5' * 5, 2: b'\x22' * 9})
        result, trap, regions = _reference_regions(checked,
            [('readbuf', b''), ('mutbuf', b''), ('mutbuf', b'')])
        self.assertEqual((result, trap, regions), ([0], None, {0: b'', 1: b'', 2: b''}))

    def test_three_generated_owner_sources_roundtrip_with_original_structural_bounds(self):
        for generator in (object_generator, frontend_generator, linker_generator):
            with self.subTest(module=generator.__name__):
                document = generator.document()
                functions = document['functions']
                blocks = [block for function in functions for block in function['blocks']]
                self.assertLessEqual(len(functions), 128)
                self.assertLessEqual(len(blocks), 1536)
                self.assertLessEqual(sum(len(block['ops']) for block in blocks), 8192)
                self.assertLessEqual(count_nodes(document), 262144)
                for function in functions:
                    self.assertLessEqual(len(function['blocks']), 256)
                    self.assertLessEqual(max(len(block['params']) for block in function['blocks']), 16)
                rendered = render_assembly(document).encode('utf-8')
                self.assertLessEqual(len(rendered), 1 << 20)
                self.assertEqual(generator.SOURCE_PATH.read_bytes(), rendered)
                self.assertEqual(assemble_program(rendered).canonical_bytes,
                                 verify_program(document).canonical_bytes)


if __name__ == '__main__':
    unittest.main()
