"""Current Store source relation and exact public import boundary controls."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import types
import unittest
from unittest import mock

from experiments.hia_native_worker_read_recovery_v1 import build_current_store as build


class CurrentStoreSourceControls(unittest.TestCase):
    def test_actual_complete_public_imports_and_69_inputs_are_source_only(self):
        script = r'''
import json, os, sys
sys.path.insert(0, sys.argv[1])
mutating = {'os.mkdir', 'os.remove', 'os.rmdir', 'os.rename', 'os.link', 'os.symlink',
            'os.chmod', 'os.chown', 'os.truncate', 'os.utime', 'subprocess.Popen',
            'os.system', 'os.exec', 'os.posix_spawn', 'os.fork', 'mmap.__new__'}
def audit(event, args):
    forbidden = event in mutating
    if event == 'open':
        flags = args[2]
        forbidden = type(flags) is int and bool(flags & (
            os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
    if forbidden:
        raise RuntimeError('source-only Store preflight attempted ' + event)
sys.addaudithook(audit)
from experiments.hia_native_worker_read_recovery_v1 import build_current_store
print(json.dumps(build_current_store.preflight(), sort_keys=True))
'''
        result = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(build.ROOT)],
            cwd=build.ROOT, env={'PATH': '', 'PYTHONDONTWRITEBYTECODE': '1'},
            capture_output=True, timeout=30, check=False)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        report = json.loads(result.stdout)
        self.assertTrue(report['passed'] and report['source_after'])
        self.assertEqual(report['core'], build.current.CORE)
        self.assertEqual(report['catalog'], build.current.CATALOG)
        self.assertEqual(report['complete_core_source_files'], 4388)
        self.assertEqual(report['native_target_entries'], 0)
        self.assertEqual(report['entry_modules'], list(build.ENTRY_MODULES))
        self.assertEqual(set(report['original_function_asts']), set(build.ORIGINAL_FUNCTIONS))
        relation = report['current_input_relation']
        self.assertEqual(len(relation['current_files']), 69)
        self.assertEqual(relation['original_units'], 26)
        self.assertEqual(relation['original_modules'], 4)
        self.assertEqual(relation['original_direct_tests'], list(build.original.DIRECT_TESTS))
        comparison = relation['retained_comparison']
        self.assertEqual(comparison['exact_current_members'], 69)
        self.assertFalse(comparison['historical_receipts_consumed'])
        self.assertFalse(comparison['qualification_transferred'])
        self.assertTrue(all(report[key] is False and relation[key] is False
                            for key in build.FALSE_BOUNDARIES))

    def test_retained_inventory_cannot_relabel_core_omit_units_or_transfer_qualification(self):
        baseline, _ = build.current.load_manifest()
        original_read = build.admission.read_regular
        manifest_path = build.HERE / 'STORE_SOURCE_PINS.json'
        original = json.loads(original_read(manifest_path))
        cases = [('core', build.current.CORE), ('original_units', 25), ('original_modules', 3),
                 ('cold_qualified', True), ('native_store_engine_qualified', True)]
        missing = copy.deepcopy(original['current_files'])
        missing.pop(next(iter(missing)))
        cases.append(('current_files', missing))
        changed = copy.deepcopy(original['current_files'])
        changed[next(iter(changed))]['git_blob'] = '0' * 40
        cases.append(('current_files', changed))
        for key, value in cases:
            mutated = copy.deepcopy(original)
            mutated[key] = value
            raw = build.canonical(mutated)

            def reader(path, *args, **kwargs):
                if Path(path) == manifest_path:
                    return raw
                return original_read(path, *args, **kwargs)

            with self.subTest(field=key), mock.patch.object(build.admission, 'read_regular', reader):
                with self.assertRaises(build.admission.SourceRefused):
                    build.capture_inputs(baseline)

    def test_foreign_public_test_module_is_refused_before_using_its_controls(self):
        importer = build.importlib.import_module

        def foreign(name):
            if name == 'tests.test_hia_agent_store_runtime':
                return types.SimpleNamespace(__file__='/unselected/test_hia_agent_store_runtime.py')
            return importer(name)

        with mock.patch.object(build.importlib, 'import_module', foreign):
            with self.assertRaises(build.admission.SourceRefused):
                build.entry_modules()


if __name__ == '__main__':
    unittest.main()
