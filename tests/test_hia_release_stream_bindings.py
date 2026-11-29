"""Current stream selection and strict publication source admission controls."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
COLD = 'examples/hia_bootstrap/cold_sha256_stream.hepta'
LEGACY = 'examples/hia_bootstrap/sha256_stream.hepta'


class ReleaseStreamBindingTests(unittest.TestCase):
    def test_native_member_and_hosted_publisher_select_the_same_stream(self):
        from hepta.artifact_publication_native import NATIVE_PUBLICATION_SOURCES
        from tools.generate_hia_release_collection_release import SPECS
        rows = [line.split('\t') for line in
                (ROOT / 'examples/hia_bootstrap/release_member_sources.tsv').read_text().splitlines()]
        artifact, = [row for row in rows if row[0] == 'hia-artifact']
        self.assertEqual(artifact, ['hia-artifact', 'artifact_publication_packer.hepta',
            'hia-artifact.hepta=artifact_publication_policy.hepta',
            'sha256_stream.hepta=cold_sha256_stream.hepta'])
        self.assertEqual(NATIVE_PUBLICATION_SOURCES[:3], (
            'examples/hia_bootstrap/artifact_publication_policy.hepta',
            'examples/hia_bootstrap/artifact_publication_packer.hepta', COLD))
        self.assertEqual([row[0] for row in SPECS[:3]],
            ['hia-release-set', 'hia-directory-release-set', 'hia-release-set-finalize'])
        self.assertEqual([row[3][-1] for row in SPECS[:3]],
            ['cold_sha256_stream.hepta'] * 3)
        self.assertEqual(SPECS[3][0], 'hia-subprocess-set')
        self.assertEqual(SPECS[3][3], ('subprocess_collection.hepta',))
        self.assertTrue((ROOT / LEGACY).is_file())

    def test_installed_source_inventory_owns_every_selected_publisher_input(self):
        from hepta.artifact_publication_native import NATIVE_PUBLICATION_SOURCES
        from hepta.hia_agent_contract import NATIVE_SOURCE_FILES, PUBLICATION_BUILD_FILES
        required = {name for name in NATIVE_PUBLICATION_SOURCES if not name.startswith('hepta/')}
        assets = (*NATIVE_SOURCE_FILES, *PUBLICATION_BUILD_FILES)
        self.assertTrue(required <= set(assets), sorted(required - set(assets)))
        self.assertEqual(assets.count(COLD), 1)
        self.assertEqual(assets.count(LEGACY), 1)

    def _admission(self, root):
        from hepta import artifact_publication_native as api
        from tests.hia_artifact_delivery_oracle import exact_image
        code = exact_image()
        for name in (*api.NATIVE_PUBLICATION_SOURCES, LEGACY):
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())
        (root / 'hia-artifact').write_bytes(code)
        record = {'schema': 'hepta.hia.artifact-publication-build.v1',
            'status': 'NATIVE_ARTIFACT_PUBLICATION_BUILT', 'profile': 'stream-source-control',
            'source_manifest': {'scope': 'admission-only'},
            'operations': list(api.NATIVE_PUBLICATION_OPERATIONS),
            'executable_path': 'hia-artifact', 'executable_sha256': sha256(code).hexdigest(),
            'source_sha256': {name: sha256((root / name).read_bytes()).hexdigest()
                              for name in api.NATIVE_PUBLICATION_SOURCES}}
        path = root / 'build.json'
        path.write_text(json.dumps(record))
        return api, path, record

    def test_legacy_stream_manifest_is_refused_even_with_exact_legacy_bytes(self):
        from hepta.artifact_publication import PublicationRejected
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            api, path, record = self._admission(root)
            record['source_sha256'].pop(COLD)
            record['source_sha256'][LEGACY] = sha256((root / LEGACY).read_bytes()).hexdigest()
            path.write_text(json.dumps(record))
            with patch.object(api, '_binding_sources', return_value=(root,
                    'stream-source-control', {'scope': 'admission-only'})), \
                    patch('hepta.hia_json_preflight_native._source_resource_path',
                          side_effect=lambda name: root / name):
                with self.assertRaisesRegex(PublicationRejected, 'current explicit native application'):
                    api._current_admitted_code(path)

    def test_captured_current_stream_is_read_again_before_admission(self):
        from hepta.artifact_publication import PublicationRejected
        from hepta.hia_artifact_delivery_protocol import private_executable
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            api, path, record = self._admission(root)
            with patch.object(api, '_binding_sources', return_value=(root,
                    'stream-source-control', {'scope': 'admission-only'})), \
                    patch('hepta.hia_json_preflight_native._source_resource_path',
                          side_effect=lambda name: root / name):
                self.assertEqual(api._current_admitted_code(path),
                                 private_executable((root / 'hia-artifact').read_bytes()))
                selected = root / COLD
                selected.write_bytes(selected.read_bytes() + b'\n')
                with self.assertRaisesRegex(PublicationRejected, 'source identity changed'):
                    api._current_admitted_code(path)
