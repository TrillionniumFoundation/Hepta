"""Development-only explicit Worker protocol generation, without activating installation."""
import json
from pathlib import Path
import struct
import tempfile
import unittest

from tools import generate_hia_worker_manifest as generator
from tools.hia_worker_protocol_model import worker_model, checked_abi_v2
from tools.hia_worker_protocols import protocol
from tools.hia_native_worker_source_authority import load_native_source_authority, SCHEMA

ROOT = Path(__file__).resolve().parents[1]
AUTHORITY = ROOT / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
RESTORED_V3_INPUTS = ('docs/HIA_CORE_CONTINUATION_ABI_V2.json', 'docs/HIA_CORE_LOWERING_ABI_V2.json', 'examples/hia_bootstrap/agent_json_wire.hepta', 'examples/hia_bootstrap/agent_native_metadata.hepta', 'examples/hia_bootstrap/agent_query.hepta', 'examples/hia_bootstrap/artifact_page.hepta', 'examples/hia_bootstrap/bounded_read.hepta', 'examples/hia_bootstrap/cli_inspect.hepta', 'examples/hia_bootstrap/continuation_inprocess_packer_v2.hepta', 'examples/hia_bootstrap/continuation_policy_v2.hepta', 'examples/hia_bootstrap/core_lowering_v2_000.hepta', 'examples/hia_bootstrap/core_lowering_v2_001.hepta', 'examples/hia_bootstrap/core_lowering_v2_002.hepta', 'examples/hia_bootstrap/core_lowering_v2_003.hepta', 'examples/hia_bootstrap/core_lowering_v2_004.hepta', 'examples/hia_bootstrap/core_lowering_v2_005.hepta', 'examples/hia_bootstrap/core_lowering_v2_006.hepta', 'examples/hia_bootstrap/core_lowering_v2_007.hepta', 'examples/hia_bootstrap/core_lowering_v2_008.hepta', 'examples/hia_bootstrap/core_lowering_v2_009.hepta', 'examples/hia_bootstrap/core_lowering_v2_010.hepta', 'examples/hia_bootstrap/core_lowering_v2_011.hepta', 'examples/hia_bootstrap/core_lowering_v2_012.hepta', 'examples/hia_bootstrap/core_lowering_v2_013.hepta', 'examples/hia_bootstrap/core_lowering_v2_014.hepta', 'examples/hia_bootstrap/core_lowering_v2_015.hepta', 'examples/hia_bootstrap/core_lowering_v2_016.hepta', 'examples/hia_bootstrap/core_lowering_v2_017.hepta', 'examples/hia_bootstrap/core_lowering_v2_018.hepta', 'examples/hia_bootstrap/core_lowering_v2_019.hepta', 'examples/hia_bootstrap/core_lowering_v2_020.hepta', 'examples/hia_bootstrap/core_lowering_v2_021.hepta', 'examples/hia_bootstrap/core_lowering_v2_022.hepta', 'examples/hia_bootstrap/core_lowering_v2_023.hepta', 'examples/hia_bootstrap/core_lowering_v2_024.hepta', 'examples/hia_bootstrap/core_lowering_v2_025.hepta', 'examples/hia_bootstrap/core_lowering_v2_026.hepta', 'examples/hia_bootstrap/core_lowering_v2_027.hepta', 'examples/hia_bootstrap/core_lowering_v2_028.hepta', 'examples/hia_bootstrap/core_lowering_v2_029.hepta', 'examples/hia_bootstrap/core_lowering_v2_030.hepta', 'examples/hia_bootstrap/core_lowering_v2_031.hepta', 'examples/hia_bootstrap/core_lowering_v2_032.hepta', 'examples/hia_bootstrap/core_lowering_v2_033.hepta', 'examples/hia_bootstrap/core_lowering_v2_034.hepta', 'examples/hia_bootstrap/core_lowering_v2_035.hepta', 'examples/hia_bootstrap/core_lowering_v2_036.hepta', 'examples/hia_bootstrap/core_lowering_v2_037.hepta', 'examples/hia_bootstrap/core_lowering_v2_038.hepta', 'examples/hia_bootstrap/core_lowering_v2_pool.hepta', 'examples/hia_bootstrap/json_pretty.hepta', 'examples/hia_bootstrap/source_worker_continuation_pack_v2.hepta')


class VersionedWorkerManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.authority = Path(self.temp.name) / 'authority.json'
        original = load_native_source_authority(AUTHORITY)
        self.paths = sorted(set(original) | set(RESTORED_V3_INPUTS))
        self.authority.write_text(json.dumps({'schema': SCHEMA, 'paths': self.paths}))

    def test_default_v1_generated_products_are_exact(self):
        source, table, spec, _ = generator.render(ROOT, AUTHORITY)
        self.assertEqual(source.encode(), (ROOT / generator.SOURCE_PATH).read_bytes())
        self.assertEqual(table, (ROOT / generator.TABLE_PATH).read_bytes())
        self.assertEqual(spec, json.loads((ROOT / generator.MODEL_PATH).read_bytes()))

    def test_explicit_protocol_shapes_and_determinism(self):
        for number, count, helper_count, units in (('01',130,37,72), ('02',134,41,72), ('03',145,45,79)):
            with self.subTest(protocol=number):
                auth = AUTHORITY if number == '01' else self.authority
                first = generator.render(ROOT, auth, protocol=number)
                self.assertEqual(first, generator.render(ROOT, auth, protocol=number))
                _, table, spec, _ = first
                selected = protocol(number)
                self.assertEqual(table[:8], selected.table_magic)
                self.assertEqual(spec['request'], selected.request_magic.decode())
                self.assertEqual(struct.unpack_from('<Q', table, 16)[0], count)
                self.assertEqual(len(spec['sources']['helpers']), helper_count)
                self.assertEqual(sum(len(f['units']) for f in spec['sources']['families']), units)
                self.assertLessEqual(len(table), 1048576)

    def test_v3_required_sources_are_present_and_fail_closed(self):
        for path in RESTORED_V3_INPUTS:
            self.assertTrue((ROOT / path).is_file(), path)
        for path in RESTORED_V3_INPUTS:
            with self.subTest(missing=path):
                self.authority.write_text(json.dumps({'schema': SCHEMA, 'paths': [p for p in self.paths if p != path]}))
                with self.assertRaises(ValueError):
                    worker_model(ROOT, self.authority, protocol='03')

    def test_v3_core_abi_and_role_reindex(self):
        result = worker_model(ROOT, self.authority, protocol='03')
        core = next(f for f in result['families'] if f['name'] == 'core-lowering')
        self.assertEqual(len(core['units']), 40)
        self.assertEqual(core['continuation_pack_magic'], 'HIACTPK2')
        self.assertEqual(core['continuation_schema'], 'hepta.hia.native-continuation-inprocess.v2')
        self.assertEqual([u['role'] for f in result['families'] for u in f['units']], list(range(1,80)))
        self.assertEqual(len(set(h['name'] for h in result['helpers'])), 45)
        raw = (ROOT / core['abi_source']).read_bytes()
        abi = checked_abi_v2(raw)
        abi['protocol_magic'] ^= 1
        with self.assertRaises(ValueError):
            checked_abi_v2(json.dumps(abi).encode())

    def test_protocol_domains_cannot_be_mixed(self):
        for invalid in ('00','04',3,None,True):
            with self.subTest(protocol=invalid):
                with self.assertRaises(ValueError):
                    protocol(invalid)
        with self.assertRaises(ValueError):
            generator.render(ROOT, self.authority, protocol='03', helper_extensions=True)
        for number in ('02','03'):
            with self.assertRaises(ValueError):
                generator.render(ROOT, AUTHORITY, protocol=number)


if __name__ == '__main__':
    unittest.main()
