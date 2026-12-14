"""Source-only discovery of an unselected compiler-owned source integration.

These controls use the real service/store and ordinary describe/read calls.
They do not invoke the compiler builder, select an image or run a native owner.
"""
from __future__ import annotations

import base64
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_contract import DISCOVERY_FILES, installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_compiler_owned_agent_contract import (
    CAPABILITY_ID, CONTRACT_RESOURCE, GUIDE_FILE, GUIDE_RESOURCE, PRODUCT_PROFILE,
)


class _UnavailableModule(types.ModuleType):
    def __getattr__(self, name):
        raise AssertionError('discovery tried to use unavailable execution code: ' + self.__name__ + '.' + name)


class CompilerOwnedAgentDiscoverySourceTests(unittest.TestCase):
    def setUp(self):
        self.scope = ExitStack()
        self.addCleanup(self.scope.close)
        directory = self.scope.enter_context(tempfile.TemporaryDirectory(prefix='hia-compiler-owned-discovery-'))
        self.root = Path(directory)
        # A real builder import or owner lookup fails even if another Source test
        # imported that module earlier. No replacement supplies a fake result.
        unavailable = (
            'hepta.hia_compiler_owned_modules',
            'hepta.hia_resource_modules_v2',
            'tools.hia_compiler_resource_workspace_v2',
            'tools.hia_selfhost_process_owner',
            'tests.hia_compiler_owned_adapter',
        )
        self.scope.enter_context(patch.dict(sys.modules, {
            name: _UnavailableModule(name) for name in unavailable
        }))
        self.scope.enter_context(patch('subprocess.Popen', side_effect=AssertionError('Source discovery spawned a child')))
        self.service = HIAAgentService(self.root / 'state')
        self.addCleanup(self.service.close)

    def _call(self, tool, arguments, status='completed'):
        response = self.service.call(tool, arguments)
        self.assertEqual(response['status'], status, response)
        return response

    def _read(self, reference):
        data, cursor, pages = bytearray(), None, 0
        while True:
            args = {'catalog_sha256': self.service.catalog_sha256,
                    'artifact': reference, 'max_bytes': 1024}
            if cursor is not None:
                args['cursor'] = cursor
            page = self._call('hia_read', args)['result']
            self.assertEqual(page['artifact'], reference)
            data.extend(page['content'].encode('utf-8') if page['encoding'] == 'utf8'
                        else base64.b64decode(page['content'], validate=True))
            pages += 1
            self.assertLessEqual(pages, 1024)
            cursor = page['next_cursor']
            if cursor is None:
                break
        raw = bytes(data)
        self.assertEqual(sha256(raw).hexdigest(), reference['sha256'])
        return raw, pages

    def _manifest(self):
        response = self._call('hia_describe', {'section': 'manifest'})['result']
        raw, _ = self._read(response['manifest'])
        return json.loads(raw), response

    def test_real_describe_and_paged_read_retain_complete_contract_and_guide(self):
        manifest, _ = self._manifest()
        raw, pages = self._read(manifest['resources'][CONTRACT_RESOURCE])
        self.assertGreater(pages, 1)
        contract = json.loads(raw)
        self.assertEqual(contract['status'], 'AVAILABLE_EXPLICIT_SOURCE_EXPORT_UNSELECTED')
        self.assertTrue(contract['availability']['agent_route_implemented'])
        self.assertFalse(contract['availability']['backend_profile_issued'])
        self.assertFalse(contract['availability']['compile_enabled'])
        self.assertFalse(contract['availability']['evaluate_enabled'])
        self.assertFalse(contract['qualification']['automatic_activation'])
        guide, guide_pages = self._read(manifest['resources'][GUIDE_RESOURCE])
        self.assertGreater(guide_pages, 1)
        self.assertEqual(guide, (ROOT / 'docs' / GUIDE_FILE).read_bytes())
        backend = self._call('hia_describe', {'section': 'backend'})['result']
        for name in (CONTRACT_RESOURCE, GUIDE_RESOURCE):
            self.assertIn(manifest['resources'][name], backend['resources'])

    def test_discovery_keeps_the_complete_catalog_and_only_the_existing_backend(self):
        manifest, response = self._manifest()
        raw, _ = self._read(manifest['resources']['tool_catalog'])
        self.assertEqual(raw, (ROOT / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
        self.assertEqual({row['name'] for row in json.loads(raw)['tools']}, {
            'hia_describe', 'hia_artifact', 'hia_read', 'hia_context', 'hia_inspect',
            'hia_candidate', 'hia_verify', 'hia_emit', 'hia_evaluate', 'hia_adopt', 'hia_rollback',
        })
        self.assertEqual(response['backend_profiles'], [self.service.profiles['backend']])
        issued = response['backend_profiles'][0]
        selected = self._call('hia_describe', {
            'section': 'backend', 'backend_profile': issued['id']})['result']
        self.assertEqual(selected['backend_profiles'], [issued])
        self.assertNotIn(issued['id'], {CAPABILITY_ID, PRODUCT_PROFILE})

    def test_reserved_profile_text_is_refused_before_any_builder_or_owner(self):
        before, _ = self._manifest()
        for identifier in (CAPABILITY_ID, PRODUCT_PROFILE):
            with self.subTest(identifier=identifier):
                response = self._call('hia_describe', {
                    'section': 'backend', 'backend_profile': identifier}, 'rejected')
                self.assertEqual(response['error']['code'], 'E_HIA_PROFILE')
                self.assertIn(CONTRACT_RESOURCE, response['error']['message'])
                self.assertEqual(response['error']['retry_action'], 'choose_supported_profile')
        after, result = self._manifest()
        self.assertEqual(after, before)
        self.assertEqual(result['backend_profiles'], [self.service.profiles['backend']])

    def test_reading_or_supplying_activation_text_never_selects_the_profile(self):
        manifest, _ = self._manifest()
        raw, _ = self._read(manifest['resources'][CONTRACT_RESOURCE])
        observed = json.loads(raw)
        observed['availability']['compile_enabled'] = True
        unchanged, _ = self._read(manifest['resources'][CONTRACT_RESOURCE])
        self.assertEqual(unchanged, raw)
        response = self._call('hia_describe', {
            'section': 'backend', 'compiler_owned_enabled': True}, 'rejected')
        self.assertEqual(response['error']['code'], 'E_HIA_SCHEMA')
        self.assertIsNone(self.service.compiler_owned_source)
        self.assertIsNone(self.service.resource_workspace)
        self.assertIsNone(self.service.typed_workspace)

    def test_guide_is_registered_and_changes_the_actual_installation_identity(self):
        from hepta import hia_agent_contract as contract
        from tools.hia_selfhost_contract import file_digests
        self.assertIn(GUIDE_FILE, DISCOVERY_FILES)
        registration = (ROOT / 'MANIFEST.in').read_text().splitlines()
        self.assertIn('include docs/' + GUIDE_FILE, registration)
        sources = file_digests()
        for path in ('hepta/hia_compiler_owned_agent_contract.py',
                     'docs/' + GUIDE_FILE, 'tests/test_hia_compiler_owned_agent_contract.py'):
            self.assertEqual(sources[path], sha256((ROOT / path).read_bytes()).hexdigest())
        before = installation_manifest()
        replacement = self.root / 'changed-guide.md'
        replacement.write_bytes((ROOT / 'docs' / GUIDE_FILE).read_bytes() + b'\n')
        original = contract._agent_resource_path
        with patch.object(contract, '_agent_resource_path', side_effect=lambda path:
                replacement if path == 'docs/' + GUIDE_FILE else original(path)):
            after = installation_manifest()
        self.assertNotEqual(after['worker_sha256'], before['worker_sha256'])
        self.assertEqual(after['catalog_sha256'], before['catalog_sha256'])

    def test_missing_registered_guide_does_not_publish_partial_discovery(self):
        from hepta import hia_agent_contract as contract
        original = contract._agent_resource_path
        missing = self.root / 'missing-guide.md'
        with patch.object(contract, '_agent_resource_path', side_effect=lambda path:
                missing if path == 'docs/' + GUIDE_FILE else original(path)):
            with self.assertRaises(FileNotFoundError):
                HIAAgentService(self.root / 'missing-state')
        self.assertFalse((self.root / 'missing-state').exists())


if __name__ == '__main__':
    unittest.main()
