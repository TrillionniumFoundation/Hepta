"""New positive/reference-parser controls for the unregistered v2 object adapter.

Compilation here interprets the HIA producer under the original two-million
step budget. These controls do not execute the emitted object or qualify a
three-resource native owner. Full-f0 emission has a separate native build gate.
"""
from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
import re
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_resource_module_object as frozen
from tools import generate_hia_resource_module_object_v2 as producer
from tools import generate_hia_selfhost as base
from tools.hia_module_kernel_sources import SHARED_SEMANTICS
from tools.hia_selfhost_capacity import count_nodes

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_SHA256 = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'
FROZEN_GENERATOR_SHA256 = '6b25708bfc2fbc7305e124dd0b1777b8f63d170e54fde523c8614883c2ea7ce4'
HEADER = 'hia-asm.v1 hepta.hia.program.v8 kernel\n'
INVALID = 0xFFFFFFFF
NO_SPACE = 0xFFFFFFFE


def frame(source: str, exports: tuple[str, ...], *, imports=()) -> bytes:
    module = b'kernel'
    raw = source.encode('ascii')
    result = bytearray(struct.pack('<8Q', producer.MAGIC, 2, len(module),
                                   len(imports), len(exports), len(raw), 0, 0))
    result.extend(module)
    for alias, target, name, parameters, returned, effects in imports:
        a, m, f = (value.encode('ascii') for value in (alias, target, name))
        types = list(parameters) + [0] * (16 - len(parameters))
        result.extend(struct.pack('<22Q', len(a), len(m), len(f), len(parameters),
                                  returned, *types, effects))
        result.extend(a + m + f)
    for name in exports:
        symbol = name.encode('ascii')
        result.extend(struct.pack('<2Q', len(symbol), len(symbol)) + symbol + symbol)
    result.extend(raw)
    return bytes(result)


def object_symbols(raw):
    if raw[:16] != b'\x7fELF\x02\x01\x01' + b'\0' * 9:
        raise AssertionError('unexpected ELF identity')
    if struct.unpack_from('<HH', raw, 16) != (1, 62):
        raise AssertionError('expected x86-64 ET_REL')
    if struct.unpack_from('<I', raw, 48)[0] != producer.ELF_FLAGS:
        raise AssertionError('wrong independent v2 object marker')
    shoff = struct.unpack_from('<Q', raw, 40)[0]
    size, count = struct.unpack_from('<HH', raw, 58)
    if size != 64 or count != 7 or shoff + size * count != len(raw):
        raise AssertionError('incomplete section table')
    rows = [struct.unpack_from('<IIQQQQIIQQ', raw, shoff + index * size)
            for index in range(count)]
    symtab = rows[2]
    strings = rows[symtab[6]]
    names = raw[strings[4]:strings[4] + strings[5]]
    if symtab[9] != 24 or symtab[5] % 24:
        raise AssertionError('invalid symbol records')
    result = {}
    for at in range(symtab[4], symtab[4] + symtab[5], 24):
        name, info, other, section, value, length = struct.unpack_from('<IBBHQQ', raw, at)
        if name:
            end = names.find(b'\0', name)
            if end < 0:
                raise AssertionError('unterminated symbol')
            key = names[name:end].decode('ascii')
            if key in result:
                raise AssertionError('duplicate named symbol')
            result[key] = {'section': section, 'value': value, 'bytes': length}
    return result


BOOL_U32 = HEADER + '''exports(entry)
fn entry(v0:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":0}
  v2:bool = compare.ne(v0,v1)
  v3:u32 = call(v2) {"function":"choose_result"}
  ret(v3)
end
fn choose_result(v0:bool) -> (u32) effects(read,write,trap) entry(start)
block start(v0:bool)
  branch v0 yes() no()
block yes()
  v1:u32 = const() {"value":4294967295}
  ret(v1)
block no()
  v2:u32 = const() {"value":2147483648}
  ret(v2)
end
'''

THREE_RESOURCES = HEADER + '''exports(entry)
fn entry(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:usize = buffer.len(v1)
  v5:usize = buffer.len(v2)
  v6:usize = const() {"value":0}
  v7:u8 = const() {"value":165}
  _ = buffer.fill_range(v1,v6,v4,v7)
  _ = buffer.fill_range(v2,v6,v5,v7)
  v8:u32 = int.cast(v3) {"mode":"wrap"}
  ret(v8)
end
'''

TAIL = HEADER + '''exports(entry)
fn entry(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(start)
block done(v4:u64)
  ret(v4)
block start(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v2,v5)
  branch v6 done(v3) again(v0,v1,v2,v3)
block again(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64)
  v11:u64 = const() {"value":1}
  v12:u64 = int.sub.wrap(v9,v11)
  v13:u64 = call(v8,v7,v12,v10) {"function":"entry"}
  ret(v13)
end
'''


class ResourceModuleKernelV2SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = producer.document()
        cls.checked = verify_program(cls.document)
        cls.reference_observations = []

    def compile_reference(self, packet):
        machine = _Machine(self.checked, 2_000_000, 0, None, 128)
        source = _Owner(-1, bytearray(packet))
        output = _Owner(-2, bytearray([0xA5]) * (1 << 20))
        workspace = _Owner(-3, bytearray([0xD3]) * (1 << 20))
        result = machine.invoke(machine.functions['f0'],
            [_View(source, False), _View(output, True), _View(workspace, True)])
        self.assertEqual(bytes(source.data), packet)
        self.assertEqual(len(result), 1)
        code = result[0]
        self.reference_observations.append({
            'input_sha256': sha256(packet).hexdigest(), 'bytes': len(packet),
            'steps': machine.steps, 'result': code,
            'error_word': int.from_bytes(workspace.data[40:48], 'little'),
        })
        if code in (INVALID, NO_SPACE):
            self.assertEqual(output.data, bytearray([0xA5]) * (1 << 20))
            return code, b''
        self.assertGreater(code, 64)
        self.assertLessEqual(code, 1 << 20)
        return code, bytes(output.data[:code])

    def test_original_full_f0_closure_types_and_capacities_are_preserved(self):
        raw = (ROOT / 'tests/fixtures/hia_selfhost_original_afe63724.hepta').read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), ORIGINAL_SHA256)
        checked = assemble_program(raw.decode('ascii'))
        functions = checked.as_dict()['functions']
        self.assertEqual(len(functions), 125)
        self.assertEqual(sum(len(fn['blocks']) for fn in functions), 1470)
        self.assertEqual(sum(len(block['ops']) for fn in functions for block in fn['blocks']), 8136)
        by_name = {fn['name']: fn for fn in functions}
        self.assertEqual([p['type'] for p in by_name['f0']['params']],
                         ['readbuf', 'mutbuf', 'mutbuf'])
        self.assertEqual(by_name['f0']['returns'], ['u32'])
        self.assertEqual([p['type'] for p in by_name['f110']['params']], ['bool', 'mutbuf', 'u64'])
        self.assertTrue(all(fn['effects'] == ['read', 'write', 'trap'] for fn in functions))
        self.assertTrue(all(fn['returns'] == ['u64'] for fn in functions if fn['name'] != 'f0'))
        reachable, pending, self_calls = set(), ['f0'], []
        while pending:
            name = pending.pop()
            if name in reachable:
                continue
            reachable.add(name)
            for block in by_name[name]['blocks']:
                for op in block['ops']:
                    if op['op'] == 'call':
                        target = op['attrs']['function']
                        if target == name:
                            self_calls.append(name)
                        else:
                            pending.append(target)
        self.assertEqual(reachable, set(by_name))
        self.assertEqual(self_calls, ['f45'])
        block = next(b for b in by_name['f45']['blocks'] if b['id'] == 'b10')
        self.assertEqual(block['ops'][-1]['attrs'], {'function': 'f45'})
        self.assertEqual(block['term'], {'op': 'ret', 'values': [block['ops'][-1]['out'][0]['name']]})
        self.assertLessEqual(count_nodes(checked.as_dict()), producer.LIMITS['Core_nodes'])

    def test_original_semantics_tail_staging_and_v1_bytes_remain_bound(self):
        path = ROOT / 'tools/generate_hia_resource_module_object.py'
        self.assertEqual(sha256(path.read_bytes()).hexdigest(), FROZEN_GENERATOR_SHA256)
        selection = producer.source_selection()
        selected = {name: (origin, text) for name, origin, text, _ in selection.definitions}
        original = base.source_program()
        for name in (*SHARED_SEMANTICS, *producer.REUSED_BULK):
            with self.subTest(name=name):
                self.assertEqual(selected[name], ('kernel', producer._definition(original, name)))
        self.assertIn(producer.retained_tail_transfer(), selected['instruction'][1])
        self.assertEqual(producer.LIMITS, frozen.LIMITS)
        self.assertNotEqual(producer.MAGIC, frozen.MAGIC)
        self.assertNotEqual(producer.ELF_FLAGS, frozen.ELF_FLAGS)
        self.assertNotEqual(producer.PUBLIC_PREFIX, frozen.PUBLIC_PREFIX)

    def test_generated_core_roundtrip_and_unchanged_limits(self):
        actual = frozen.capacity(self.document)
        self.assertTrue(all(actual[name] <= producer.LIMITS[name] for name in actual))
        self.assertLessEqual(count_nodes(self.document), producer.LIMITS['Core_nodes'])
        source = render_assembly(self.document)
        self.assertLessEqual(len(source.encode()), 1 << 20)
        self.assertEqual(assemble_program(source).as_dict(), self.checked.as_dict())
        self.assertEqual(producer.SOURCE_PATH.read_bytes(), source.encode())

    def test_reference_bool_u32_and_external_u32_declaration_are_positive(self):
        code, raw = self.compile_reference(frame(BOOL_U32, ('entry',)))
        self.assertNotIn(code, (INVALID, NO_SPACE))
        names = object_symbols(raw)
        expected = producer.PUBLIC_PREFIX.decode() + '0101r03e0e.entry'
        self.assertIn(expected, names)
        self.assertEqual(names[expected]['bytes'], 13)
        public_bool = BOOL_U32.replace('exports(entry)', 'exports(choose_result)')
        self.assertEqual(self.compile_reference(frame(public_bool, ('entry', 'choose_result')))[0], INVALID)
        source = HEADER + '''fn entry(v0:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u32 = call(v0) {"function":"external"}
  ret(v1)
end
'''
        imports = (('external', 'provider', 'convert', (1,), 3, 14),)
        code, raw = self.compile_reference(frame(source, ('entry',), imports=imports))
        self.assertNotIn(code, (INVALID, NO_SPACE))
        names = object_symbols(raw)
        self.assertTrue(any(row['section'] == 0 and name.endswith('p0101r03e0e')
                            for name, row in names.items()))
        wrong = (('external', 'provider', 'convert', (1,), 1, 14),)
        self.assertEqual(self.compile_reference(frame(source, ('entry',), imports=wrong))[0], INVALID)

    def test_reference_three_ordered_resources_fill_ranges_and_public_result(self):
        assemble_program(THREE_RESOURCES.replace('exports(entry)\n', '', 1))
        code, raw = self.compile_reference(frame(THREE_RESOURCES, ('entry',)))
        self.assertNotIn(code, (INVALID, NO_SPACE))
        names = object_symbols(raw)
        expected = producer.PUBLIC_PREFIX.decode() + '03060707r03e0e.entry'
        self.assertEqual(names[expected]['bytes'], 13)
        internal = next(row for name, row in names.items()
                        if name.startswith(producer.NAMESPACE_PREFIX.decode()))
        public = names[expected]
        wrapper = raw[64 + public['value']:64 + public['value'] + public['bytes']]
        self.assertEqual(wrapper[:5], b'\x55\x48\x89\xe5\xe8')
        self.assertEqual(wrapper[9:], b'\x31\xc0\xc9\xc3')
        self.assertEqual(public['value'] + 9 + struct.unpack_from('<i', wrapper, 5)[0],
                         internal['value'])

    def test_reference_direct_tail_with_parallel_resources_and_nonfirst_entry(self):
        assemble_program(TAIL.replace('exports(entry)\n', '', 1))
        code, raw = self.compile_reference(frame(TAIL, ('entry',)))
        self.assertNotIn(code, (INVALID, NO_SPACE))
        names = object_symbols(raw)
        self.assertIn(producer.PUBLIC_PREFIX.decode() + '0407070101r01e0e.entry', names)
        # A normal call remains valid alongside the checked self-tail path.
        caller = '''fn caller(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v0,v1,v2,v3) {"function":"entry"}
  ret(v4)
end
'''
        code, raw = self.compile_reference(frame(TAIL + caller, ('entry', 'caller')))
        self.assertNotIn(code, (INVALID, NO_SPACE))

    def test_reference_exact_tail_and_nonself_cycle_refusals_remain_transactional(self):
        wrong_result = TAIL.replace('  ret(v13)\n', '  ret(v10)\n')
        continuation = TAIL.replace('  ret(v13)\n',
            '  v14:u64 = int.add.wrap(v13,v11)\n  ret(v14)\n')
        edge = TAIL.replace('  ret(v13)\n', '  jump done(v13)\n')
        alias = TAIL.replace('call(v8,v7,v12,v10)', 'call(v7,v7,v12,v10)')
        missing = TAIL.replace('call(v8,v7,v12,v10)', 'call(v8,v7,v12)')
        for label, source in (('result', wrong_result), ('continuation', continuation),
                              ('edge', edge), ('alias', alias), ('arity', missing)):
            with self.subTest(label=label):
                self.assertEqual(self.compile_reference(frame(source, ('entry',)))[0], INVALID)
        cycle = HEADER + '''fn a(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = call(v0) {"function":"b"}
  ret(v1)
end
fn b(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = call(v0) {"function":"a"}
  ret(v1)
end
'''
        self.assertEqual(self.compile_reference(frame(cycle, ('a',)))[0], INVALID)

    def test_reference_fill_range_still_checks_authority_types_effects_and_void(self):
        readonly = THREE_RESOURCES.replace('fill_range(v1,v6,v4,v7)', 'fill_range(v0,v6,v4,v7)')
        wrong_type = THREE_RESOURCES.replace('v6:usize', 'v6:u64')
        scalar_result = THREE_RESOURCES.replace('_ = buffer.fill_range(v1,', 'v9:u64 = buffer.fill_range(v1,')
        missing_write = THREE_RESOURCES.replace('effects(read,write,trap)', 'effects(read,trap)')
        for label, source in (('readonly', readonly), ('index-type', wrong_type),
                              ('nonvoid', scalar_result), ('effects', missing_write)):
            with self.subTest(label=label):
                self.assertEqual(self.compile_reference(frame(source, ('entry',)))[0], INVALID)

    def test_reference_old_packet_and_unadmitted_results_remain_rejected(self):
        packet = bytearray(frame(BOOL_U32, ('entry',)))
        packet[:8] = frozen.MAGIC_BYTES
        self.assertEqual(self.compile_reference(bytes(packet))[0], INVALID)
        packet = bytearray(frame(BOOL_U32, ('entry',)))
        struct.pack_into('<Q', packet, 8, 1)
        self.assertEqual(self.compile_reference(bytes(packet))[0], INVALID)
        resource_return = BOOL_U32.replace('-> (u32)', '-> (mutbuf)')
        self.assertEqual(self.compile_reference(frame(resource_return, ('entry',)))[0], INVALID)
        bool_return = BOOL_U32.replace('-> (u32)', '-> (bool)')
        self.assertEqual(self.compile_reference(frame(bool_return, ('entry',)))[0], INVALID)


if __name__ == '__main__':
    unittest.main()
