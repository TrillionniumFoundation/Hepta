"""Source/build and bounded reference-parser controls for the new module kernel.

The parser runs as generated HIA in the existing finite reference VM. These
tests never load target machine code or replace fresh-cold/native acceptance.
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
from tools import generate_hia_resource_module_object as producer
from tools import generate_hia_selfhost as base
from tools.hia_module_kernel_sources import SHARED_SEMANTICS, select_sources
from tools.hia_selfhost_capacity import count_nodes

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_SHA256 = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'
CLOSURE = ('f37', 'f36', 'f39', 'f112', 'f113', 'f38', 'f35', 'f96', 'f98', 'f121')
SPAN_SHA256 = {
    'f35': 'd5babe4d820731b017f5479c0c0a7fb52fcac03c8de83d1d02f5cec8bc13ee6e',
    'f36': '89966ad4a14411c6deffc2fe32fba4941f3bb02ef4c8230d16ce79b1b656f606',
    'f37': '3898922bbb7b9025a33deaae6b28c367151a04a79f3ee395c94b695fb2c14b99',
    'f38': '9f486c8c25dbc0ca42a0c319aead36e5d257949b792adfcf6d59cc512a63cb6f',
    'f39': '1efb217133ad6e76722809d839ffbf3983265de11d4c0261410ab48876f59237',
    'f96': '9b77a9bd0e30e0943b53a500420d474dbb05d8dec4d60594a1c68fbca5030953',
    'f98': '5e2ebb36d0c333fed8c9bb89b68c642b55dd1dd74dcedf9dbba0c119588d10c0',
    'f112': '7c7fdd92a5e913a5d3b92486f21085d74bd8f202f08e08210a40dc5cacfabb7d',
    'f113': 'ba48d822a4bb1bdfde20ffbaa03df4733764e01476d9632fcc25c6e4096693d0',
    'f121': '36161d46dc67382be4d54b9f01dab04cc5ad30f7fdd5c3ee8bb3a26605f86cf4',
}
HEADER = 'hia-asm.v1 hepta.hia.program.v8 kernel\n'


def original_spans() -> dict[str, str]:
    raw = (ROOT / 'tests/fixtures/hia_selfhost_original_afe63724.hepta').read_bytes()
    if sha256(raw).hexdigest() != ORIGINAL_SHA256:
        raise AssertionError('original compiler source changed; review the closure explicitly')
    text = raw.decode('ascii')
    rows = list(re.finditer(r'^fn (\w+)\(', text, re.MULTILINE))
    all_spans = {row.group(1): text[row.start():rows[index + 1].start()
                                  if index + 1 < len(rows) else len(text)]
                 for index, row in enumerate(rows)}
    result = {name: all_spans[name] for name in CLOSURE}
    for name, span in result.items():
        if sha256(span.encode()).hexdigest() != SPAN_SHA256[name]:
            raise AssertionError('original function body changed: ' + name)
    return result


def frame(source: str, exports: tuple[str, ...], *, imports=()) -> bytes:
    """Development fixture encoder; generated HIA checks the actual packet."""
    module = b'kernel'
    source_bytes = source.encode()
    result = bytearray(struct.pack('<8Q', producer.MAGIC, 1, len(module),
                                   len(imports), len(exports), len(source_bytes), 0, 0))
    result.extend(module)
    for alias, target_module, function, parameters, effects in imports:
        a, m, f = (value.encode() for value in (alias, target_module, function))
        types = list(parameters) + [0] * (16 - len(parameters))
        result.extend(struct.pack('<22Q', len(a), len(m), len(f), len(parameters), 1,
                                  *types, effects))
        result.extend(a + m + f)
    for function in exports:
        name = function.encode()
        result.extend(struct.pack('<2Q', len(name), len(name)) + name + name)
    result.extend(source_bytes)
    return bytes(result)


def symbols(raw: bytes):
    """Read generated ELF metadata independently of the module writer."""
    if raw[:16] != b'\x7fELF\x02\x01\x01' + b'\0' * 9:
        raise AssertionError('unexpected ELF identity')
    if struct.unpack_from('<HH', raw, 16) != (1, 62):
        raise AssertionError('object is not x86-64 ET_REL')
    if struct.unpack_from('<I', raw, 48)[0] != producer.ELF_FLAGS:
        raise AssertionError('wrong independent resource-kernel marker')
    shoff = struct.unpack_from('<Q', raw, 40)[0]
    size, count = struct.unpack_from('<HH', raw, 58)
    if size != 64 or count != 7 or shoff + size * count != len(raw):
        raise AssertionError('section table is not complete')
    rows = [struct.unpack_from('<IIQQQQIIQQ', raw, shoff + index * size)
            for index in range(count)]
    table = rows[2]
    strings = rows[table[6]]
    string_bytes = raw[strings[4]:strings[4] + strings[5]]
    names, entries = [], []
    if table[9] != 24:
        raise AssertionError('unexpected symbol record size')
    for offset in range(table[4], table[4] + table[5], 24):
        name, info, other, section, value, length = struct.unpack_from('<IBBHQQ', raw, offset)
        if name:
            end = string_bytes.find(b'\0', name)
            if end < 0:
                raise AssertionError('unterminated symbol')
            names.append(string_bytes[name:end].decode('ascii'))
            entries.append((section, value, length))
    return names, entries


SCALAR = HEADER + '''fn entry(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  ret(v0)
end
'''

DUAL_LOOP = HEADER + '''fn entry(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(start)
block start(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  jump again(v0,v1,v2,v3)
block again(v4:readbuf,v5:mutbuf,v6:u64,v7:u64)
  v8:bool = compare.lt(v7,v6)
  branch v8 body(v4,v5,v6,v7) done(v7)
block body(v9:readbuf,v10:mutbuf,v11:u64,v12:u64)
  v13:usize = int.cast(v12) {"mode":"wrap"}
  v14:u8 = buffer.load(v9,v13)
  _ = buffer.store(v10,v13,v14)
  v15:u64 = const() {"value":1}
  v16:u64 = int.add.wrap(v12,v15)
  jump again(v9,v10,v11,v16)
block done(v17:u64)
  ret(v17)
end
'''


class ResourceModuleKernelSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = producer.document()
        cls.checked = verify_program(cls.document)
        cls.reference_observations = []

    def compile_reference(self, packet: bytes):
        # Original bounded VM, caller-owned disjoint bytearrays. No native
        # pointer, selected host image or executing target ELF participates.
        machine = _Machine(self.checked, 2_000_000, 0, None, 128)
        source = _Owner(-1, bytearray(packet))
        output = _Owner(-2, bytearray([0xA5]) * (1 << 20))
        workspace = _Owner(-3, bytearray([0xD3]) * (1 << 20))
        actual = machine.invoke(machine.functions['f0'],
                                [_View(source, False), _View(output, True),
                                 _View(workspace, True)])
        self.assertEqual(bytes(source.data), packet)
        self.assertEqual(len(actual), 1)
        code = actual[0]
        self.reference_observations.append({
            'input_sha256': sha256(packet).hexdigest(), 'bytes': len(packet),
            'steps': machine.steps, 'result': code,
            'error_word': int.from_bytes(workspace.data[40:48], 'little'),
        })
        if code in (0xFFFFFFFF, 0xFFFFFFFE):
            self.assertEqual(output.data, bytearray([0xA5]) * (1 << 20))
            return code, b''
        self.assertLessEqual(code, 1 << 20)
        self.assertGreater(code, 64)
        return code, bytes(output.data[:code])

    def test_retained_semantics_are_exact_and_shadowing_is_refused(self):
        selection = producer.source_selection()
        original_source = base.source_program()
        original = {node.name: ast.get_source_segment(original_source, node) + '\n'
                    for node in ast.parse(original_source).body}
        selected = {name: (origin, text) for name, origin, text, _ in selection.definitions}
        for name in SHARED_SEMANTICS:
            with self.subTest(name=name):
                self.assertEqual(selected[name], ('kernel', original[name]))
        with self.assertRaisesRegex(ValueError, 'cannot be shadowed'):
            select_sources(original_source, producer._expand(producer._module_template()),
                           producer._expand(producer.ADAPTER) + '\n' + original['edge'])
        with self.assertRaisesRegex(ValueError, 'unresolved'):
            select_sources(original_source, producer._expand(producer._module_template()),
                           producer._expand(producer.ADAPTER).replace(
                               'return fail(w, 68)', 'return undeclared_host_helper(w)', 1))

    def test_generated_core_roundtrip_and_unchanged_capacity(self):
        actual = producer.capacity(self.document)
        self.assertTrue(all(actual[name] <= producer.LIMITS[name] for name in actual))
        self.assertLessEqual(count_nodes(self.document), producer.LIMITS['Core_nodes'])
        source = render_assembly(self.document)
        self.assertLessEqual(len(source.encode()), 1 << 20)
        self.assertEqual(assemble_program(source).as_dict(), self.checked.as_dict())
        self.assertEqual(producer.SOURCE_PATH.read_bytes(), source.encode())

    def test_original_ten_functions_retain_bodies_effects_and_dual_order(self):
        spans = original_spans()
        original = assemble_program(HEADER + ''.join(spans.values())).as_dict()
        self.assertEqual(len(original['functions']), 10)
        self.assertEqual(sum(len(fn['blocks']) for fn in original['functions']), 47)
        self.assertEqual(sum(len(block['ops']) for fn in original['functions']
                             for block in fn['blocks']), 360)
        by_name = {fn['name']: fn for fn in original['functions']}
        for fn in original['functions']:
            self.assertEqual(fn['effects'], ['read', 'write', 'trap'])
            self.assertEqual(fn['returns'], ['u64'])
        for name in ('f96', 'f98'):
            self.assertEqual([p['type'] for p in by_name[name]['params']], ['u64'])
        for name in ('f112', 'f113', 'f121'):
            self.assertEqual([p['type'] for p in by_name[name]['params']][:2],
                             ['readbuf', 'mutbuf'])
        packet = frame(HEADER + ''.join(spans.values()), ('f121',))
        self.assertIn(spans['f121'].encode(), packet)
        self.assertLess(len(packet), 1 << 20)

    def test_reference_scalar_and_original_mask14_chain_emit_typed_symbols(self):
        spans = original_spans()
        for source, exported in ((SCALAR, 'entry'),
                                  (HEADER + spans['f96'] + spans['f98'], 'f98')):
            with self.subTest(exported=exported):
                code, raw = self.compile_reference(frame(source, (exported,)))
                self.assertNotIn(code, (0xFFFFFFFF, 0xFFFFFFFE))
                names, entries = symbols(raw)
                self.assertEqual(len(names), 1)
                self.assertTrue(names[0].startswith(producer.NAMESPACE_PREFIX.decode()))
                self.assertTrue(names[0].endswith('p0101r01e0e'))
                self.assertEqual(entries[0][0], 1)

    def test_reference_dual_resource_loop_uses_general_cfg_and_full_signature(self):
        assemble_program(DUAL_LOOP)
        code, raw = self.compile_reference(frame(DUAL_LOOP, ('entry',)))
        self.assertNotIn(code, (0xFFFFFFFF, 0xFFFFFFFE))
        names, _ = symbols(raw)
        self.assertEqual(len(names), 1)
        self.assertTrue(names[0].endswith('p03060701r01e0e'))
        self.assertNotIn(b'.hia_borrowed_v2', raw)
        self.assertNotIn(b'.hia_borrowed_v3', raw)

    def test_reference_entry_arity_and_resource_origin_joins_are_checked(self):
        fewer = SCALAR.replace('block b0(v0:u64)\n  ret(v0)',
                               'block b0()\n  v1:u64 = const() {"value":0}\n  ret(v1)')
        more = SCALAR.replace('block b0(v0:u64)', 'block b0(v0:u64,v1:u64)')
        mismatch = DUAL_LOOP.replace('jump again(v9,v10,v11,v16)',
                                    'jump again(v9,v10,v16,v11,v16)')
        wrong_type = DUAL_LOOP.replace('jump again(v9,v10,v11,v16)',
                                      'jump again(v10,v9,v11,v16)')
        different_origin = HEADER + '''fn entry(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(start)
block start(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 join(v0,v1,v2) other(v0,v1,v2)
block other(v5:mutbuf,v6:mutbuf,v7:u64)
  jump join(v6,v5,v7)
block join(v8:mutbuf,v9:mutbuf,v10:u64)
  ret(v10)
end
'''
        for label, source in (('fewer', fewer), ('more', more), ('edge-count', mismatch),
                              ('edge-types', wrong_type), ('origin-join', different_origin)):
            with self.subTest(label=label):
                self.assertEqual(self.compile_reference(frame(source, ('entry',)))[0], 0xFFFFFFFF)

    def test_reference_explicit_public_entry_binds_full_vector_and_real_wrapper(self):
        spans = original_spans()
        for source, exported, vector in (
                (SCALAR, 'entry', '0101'),
                (HEADER + spans['f39'], 'f39', '020701'),
                (DUAL_LOOP, 'entry', '03060701')):
            with self.subTest(vector=vector):
                source = source.replace(HEADER, HEADER + 'exports(' + exported + ')\n', 1)
                code, raw = self.compile_reference(frame(source, (exported,)))
                self.assertNotIn(code, (0xFFFFFFFF, 0xFFFFFFFE))
                names, entries = symbols(raw)
                expected = producer.PUBLIC_PREFIX.decode() + vector + 'r01e0e.' + exported
                self.assertIn(expected, names)
                public = entries[names.index(expected)]
                internal = next(entry for name, entry in zip(names, entries)
                                if name.startswith(producer.NAMESPACE_PREFIX.decode()))
                self.assertEqual(public[0], 1)
                self.assertEqual(public[2], 13)
                wrapper = raw[64 + public[1]:64 + public[1] + public[2]]
                self.assertEqual(wrapper[:5], b'\x55\x48\x89\xe5\xe8')
                self.assertEqual(wrapper[9:], b'\x31\xc0\xc9\xc3')
                target = public[1] + 9 + struct.unpack_from('<i', wrapper, 5)[0]
                self.assertEqual(target, internal[1])
                self.assertEqual(self.compile_reference(frame(source, ()))[0], 0xFFFFFFFF)

    def test_reference_public_name_128_boundary_is_closed_before_output(self):
        parameters = ','.join('v' + str(index) + ':u64' for index in range(16))
        for length, accepted in ((63, True), (64, False)):
            name = 'f' + 'x' * (length - 1)
            source = (HEADER + 'exports(' + name + ')\nfn ' + name + '(' + parameters
                      + ') -> (u64) effects(read,write,trap) entry(b0)\nblock b0('
                      + parameters + ')\n  ret(v0)\nend\n')
            assemble_program(source)
            with self.subTest(public_bytes=33 + 2 * 16 + length):
                code, raw = self.compile_reference(frame(source, (name,)))
                if accepted:
                    self.assertNotIn(code, (0xFFFFFFFF, 0xFFFFFFFE))
                    names, _ = symbols(raw)
                    actual = next(value for value in names
                                  if value.startswith(producer.PUBLIC_PREFIX.decode()))
                    self.assertEqual(len(actual.encode('ascii')), 128)
                else:
                    self.assertEqual(code, 0xFFFFFFFF)

    def test_reference_closed_policy_retains_refusals_and_distinguishes_recursion(self):
        allocation = SCALAR.replace('  ret(v0)',
                                    '  v1:buffer = buffer.new(v0)\n  ret(v0)')
        resource_result = SCALAR.replace('(u64) effects', '(mutbuf) effects')
        missing_effects = DUAL_LOOP.replace('effects(read,write,trap)', 'effects(read,trap)')
        store_readonly = DUAL_LOOP.replace('buffer.store(v10,v13,v14)', 'buffer.store(v9,v13,v14)')
        recursion = SCALAR.replace('  ret(v0)', '  v1:u64 = call(v0) {"function":"entry"}\n  ret(v1)')
        public_abi = SCALAR.replace(HEADER, HEADER + 'exports(missing)\n')
        for label, source in (('owner', allocation), ('resource-result', resource_result),
                              ('effects', missing_effects), ('readonly', store_readonly),
                              ('recursive-call', recursion), ('unbound-public-entry', public_abi)):
            with self.subTest(label=label):
                self.assertEqual(self.compile_reference(frame(source, ('entry',)))[0], 0xFFFFFFFF)
        # The original f35 is not a leaf: f38/f39 must be in its module closure.
        self.assertEqual(self.compile_reference(frame(HEADER + original_spans()['f35'], ('f35',)))[0], 0xFFFFFFFF)
        packet = bytearray(frame(SCALAR, ('entry',)))
        packet[:8] = b'HIABORC3'
        self.assertEqual(self.compile_reference(bytes(packet))[0], 0xFFFFFFFF)


if __name__ == '__main__':
    unittest.main()
