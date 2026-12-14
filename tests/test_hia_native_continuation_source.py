"""Exact native input sets and fail-closed source fixture declarations."""
import ast
from copy import deepcopy
import gc
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import weakref
from tools import hia_native_continuation_source as source

ROOT = Path(__file__).resolve().parents[1]


class NativeContinuationAuthorTests(unittest.TestCase):
    def test_new_support_and_reader_require_committed_bytes_mode_and_membership(self):
        from tools import generate_hia_native_continuation_source as author
        for name in ('tools/new-support.py', 'tools/new-reader.py'):
            raw = b'# complete committed native source\n'
            index = {name: {'kind': 'blob', 'mode': '100644',
                            'blob': source.lineage.git_hash('blob', raw)}}
            for fault in (None, 'bytes', 'mode', 'membership'):
                with self.subTest(name=name, fault=fault), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    path = root / name
                    path.parent.mkdir()
                    path.write_bytes(raw + (b'\n' if fault == 'bytes' else b''))
                    path.chmod(0o755 if fault == 'mode' else 0o644)
                    capture = source.package.Capture(root)
                    selected = {} if fault == 'membership' else index
                    if fault is None:
                        self.assertEqual(author.committed_input(capture, selected, name), raw)
                        capture.verify()
                    else:
                        with self.assertRaisesRegex(ValueError, 'committed'):
                            author.committed_input(capture, selected, name)

    def test_own_reader_permits_only_its_profile_declaration_to_change(self):
        from tools import generate_hia_native_continuation_source as author
        name = source.SELF
        original = b"PROFILE_PIN = None\nSCHEMA = 'complete-native-reader'\n"
        index = {name: {'kind': 'blob', 'mode': '100644',
                        'blob': source.lineage.git_hash('blob', original)}}
        sealed = original.replace(b'PROFILE_PIN = None', b"PROFILE_PIN = {'bytes': 1}")
        for fault in (None, 'body', 'mode'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                path = root / name
                path.parent.mkdir()
                raw = sealed + (b'UNCOMMITTED = True\n' if fault == 'body' else b'')
                path.write_bytes(raw)
                path.chmod(0o755 if fault == 'mode' else 0o644)
                capture = source.package.Capture(root)
                with patch.object(author.git, 'blob', return_value=original):
                    if fault is None:
                        self.assertEqual(author.committed_input(capture, index, name,
                            template=source.template), sealed)
                        capture.verify()
                    else:
                        with self.assertRaisesRegex(ValueError, 'committed native input'):
                            author.committed_input(capture, index, name, template=source.template)

    def test_current_bootstrap_and_all_six_consumers_are_bound_support(self):
        expected = {
            'tools/qualify_hia_current_verified_record_bootstrap.py',
            'tests/test_hia_current_verified_record_bootstrap_source.py',
            'tools/qualify_hia_arm64_pipeline.py',
            'tools/qualify_hia_current_arm64_components.py',
            'tools/qualify_hia_mcp_job_bridge_current.py',
            'tools/qualify_hia_mcp_selfhost_profile.py',
            'tools/qualify_hia_worker_compiler_product.py',
            'tools/qualify_hia_worker_compiler_selection.py',
        }
        self.assertLessEqual(expected, set(source.COMPILER_SUPPORT))
        manifest = source.package.manifest_names((ROOT / 'MANIFEST.in').read_bytes())
        inventory = source.leaf.workspace._source_files((ROOT / 'tools/hia_selfhost_contract.py').read_bytes())
        for name in expected:
            with self.subTest(name=name):
                self.assertEqual(source.SUPPORT.count(name), 1)
                self.assertEqual(manifest.count(name), 1)
                self.assertEqual(inventory.count(name), 1)


class NativeContinuationSourceTests(unittest.TestCase):
    def test_completed_source_owner_releases_without_a_collection_cycle(self):
        capture = source.physical.Capture(ROOT)
        collecting = gc.isenabled()
        gc.disable()
        try:
            held = source.SourceInputs(ROOT, read=capture.read)
            observed = weakref.ref(held)
            held.verify()
            del held
            self.assertIsNone(observed())
            capture.verify()
        finally:
            if collecting:
                gc.enable()

    def test_complete_original_stage38_inventory_is_eighteen(self):
        raw = (ROOT / source.ORIGINAL_TEST).read_bytes()
        self.assertEqual(len(source.original_ids(raw)), 18)
        tree = ast.parse(raw)
        owner = next(node for node in tree.body if isinstance(node, ast.ClassDef))
        method = next(node for node in owner.body if isinstance(node, ast.FunctionDef)
                      and node.name.startswith('test_'))
        owner.body.remove(method)
        with self.assertRaises(ValueError):
            source.original_ids(ast.unparse(tree).encode())

    def test_complete_catalogs_reject_duplicates_missing_and_redirected_members(self):
        cold = ['examples/hia_bootstrap/a.hepta', 'examples/hia_bootstrap/b.hepta']
        authority = {'schema': 'hepta.hia.native-source-authority.v1',
                     'paths': sorted([source.CONTRACT, *cold])}
        value = {'schema': 'hepta.hia.native-source-files.v1', 'mode': 'native_only', 'files': cold}
        self.assertEqual(source.complete_native(source.canonical(authority), source.canonical(value)),
                         (authority['paths'], cold))
        for change in ('duplicate', 'missing-contract', 'extra-cold', 'redirected'):
            a, b = deepcopy(authority), deepcopy(value)
            if change == 'duplicate':
                a['paths'].append(a['paths'][-1])
            elif change == 'missing-contract':
                a['paths'].remove(source.CONTRACT)
            elif change == 'extra-cold':
                b['files'].append('examples/hia_bootstrap/other.hepta')
            else:
                b['files'][0] = '../outside.hepta'
                a['paths'] = sorted([source.CONTRACT, *b['files']])
            with self.subTest(change=change), self.assertRaises(ValueError):
                source.complete_native(source.canonical(a), source.canonical(b))

    def test_pending_fixture_cannot_claim_a_selection(self):
        if source.PROFILE_PIN is None:
            self.assertEqual((ROOT / source.FIXTURE).read_bytes(), source.canonical(source.PENDING))
            with self.assertRaisesRegex(ValueError, 'has not been sealed'):
                source.SourceInputs()
        else:
            with patch.object(source, 'PROFILE_PIN', None):
                with self.assertRaisesRegex(ValueError, 'executing declaration'):
                    source.SourceInputs()

    def test_runtime_fixture_rebinding_is_refused(self):
        with patch.object(source, 'PROFILE_PIN', {'bytes': 0, 'sha256': '0' * 64}):
            with self.assertRaisesRegex(ValueError, 'executing declaration'):
                source.SourceInputs()

    def test_source_comparison_does_not_transfer_qualification(self):
        self.assertTrue(source.QUALIFICATION)
        self.assertTrue(all(value is False for value in source.QUALIFICATION.values()))
        self.assertEqual(source.BASE_HEAD, 'ad80d119f23ee2b2397df896daadff71a930fe84')

    def test_native_author_relations_require_catalog_owner_and_dependencies(self):
        self.assertEqual(source.AUTHOR_NAMES, (source.CATALOG, source.OWNER, source.DEPENDENCIES))
        self.assertEqual(source.DEPENDENCIES, 'tools/hia_native_release_dependencies.py')
        complete = dict.fromkeys(source.AUTHOR_NAMES, {})
        values = [dict.fromkeys((source.CATALOG, source.OWNER), {}),
                  dict(complete, **{'tools/unreviewed_author.py': {}}), {}]
        for rows in values:
            with self.subTest(paths=tuple(rows)), self.assertRaisesRegex(ValueError, 'author relation inventory'):
                source.verify_author_relations(rows, None, None, None)

    def test_dependencies_predecessor_keeps_the_complete_original_workspace_pin(self):
        self.assertEqual(source.leaf.workspace.PINS['dependencies'],
                         (14361, '35a3f2bd0efe29f9dbce70dc7a98bbe2fb77001647c96bab7c7fc27f5ae43451'))
        actual = (ROOT / source.DEPENDENCIES).read_bytes()
        self.assertNotEqual(source.pin(actual),
                            source.identity.pair(source.leaf.workspace.PINS['dependencies']))
        for raw in (actual, actual + b'\n', actual[:-1]):
            with self.subTest(bytes=len(raw)), self.assertRaisesRegex(ValueError, 'original workspace pin'):
                source.author_predecessor(source.DEPENDENCIES, raw, {})
        with self.assertRaisesRegex(ValueError, 'undeclared native continuation author'):
            source.author_predecessor('tools/unreviewed_author.py', actual, {})

    def test_sealed_dependencies_relation_replays_its_complete_git_endpoints(self):
        import gzip
        import json
        profile_raw = (ROOT / source.FIXTURE).read_bytes()
        self.assertEqual(source.pin(profile_raw), source.PROFILE_PIN)
        profile = json.loads(profile_raw)
        self.assertEqual(set(profile['author_relations']), set(source.AUTHOR_NAMES))
        row = profile['author_relations'][source.DEPENDENCIES]
        self.assertEqual(row['path'], source.DEPENDENCIES)
        actual = (ROOT / source.DEPENDENCIES).read_bytes()
        before = source.splices.project(actual, row, reverse=True)
        self.assertEqual(source.author_predecessor(source.DEPENDENCIES, before, {}), before)
        self.assertEqual(source.splices.project(before, row, reverse=False), actual)
        packed = (ROOT / source.ARCHIVE).read_bytes()
        self.assertEqual(source.pin(packed), profile['history']['compressed'])
        payload = gzip.decompress(packed)
        self.assertEqual(source.pin(payload), profile['history']['raw'])
        history = json.loads(payload)
        self.assertEqual(history['historical_git']['head'], source.BASE_HEAD)
        original = source.lineage.checked_git_index(history['historical_git'])
        current = source.lineage.checked_git_index(history['source_base_git'])
        self.assertEqual(source.lineage.git_hash('blob', before), original[source.DEPENDENCIES]['blob'])
        self.assertEqual(source.lineage.git_hash('blob', actual), current[source.DEPENDENCIES]['blob'])
        self.assertEqual(source.pin(before), source.identity.pair(source.leaf.workspace.PINS['dependencies']))
        for changed in (actual + b'\n', actual[:-1]):
            with self.assertRaises(ValueError):
                source.splices.project(changed, row, reverse=True)
        damaged = deepcopy(row)
        damaged['before']['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            source.splices.project(actual, damaged, reverse=True)

    def test_historical_inventory_includes_every_native_and_cold_input(self):
        cold = ['Makefile', *('cold/input-' + str(i) + '.hepta' for i in range(1888))]
        cold.sort()
        paths = sorted([source.CONTRACT, *cold])
        retained = (source.ORIGINAL_TEST, source.leaf.SELF, source.leaf.FIXTURE)
        data = {'tools/hia_selfhost_contract.py': b'', 'MANIFEST.in': b'',
                source.AUTHORITY: source.canonical({
                    'schema': 'hepta.hia.native-source-authority.v1', 'paths': paths}),
                source.COLD: source.canonical({
                    'schema': 'hepta.hia.native-source-files.v1',
                    'mode': 'native_only', 'files': cold})}
        index = dict.fromkeys([*data, *paths, *retained])
        selected = dict(retained_reads=[], retained_dependencies=[], retained_selection=[])
        with patch.object(source.physical, 'source_names', return_value=retained), \
                patch.object(source.leaf, 'relation', return_value=selected):
            observed = source.historical_names(index, data.__getitem__)
        self.assertEqual(observed, sorted(index))
        self.assertEqual(set(paths) - set(observed), set())

    def test_complete_original_package_bindings_are_checked_after_explicit_selection(self):
        raw = (ROOT / source.package.SELF).read_bytes()
        bindings = dict(vars(source.package))
        source.package_loaded_functions(raw, bindings)
        with patch.object(source.package, 'Selection', object()):
            source.package_loaded_functions(raw, bindings)
            with self.assertRaises(ValueError):
                source.package_loaded_functions(raw, vars(source.package))
        with self.assertRaises(ValueError):
            source.package_loaded_functions(raw, {})

    def test_original_package_class_and_function_bodies_cannot_be_replaced(self):
        raw = (ROOT / source.package.SELF).read_bytes()
        bindings = dict(vars(source.package))
        with patch.object(source.package.Selection, 'verify', lambda self: None):
            with self.assertRaises(ValueError):
                source.package_loaded_functions(raw, bindings)
        bindings['extend_caller_profile'] = lambda *args, **kwargs: {}
        with self.assertRaises(ValueError):
            source.package_loaded_functions(raw, bindings)

    def test_unowned_package_binding_replacement_is_refused(self):
        held = source.SourceInputs.__new__(source.SourceInputs)
        held.root = ROOT
        held.package_originals = tuple(getattr(source.package, name) for name in source.PACKAGE_SCOPE)
        raw = (ROOT / source.package.SELF).read_bytes()
        held.verify_package_reader(raw)
        with patch.object(source.package, 'Selection', object()):
            with self.assertRaisesRegex(ValueError, 'undeclared current package source'):
                held.verify_package_reader(raw)

    def test_template_accepts_one_complete_binding_only(self):
        raw = (ROOT / source.SELF).read_bytes()
        self.assertEqual(source.template(raw).count(b'\nPROFILE_PIN = None\n'), 1)
        with self.assertRaises(ValueError):
            source.template(raw + b'\nPROFILE_PIN = None\n')


if __name__ == '__main__':
    unittest.main()
