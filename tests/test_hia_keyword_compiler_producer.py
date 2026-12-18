"""Selection contracts with inert bytes, separate from actual native qualification.

These tests never execute their deliberately synthetic descriptor bytes.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_program_selfhost as native
from hepta.hia_compiler_producer import SelfhostProducer
from tests.test_hia_agent_entry import fixture
from tests.test_hia_program_selfhost import _test_executable

ROOT = Path(__file__).resolve().parents[1]


def digest(raw):
    return sha256(raw).hexdigest()


def descriptor(folder):
    from tools.generate_hia_selfhost_keyword_modules import adapter_template
    from tools.generate_hia_core_json_cli import template
    initializer, semantic, packer = (b'inert-initializer-descriptor',
                                    b'inert-semantic-descriptor', b'inert-keyword-packer-descriptor')
    adapter, holes = adapter_template()
    adapter = bytearray(adapter)
    for key, offset in holes.items():
        target = len(adapter) + (len(initializer) if key == 'semantic' else 0)
        struct.pack_into('<i', adapter, offset, target - offset - 4)
    bundle = bytes(adapter) + initializer + semantic
    sources = {name: digest((ROOT / name).read_bytes()) for name in native.KEYWORD_SOURCE_FILES}
    provenance = {
        'schema': 'hepta.hia.keyword-compiler-provenance.v1',
        'profile': 'selfhost-keyword-modules-v1-linux-x86_64',
        'qualification_report_sha256': digest(b'inert qualification identity'),
        'nested_report_sha256': digest(b'inert nested identity'),
        'predecessor_compiler_sha256': digest(b'inert classic predecessor identity'),
        'bundle_sha256': digest(bundle), 'bundle_bytes': len(bundle),
        'adapter_bytes': len(adapter), 'adapter_sha256': digest(bytes(adapter)),
        'components': {key: {'source_sha256': sources[source],
                             'image_sha256': digest(raw), 'image_bytes': len(raw)}
                       for (key, source), raw in zip(native.KEYWORD_COMPONENT_SOURCES,
                                                    (initializer, semantic, packer))},
        'initialization': 'private-workspace-initializer-before-semantic',
        'qualification_wall_limit_seconds': 180, 'cleanup_wall_limit_seconds': 3,
    }
    frontend = b'inert-Core-JSON-frontend-descriptor'
    prefix, holes = template()
    prefix = bytearray(prefix)
    size = len(prefix) + len(frontend) + len(bundle)
    for offset in (96, 104):
        struct.pack_into('<Q', prefix, offset, size)
    struct.pack_into('<I', prefix, holes['profile'], 1)
    struct.pack_into('<i', prefix, holes['frontend'], len(prefix) - holes['frontend'] - 4)
    struct.pack_into('<i', prefix, holes['compiler'], len(prefix) + len(frontend) - holes['compiler'] - 4)
    executable = folder / 'hia-core-json'
    executable.write_bytes(bytes(prefix) + frontend + bundle)
    value = native.manifest_value(executable, compiler_sha256=digest(bundle),
        frontend_sha256=digest(frontend), packer_sha256=digest(b'inert-Core-JSON-packer'),
        source_sha256=sources, cold_report_sha256=digest(b'inert cold identity'),
        keyword_bundle=provenance)
    manifest = folder / 'compiler-manifest.json'
    manifest.write_text(json.dumps(value, sort_keys=True) + '\n')
    return manifest, value, bundle, frontend


class KeywordCompilerProducerSourceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-keyword-source-')
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)

    def test_discovery_is_detached_and_has_both_families_without_effects(self):
        from hepta.hia_core_api import build_profiles
        build_profiles()
        with (patch('subprocess.Popen', side_effect=AssertionError('unexpected process')),
              patch.object(Path, 'read_bytes', side_effect=AssertionError('unexpected source read'))):
            profiles = build_profiles()
            families = profiles['selfhost']['compiler_families']
            self.assertEqual(set(families), {'classic-v1', 'keyword-modules-v1'})
            self.assertEqual(families['classic-v1']['manifest_schema'], native.SCHEMA)
            self.assertEqual(families['keyword-modules-v1']['manifest_schema'], native.KEYWORD_SCHEMA)
            self.assertTrue(families['keyword-modules-v1']['complete_initialized_bundle_required'])
            self.assertFalse(families['keyword-modules-v1']['consumer_replays_qualification'])
            families['keyword-modules-v1']['source_files'].clear()
            self.assertEqual(build_profiles()['selfhost']['compiler_families']
                             ['keyword-modules-v1']['source_files'], list(native.KEYWORD_SOURCE_FILES))
            self.assertFalse(profiles['selfhost']['whole_native_delivery_qualified'])

    def test_classic_manifest_keeps_exact_four_sources_and_v1_fields(self):
        self.assertEqual(native.SOURCE_FILES, (
            'examples/hia_bootstrap/selfhost.hepta',
            'examples/hia_bootstrap/core_json_frontend.hepta',
            'examples/hia_bootstrap/core_json_cli_packer.hepta',
            'docs/HIA_SELFHOST_CORE_SUPPORT.json'))
        executable = self.folder / 'classic-inert'
        executable.write_bytes(_test_executable(b'inert descriptor'))
        value = native.manifest_value(executable, compiler_sha256='1' * 64,
            frontend_sha256='2' * 64, packer_sha256='3' * 64, cold_report_sha256=None,
            source_sha256={name: digest((ROOT / name).read_bytes()) for name in native.SOURCE_FILES})
        self.assertEqual(set(value), {'schema', 'profile', 'target', 'output_profile',
            'executable_path', 'executable_sha256', 'executable_bytes', 'compiler_sha256',
            'frontend_sha256', 'packer_sha256', 'source_sha256', 'cold_report_sha256'})
        path = self.folder / 'classic.json'
        path.write_text(json.dumps(value))
        with patch('subprocess.Popen', side_effect=AssertionError('unexpected process')):
            selected = native._Selection(path, digest(path.read_bytes()))
            self.assertEqual(selected.value['schema'], native.SCHEMA)
            self.assertEqual(native.compiler_provenance(selected.value), {
                'compiler_sha256': '1' * 64, 'frontend_sha256': '2' * 64, 'packer_sha256': '3' * 64})

    def test_selection_and_producer_description_bind_v2_and_detach_provenance(self):
        manifest, value, bundle, _ = descriptor(self.folder)
        with patch('subprocess.Popen', side_effect=AssertionError('unexpected process')):
            producer = SelfhostProducer(manifest, digest(manifest.read_bytes()))
            description = producer.description()
            self.assertEqual(description['manifest_schema'], native.KEYWORD_SCHEMA)
            self.assertEqual(description['compiler_family'], 'keyword-modules-v1')
            self.assertEqual(description['compiler_provenance']['compiler_sha256'], digest(bundle))
            self.assertEqual(description['compiler_provenance']['keyword_bundle'], value['keyword_bundle'])
            self.assertEqual(description['qualification'],
                             'builder_observed_keyword_qualification_identity_not_consumer_replay')
            self.assertNotIn('execution_profile', description)
            identity = producer.backend_identity('4' * 64)
            description['compiler_provenance']['keyword_bundle']['components'].clear()
            self.assertEqual(producer.backend_identity('4' * 64), identity)
            self.assertEqual(set(producer.description()['compiler_provenance']['keyword_bundle']['components']),
                             {'initializer', 'semantic', 'packer'})

    def test_public_api_seals_exact_selected_v2_bytes_before_native_invocation(self):
        from hepta.hia_core_api import build_core
        manifest, _, _, _ = descriptor(self.folder)
        selected_bytes = (self.folder / 'hia-core-json').read_bytes()
        class ObservedSelectedBytes(Exception):
            pass
        def observe(fd, wire, timeout, temporary, *, deadline):
            self.assertEqual(os.pread(fd, len(selected_bytes) + 1, 0), selected_bytes)
            self.assertEqual(json.loads(wire)['schema'], 'hepta.hia.program.v8')
            self.assertGreater(timeout, 0)
            raise ObservedSelectedBytes()
        output = self.folder / 'program.o'
        with (patch.object(native, '_run', side_effect=observe) as run,
              patch('subprocess.Popen', side_effect=AssertionError('inert descriptor executed'))):
            with self.assertRaises(ObservedSelectedBytes):
                build_core(fixture(), output, backend='selfhost', manifest=manifest,
                           manifest_sha256=digest(manifest.read_bytes()))
            self.assertEqual(run.call_count, 1)
        self.assertFalse(output.exists())

    def test_unsupported_keyword_output_and_candidate_reject_before_effects(self):
        from tools.build_hia_core_json_cli import build
        from tools.build_hia_json_preflight import build as frontend
        missing = self.folder / 'absent'
        with (patch.object(Path, 'read_bytes', side_effect=AssertionError('unexpected input read')),
              patch.object(Path, 'mkdir', side_effect=AssertionError('unexpected directory')),
              patch('subprocess.Popen', side_effect=AssertionError('unexpected process'))):
            for profile in ('flat', 'exec'):
                with self.subTest(profile=profile), self.assertRaisesRegex(ValueError, 'explicit elf'):
                    build(missing, missing, missing, output_profile=profile, keyword_qualification=missing)
            with self.assertRaisesRegex(ValueError, 'limited to the Core-JSON frontend'):
                frontend(missing, missing, missing, keyword_qualification=missing)

    def test_installed_resource_inventory_has_both_families_without_duplicates(self):
        from hepta.hia_agent_contract import COMPILER_BUILD_FILES, SOURCE_BUILD_FILES, NATIVE_SOURCE_FILES
        inventory = COMPILER_BUILD_FILES + SOURCE_BUILD_FILES + NATIVE_SOURCE_FILES
        self.assertEqual(len(inventory), len(set(inventory)))
        for _, source in native.KEYWORD_COMPONENT_SOURCES:
            self.assertIn(source, COMPILER_BUILD_FILES)
            self.assertIn('include ' + source, (ROOT / 'MANIFEST.in').read_text().splitlines())
        self.assertIn('examples/hia_bootstrap/selfhost.hepta', SOURCE_BUILD_FILES)

    def test_incomplete_keyword_qualification_rejects_without_native_or_output(self):
        from tools.build_hia_core_json_cli import build
        compiler, cold, qualification = (self.folder / name for name in
                                         ('compiler.bin', 'cold.json', 'qualification.json'))
        compiler.write_bytes(b'unqualified compiler bytes')
        cold.write_text('{}')
        qualification.write_text(json.dumps({'status': 'FAIL'}))
        output = self.folder / 'absent-output'
        with patch('subprocess.Popen', side_effect=AssertionError('unqualified compiler executed')):
            with self.assertRaisesRegex(ValueError, 'original path and SHA256 pin required'):
                build(output, compiler, cold, output_profile='elf', keyword_qualification=qualification)
        self.assertFalse(output.exists())

    def test_v1_does_not_implicitly_accept_v2_fields_or_keyword_source_keys(self):
        manifest, value, _, _ = descriptor(self.folder)
        value['schema'] = native.SCHEMA
        manifest.write_text(json.dumps(value))
        with (patch('subprocess.Popen', side_effect=AssertionError('unexpected process')),
              patch.object(native, '_source_resource_path', side_effect=AssertionError('source read'))):
            with self.assertRaisesRegex(native.SelfhostBuildRejected, 'unsupported native compiler selection'):
                native._Selection(manifest, digest(manifest.read_bytes()))

    def test_keyword_builder_preserves_selection_into_frontend_and_manifest(self):
        from tools import build_hia_core_json_cli as builder
        from tools import hia_keyword_compiler_admission as admission
        fixture_folder = self.folder / 'fixture'
        fixture_folder.mkdir()
        _, expected, bundle, frontend_raw = descriptor(fixture_folder)
        executable_raw = (fixture_folder / 'hia-core-json').read_bytes()
        compiler = self.folder / 'B3-bundle.image.bin'
        compiler.write_bytes(bundle)
        cold = self.folder / 'cold.json'
        cold.write_bytes(b'inert cold identity')
        qualification = self.folder / 'keyword.json'
        qualification.write_bytes(b'inert qualification identity')
        sources = expected['source_sha256']
        provenance = expected['keyword_bundle']
        observations = []
        class AdmittedFixture:
            def __init__(self, selected, selected_cold, selected_qualification):
                observations.append((selected, selected_cold, selected_qualification))
                self.sources = sources
            def check(self):
                observations.append('readback')
            def provenance(self):
                return deepcopy(provenance)
        def frontend(output, selected, selected_cold, *, candidate, keyword_qualification):
            observations.append(('frontend', selected, selected_cold, candidate, keyword_qualification))
            output.mkdir()
            (output / 'frontend.image.bin').write_bytes(frontend_raw)
            path = output / 'manifest.json'
            path.write_text(json.dumps({'image_path': 'frontend.image.bin',
                'image_sha256': digest(frontend_raw), 'compiler_sha256': digest(bundle)}))
            return path
        packer_raw = b'inert-Core-JSON-packer'
        def compile_packer(output, label, selected, source):
            observations.append(('packer', selected, digest(source)))
            path = output / (label + '.image.bin')
            path.write_bytes(packer_raw)
            return path, {'source_control_only': True}
        def pack(output, label, packer, wire):
            self.assertEqual(wire[32:], frontend_raw + bundle)
            return {'status': 'returned', 'abi_status': 0, 'core_u32': len(executable_raw),
                    'image_sha256': digest(packer_raw), 'source_sha256': digest(wire),
                    'source_unchanged': True}, executable_raw
        with (patch.object(admission, 'KeywordCompilerAdmission', AdmittedFixture),
              patch.object(builder, 'admit_cold_build', side_effect=AssertionError('classic fallback')),
              patch.object(builder, 'build_frontend', side_effect=frontend),
              patch.object(builder, 'compile_stage', side_effect=compile_packer),
              patch.object(builder, 'invoke', side_effect=pack),
              patch.object(builder, 'current_sources', return_value=sources),
              patch('subprocess.Popen', side_effect=AssertionError('inert descriptor executed'))):
            output = self.folder / 'build'
            executable = builder.build(output, compiler, cold, output_profile='elf',
                                       keyword_qualification=qualification)
        self.assertEqual(executable.read_bytes(), executable_raw)
        value = json.loads((output / 'compiler-manifest.json').read_bytes())
        self.assertEqual(value, expected)
        self.assertIn(('frontend', compiler, cold, 'core-frontend', qualification), observations)
        self.assertIn(('packer', compiler, digest(builder.SOURCE.read_bytes())), observations)
        self.assertGreaterEqual(observations.count('readback'), 2)
        report = json.loads((output / 'build.json').read_bytes())
        self.assertEqual(report['compiler_family'], 'keyword-modules-v1')
        self.assertEqual(report['keyword_bundle'], provenance)


if __name__ == '__main__':
    unittest.main()
