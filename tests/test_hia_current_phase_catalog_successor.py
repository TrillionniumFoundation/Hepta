"""Current catalog/source controls; report fixtures never execute native code."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from tests import test_hia_cold_catalog_consumers as retained_controls
from tools import hia_current_phase_catalog_successor as successor
from tools import read_hia_exec_release as reader

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_CLASS = (16721, '4d15af375fe50f66c987d7ceeb8b9c4320e3aa694a69d2ace2c4018cd9964580')


def report_fixture(metadata):
    # Reuse the explicitly synthetic parser input, never a native receipt file.
    return retained_controls.ColdCatalogConsumerTests('runTest').synthetic_report(metadata)


class CurrentPhaseCatalogConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import hia_borrowed_u64_cold_profile as borrowed
        cls.capture, cls.actual, cls.previous, cls.metadata_raw, cls.u64 = successor.capture_current()
        cls.addClassCleanup(cls.capture.verify)
        cls.metadata = json.loads(cls.metadata_raw)
        cls.retained = json.loads(borrowed.metadata_predecessor(cls.u64))

    def test_complete_actual_metadata_plan_and_both_catalogs_remain_bound(self):
        observed = successor.observation()
        self.assertEqual(observed['status'], successor.STATUS)
        self.assertEqual(observed['physical_metadata'], dict(zip(('bytes', 'sha256'), successor.CURRENT_METADATA)))
        self.assertEqual(observed['current_catalog'], dict(zip(('bytes', 'sha256'), successor.CURRENT_CATALOG)))
        self.assertEqual(observed['retained_catalog'], dict(zip(('bytes', 'sha256'), successor.RETAINED_CATALOG)))
        self.assertEqual((observed['phase_count'], observed['qualification_nodes'],
                          observed['qualification_wall_limit_seconds'], observed['cleanup_wall_limit_seconds']),
                         (60, 479890, 180, 3))
        for name in ('current_contract_overridden', 'native_execution_qualified',
                     'cold_qualified', 'whole_native_delivery_qualified'):
            self.assertIs(observed[name], False)
        self.assertEqual(successor.pin((ROOT / successor.PLAN).read_bytes()), successor.CURRENT_PLAN)

    def test_normal_current_report_reader_uses_the_current_complete_catalog(self):
        report, compiler, sources = report_fixture(self.metadata)
        result = reader.native_report(successor.catalog_bytes(report), compiler, self.metadata, sources)
        self.assertEqual(result, report)
        entries = self.metadata['native_cold_qualification']['phase_plan_catalog']
        with self.assertRaisesRegex(ValueError, 'complete reviewed native phase catalog'):
            reader.reviewed_phase_catalog(entries)

    def test_two_declared_source_profiles_select_only_their_complete_catalogs(self):
        current = self.metadata['native_cold_qualification']['phase_plan_catalog']
        previous = self.retained['native_cold_qualification']['phase_plan_catalog']
        self.assertEqual(reader.selected_phase_catalog(current, self.metadata['profile']), 479890)
        self.assertEqual(reader.selected_phase_catalog(previous, self.retained['profile']), 479890)
        for entries, profile in ((current, self.retained['profile']),
                                 (previous, self.metadata['profile']), (current, 'unreviewed')):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                reader.selected_phase_catalog(entries, profile)

    def test_current_native_report_reader_stays_independent_without_site_packages(self):
        report, compiler, sources = report_fixture(self.metadata)
        payload = {'reader': str(ROOT / successor.READER), 'report': report,
                   'compiler_hex': compiler.hex(), 'metadata': self.metadata, 'sources': sources}
        code = """
import json, runpy, sys
data = json.load(sys.stdin)
api = runpy.run_path(data['reader'], run_name='independent_current_catalog_reader')
raw = json.dumps(data['report'], sort_keys=True, separators=(',', ':')).encode()
assert api['native_report'](raw, bytes.fromhex(data['compiler_hex']),
                            data['metadata'], data['sources']) == data['report']
assert not any(name == 'hepta' or name.startswith(('hepta.', 'tools.', 'tests.'))
               for name in sys.modules)
print('PASS_CURRENT_CATALOG_NONEXECUTING_DATA_READER')
"""
        result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', code],
                                cwd=ROOT.parent, env={'PATH': os.defpath},
                                input=json.dumps(payload).encode(), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stdout, b'PASS_CURRENT_CATALOG_NONEXECUTING_DATA_READER\n')

    def test_whole_reader_relation_keeps_original_checks_and_imports(self):
        self.assertEqual(successor.pin(self.previous), successor.READER_PREDECESSOR)
        self.assertEqual(successor.compose_reader(self.previous), self.actual)
        self.assertEqual(successor.reader_predecessor(self.actual), self.previous)
        before, after = ast.parse(self.previous), ast.parse(self.actual)
        old_functions = {node.name: ast.get_source_segment(self.previous.decode(), node)
                         for node in before.body if isinstance(node, ast.FunctionDef)}
        new_functions = {node.name: ast.get_source_segment(self.actual.decode(), node)
                         for node in after.body if isinstance(node, ast.FunctionDef)}
        self.assertEqual({name for name in old_functions if old_functions[name] != new_functions[name]},
                         {'native_report'})
        self.assertEqual(old_functions['reviewed_phase_catalog'], new_functions['reviewed_phase_catalog'])
        old_imports = [ast.dump(node) for node in before.body if isinstance(node, (ast.Import, ast.ImportFrom))]
        new_imports = [ast.dump(node) for node in after.body if isinstance(node, (ast.Import, ast.ImportFrom))]
        self.assertEqual(old_imports, new_imports)

    def test_all_eight_original_control_methods_remain_byte_identical(self):
        raw = (ROOT / successor.CONTROL).read_bytes()
        tree = ast.parse(raw)
        original = next(node for node in tree.body
                        if isinstance(node, ast.ClassDef) and node.name == 'ColdCatalogConsumerTests')
        body = b''.join(raw.splitlines(keepends=True)[original.lineno - 1:original.end_lineno])
        self.assertEqual((len(body), sha256(body).hexdigest()), ORIGINAL_CLASS)
        self.assertEqual(len([node for node in original.body if isinstance(node, ast.FunctionDef)
                              and node.name.startswith('test_')]), 8)

    def test_existing_final_exporter_already_selects_actual_current_metadata(self):
        from tools import export_hia_native_final_bootstrap as exporter
        self.assertEqual(exporter.reviewed_metadata(self.metadata_raw), 479890)

    def test_current_report_keeps_original_budgets_and_complete_phase_data(self):
        report, compiler, sources = report_fixture(self.metadata)
        changes = (lambda value: value.update(qualification_wall_limit_seconds=181),
                   lambda value: value.update(cleanup_wall_limit_seconds=4),
                   lambda value: value['phases'].pop(),
                   lambda value: value.update(source_manifest={}))
        for change in changes:
            altered = deepcopy(report)
            change(altered)
            with self.subTest(change=change), self.assertRaises(ValueError):
                reader.native_report(successor.catalog_bytes(altered), compiler, self.metadata, sources)


if __name__ == '__main__':
    unittest.main()
