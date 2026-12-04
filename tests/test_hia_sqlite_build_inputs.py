"""Real file/Git SQLite custody controls, never native build qualifications.

Only complete cold admission is substituted. Physical generation/index reads,
Git object and mode checks, source-domain separation, and dependency readback
all run unchanged. The synthetic compiler bytes are never executed.
"""
from copy import deepcopy
from contextlib import ExitStack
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


class ColdBuilderDomainTests(unittest.TestCase):
    """Exercise ordinary builder boundaries with real Git and physical B1/B2/B3.

    Admission and native computation are recording stubs here. These controls
    cannot produce a native qualification or substitute for the original CI
    construction and installed executable gates.
    """

    git = SqliteBuildInputTests.git
    commit = SqliteBuildInputTests.commit

    def setUp(self):
        from tools import build_hia_agent_read_page, build_hia_exec_release

        self.page = build_hia_agent_read_page
        self.release = build_hia_exec_release
        SqliteBuildInputTests.setUp(self)
        self.page_source = 'examples/hia_bootstrap/mcp_request_route.hepta'
        names = set(self.release.SOURCES) | {
            self.page_source, self.page.DRIVER, self.page.STDIO_PACKER}
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(('unexecuted builder input: ' + name + '\n').encode())
        self.git('add', '.')
        self.commit()
        self.head = self.git('rev-parse', 'HEAD').strip()
        self.sources = {name: sha256((self.root / name).read_bytes()).hexdigest()
                        for name in names if name.endswith(('.hepta', '.S'))}
        self.report['source_manifest'] = self.sources
        self.index['source_head'] = self.head
        self.write_cold()
        self.manifest = self.base / 'manifest.json'
        self.component = self.base / 'mcp-request.image.bin'
        self.component.write_bytes(b'unexecuted MCP component custody control')
        self.manifest.write_text(json.dumps({
            'schema': self.page.VARIANTS['mcp-request'][1],
            'compiler_sha256': sha256(self.image).hexdigest(),
            'source_sha256': self.sources[self.page_source],
            'image_path': self.component.name,
            'image_sha256': sha256(self.component.read_bytes()).hexdigest(),
        }))
        self.stack = self.enterContext(ExitStack())
        for module in (self.page, self.release):
            self.stack.enter_context(patch.object(module, 'ROOT', self.root))
            self.stack.enter_context(patch.object(module, 'admit_cold_build',
                                                   side_effect=lambda *_: self.sources))
            self.stack.enter_context(patch.object(module, 'current_sources',
                                                   side_effect=lambda: self.sources))
        self.stack.enter_context(patch('tools.build_hia_json_preflight.admit_cold_build',
                                       side_effect=lambda *_: self.sources))
        self.pack_mutation = None
        self.packer = self.stack.enter_context(patch.object(self.page, 'pack_stdio',
                                                            side_effect=self.pack))
        self.compiler_call = self.stack.enter_context(patch.object(
            self.release, 'compile_stage', side_effect=self.CompilationReached))

    class CompilationReached(Exception):
        pass

    def write_cold(self):
        self.cold.write_text(json.dumps(self.report))
        self.index['native_report'].update(bytes=self.cold.stat().st_size,
                                           sha256=sha256(self.cold.read_bytes()).hexdigest())
        self.index_path.write_text(json.dumps(self.index))

    def pack(self, *args):
        if self.pack_mutation is not None:
            self.pack_mutation()
        return b'unexecuted packed custody control', {
            'custody_stub': True, 'native_execution': False}

    def page_build(self, output):
        return self.page.build(output, self.compiler, self.cold, self.manifest,
                               kind='mcp-request')

    def release_receipt(self, artifact, source, output):
        return {
            'status': 'returned', 'abi_status': 0, 'core_u32': len(output),
            'result_u64': len(output), 'format': 'flat-x86-64',
            'return_encoding': 'zero-extended-u32',
            'artifact_sha256': sha256(artifact).hexdigest(),
            'image_sha256': sha256(artifact).hexdigest(),
            'input_sha256': sha256(source).hexdigest(),
            'source_sha256': sha256(source).hexdigest(), 'input_bytes': len(source),
            'source_unchanged': True, 'forbidden_compiler_modules_loaded': [],
            'output_sha256': sha256(output).hexdigest(),
            'produced_sha256': sha256(output).hexdigest(), 'produced_bytes': len(output),
            'custody_stub': True, 'native_execution': False,
        }

    def release_stages(self):
        """Record files/receipts while retaining all actual admission/readbacks."""
        def compile_stage(output, label, compiler, source):
            raw = ('unexecuted compiled custody control: ' + label).encode()
            path = output / (label + '.fixture.bin')
            path.write_bytes(raw)
            receipt = self.release_receipt(compiler.read_bytes(), source, raw)
            (output / (label + '.receipt.json')).write_text(json.dumps(receipt))
            return path, receipt

        def invoke(output, label, image, source):
            raw = b'unexecuted packed exec-release custody control'
            receipt = self.release_receipt(image.read_bytes(), source, raw)
            (output / (label + '.receipt.json')).write_text(json.dumps(receipt))
            if self.pack_mutation is not None:
                self.pack_mutation()
            return receipt, raw

        self.compiler_call.side_effect = compile_stage
        self.stack.enter_context(patch.object(self.release, 'invoke', side_effect=invoke))
        self.stack.enter_context(patch.object(self.release, 'inspect_executable', return_value={
            'program_headers': ['PT_LOAD_RX', 'PT_GNU_STACK_RW'],
            'custody_stub': True, 'native_execution': False}))

    def test_release_final_publication_retains_both_domains_without_native_pass(self):
        self.release_stages()
        output = self.base / 'release-complete'
        target = self.release.build(output, self.compiler, self.cold)
        self.assertEqual(target.read_bytes(), b'unexecuted packed exec-release custody control')
        report = json.loads((output / 'build.json').read_bytes())
        custody = report['component_input_custody']
        self.assertEqual(custody['source_head'], self.head)
        self.assertEqual(report['source_manifest'], self.sources)
        self.assertIn('tools/build_hia_exec_release.py', custody['host_authoring_inputs'])
        self.assertNotIn('tools/build_hia_exec_release.py', report['source_manifest'])
        self.assertFalse(custody['host_authoring_is_native_qualified'])
        self.assertFalse(custody['whole_native_delivery_qualified'])
        self.assertFalse(report['whole_native_delivery_qualified'])
        self.assertEqual(self.compiler_call.call_count, 4)
        self.assertTrue(all(row['custody_stub'] and not row['native_execution']
                            for row in report['compile_receipts'].values()))

    def test_release_post_pack_custody_changes_prevent_final_target(self):
        self.release_stages()
        paths = (self.root / 'tools/build_hia_exec_release.py',
                 self.root / self.release.SOURCES[0], self.root / SELF,
                 self.root / NATIVE_CUSTODY_INPUTS[0], self.images[0],
                 self.index_path, self.cold, self.compiler)
        originals = {path: path.read_bytes() for path in paths}
        for number, path in enumerate(paths):
            for original, raw in originals.items():
                original.write_bytes(raw)
            self.pack_mutation = lambda path=path: path.write_bytes(
                originals[path] + b' changed during recorded packing')
            output = self.base / ('release-post-pack-' + str(number))
            with self.subTest(path=path.name), self.assertRaises(ValueError):
                self.release.build(output, self.compiler, self.cold)
            self.assertFalse((output / 'hia-exec-release').exists())
            self.assertFalse((output / 'build.json').exists())

    def test_release_final_readback_rechecks_custody_after_report_write(self):
        self.release_stages()
        original = self.images[0].read_bytes()
        exact_file = self.release.exact_file
        for case in ('changed-B1', 'successor-commit'):
            self.images[0].write_bytes(original)

            def publish(path, raw, mode):
                result = exact_file(path, raw, mode)
                if path.name == 'build.json':
                    if case == 'changed-B1':
                        self.images[0].write_bytes(original + b' changed after report write')
                    else:
                        self.commit('--allow-empty')
                return result

            with self.subTest(case=case), patch.object(self.release, 'exact_file', publish):
                with self.assertRaises(ValueError):
                    self.release.build(self.base / ('release-final-' + case),
                                       self.compiler, self.cold)

    def test_native_domains_reach_each_original_build_boundary(self):
        original = self.cold.read_bytes()
        output = self.base / 'page'
        target = self.page_build(output)
        self.assertEqual(target.read_bytes(), b'unexecuted packed custody control')
        report = json.loads((output / 'build.json').read_bytes())
        custody = report['component_input_custody']
        self.assertEqual(custody['source_head'], self.head)
        self.assertEqual(set(custody['native_inputs']),
                         {self.page_source, self.page.STDIO_PACKER})
        self.assertIn(self.page.DRIVER, custody['host_authoring_inputs'])
        self.assertNotIn(self.page.DRIVER, report['source_manifest'])
        self.assertFalse(custody['host_authoring_is_native_qualified'])
        self.assertFalse(custody['whole_native_delivery_qualified'])
        self.assertFalse(report['native_packing']['native_execution'])
        with self.assertRaises(self.CompilationReached):
            self.release.build(self.base / 'release', self.compiler, self.cold)
        self.assertEqual(self.compiler_call.call_count, 1)
        self.assertEqual(self.cold.read_bytes(), original)

    def test_failed_complete_admission_precedes_any_output_or_native_stage(self):
        for label, module, invoke in (
                ('page', self.page, self.page_build),
                ('release', self.release,
                 lambda out: self.release.build(out, self.compiler, self.cold))):
            output = self.base / ('refused-' + label)
            with self.subTest(builder=label), patch.object(
                    module, 'admit_cold_build', side_effect=ValueError('cold rejected')):
                with self.assertRaisesRegex(ValueError, 'cold rejected'):
                    invoke(output)
                self.assertFalse(output.exists())
        self.packer.assert_not_called()
        self.compiler_call.assert_not_called()

    def test_native_inputs_and_exact_campaign_remain_required_before_output(self):
        original_sources = dict(self.sources)
        original_index = deepcopy(self.index)
        drivers = (self.page.DRIVER, 'tools/build_hia_exec_release.py')
        originals = {self.root / name: (self.root / name).read_bytes() for name in drivers}
        originals[self.images[0]] = self.images[0].read_bytes()
        for label, invoke in (
                ('page', self.page_build),
                ('release', lambda out: self.release.build(out, self.compiler, self.cold))):
            native = self.page_source if label == 'page' else self.release.SOURCES[0]
            driver = drivers[0 if label == 'page' else 1]
            for case in ('missing-native', 'wrong-native', 'dirty-driver',
                         'other-campaign', 'changed-B1'):
                self.sources.clear()
                self.sources.update(original_sources)
                self.index = deepcopy(original_index)
                for path, raw in originals.items():
                    path.write_bytes(raw)
                if case == 'missing-native':
                    self.sources.pop(native)
                elif case == 'wrong-native':
                    self.sources[native] = '0' * 64
                elif case == 'dirty-driver':
                    (self.root / driver).write_bytes(b'changed authoring input')
                elif case == 'other-campaign':
                    self.index['source_head'] = '1' * 40
                else:
                    self.images[0].write_bytes(b'changed original B1')
                self.write_cold()
                output = self.base / (label + '-' + case)
                with self.subTest(builder=label, case=case), self.assertRaises(ValueError):
                    invoke(output)
                self.assertFalse(output.exists())
        self.packer.assert_not_called()
        self.compiler_call.assert_not_called()

    def test_page_rechecks_authoring_generation_index_and_all_consumed_inputs(self):
        paths = (self.root / self.page.DRIVER, self.root / self.page_source,
                 self.root / self.page.STDIO_PACKER, self.root / SELF,
                 self.root / NATIVE_CUSTODY_INPUTS[0], self.images[0],
                 self.index_path, self.cold, self.compiler, self.manifest, self.component)
        originals = {path: path.read_bytes() for path in paths}
        for number, path in enumerate(paths):
            for original, raw in originals.items():
                original.write_bytes(raw)
            self.pack_mutation = lambda path=path: path.write_bytes(
                originals[path] + b' changed during native packing')
            output = self.base / ('changed-' + str(number))
            with self.subTest(path=path.name), self.assertRaises(ValueError):
                self.page_build(output)
            self.assertFalse((output / 'hia-agent-mcp-request').exists())
            self.assertFalse((output / 'build.json').exists())
        self.assertEqual(self.packer.call_count, len(paths))

    def test_unchanged_bytes_at_a_successor_commit_cannot_be_published(self):
        self.pack_mutation = lambda: self.commit('--allow-empty')
        output = self.base / 'changed-head'
        with self.assertRaises(ValueError):
            self.page_build(output)
        self.assertFalse((output / 'hia-agent-mcp-request').exists())
        self.assertFalse((output / 'build.json').exists())

    def test_legacy_builder_keeps_full_original_source_map_requirement(self):
        names = (self.page_source, self.page.DRIVER, self.page.STDIO_PACKER)
        self.sources = {name: sha256((self.root / name).read_bytes()).hexdigest()
                        for name in names}
        self.report = {'schema': 'hepta.hia.selfhost-cold-replay.v1',
                       'source_manifest': self.sources}
        self.write_cold()
        output = self.base / 'legacy'
        self.page_build(output)
        report = json.loads((output / 'build.json').read_bytes())
        self.assertNotIn('component_input_custody', report)
        self.assertNotIn('development_inputs', report)
        self.sources.pop(self.page.DRIVER)
        self.write_cold()
        refused = self.base / 'legacy-missing-driver'
        with self.assertRaisesRegex(ValueError, 'legacy component inputs'):
            self.page_build(refused)
        self.assertFalse(refused.exists())


if __name__ == '__main__':
    unittest.main()
