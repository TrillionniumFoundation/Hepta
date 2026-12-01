"""Real file/Git SQLite custody controls, never native build qualifications.

Only complete cold admission is substituted. Physical generation/index reads,
Git object and mode checks, source-domain separation, and dependency readback
all run unchanged. The synthetic compiler bytes are never executed.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.hia_cold_compiler import NATIVE_CUSTODY_INPUTS
from tools.hia_native_cold_admission import SCHEMA
from tools.hia_sqlite_build_inputs import SELF, capture_builder_inputs, verify_dependency_inputs


class SqliteBuildInputTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-sqlite-build-inputs-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / 'source'
        self.root.mkdir()
        self.captured = {'native/pager.hepta': b'unexecuted native control\n',
                         'tools/pager.S': b'unexecuted syscall adapter control\n',
                         'tools/build_pager.py': b'# unexecuted host control\n'}
        files = {**self.captured, **{name: ('# custody control: ' + name).encode()
                                    for name in (SELF, *NATIVE_CUSTODY_INPUTS)}}
        for name, raw in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.git('init', '-q')
        self.git('add', '.')
        self.commit()
        self.head = self.git('rev-parse', 'HEAD').strip()
        self.sources = {name: sha256(raw).hexdigest() for name, raw in self.captured.items()
                        if not name.endswith('.py')}
        self.image = b'synthetic compiler control, never executable'
        self.cold = self.base / 'cold.json'
        self.report = {'schema': SCHEMA, 'source_manifest': self.sources,
                       'generation_sha256': [sha256(self.image).hexdigest()] * 3}
        self.cold.write_text(json.dumps(self.report))
        self.images = [self.base / ('B' + str(n) + '.flat') for n in (1, 2, 3)]
        for path in self.images:
            path.write_bytes(self.image)
        self.compiler = self.images[-1]
        self.index = {'schema': 'hepta.hia.native-cold-generation-index.v1',
                      'source_head': self.head, 'location_index_only': True,
                      'hosted_qualification_claimed': False,
                      'native_report': {'path': str(self.cold), 'bytes': self.cold.stat().st_size,
                                        'sha256': sha256(self.cold.read_bytes()).hexdigest()},
                      'generations': [{'name': 'B' + str(n), 'produced_image': str(path),
                                       'produced_bytes': len(self.image),
                                       'produced_sha256': sha256(self.image).hexdigest()}
                                      for n, path in enumerate(self.images, 1)]}
        self.index_path = self.cold.with_suffix('.generations.json')
        self.index_path.write_text(json.dumps(self.index))

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, text=True,
                                       stderr=subprocess.STDOUT)

    def commit(self, *args):
        self.git('-c', 'user.name=Custody control', '-c', 'user.email=control@example.invalid',
                 'commit', '-qm', 'unexecuted SQLite custody controls', *args)

    def capture(self):
        with patch('tools.build_hia_json_preflight.admit_cold_build', return_value=self.sources):
            return capture_builder_inputs(self.compiler, self.cold, self.image,
                                           self.cold.read_bytes(), self.sources,
                                           self.captured, root=self.root)

    def build_report(self, binding):
        return {**binding.report_fields(),
                'cold_report_sha256': sha256(self.cold.read_bytes()).hexdigest(),
                'source_sha256': {name: sha256(raw).hexdigest()
                                  for name, raw in self.captured.items()}}

    def verify(self, report):
        verify_dependency_inputs(report, self.image, self.cold, self.sources, root=self.root)

    def test_native_report_stays_unchanged_and_host_inputs_are_separately_bound(self):
        original = self.cold.read_bytes()
        binding = self.capture()
        fields = binding.report_fields()
        self.assertEqual(fields['source_manifest'], self.sources)
        self.assertNotIn('tools/build_pager.py', fields['source_manifest'])
        self.assertIn('tools/build_pager.py', fields['component_inputs'])
        self.assertIn(SELF, fields['component_inputs'])
        self.assertEqual(set(fields['development_inputs']), set(NATIVE_CUSTODY_INPUTS))
        custody = fields['component_input_custody']
        self.assertEqual(custody['source_head'], self.head)
        self.assertFalse(custody['host_authoring_is_native_qualified'])
        self.assertFalse(custody['whole_native_delivery_qualified'])
        binding.unchanged()
        self.verify(self.build_report(binding))
        self.assertEqual(self.cold.read_bytes(), original)

    def test_dirty_host_driver_is_refused_before_construction(self):
        (self.root / 'tools/build_pager.py').write_bytes(b'# changed driver\n')
        with self.assertRaises(ValueError):
            self.capture()

    def test_native_source_cannot_be_recategorized_as_host_authoring(self):
        self.sources.pop('native/pager.hepta')
        self.cold.write_text(json.dumps(self.report))
        self.index['native_report'].update(bytes=self.cold.stat().st_size,
                                          sha256=sha256(self.cold.read_bytes()).hexdigest())
        self.index_path.write_text(json.dumps(self.index))
        with self.assertRaisesRegex(ValueError, 'absent from cold authority'):
            self.capture()

    def test_other_campaign_or_other_compiler_is_refused(self):
        self.index['source_head'] = '1' * 40
        self.index_path.write_text(json.dumps(self.index))
        with self.assertRaisesRegex(ValueError, 'differs from the native cold campaign'):
            self.capture()
        self.index['source_head'] = self.head
        self.index_path.write_text(json.dumps(self.index))
        self.images[0].write_bytes(b'a different physical compiler')
        with self.assertRaisesRegex(ValueError, 'physical native compiler bytes differ'):
            self.capture()

    def test_post_capture_input_and_generation_changes_are_refused(self):
        binding = self.capture()
        for path in (self.root / 'tools/build_pager.py', self.root / SELF,
                     self.images[0], self.index_path, self.cold):
            original = path.read_bytes()
            with self.subTest(path=path.name):
                path.write_bytes(original + b'changed')
                with self.assertRaises(ValueError):
                    binding.unchanged()
                path.write_bytes(original)

    def test_committed_successor_cannot_borrow_original_campaign(self):
        self.commit('--allow-empty')
        with self.assertRaisesRegex(ValueError, 'differs from the native cold campaign'):
            self.capture()

    def test_dependency_cannot_drop_or_forge_host_custody(self):
        original = self.build_report(self.capture())
        mutations = (
            lambda r: r.pop('component_input_custody'),
            lambda r: r['component_inputs'].update({'tools/build_pager.py': '0' * 64}),
            lambda r: r['component_input_custody'].update(host_authoring_is_native_qualified=True),
            lambda r: r['source_sha256'].update({'tools/build_pager.py': '0' * 64}),
            lambda r: r['development_inputs'].pop(NATIVE_CUSTODY_INPUTS[0]),
            lambda r: r['source_manifest'].update({'tools/build_pager.py': '0' * 64}),
        )
        for number, mutate in enumerate(mutations):
            with self.subTest(mutation=number):
                report = deepcopy(original)
                mutate(report)
                with self.assertRaises(ValueError):
                    self.verify(report)

    def test_legacy_complete_source_requirement_is_preserved(self):
        self.sources = {name: sha256(raw).hexdigest() for name, raw in self.captured.items()}
        self.report = {'schema': 'hepta.hia.selfhost-cold-replay.v1',
                       'source_manifest': self.sources}
        self.cold.write_text(json.dumps(self.report))
        binding = self.capture()
        fields = binding.report_fields()
        self.assertNotIn('component_input_custody', fields)
        self.assertNotIn('development_inputs', fields)
        self.verify(self.build_report(binding))
        self.sources.pop('tools/build_pager.py')
        self.cold.write_text(json.dumps(self.report))
        with self.assertRaisesRegex(ValueError, 'legacy component inputs'):
            self.capture()


if __name__ == '__main__':
    unittest.main()
