"""S4 discovery controls through the explicit two-image native bootstrap owner.

These component controls retain the historical five-body qualification domain.
Only the current adapter/author comparison bindings differ from the original S4
nine methods. Their fixture must be explicitly supplied; they grant no fresh-cold, installed
release, complete native stack, or fresh-agent learning qualification.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from hepta import hia_agent_service as service_api
from hepta import hia_service_bootstrap_native as native
from hepta import hia_service_bootstrap_discovery_native as composed
from tests import test_hia_agent_tool_discovery as discovery_tests


def selected_environment(manifest):
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith(('HEPTA_HIA_', 'PYTHON'))}
    environment[native.SELECTOR] = str(manifest)
    return environment


def forbidden_retained(*args, **kwargs):
    raise AssertionError('bootstrap-only discovery entered a retained whole method')


def loss_observation(manifest, root, event):
    """Lose a real native return, before its delivery ACK is observed by Python."""
    from hepta.hia_native_delivery import custody_snapshot
    selection = composed.installed_service_bootstrap(manifest)
    image = selection.bootstrap
    actual = image._entry
    frames, effects, injections = [], [], []
    initialize = native.ServiceBootstrapFrame.__init__
    resource = composed._DiscoveryProfilesFrame._port_profiles_resources
    manifest_provider = composed._DiscoveryProfilesFrame._port_profiles_manifest

    def observe_init(frame, *args, **kwargs):
        initialize(frame, *args, **kwargs)
        if frame.mode == native.PROFILES:
            frames.append(frame)

    def resources(service):
        effects.append('resources')
        return resource(service)

    def manifest_document(service):
        effects.append('manifest')
        return manifest_provider(service)

    def lose(source, size, output, capacity, state, extent):
        request = struct.unpack('<16Q', ctypes.string_at(source, size))
        result = actual(source, size, output, capacity, state, extent)
        target = (request[5] == native.PROFILES and request[1] == event
                  and (event == native.FINALIZE
                       or request[3] == native.PORT['profiles_resources']))
        if target:
            injections.append(result)
            raise ValueError('actual bootstrap discovery ACK lost')
        return result

    before = sum(row['lost'] for row in custody_snapshot())
    with (patch.object(native.ServiceBootstrapFrame, '__init__', observe_init),
          patch.object(image, '_entry', lose),
          patch.object(composed._DiscoveryProfilesFrame, '_port_profiles_resources', resources),
          patch.object(composed._DiscoveryProfilesFrame, '_port_profiles_manifest', manifest_document),
          patch.dict(service_api._SERVICE_BOOTSTRAP_REFERENCES,
                     {mode: forbidden_retained for mode in (1, 2, 3)})):
        try:
            service_api.HIAAgentService(Path(root) / 'state')
        except native.ServiceBootstrapUnknown:
            public_returned = False
        else:
            raise AssertionError('lost bootstrap ACK published a completed service')
    if len(frames) != 1:
        raise AssertionError('current profile invocation changed')
    frame = frames[0]
    return {'event': event, 'injections': injections, 'effects': effects,
            'public_returned': public_returned, 'fenced': frame.fenced,
            'finished': frame.finished, 'native_failed': frame.native_failed,
            'lost_delta': sum(row['lost'] for row in custody_snapshot()) - before}


class BootstrapToolDiscoveryTests(discovery_tests.ToolDiscoveryTests):
    """The four unchanged discovery integration controls with only Bootstrap."""
    manifest = None

    def setUp(self):
        if self.manifest is None:
            self.skipTest('provide the matching native service bootstrap image')
        environment = patch.dict(os.environ, selected_environment(self.manifest), clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        retained = patch.dict(service_api._SERVICE_BOOTSTRAP_REFERENCES,
                              {mode: forbidden_retained for mode in (1, 2, 3)})
        retained.start()
        self.addCleanup(retained.stop)
        super().setUp()


class ServiceBootstrapDiscoveryNativeTests(unittest.TestCase):
    manifest = None
    discovery_manifest = None
    answer_manifest = None
    test_root = None

    def setUp(self):
        if self.manifest is None:
            self.skipTest('provide the matching native service bootstrap image')
        environment = patch.dict(os.environ, selected_environment(self.manifest), clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        self.temporary = tempfile.TemporaryDirectory(dir=self.test_root)
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.selection = composed.installed_service_bootstrap(str(self.manifest))
        self.image = self.selection.bootstrap

    def test_all_six_sections_exact_paged_resources_and_confirmed_native_ports(self):
        entries, effects = [], []
        call = native.ServiceBootstrapFrame.call
        resources = composed._DiscoveryProfilesFrame._port_profiles_resources
        manifest = composed._DiscoveryProfilesFrame._port_profiles_manifest

        def observed(frame, event, observation=0):
            result = call(frame, event, observation)
            entries.append((frame.mode, event, frame.receipt.port, frame.receipt.phase))
            return result

        def resource_provider(service):
            self.assertEqual(entries[-1], (native.PROFILES, native.CLAIM,
                native.PORT['profiles_resources'], native.CLAIMED))
            effects.append('resources')
            return resources(service)

        def manifest_provider(service):
            self.assertEqual(entries[-1], (native.PROFILES, native.CLAIM,
                native.PORT['profiles_manifest'], native.CLAIMED))
            effects.append('manifest')
            return manifest(service)

        with (patch.object(native.ServiceBootstrapFrame, 'call', observed),
              patch.object(composed._DiscoveryProfilesFrame, '_port_profiles_resources', resource_provider),
              patch.object(composed._DiscoveryProfilesFrame, '_port_profiles_manifest', manifest_provider),
              patch.dict(service_api._SERVICE_BOOTSTRAP_REFERENCES,
                         {mode: forbidden_retained for mode in (1, 2, 3)})):
            service = service_api.HIAAgentService(self.root / 'state')
            try:
                client = discovery_tests.DiscoveredClient(service.call, page_bytes=8192)
                for section in ('manifest', 'language', 'backend', 'examples', 'diagnostics', 'plans'):
                    with self.subTest(section=section):
                        client.call('hia_describe', {'section': section})
                self.assertEqual(client.catalog_bytes, service_api._agent_resource_path(
                    'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
                self.assertEqual(client.verification_examples, service_api._verification_examples_document(
                    service.catalog_sha256, service.profiles, service.resources["tool_catalog"]))
                self.assertEqual(client.verification_examples['input_schema_resource'],
                                 client.manifest['resources']['tool_catalog'])
                self.assertIn('read tool_catalog', client.manifest['cold_start'][0])
                self.assertIn('read verification_examples', client.manifest['cold_start'][1])
                catalog_reads = [row for row in client.records if row['tool'] == 'hia_read'
                    and row['arguments']['artifact'] == client.manifest['resources']['tool_catalog']]
                self.assertGreater(len(catalog_reads), 1)
                self.assertEqual(effects, ['resources', 'manifest'])
                self.assertIn((native.PROFILES, native.FINALIZE, 0, native.RETURNED), entries)
                self.assertEqual(entries[-1][0], native.INIT)
                self.assertEqual(entries[-1][1], native.FINALIZE)
            finally:
                service.close()
            self.assertEqual(entries[-1][0], native.CLOSE)
            self.assertEqual(entries[-1][1], native.FINALIZE)

    def test_empty_or_missing_explicit_selectors_are_refused(self):
        for index, selections in enumerate((
                {native.SELECTOR: ''},
                {native.SELECTOR: str(self.root / 'absent-bootstrap.json')},
                {'HEPTA_HIA_AGENT_DISCOVERY_MANIFEST': ''},
                {'HEPTA_HIA_AGENT_DISCOVERY_MANIFEST': str(self.root / 'absent-discovery.json')})):
            with self.subTest(selectors=selections), patch.dict(os.environ, selections):
                with self.assertRaises((ValueError, OSError)):
                    service_api.HIAAgentService(self.root / ('invalid-' + str(index)))

    def test_unknown_current_profile_options_are_rejected_before_native_entry(self):
        with patch.object(self.image, '_entry', side_effect=AssertionError('invalid option entered HIA')):
            for options in (False, '', {}, {'discovery_resources': False},
                            {'discovery_resources': 1}, {'discovery_resources': True, 'unknown': True}):
                with self.subTest(options=options), self.assertRaises(ValueError):
                    composed.ServiceBootstrapFrame(self.selection, native.PROFILES, {'self': object()},
                                                 service_options=options)

    def test_lost_resource_claim_or_final_ACK_never_returns_a_completed_service(self):
        for event in (native.CLAIM, native.FINALIZE):
            directory = self.root / str(event)
            directory.mkdir()
            code = ('import sys,json;sys.path.insert(0,' + repr(str(ROOT)) + ');'
                    'from tests.test_hia_bootstrap_discovery_composition import loss_observation;'
                    'print(json.dumps(loss_observation(' + repr(str(self.manifest)) + ','
                    + repr(str(directory)) + ',' + repr(event) + ')))')
            child = subprocess.run([sys.executable, '-I', '-B', '-c', code], cwd=ROOT,
                env=selected_environment(self.manifest), capture_output=True, timeout=60)
            with self.subTest(event=event):
                self.assertEqual(child.returncode, 0, child.stderr.decode())
                self.assertEqual(child.stderr, b'')
                value = json.loads(child.stdout)
                self.assertEqual(value['injections'], [native.OUTPUT_BYTES])
                self.assertEqual(value['effects'], [] if event == native.CLAIM else ['resources', 'manifest'])
                self.assertFalse(value['public_returned'])
                self.assertFalse(value['finished'])
                self.assertTrue(value['fenced'])
                self.assertTrue(value['native_failed'])
                self.assertGreaterEqual(value['lost_delta'], 1)

    def test_selected_discovery_and_answer_keep_native_templates(self):
        if self.discovery_manifest is None or self.answer_manifest is None:
            self.skipTest('provide matching discovery and answer images for composition')
        selections = {'HEPTA_HIA_AGENT_DISCOVERY_MANIFEST': str(self.discovery_manifest),
                      'HEPTA_HIA_AGENT_DESCRIBE_ANSWER_MANIFEST': str(self.answer_manifest)}
        with (patch.dict(os.environ, selections),
              patch.dict(service_api._SERVICE_BOOTSTRAP_REFERENCES,
                         {mode: forbidden_retained for mode in (1, 2)}),
              patch.object(service_api, '_profile_documents', side_effect=AssertionError('hosted profiles')),
              patch.object(service_api, '_manifest_document', side_effect=AssertionError('hosted manifest')),
              patch.object(service_api, '_verification_examples_document', side_effect=AssertionError('hosted templates')),
              patch.object(service_api.HIAAgentService, '_reference_describe', side_effect=AssertionError('hosted routing')),
              # Current source has only the complete document author, forbidden above.
              patch.object(service_api.HIAAgentService, '_reference_resource_documents', side_effect=AssertionError('hosted resources')),
              patch.object(composed._DiscoveryProfilesFrame, '_port_profiles_resources', side_effect=AssertionError('unselected providers'))):
            service = service_api.HIAAgentService(self.root / 'native-discovery')
            try:
                client = discovery_tests.DiscoveredClient(service.call)
                for section in ('manifest', 'language', 'backend', 'examples', 'diagnostics', 'plans'):
                    client.call('hia_describe', {'section': section})
                self.assertEqual(sha256(client.catalog_bytes).hexdigest(), service.catalog_sha256)
            finally:
                service.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--discovery-manifest', type=Path, required=True)
    parser.add_argument('--answer-manifest', type=Path, required=True)
    parser.add_argument('--test-root', type=Path, required=True)
    args = parser.parse_args()
    args.test_root.mkdir(parents=True, exist_ok=False)
    BootstrapToolDiscoveryTests.manifest = args.manifest.resolve()
    ServiceBootstrapDiscoveryNativeTests.manifest = args.manifest.resolve()
    ServiceBootstrapDiscoveryNativeTests.discovery_manifest = args.discovery_manifest.resolve()
    ServiceBootstrapDiscoveryNativeTests.answer_manifest = args.answer_manifest.resolve()
    ServiceBootstrapDiscoveryNativeTests.test_root = args.test_root.resolve()
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(case)
        for case in (BootstrapToolDiscoveryTests, ServiceBootstrapDiscoveryNativeTests))
    if suite.countTestCases() != 9:
        raise ValueError('the complete bootstrap discovery gate requires all nine methods')
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    complete = (result.wasSuccessful() and result.testsRun == 9 and not result.skipped
                and not result.expectedFailures and not result.unexpectedSuccesses)
    return 0 if complete else 1


if __name__ == '__main__':
    raise SystemExit(main())
