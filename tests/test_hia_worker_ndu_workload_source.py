"""Current NDU workload custody plus the complete original six-control domain."""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

from tools import hia_component_ndu_reader_source as ndu
from tools import hia_component_reader_source as component
from tools import hia_frozen_component_sources as engine
from tools import hia_worker_installed_workload_source as workload
from tests import hia_retained_caller_source_fixture as retained

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_TEST = 'tests/test_hia_worker_installed_workload_source.py'
ORIGINAL_TEST_SHA256 = '6d8787746a256d260a1ab3fd5d2eb5bafb00e199672ea4bc28067bde338c8bc5'
CURRENT_WORKLOAD_SHA256 = 'f4f20e937748157f6407d99f995d1e6d5c9939356c9b09ae9c7bb6f034a686ce'
ORIGINAL_WORKLOAD_READER_SHA256 = '7e058d1ab9e1d48270245851fbb37cf80aa6682d895632eefda72ab5df533c44'
WORKLOAD_CHANGES = [["    captured, loaded, component_histories = {}, {}, []\n", "    captured, loaded, component_histories = {}, {}, []\n    component_successors = []\n"], ["                compared, review = component_source.prepare(root, raw, take=capture)\n", "                resource_history = capture(root / component_source.HISTORY)\n                if pin(resource_history) == component_source.HISTORY_PIN:\n                    compared, review = component_source.prepare(root, raw, take=capture)\n                else:\n                    from tools import hia_component_ndu_reader_source as ndu_source\n                    try:\n                        compared, review, successor = ndu_source.prepare(root, raw, take=capture)\n                    except OSError as error:\n                        raise ValueError('current NDU workload source is unavailable') from error\n                    component_successors.append(successor)\n"], ["    return admission\n", "    if component_successors:\n        admission[\"proof\"][\"current_ndu_component_sources\"] = component_successors\n    return admission\n"]]


def previous_workload_reader(raw):
    if sha256(raw).hexdigest() != CURRENT_WORKLOAD_SHA256:
        raise ValueError('complete current workload reader differs')
    current = raw.decode()
    for previous, following in reversed(WORKLOAD_CHANGES):
        if current.count(following) != 1:
            raise ValueError('workload reader complete inverse differs')
        current = current.replace(following, previous, 1)
    prior = current.encode()
    if sha256(prior).hexdigest() != ORIGINAL_WORKLOAD_READER_SHA256:
        raise ValueError('complete original workload reader differs')
    replay = current
    for previous, following in WORKLOAD_CHANGES:
        if replay.count(previous) != 1:
            raise ValueError('workload reader complete replay differs')
        replay = replay.replace(previous, following, 1)
    if replay.encode() != raw:
        raise ValueError('whole workload reader forward relation differs')
    return prior


class WorkerNduWorkloadSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admission = workload.capture_workload_source(ROOT)

    @classmethod
    def tearDownClass(cls):
        workload.verify_workload_source(cls.admission)

    def stage(self, root):
        for name, raw in self.admission['captured'].items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(stat.S_IMODE((ROOT / name).stat().st_mode))

    def test_current_relation_retains_every_physical_and_historical_domain(self):
        admitted = self.admission
        self.assertEqual(workload.pin(admitted['original']), workload.ORIGINAL)
        self.assertEqual(workload.pin(admitted['physical']), workload.CURRENT)
        self.assertEqual(workload.pin(admitted['captured'][component.HISTORY]), ndu.NDU_HISTORY_PIN)
        review, = admitted['proof']['current_ndu_component_sources']
        self.assertEqual(review['retained_comparison_inputs'][component.HISTORY], component.HISTORY_PIN)
        self.assertEqual(review['complete_physical_inputs'][component.HISTORY], ndu.NDU_HISTORY_PIN)
        self.assertTrue(review['current_history_reader_executed'])
        self.assertFalse(review['historical_reader_executed_as_current'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(admitted['proof']['native_distribution_qualified'])
        self.assertEqual(len(admitted['component_histories']), 1)
        workload.verify_workload_source(admitted)

    def test_complete_foreign_root_requires_the_same_actual_current_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root)
            admitted = workload.capture_workload_source(root)
            self.assertEqual(admitted['captured'], self.admission['captured'])
            self.assertEqual(admitted['original'], self.admission['original'])
            workload.verify_workload_source(admitted)

    def test_each_missing_or_changed_current_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root)
            for name in self.admission['captured']:
                path = root / name
                raw = path.read_bytes()
                with self.subTest(path=name, change='missing'):
                    path.unlink()
                    try:
                        with self.assertRaises(ValueError):
                            workload.capture_workload_source(root)
                    finally:
                        path.write_bytes(raw)
                with self.subTest(path=name, change='bytes'):
                    path.write_bytes(raw+b'\n')
                    try:
                        with self.assertRaises(ValueError):
                            workload.capture_workload_source(root)
                    finally:
                        path.write_bytes(raw)

    def test_current_ndu_bytes_and_modes_remain_bound_at_terminal_readback(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.stage(root)
            for name in (component.HISTORY, ndu.SELF, 'tools/hia_current_source_generation.py'):
                path = root / name
                raw, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
                admitted = workload.capture_workload_source(root)
                for change in ('bytes','mode'):
                    with self.subTest(path=name,change=change):
                        if change == 'bytes':
                            path.write_bytes(raw+b'\n')
                        else:
                            path.chmod(mode ^ stat.S_IXUSR)
                        try:
                            with self.assertRaises(ValueError):
                                workload.verify_workload_source(admitted)
                        finally:
                            path.write_bytes(raw)
                            path.chmod(mode)

    def test_callback_cannot_supply_historical_bytes_as_physical_current_source(self):
        raw = (ROOT / component.HISTORY).read_bytes()
        prior = retained._ndu_inventory_reader_predecessor(component.HISTORY, raw, engine)
        self.assertEqual(workload.pin(prior), component.HISTORY_PIN)
        def take(path):
            return prior if path == ROOT / component.HISTORY else path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'physical source'):
            workload.capture_workload_source(ROOT, take=take)

    def test_complete_original_reader_inverse_rejects_unknown_source(self):
        raw = (ROOT / workload.SOURCE).read_bytes()
        prior = previous_workload_reader(raw)
        self.assertEqual(len(prior), 5835)
        for changed in (raw+b'\n', raw[:-1]):
            with self.assertRaises(ValueError):
                previous_workload_reader(changed)

    def test_all_original_six_methods_execute_in_their_complete_retained_view(self):
        test_raw = (ROOT / ORIGINAL_TEST).read_bytes()
        self.assertEqual(sha256(test_raw).hexdigest(), ORIGINAL_TEST_SHA256)
        with tempfile.TemporaryDirectory(prefix='hia-workload-original-six-') as temporary:
            root = Path(temporary)
            self.stage(root)
            (root / workload.SOURCE).write_bytes(
                previous_workload_reader((ROOT / workload.SOURCE).read_bytes()))
            current = (ROOT / component.HISTORY).read_bytes()
            prior = retained._ndu_inventory_reader_predecessor(component.HISTORY,current,engine)
            self.assertEqual(workload.pin(prior),component.HISTORY_PIN)
            (root / component.HISTORY).write_bytes(prior)
            for name in (ORIGINAL_TEST,'tests/__init__.py','tools/__init__.py'):
                if (ROOT / name).exists():
                    (root / name).write_bytes((ROOT / name).read_bytes())
                else:
                    self.assertNotEqual(name, ORIGINAL_TEST)
                    self.assertFalse((root / name).exists())
            physical = {p.relative_to(root).as_posix():(p.read_bytes(),stat.S_IMODE(p.stat().st_mode))
                        for p in root.rglob('*') if p.is_file()}
            child = r'''from pathlib import Path
from hashlib import sha256
import json,sys,unittest
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
from tests import test_hia_worker_installed_workload_source as original
assert Path(original.__file__).resolve()==root/'tests/test_hia_worker_installed_workload_source.py'
assert sha256(Path(original.__file__).read_bytes()).hexdigest()==sys.argv[2]
suite=unittest.defaultTestLoader.loadTestsFromTestCase(original.InstalledWorkloadSourceCustodyTests)
ids=[case.id() for case in suite]
assert len(ids)==6 and len(set(ids))==6
class Result(unittest.TextTestResult):
 def startTest(self,case):
  self.started.append(case.id());super().startTest(case)
 def stopTest(self,case):
  self.stopped.append(case.id());super().stopTest(case)
 started=[]
 stopped=[]
result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
assert result.testsRun==6 and result.started==ids and result.stopped==ids
assert result.wasSuccessful() and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses
print(json.dumps({'loaded_ids':ids,'started_ids':result.started,'stopped_ids':result.stopped,'tests_run':result.testsRun,'passed':True,'skips':0,'scope':'COMPLETE_RETAINED_SOURCE_CONTROL_DOMAIN_ONLY'},sort_keys=True))
'''
            process = subprocess.run([sys.executable,'-I','-S','-B','-c',child,str(root),ORIGINAL_TEST_SHA256],
                                     cwd=root,capture_output=True,timeout=60,
                                     env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            self.assertEqual(process.returncode,0,process.stdout+process.stderr)
            report=json.loads(process.stdout)
            self.assertEqual(report['tests_run'],6)
            self.assertTrue(report['passed'])
            self.assertEqual(report['skips'],0)
            self.assertEqual(physical,{p.relative_to(root).as_posix():(p.read_bytes(),stat.S_IMODE(p.stat().st_mode))
                                      for p in root.rglob('*') if p.is_file()})
            sys.stderr.write(process.stderr.decode())
            evidence=os.environ.get('HEPTA_HIA_WORKLOAD_SOURCE_EVIDENCE')
            if evidence:
                folder=Path(evidence).absolute()
                self.assertFalse(folder.is_relative_to(ROOT))
                folder.mkdir(mode=0o700,parents=True,exist_ok=True)
                for name,raw in (('original-six.stdout.json',process.stdout),
                                 ('original-six.stderr.log',process.stderr)):
                    with (folder/name).open('xb') as stream:stream.write(raw)
        workload.verify_workload_source(self.admission)


if __name__ == '__main__':
    unittest.main()
