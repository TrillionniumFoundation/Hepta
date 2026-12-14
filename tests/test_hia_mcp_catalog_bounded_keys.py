"""Keep the catalog's original capacities and bound duplicate-key scratch."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tests.test_hia_elf_linker import reference
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_json_decode import bounded_key_preflight, source_program
from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = 8192
PROBE = '''
def bounded_keys(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    put(w, 48, 262144)
    put(w, 56, 128)
    return preflight(s, o, w)
'''


def probe_source():
    return render_assembly(document(PROBE + bounded_key_preflight(), 'bounded_catalog_keys'))


def row(count):
    return b'{' + b','.join(json.dumps('k' + str(i)).encode() + b':0'
                            for i in range(count)) + b'}'


class CatalogBoundedKeySourceTests(unittest.TestCase):
    def test_default_decoder_profiles_remain_complete_original_bytes(self):
        expected = {
            False: (18760, 'be39d902241733e94fd41518ff68ff4d8f416b4dd16ddeb4f902f4b5ba229cf6'),
            True: (20077, '1a965d824f39f924b10366e6056a817b2366c49200209f529d3e744a42708e38'),
        }
        for wire_spans, identity in expected.items():
            with self.subTest(wire_spans=wire_spans):
                raw = source_program(wire_spans=wire_spans).encode()
                self.assertEqual((len(raw), sha256(raw).hexdigest()), identity)
        for invalid in (None, 0, 1, 'bounded'):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    source_program(bounded_key_table=invalid)


class CatalogBoundedKeyNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = probe_source().encode()
        cls.checked = assemble_program(source.decode())
        temp = tempfile.TemporaryDirectory(prefix='hia-catalog-bounded-keys-')
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        seed, _ = build_seed(cls.folder)
        compiler, _ = compile_stage(cls.folder, 'B1', seed,
            (ROOT / 'examples/hia_bootstrap/selfhost.hepta').read_bytes(),
            image_format='seed-shared')
        cls.image, _ = compile_stage(cls.folder, 'bounded-keys', compiler, source)
        cls.sequence = 0

    def compare(self, wire, status, capacity=128):
        expected = reference(self.checked, wire, capacity=capacity, workspace=WORKSPACE)
        self.assertEqual(expected[0], status)
        self.__class__.sequence += 1
        receipt, output = invoke(self.folder, 'case-' + str(self.sequence), self.image, wire,
            capacity=capacity, workspace_size=WORKSPACE, workspace_fill=165)
        self.assertEqual(receipt['status'], 'returned', receipt)
        self.assertEqual(receipt['abi_status'], 0, receipt)
        self.assertEqual((receipt['core_u32'], output), expected)

    def test_exact_half_load_next_insert_and_small_buffers(self):
        self.compare(row(8), 0)
        self.compare(row(9), 3)
        self.compare(row(4), 0, capacity=127)
        self.compare(row(5), 3, capacity=127)
        self.compare(b'{"a":0}', 0, capacity=16)
        self.compare(b'{"a":0,"b":0}', 3, capacity=16)
        for capacity in (0, 7, 15):
            with self.subTest(capacity=capacity):
                self.compare(b'{}', 3, capacity=capacity)

    def test_duplicates_still_refuse_at_half_load_and_across_escapes(self):
        self.compare(row(8)[:-1] + b',"k7":1}', 4)
        self.compare(b'{"a":0,"\\u0061":1}', 4)
        self.compare(b'{"outer":{"x":0,"\\u0078":1}}', 4)
        self.compare(b'{"x":0,"left":{"x":0},"right":{"x":0}}', 0)
        self.compare(b'[{"x":0},{"x":1}]', 0)

    def test_colliding_keys_and_global_nested_scope_count(self):
        # For 16 slots, FNV-1a of these ASCII keys has the same low four bits.
        keys = ['a', 'q', 'A', 'Q', '1', '!']
        low = set()
        for key in keys:
            value = 14695981039346656037
            for letter in key.encode():
                value = ((value ^ letter) * 1099511628211) & ((1 << 64) - 1)
            low.add(value & 15)
        self.assertEqual(len(low), 1)
        self.compare(json.dumps({key: 0 for key in keys}, separators=(',', ':')).encode(), 0)
        self.compare(b'{"a":{"x":0},"b":{"x":1},"c":{"x":2},"d":{"x":3}}', 0)
        self.compare(b'{"a":{"x":0},"b":{"x":1},"c":{"x":2},"d":{"x":3},"e":0}', 3)

    def test_long_whitespace_and_strings_do_not_reserve_fictional_keys(self):
        self.compare(b' ' * 4096 + b'{"x":"' + b'z' * 1024 + b'"}\n', 0)
        self.compare(b' ' * 4096 + b'{"x":0,"\\u0078":1}', 4)
        self.compare(b' ' * 4096 + b'{"x":}', 1)


if __name__ == '__main__':
    unittest.main()
