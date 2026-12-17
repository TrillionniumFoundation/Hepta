"""Reference-only negative controls for v4 packet and typed linker owners."""
from copy import deepcopy
import json
import struct
import unittest

from generate_compiler_module_v4 import HERE, PUBLIC_PREFIX
from generate_compiler_module_v4_transport import LINK_MAGIC, INPUT_SCHEMA
from closure_fixture import reference_run, packet
from run_transport_reference import load_checked
from hepta.hia_agent_assembly import _parse_assembly_document
from tests.test_hia_scalar_modules_native import object_tables


MINIMAL = '''hia-asm.v1 hepta.hia.program.v8 control
fn one(s:readbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,w:mutbuf)
  zero:u64 = const() {"value":0}
  ret(zero)
end
'''


class CompilerModuleTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.producer = load_checked('compiler_module_v4')
        cls.linker = load_checked('compiler_module_v4_linker')

    def reject_source(self, source, expected_error):
        core = _parse_assembly_document(source)
        module = {'core': core, 'imports': [], 'exports': [core['functions'][0]['name']]}
        raw, _source, _declarations = packet(module, {fn['name']: fn for fn in core['functions']}, public=True)
        status, roots = reference_run(self.producer, [raw, b'\xa5' * (1 << 20), bytes(1 << 20)], max_steps=3_000_000)
        self.assertEqual(status['status'], 'returned', status)
        self.assertEqual(status['values'], [0xffffffff])
        self.assertEqual(struct.unpack_from('<Q', roots[2], 40)[0], expected_error)
        self.assertEqual(roots[0], raw)
        self.assertEqual(roots[1], b'\xa5' * (1 << 20))

    def test_object_refuses_weakened_effects_and_resource_results(self):
        self.reject_source(MINIMAL.replace('effects(read,write,trap)', 'effects(read,trap)'), 65)
        forged = MINIMAL.replace('  zero:u64 = const()', '  forged:mutbuf = const()')
        self.reject_source(forged, 37)

    def test_object_refuses_entry_backedge_and_unreachable_block(self):
        self.reject_source(MINIMAL.replace('  ret(zero)', '  jump start(s,w)'), 18)
        extra = 'block detached(a:readbuf,b:mutbuf)\n  other:u64 = const() {"value":1}\n  ret(other)\n'
        self.reject_source(MINIMAL.replace('end\n', extra + 'end\n'), 43)

    def test_object_retains_local_callgraph_cycle_refusal(self):
        source = MINIMAL.replace('  zero:u64 = const() {"value":0}',
                                 '  zero:u64 = call(s,w) {"function":"two"}')
        source += '''fn two(s:readbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,w:mutbuf)
  answer:u64 = call(s,w) {"function":"one"}
  ret(answer)
end
'''
        self.reject_source(source, 56)

    def link(self, objects, *, argc=2, entry=None):
        name = PUBLIC_PREFIX + b'02.probe' if entry is None else entry
        raw = struct.pack('<4Q', LINK_MAGIC, len(objects), len(name), argc) + name
        raw += b''.join(struct.pack('<Q', len(obj)) + obj for obj in objects)
        status, roots = reference_run(self.linker, [raw, b'\xa5' * 16384, bytes(16 << 20)], max_steps=3_000_000)
        self.assertEqual(status['status'], 'returned', status)
        self.assertEqual(roots[0], raw)
        return status['values'][0], roots[1]

    def test_linker_accepts_real_scalar_import_and_two_resource_public_signature(self):
        objects = ((HERE / 'compiler_types.reference.o').read_bytes(), (HERE / 'entry_probe.reference.o').read_bytes())
        result, output = self.link(objects)
        self.assertEqual(result, 4352)
        self.assertEqual(output[result:], b'\xa5' * (16384 - result))
        words = struct.unpack_from('<32Q', output, result - 256)
        self.assertEqual(words[8:12], (2, 16, 1, 14))
        self.assertEqual(words[12:28], (6, 7) + (0,) * 14)
        self.assertEqual(output[232:234], b'\x0f\x0b')

    def test_linker_refuses_old_flags_wrong_public_signature_and_typed_import(self):
        library = (HERE / 'compiler_types.reference.o').read_bytes()
        caller = (HERE / 'entry_probe.reference.o').read_bytes()
        old = bytearray(library)
        struct.pack_into('<I', old, 48, int.from_bytes(b'HBC3', 'little'))
        cases = [((bytes(old), caller), 2, None), ((library, caller), 3, None),
                 ((library, caller), 2, PUBLIC_PREFIX.replace(b'r6m7', b'r7m6') + b'02.probe'),
                 ((library, library, caller), 2, None)]
        sections, symbols, _relocations = object_tables(caller)
        imported = [row['name'] for row in symbols if row['section'] == 0 and row['binding'] == 1]
        self.assertEqual(len(imported), 1)
        name = imported[0]
        # The complete internal signature name, not a marker, must resolve.
        mutated = bytearray(caller)
        where = bytes(mutated).index(name)
        mutated[where + len(name) - 1] = ord('f') if name[-1] != ord('f') else ord('e')
        cases.append(((library, bytes(mutated)), 2, None))
        for objects, argc, entry in cases:
            result, output = self.link(objects, argc=argc, entry=entry)
            self.assertEqual(result, 0xffffffff)
            self.assertEqual(output, b'\xa5' * 16384)


if __name__ == '__main__':
    unittest.main()
