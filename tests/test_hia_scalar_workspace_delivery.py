"""Current readback refusal controls; these fixtures grant no native status."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from tools import bind_hia_scalar_workspace_delivery as selected

ROOT = Path(__file__).resolve().parents[1]


class ScalarWorkspaceDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = selected.modules()

    def test_complete_retained_methods_and_original_projector_are_selected(self):
        selected.checked_readers(self.m, lambda name: (ROOT / name).read_bytes())
        identity = {'head': '1' * 40, 'tree': '2' * 40, 'tracked_status': ''}
        observation = selected.binding_observation(self.m, ROOT, ROOT, identity,
                                                     self.m.retained.Capture(), {})
        self.assertIs(observation.document.__func__, self.m.publication.Observation.document)
        self.assertIs(observation.bind_delivery.__func__, self.m.publication.Observation.bind_delivery)
        self.assertEqual(tuple(name for _, name in selected.REPORTS), self.m.publication.REPORTS)
        self.assertEqual(len(self.m.portable.MEMBERS), 13)
        self.assertNotEqual(selected.SCHEMA, 'hepta.hia.background-bridge-publication-observation.v1')

    def test_changed_loaded_original_method_or_projector_is_refused(self):
        for target, name in ((self.m.publication.Observation, 'bind_delivery'),
                             (self.m.portable, 'project')):
            with self.subTest(name=name), patch.object(target, name, lambda *args: None):
                with self.assertRaisesRegex(ValueError, 'loaded retained function'):
                    selected.checked_readers(self.m, lambda name: (ROOT / name).read_bytes())

    def scope_fixture(self):
        source = Path('/current/source')
        derivation = Path('/current/derivation')
        identity = {'head': 'a' * 40, 'tree': 'b' * 40, 'tracked_status': ''}
        schemas = (
            'hepta.hia.current-independent-entry-tools.v1',
            'hepta.hia.current-native-source-preparation.v1',
            'hepta.hia.native-distribution-current-authoring.v1',
            'hepta.hia.public-native-production-construction.v1',
            'hepta.hia.current-native-bootstrap-export-readback.v1',
            'hepta.hia.native-distribution-frontend-export.v1',
        )
        documents = {}
        for (key, _), schema in zip(selected.REPORTS, schemas, strict=True):
            documents[key] = {'schema': schema, 'passed': True, 'source': str(source),
                'whole_cold_qualified': False,
                'whole_native_distribution_qualified' if key in ('authoring', 'frontend')
                    else 'whole_native_delivery_qualified': False}
        for key in ('authoring', 'export', 'frontend'):
            documents[key].update(source_before=identity, source_after=identity)
        documents['preseed'].update(sources={str(i): {} for i in range(16)},
            invocations=[{}] * 61, current_root_derivations={
                'hia-cold-process-owner': {'helper_source_head': identity['head']}})
        documents['preparation'].update(base_commit=identity['head'], source_count=1884,
                                        changed_sources=[], changed_development_artifacts=[])
        documents['build'].update(source_head=identity['head'], source_count=1884,
                                  installed_count=51, stages=[{}] * 7)
        documents['export'].update(output=str(derivation / 'bootstrap'),
            preparation_base_commit=identity['head'], source_count=1884,
            original_preseed_invocations=61, original_stage_count=7, installed_tool_count=51)
        documents['frontend'].update(overlay=None, delivery=str(derivation / 'frontend/frontend'),
            independent_rebuilds=2, complete_product_bytes_equal=True,
            native_component_construction_passed=True, source_and_inputs_unchanged=True)
        return source, derivation, identity, documents

    def test_six_current_scopes_reject_prior_heads_changed_sources_and_claims(self):
        source, derivation, identity, documents = self.scope_fixture()
        selected.report_scopes(source, derivation, identity, documents)
        changes = (
            ('preseed', ('current_root_derivations', 'hia-cold-process-owner', 'helper_source_head'), '0' * 40),
            ('preseed', ('invocations',), [{}] * 60),
            ('preparation', ('base_commit',), '0' * 40),
            ('preparation', ('source_count',), 1878),
            ('preparation', ('changed_sources',), ['changed.hepta']),
            ('build', ('source_head',), '0' * 40),
            ('build', ('installed_count',), 50),
            ('export', ('output',), '/copied/bootstrap'),
            ('frontend', ('overlay',), '/substituted/sources'),
            ('frontend', ('independent_rebuilds',), 1),
            ('frontend', ('complete_product_bytes_equal',), False),
            ('authoring', ('source_after',), dict(identity, head='0' * 40)),
        )
        for key, tokens, value in changes:
            altered = deepcopy(documents)
            target = altered[key]
            for token in tokens[:-1]:
                target = target[token]
            target[tokens[-1]] = value
            with self.subTest(report=key, field=tokens):
                with self.assertRaises(ValueError):
                    selected.report_scopes(source, derivation, identity, altered)
        for key, _ in selected.REPORTS:
            for field, value in (('passed', 1), ('whole_cold_qualified', True)):
                altered = deepcopy(documents)
                altered[key][field] = value
                with self.subTest(report=key, field=field):
                    with self.assertRaises(ValueError):
                        selected.report_scopes(source, derivation, identity, altered)

    def test_six_real_report_files_require_exact_pins_and_success_types(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            digests = {}
            for key, name in selected.REPORTS:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                raw = self.m.retained.json_bytes({'passed': True, 'fixture': key})
                path.write_bytes(raw)
                digests[key] = selected.pin(raw)['sha256']
            documents, rows = selected.report_inputs(self.m, self.m.retained.Capture(), root, digests)
            self.assertEqual(set(documents), set(digests))
            self.assertEqual(len(rows), 6)
            for key in digests:
                bad = dict(digests, **{key: '0' * 64})
                with self.subTest(report=key):
                    with self.assertRaises(ValueError):
                        selected.report_inputs(self.m, self.m.retained.Capture(), root, bad)
            with self.assertRaises(ValueError):
                selected.report_inputs(self.m, self.m.retained.Capture(), root,
                                       {key: value for key, value in digests.items() if key != 'frontend'})
            path = root / 'frontend/qualification.json'
            raw = self.m.retained.json_bytes({'passed': 1})
            path.write_bytes(raw)
            digests['frontend'] = selected.pin(raw)['sha256']
            with self.assertRaises(ValueError):
                selected.report_inputs(self.m, self.m.retained.Capture(), root, digests)

    def test_same_bytes_under_a_new_descriptor_cannot_inherit_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'evidence'
            path.write_bytes(b'complete evidence')
            capture = self.m.retained.Capture()
            capture.read(path)
            recorded = deepcopy(capture.rows)
            selected.recapture(self.m.retained.Capture(), recorded)
            replacement = path.with_name('replacement')
            replacement.write_bytes(path.read_bytes())
            os.replace(replacement, path)
            with self.assertRaises(ValueError):
                selected.recapture(self.m.retained.Capture(), recorded)

    def binder_fixture(self, root, identity):
        for _, name in selected.REPORTS:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            value = {'passed': True}
            if name == 'frontend/qualification.json':
                value.update(source_before=identity, source_after=identity,
                             independent_rebuilds=2, complete_product_bytes_equal=True)
            path.write_bytes(self.m.retained.json_bytes(value))
        for prefix, names in (
            ('bootstrap', ('manifest.json', *('bin/' + name for name in self.m.retained.BOOTSTRAP_NAMES))),
            ('frontend/frontend', ('manifest.json', 'sources.hiasxm',
                                  *('bin/' + name for name in self.m.frontend.PRODUCT_NAMES))),
        ):
            for name in names:
                path = root / prefix / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(('fixture-only:' + prefix + '/' + name).encode())
                path.chmod(0o500 if name.startswith('bin/') else 0o400)

    def test_unmodified_binding_reads_exact_thirteen_members_and_all_modes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            identity = {'head': '1' * 40, 'tree': '2' * 40, 'tracked_status': ''}
            self.binder_fixture(root, identity)
            report = {}
            observer = selected.binding_observation(self.m, ROOT, root, identity,
                                                      self.m.retained.Capture(), report)
            with patch.object(self.m.publication, 'main', side_effect=AssertionError('old CLI must not run')):
                observer.bind_delivery()
            self.assertEqual(set(report['delivery']['files']), set(self.m.portable.MEMBERS))
            self.assertEqual(len(report['delivery']['files']), 13)
            delivered = self.m.retained.unique((root / 'delivery-manifest.json').read_bytes())
            self.assertTrue(delivered['source_derivation_only'])
            for field in ('whole_cold_qualified', 'whole_native_delivery_qualified',
                          'historical_qualification_reused', 'production_authority_changed'):
                self.assertIs(delivered[field], False)
            for name, row in delivered['files'].items():
                self.assertEqual(row['mode'], 0o500 if '/bin/' in name else 0o400)
                self.assertEqual(selected.pin((root / 'delivery' / name).read_bytes()),
                                 {key: row[key] for key in ('bytes', 'sha256')})

    def test_original_binding_rejects_an_extra_member_wrong_mode_or_missing_rebuild(self):
        for fault in ('extra', 'mode', 'rebuild'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                identity = {'head': '1' * 40, 'tree': '2' * 40, 'tracked_status': ''}
                self.binder_fixture(root, identity)
                if fault == 'extra':
                    path = root / 'bootstrap/unregistered'
                    path.write_bytes(b'extra')
                    path.chmod(0o400)
                elif fault == 'mode':
                    (root / 'bootstrap/bin/hia-cold-build').chmod(0o700)
                else:
                    path = root / 'frontend/qualification.json'
                    value = self.m.retained.unique(path.read_bytes())
                    value['independent_rebuilds'] = 1
                    path.write_bytes(self.m.retained.json_bytes(value))
                observer = selected.binding_observation(self.m, ROOT, root, identity,
                                                          self.m.retained.Capture(), {})
                with self.assertRaises(ValueError):
                    observer.bind_delivery()

    def binding_fixture(self):
        names = self.m.retained.BOOTSTRAP_NAMES
        bootstrap = {name: selected.pin(name.encode()) for name in names}
        runner = b'fixture-runner'
        digests = [bootstrap[name]['sha256'] for name in names]
        digests.append(selected.pin(runner)['sha256'])
        packed = b''.join(bytes.fromhex(value) for value in digests)
        offset = 128
        unbound = b'p' * offset + bytes(288) + b'complete-policy-tail'
        entry = unbound[:offset] + packed + unbound[offset + 288:]
        products = {'hia-native-distribution': entry, 'hia-subprocess-wheel': runner}
        value = {'entry_binding': {'order': [*names, 'hia-subprocess-wheel'],
                                   'table_offset': offset, 'sha256': digests}}
        calls = [({'arguments': ['build']}, b'HIADFBD1' + packed + unbound, entry)]
        return value, products, calls, bootstrap, {'offsets': {'entry_pins': offset}}

    def test_actual_binder_request_uses_all_nine_pins_and_complete_return_bytes(self):
        arguments = self.binding_fixture()
        selected.verify_bound_entry(self.m, *arguments)
        value, products, calls, bootstrap, layout = arguments
        corrupt = deepcopy(products)
        corrupt['hia-native-distribution'] = b'x' + products['hia-native-distribution'][1:]
        for changed_products, changed_calls, changed_layout in (
            (corrupt, [(calls[0][0], calls[0][1], corrupt['hia-native-distribution'])], layout),
            (products, [(calls[0][0], calls[0][1][:-1], calls[0][2])], layout),
            (products, [({'arguments': ['compile']}, calls[0][1], calls[0][2])], layout),
            (products, calls, {'offsets': {'entry_pins': 129}}),
            (products, calls * 2, layout),
        ):
            with self.assertRaises(ValueError):
                selected.verify_bound_entry(self.m, value, changed_products, changed_calls,
                                            bootstrap, changed_layout)
        changed_bootstrap = deepcopy(bootstrap)
        changed_bootstrap[self.m.retained.BOOTSTRAP_NAMES[-1]]['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            selected.verify_bound_entry(self.m, value, products, calls, changed_bootstrap, layout)

    def test_complete_original_manifest_expression_rejects_other_source_bytes(self):
        module = self.m.retained
        raw = Path(module.__file__).read_bytes()
        identity = {'head': '1' * 40, 'tree': '2' * 40, 'tracked_status': ''}
        values = {'before': identity, 'source_raw': b'fixture-source-manifest',
            'exported': {name: ('fixture:' + name).encode() for name in module.BOOTSTRAP_NAMES},
            'derivation': {'fixture': 'qualification-driver'},
            'seeds': {'current_root_derivations': {'hia-cold-process-owner': {'fixture': 'owner'}}},
            'build_row': {'fixture': 'build'}, 'prep_row': {'fixture': 'preparation'},
            'seeds_row': {'fixture': 'preseed'}}
        bootstrap = selected.original_assignment(module, raw, 'publication', values)
        self.assertEqual(len(bootstrap['executables']), 8)
        self.assertEqual(bootstrap['source']['commit'], identity['head'])
        self.assertIs(bootstrap['construction']['whole_cold_qualified'], False)
        front = selected.original_assignment(self.m.frontend,
            Path(self.m.frontend.__file__).read_bytes(), 'document', {
                'products': {}, 'manifest_raw': module.json_bytes(bootstrap),
                'bootstrap': {}, 'binding': {}, 'used': {}, 'sources_raw': b'fixture-source',
                'record': {'native_policy': {}, 'native_sha': {}, 'subprocess_policy': {}},
                'report': {'iterations': [{'bytes': 1, 'sha256': '0' * 64}] * 2}})
        self.assertEqual(front['construction']['independent_rebuilds'], 2)
        self.assertIs(front['whole_native_distribution_qualified'], False)
        for changed in (raw + b'\n', raw[:-1]):
            with self.assertRaises(ValueError):
                selected.original_assignment(module, changed, 'publication', {})


if __name__ == '__main__':
    unittest.main()
