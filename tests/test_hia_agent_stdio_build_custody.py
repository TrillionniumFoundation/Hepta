"""Real file/Git custody at the page, journal and MCP builder boundary.

Cold qualification and packing are substituted with nonexecuting fixtures.
The original physical B1/B2/B3, exact source commit, native/host separation,
and final publication checks run unchanged. No native qualification is claimed.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_agent_read_page as builder
from tools.hia_cold_compiler import INDEX_SCHEMA, NATIVE_CUSTODY_INPUTS
from tools.hia_native_cold_admission import SCHEMA
from tools.hia_sqlite_build_inputs import SELF


class AgentStdioBuildCustodyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-agent-stdio-custody-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / 'source'
        self.root.mkdir()
        self.native_path = 'examples/hia_bootstrap/mcp_request_route.hepta'
        self.captured = {
            self.native_path: b'nonexecuting MCP source fixture\n',
            builder.STDIO_PACKER: b'nonexecuting packer source fixture\n',
            builder.DRIVER: b'# nonexecuting builder source fixture\n',
        }
        for name, raw in {**self.captured, **{
                name: ('# custody fixture: ' + name).encode()
                for name in (SELF, *NATIVE_CUSTODY_INPUTS)}}.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.git('init', '-q')
        self.git('add', '.')
        self.commit()
        self.head = self.git('rev-parse', 'HEAD').strip()
        self.sources = {name: sha256(raw).hexdigest()
                        for name, raw in self.captured.items() if name.endswith('.hepta')}
        self.compiler_bytes = b'compiler custody fixture, never executable'
        self.generations = [self.base / ('B' + str(n) + '.flat') for n in (1, 2, 3)]
        for path in self.generations:
            path.write_bytes(self.compiler_bytes)
        self.compiler = self.generations[-1]
        self.cold = self.base / 'cold.json'
        self.index_path = self.cold.with_suffix('.generations.json')
        self.report = {'schema': SCHEMA, 'source_manifest': self.sources,
                       'generation_sha256': [sha256(self.compiler_bytes).hexdigest()] * 3}
        self.index = {'schema': INDEX_SCHEMA, 'source_head': self.head,
                      'location_index_only': True, 'hosted_qualification_claimed': False,
                      'generations': [{'name': 'B' + str(n), 'produced_image': str(path),
                                       'produced_bytes': len(self.compiler_bytes),
                                       'produced_sha256': sha256(self.compiler_bytes).hexdigest()}
                                      for n, path in enumerate(self.generations, 1)]}
        self.write_report()
        self.image = self.base / 'fixture.bin'
        self.image.write_bytes(b'nonexecuting selected image fixture')
        self.manifest = self.base / 'manifest.json'
        self.manifest.write_text(json.dumps({
            'schema': builder.VARIANTS['mcp-request'][1],
            'compiler_sha256': sha256(self.compiler_bytes).hexdigest(),
            'source_sha256': self.sources[self.native_path],
            'image_path': self.image.name,
            'image_sha256': sha256(self.image.read_bytes()).hexdigest(),
        }))
        self.output = self.base / 'output'
        self.packed = b'nonexecuting packed-image fixture'
        self.mutate = None
        self.pack_calls = 0

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, text=True,
                                       stderr=subprocess.STDOUT)

    def commit(self, *args):
        self.git('-c', 'user.name=Custody control', '-c', 'user.email=control@example.invalid',
                 'commit', '-qm', 'Nonexecuting MCP custody fixture', *args)

    def write_report(self):
        self.cold.write_text(json.dumps(self.report))
        self.index['native_report'] = {'path': str(self.cold), 'bytes': self.cold.stat().st_size,
                                      'sha256': sha256(self.cold.read_bytes()).hexdigest()}
        self.index_path.write_text(json.dumps(self.index))

    def pack(self, *args):
        self.pack_calls += 1
        if self.mutate is not None:
            self.mutate()
        return self.packed, {'nonexecuting_custody_fixture': True}

    def build(self):
        with patch.object(builder, 'ROOT', self.root), \
                patch.object(builder, 'admit_cold_build', return_value=self.sources), \
                patch('tools.build_hia_json_preflight.admit_cold_build', return_value=self.sources), \
                patch.object(builder, 'current_sources', return_value=self.sources), \
                patch.object(builder, 'pack_stdio', side_effect=self.pack):
            return builder.build(self.output, self.compiler, self.cold, self.manifest,
                                 kind='mcp-request')

    def test_native_build_binds_host_driver_without_putting_it_in_cold_authority(self):
        original = self.cold.read_bytes()
        target = self.build()
        self.assertEqual(target.read_bytes(), self.packed)
        self.assertEqual(self.pack_calls, 1)
        report = json.loads((self.output / 'build.json').read_text())
        self.assertEqual(report['source_manifest'], self.sources)
        custody = report['component_input_custody']
        self.assertEqual(custody['source_head'], self.head)
        self.assertIn(builder.DRIVER, custody['host_authoring_inputs'])
        self.assertNotIn(builder.DRIVER, report['source_manifest'])
        self.assertEqual(set(custody['native_inputs']), set(self.sources))
        self.assertFalse(custody['host_authoring_is_native_qualified'])
        self.assertFalse(custody['whole_native_delivery_qualified'])
        self.assertEqual(self.cold.read_bytes(), original)

    def test_missing_native_input_cannot_be_admitted_as_host_authoring(self):
        self.sources.pop(self.native_path)
        self.write_report()
        with self.assertRaisesRegex(ValueError, 'absent from cold authority'):
            self.build()
        self.assertEqual(self.pack_calls, 0)
        self.assertFalse(self.output.exists())

    def test_dirty_driver_and_wrong_commit_refuse_before_packing(self):
        path = self.root / builder.DRIVER
        path.write_bytes(path.read_bytes() + b'# changed\n')
        with self.assertRaisesRegex(ValueError, 'uncommitted tracked changes'):
            self.build()
        path.write_bytes(self.captured[builder.DRIVER])
        self.commit('--allow-empty')
        with self.assertRaisesRegex(ValueError, 'differs from the native cold campaign'):
            self.build()
        self.assertEqual(self.pack_calls, 0)
        self.assertFalse(self.output.exists())

    def test_generation_or_index_change_during_packing_prevents_publication(self):
        for number, path in enumerate((self.generations[0], self.index_path)):
            with self.subTest(path=path.name):
                self.output = self.base / ('output-' + str(number))
                original = path.read_bytes()
                self.mutate = lambda: path.write_bytes(original + b'changed')
                with self.assertRaises(ValueError):
                    self.build()
                self.assertFalse((self.output / 'hia-agent-mcp-request').exists())
                self.assertFalse((self.output / 'build.json').exists())
                path.write_bytes(original)
        self.assertEqual(self.pack_calls, 2)

    def test_legacy_profile_still_requires_the_complete_host_source_map(self):
        self.sources.update({builder.DRIVER: sha256(self.captured[builder.DRIVER]).hexdigest()})
        self.report = {'schema': 'hepta.hia.selfhost-cold-replay.v1',
                       'source_manifest': self.sources}
        self.write_report()
        self.build()
        report = json.loads((self.output / 'build.json').read_text())
        self.assertNotIn('component_input_custody', report)
        self.sources.pop(builder.DRIVER)
        self.write_report()
        self.output = self.base / 'legacy-rejected'
        with self.assertRaisesRegex(ValueError, 'legacy component inputs|matching cold sources'):
            self.build()
        self.assertEqual(self.pack_calls, 1)
        self.assertFalse(self.output.exists())


if __name__ == '__main__':
    unittest.main()
