from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare import ASSEMBLY, prepare
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_assembly import assemble_program
from tools.hia_agent_native_qualification import Session, ToolClient, add_assembly_v2

V1, V2 = ASSEMBLY


class WireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            svc = HIAAgentService(Path(d) / 'store')
            try:
                session = Session(ToolClient(svc.call))
                cls.manifest = session.manifest
            finally:
                svc.close()
        cls.source = add_assembly_v2(optimized=True).encode()

    def render(self, doc=None, source=None, client=(V1,), wire=V1):
        raw = json.dumps(self.manifest if doc is None else doc).encode()
        return prepare(self.source if source is None else source, raw, sha256(raw).hexdigest(), list(client), wire)

    def test_client_intersection_preserves_live_program(self):
        result = self.render()
        self.assertEqual(result['available_assembly'], [V1])
        self.assertEqual(result['wire_sha256'], '7ccc53bc8e5a4d2a9192d4ea1a60c8575791a6f1ccaf4c8488b633072788acc8')
        self.assertEqual(result['core_sha256'], '15b7e8c1950533938b6a977c3e5a5378a814886bb8f21aea2f04cff25397d1a7')
        self.assertEqual(assemble_program(result['wire_source']).canonical_bytes,
                         assemble_program(self.source).canonical_bytes)
        self.assertFalse(result['submitted'] or result['target_executed'])

    def test_native_v2_text_preserves_comments_and_crlf(self):
        original = self.source.replace(b'\n', b'\r\n')
        result = self.render(source=original, client=(V1, V2), wire=V2)
        self.assertEqual(result['wire_source'].encode(), original)
        self.assertEqual(result['wire_sha256'], result['source_sha256'])

    def test_refuse_missing_client_or_service_format(self):
        with self.assertRaises(ValueError):
            self.render(wire=V2)
        info = deepcopy(self.manifest)
        info['selected_capabilities']['frontend']['source_formats'] = [V2]
        with self.assertRaises(ValueError):
            self.render(doc=info)

    def test_no_silent_version_or_catalog_change(self):
        info = deepcopy(self.manifest)
        info['selected_capabilities']['frontend']['assembly_core_schemas'] = ['hepta.hia.program.v7']
        with self.assertRaises(ValueError):
            self.render(doc=info)
        for key in ('catalog_sha256', 'installation', 'resources'):
            info = deepcopy(self.manifest)
            if key == 'resources':
                info[key]['tool_catalog']['sha256'] = '0' * 64
            elif key == 'installation':
                info[key]['catalog_sha256'] = '0' * 64
            else:
                info[key] = '0' * 64
            with self.assertRaises(ValueError):
                self.render(doc=info)

    def test_refuse_stale_duplicate_and_invalid(self):
        for raw, pin in [(b'{}', '0' * 64), (b'{"a":1,"a":2}', None)]:
            with self.assertRaises(ValueError):
                prepare(self.source, raw, pin or sha256(raw).hexdigest(), [V1], V1)
        with self.assertRaises(ValueError):
            self.render(source=self.source.replace(b'const 7', b'const 256'))


if __name__ == '__main__':
    unittest.main()
