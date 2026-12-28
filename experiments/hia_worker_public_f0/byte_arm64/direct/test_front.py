"""Offline reproduction and evidence checks from the checkout root."""
import json
from pathlib import Path
import sys
import unittest
from struct import unpack_from

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd().resolve()
sys.path[:0] = [str(HERE), str(ROOT)]
import author_records
import envelope
import front


class FrontTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((HERE/'front.json').read_bytes())
        cls.direct = ROOT/front.BASE/'byte_arm64/direct'
        cls.original = json.loads(front.read(cls.direct/'rebuild.json', front.REPORT))

    def test_authoring(self):
        for name, value in author_records.sources(ROOT).items():
            self.assertEqual((HERE/name).read_bytes(), value)

    def test_roster(self):
        self.assertEqual(self.report['standalone_report'], front.REPORT)
        self.assertEqual(self.report['build']['sources'], front.SOURCES)
        for key, pin in front.SOURCES.items():
            location = self.direct if key == 'emit' else HERE
            front.read(location/(key+'.hepta'), pin)
        for k, digest in front.TOOLS.items():
            self.assertEqual(self.report['build']['tools'][k][0], digest)
        self.assertEqual(self.report['build']['pack_refusals'], 13)

    def test_all_62(self):
        cases = self.report['cases']
        self.assertEqual(len(cases), 62)
        self.assertEqual(cases.keys(), self.original['cases'].keys())
        for name, row in cases.items():
            prior = self.original['cases'][name]
            for key in ('bytes', 'core', 'image', 'source', 'wire', 'records'):
                self.assertEqual(row[key], prior[key])
            self.assertEqual(row['vm_ticks'], prior['ticks'])
            self.assertEqual(row['call_sites']+1, prior['calls'])
            self.assertEqual(row['domain'], prior['outputs'])

    def test_all_variants(self):
        rows = [*self.report['cases'].values(), *self.report['variants'].values()]
        self.assertEqual(len(rows), 76)
        for key in ('source', 'core', 'image', 'wire'):
            self.assertEqual(len({v[key] for v in rows}), 76)
        for row in rows:
            self.assertTrue(row['emulated'])
            self.assertTrue(284 <= row['bytes'] <= 8320 and row['bytes'] % 4 == 0)
            self.assertTrue(2 <= row['records'] <= 144)

    def test_boundaries(self):
        cases = self.report['cases']
        self.assertEqual(cases['identity']['bytes'], 284)
        self.assertEqual(cases['identity']['records'], 2)
        self.assertEqual(cases['max_rows']['records'], 144)
        self.assertEqual(cases['max_rows']['vm_ticks'], [1240, 1240])
        self.assertEqual(cases['max_rows']['call_sites'], 9)
        self.assertEqual(self.report['opcodes'], list(range(1, 25)))

    def test_graph_refusals(self):
        refused = self.report['refused_by_each']
        self.assertEqual(len(refused), 77)
        self.assertEqual(sum(k.startswith('graph/') for k in refused), 40)
        for name in ('self_call', 'mutual_recursion', 'two_block_cycle', 'call_wrong_type',
                     'wrong_jump_type', 'backward_jump', 'wrong_branch_cond'):
            self.assertIn('graph/'+name, refused)

    def test_emulation_scope(self):
        self.assertFalse(self.report['hardware_execution'])
        self.assertFalse(self.report['semantic_proof'])
        self.assertFalse(self.report['release_qualified'])
        self.assertEqual(self.report['distinct_input_pairs'], 19456)
        self.assertEqual(self.report['emulated_write_sizes'], [256, 255])

    def test_source_to_wire_boundary(self):
        key = self.report['cases']['identity']
        wire = bytes([1, 1, 1])+bytes(9)+bytes([22, 1])+bytes(10)
        self.assertEqual(key['wire'], front.digest(wire))
        self.assertLess(len(wire), 56)

    def test_fixed_composition(self):
        for n in (0, 1, 2, 5):
            with self.assertRaises(ValueError):
                envelope.expected([b'']*n)

    def test_displacements(self):
        from tools.generate_hia_core_workspace_pipeline import template
        old, _ = template()
        parts = [self.report['build']['parts'][k][1] for k in front.COMPONENTS]
        parts[3] -= 542
        for n, name in ((3, 'wire'), (4, 'a64')):
            frame, offsets = envelope.template(n == 4)
            image = envelope.expected([bytes(i) for i in parts[:n]])
            self.assertEqual(len(image), self.report['build']['tools'][name][1])
            self.assertEqual(unpack_from('<QQ', image, 96), (len(image), len(image)))
            self.assertEqual(frame[-116:], old[-116:])
            for off in envelope.EXITS:
                previous = unpack_from('<i', old, off)[0]
                actual = unpack_from('<i', frame, off)[0]
                self.assertEqual(actual-previous, len(frame)-len(old))
            start = len(frame)
            for off, length in zip(offsets, parts[:n], strict=True):
                self.assertEqual(off+4+unpack_from('<i', image, off)[0], start)
                start += length
            self.assertEqual(start, len(image))

    def test_target_header(self):
        blob = envelope.target_prefix(284)
        self.assertEqual(len(blob), 256)
        self.assertEqual(unpack_from('<HH', blob, 16), (2, 183))
        self.assertEqual(unpack_from('<QQ', blob, 96), (284, 284))
        self.assertEqual(unpack_from('<I', blob, 192), (0x94000010,))

    def test_immutable_record_sources(self):
        with self.assertRaises(ValueError):
            front.read(HERE/'lower.hepta', front.SOURCES['pack'])
        with self.assertRaises(ValueError):
            front.read(HERE/'pack.hepta', front.SOURCES['lower'])


if __name__ == '__main__':
    unittest.main()
