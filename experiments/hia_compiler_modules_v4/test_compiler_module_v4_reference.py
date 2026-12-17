"""Pure Core-interpreter controls for scratch module ABI and CFG admission."""
from __future__ import annotations

from copy import deepcopy
import itertools
import json
import struct
import unittest

from generate_compiler_module_v4 import HERE, REPO, MBASE, IMPORTS, EXPORTS
from closure_fixture import reference_run, closure, graph_admit, packet
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_module_graph_native import encode_workspace, SOURCE as GRAPH_SOURCE


def put(region, at, value):
    struct.pack_into('<Q', region, at, value)


class CompilerModuleReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from workspace import SOURCE_ROOT
        for name in ('compiler_module_v4.hepta', 'compiler_module_v4_frontend.hepta',
                     'compiler_module_v4_linker.hepta'):
            if (HERE / name).read_bytes() != (SOURCE_ROOT / 'sources' / name).read_bytes():
                raise AssertionError('Source authoring no longer reproduces retained HIA: ' + name)
        cls.checked = verify_program(json.loads((HERE / 'compiler_module_v4.core.json').read_text()))
        cls.names = json.loads((HERE / 'source_report.json').read_text())['functions']
        cls.graph = assemble_program(GRAPH_SOURCE.read_bytes())

    def helper(self, name, arguments):
        status, roots = reference_run(self.checked, arguments, function=self.names[name], max_steps=500_000)
        self.assertEqual(status['status'], 'returned', status)
        return status['values'][0], roots

    def test_signature_families_exhaustive_short_prefixes(self):
        for length in range(4):
            for types in itertools.product((1, 2, 4, 5, 6, 7, 8), repeat=length):
                region = bytearray(8192)
                put(region, 4096 + 24, length)
                for index, typ in enumerate(types):
                    put(region, 4096 + 48 + index * 8, typ)
                expected = (all(t == 1 for t in types)
                            or len(types) >= 1 and types[0] == 7 and all(t == 1 for t in types[1:])
                            or len(types) >= 2 and types[:2] == (6, 7) and all(t == 1 for t in types[2:]))
                result, _ = self.helper('borrowed_signature', [region, 4096, length, 1])
                self.assertEqual(result, int(expected), types)
        for length in (16, 17):
            region = bytearray(8192)
            for index in range(length):
                put(region, 4096 + 48 + index * 8, 1)
            result, _ = self.helper('borrowed_signature', [region, 4096, length, 1])
            self.assertEqual(result, int(length == 16))
        result, _ = self.helper('borrowed_signature', [bytes(8192), 4096, 0, 7])
        self.assertEqual(result, 0)

    def test_both_resource_origins_are_identity_bound(self):
        region = bytearray(1 << 20)
        put(region, MBASE + 96, 9)
        put(region, MBASE + 104, 11)
        for typ, value, expected in ((6, 9, 1), (7, 11, 1), (6, 11, 0), (7, 9, 0),
                                     (6, 0, 0), (7, 0, 0), (1, 0, 1)):
            result, _ = self.helper('resource_argument', [region, value, typ])
            self.assertEqual(result, expected)

    def test_reachability_retains_cycles_and_refuses_disconnected_blocks(self):
        for successors, expected in (
                (((1,), (2,), (1, 3), ()), 0),
                (((1,), (1,), ()), 43),
                (((1,), (3,), ()), 42),
                (((),), 0)):
            region = bytearray(1 << 20)
            put(region, 72, 0)
            put(region, 4096 + 8, 5)
            put(region, 4096 + 16, len(successors))
            for index, edges in enumerate(successors):
                record = 45056 + (5 + index) * 320
                put(region, record + 16, 0)
                for arm in range(2):
                    put(region, record + 288 + arm * 8,
                        5 + edges[arm] if arm < len(edges) else (1 << 64) - 1)
            _result, roots = self.helper('cfg_reachability', [region])
            self.assertEqual(struct.unpack_from('<Q', roots[0], 40)[0], expected)

    def test_workspace_regions_are_disjoint_under_original_one_mib(self):
        from tools import generate_hia_selfhost as base
        active = [(base.LITERAL_FLAGS, base.LITERAL_FLAGS + 2048),
                  (base.LITERAL_VALUES, base.LITERAL_VALUES + 2048 * 8),
                  (base.RAX_VALUE, base.RAX_POSITION + 8),
                  (MBASE, MBASE + 256), (IMPORTS, IMPORTS + 128 * 8),
                  (EXPORTS, EXPORTS + 128 * 32), (1048568, 1048576)]
        self.assertEqual(EXPORTS + 128 * 32, 1045952)
        for index, (left, right) in enumerate(active):
            self.assertLessEqual(right, 1 << 20)
            for other_left, other_right in active[index + 1:]:
                self.assertTrue(right <= other_left or other_right <= left, (left, right, other_left, other_right))

    def test_actual_module_graph_keeps_unused_import_cycle_and_visibility_checks(self):
        _checked, workspace, _provenance = closure()
        base_status = graph_admit(workspace)
        self.assertEqual(base_status['imports'], 6)
        variants = []
        hidden = deepcopy(workspace)
        hidden['modules'][0]['exports'].remove('f37')
        variants.append(hidden)
        cyclic = deepcopy(workspace)
        cyclic['modules'][0]['imports'].append({'alias': 'unused_cycle', 'module': 'compiler_exports', 'symbol': 'f121'})
        variants.append(cyclic)
        missing = deepcopy(workspace)
        missing['modules'][3]['imports'][0]['module'] = 'missing'
        variants.append(missing)
        for candidate in variants:
            wire = encode_workspace(candidate)[0]
            status, roots = reference_run(self.graph, [wire, bytes(1024), bytes(8192)], max_steps=3_000_000)
            self.assertEqual(status['status'], 'returned', status)
            self.assertGreaterEqual(status['values'][0], 0xfffffff0)
            self.assertEqual(roots[0], wire)

    def test_mutable_descriptor_cannot_appear_twice_in_a_signature(self):
        source = '''hia-asm.v1 hepta.hia.program.v8 alias_case
fn entry(a:mutbuf,b:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(a:mutbuf,b:mutbuf)
  zero:u64 = const() {"value":0}
  ret(zero)
end
'''
        core = assemble_program(source).as_dict()
        module = {'core': core, 'imports': [], 'exports': ['entry']}
        wire, _source, _declarations = packet(module, {'entry': core['functions'][0]})
        status, roots = reference_run(self.checked, [wire, bytes(1 << 20), bytes(1 << 20)], max_steps=1_000_000)
        self.assertEqual(status['status'], 'returned', status)
        self.assertEqual(status['values'], [0xffffffff])
        self.assertEqual(struct.unpack_from('<Q', roots[2], 40)[0], 65)
        self.assertEqual(roots[0], wire)


if __name__ == '__main__':
    unittest.main()
