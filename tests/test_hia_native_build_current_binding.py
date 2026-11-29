"""Actual private Git and native-image controls for final build source binding."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_current_checker_sources import SourceSnapshot, read_source_record
from hepta.hia_native_build_native import SELECTOR
from hepta.hia_native_build_selection import SOURCE_FILES
from tools import qualify_hia_native_build_current as subject

ROOT = Path(__file__).absolute().parents[1]

CHILD = r'''
from pathlib import Path
import ctypes,json,os,platform,subprocess,sys
root,component,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path.insert(0,str(root))
from tools import qualify_hia_native_build_current as subject
from hepta import hia_program_native as public
manifest=component/'manifest.json'
compiler=component/'compiler.flat'
receipt=component/'compile.receipt.json'
os.environ['HEPTA_HIA_NATIVE_BUILD_MANIFEST']=str(manifest)
head=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()
producer=root/'tools/hia_native_build_policy.py'
if mode=='wrong_head':head='0'*40
if mode=='dirty_source':producer.write_bytes(producer.read_bytes()+b'\n# physical before-use drift\n')
if mode=='manifest_source':
 value=json.loads(manifest.read_bytes());value['source_sha256']='0'*64
 manifest.write_text(json.dumps(value)+'\n')
if mode=='compiler_bytes':
 raw=bytearray(compiler.read_bytes());raw[-1]^=1
 permission=compiler.stat().st_mode&0o777;compiler.chmod(permission|0o200)
 compiler.write_bytes(raw);compiler.chmod(permission)
if mode=='receipt_result':
 value=json.loads(receipt.read_bytes());value['produced_sha256']='0'*64
 receipt.write_text(json.dumps(value)+'\n')
if mode=='receipt_reader':
 from tools import build_hia_core_json_bytes as reader
 reader.admit_compile_receipt=lambda *args,**kwargs: None
observed=None
rejected=False
try:
 with subject.current_build_binding(manifest,expected_head=head,compiler=compiler,
                                    compile_receipt=receipt) as observed:
  assert observed['source_head']==head and observed['source_bytes_modes_stable'] is False
  assert public._host()=={'system':platform.system(),'machine':platform.machine(),
                          'byteorder':sys.byteorder,'pointer_bits':ctypes.sizeof(ctypes.c_void_p)*8,
                          'long_bits':ctypes.sizeof(ctypes.c_long)*8,
                          'size_t_bits':ctypes.sizeof(ctypes.c_size_t)*8}
  if mode=='late_source':producer.write_bytes(producer.read_bytes()+b'\n# terminal drift\n')
  if mode=='late_mode':producer.chmod(producer.stat().st_mode&0o777&~0o200)
  if mode=='late_head':
   subprocess.run(['git','-C',str(root),'-c','user.name=Native Build Control',
                   '-c','user.email=native-build-control@example.invalid',
                   'commit','--allow-empty','-qm','private terminal identity control'],check=True)
  if mode=='metadata':observed['source_head']='0'*40
  if mode=='late_manifest':manifest.write_bytes(manifest.read_bytes()+b' ')
  if mode=='late_receipt':receipt.write_bytes(receipt.read_bytes()+b' ')
  if mode=='late_image':
   image=component/json.loads(manifest.read_bytes())['image_path']
   raw=bytearray(image.read_bytes());raw[-1]^=1;image.write_bytes(raw)
except ValueError as error:
 rejected=True
 reason=str(error)
if mode=='clean':
 assert not rejected
 assert observed['source_bytes_modes_stable'] is True
 assert observed['source_head']==head and len(observed['source_tree'])==40
 assert observed['source_files']['tools/hia_native_build_policy.py']['git_blob']
else:
 assert rejected,mode
 assert observed is None or observed['source_bytes_modes_stable'] is False
print(json.dumps({'mode':mode,'rejected':rejected,'passed':True,
                  'source_head':head,'reason':reason if rejected else None},sort_keys=True))
'''


class CurrentNativeBuildBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = Path(os.environ.get(SELECTOR, '')).absolute()
        if not os.environ.get(SELECTOR) or not manifest.is_file():
            raise AssertionError('binding controls require the actual native-build manifest')
        compiler = os.environ.get('HEPTA_NATIVE_BUILD_CURRENT_COMPILER')
        receipt = os.environ.get('HEPTA_NATIVE_BUILD_CURRENT_COMPILE_RECEIPT')
        if not compiler or not receipt:
            raise AssertionError('binding controls require actual compiler and receipt paths')
        cls.directory = tempfile.TemporaryDirectory(prefix='hia-native-build-git-controls-')
        cls.addClassCleanup(cls.directory.cleanup)
        cls.base = Path(cls.directory.name)
        cls.template = cls.base / 'template'
        cls.template.mkdir()
        head = subject._git('rev-parse', 'HEAD').decode().strip()
        _, _, entries = subject._git_state(head)
        snapshot = SourceSnapshot(SOURCE_FILES)
        names = set(snapshot.raw)
        names.update(name for name in entries
                     if name.startswith(('hepta/', 'tools/')) and name.endswith('.py'))
        names.update(subject.AUTHOR_INPUTS)
        names.update(name.replace('.', '/') + '.py' for name in subject.CONTROL_MODULES)
        names.update(('tests/__init__.py', 'pyproject.toml', 'MANIFEST.in',
                      'tests/test_hia_native_build_current_binding.py'))
        fixture = json.loads((ROOT / subject.FIXTURE).read_bytes())
        names.update(fixture['current_source_pins'])
        cls.held = {}
        for name in sorted(names):
            raw, mode = read_source_record(ROOT / name)
            cls.held[ROOT / name] = (raw, mode)
            path = cls.template / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        snapshot.check()
        cls.components = cls.base / 'components'
        cls.components.mkdir()
        raw, mode = read_source_record(manifest)
        parsed = json.loads(raw)
        external = ((manifest, 'manifest.json'),
                    (manifest.parent / parsed['image_path'], parsed['image_path']),
                    (Path(compiler).absolute(), 'compiler.flat'),
                    (Path(receipt).absolute(), 'compile.receipt.json'))
        for original, name in external:
            raw, mode = read_source_record(original)
            cls.held[original] = (raw, mode)
            path = cls.components / name
            path.write_bytes(raw)
            path.chmod(mode)
        for args in (['init', '-q'], ['add', '--all'],
                     ['-c', 'user.name=Native Build Control',
                      '-c', 'user.email=native-build-control@example.invalid',
                      'commit', '-qm', 'complete private native-build source fixture']):
            subprocess.run(['git', '-C', str(cls.template), *args], check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        cls.sequence = 0

    @classmethod
    def tearDownClass(cls):
        for path, record in cls.held.items():
            if read_source_record(path) != record:
                raise AssertionError('binding control changed its original input: ' + str(path))

    def run_control(self, mode):
        type(self).sequence += 1
        directory = self.base / ('case-' + str(self.sequence))
        source = directory / 'source'
        component = directory / 'component'
        shutil.copytree(self.template, source, copy_function=shutil.copy2)
        shutil.copytree(self.components, component, copy_function=shutil.copy2)
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        result = subprocess.run([sys.executable, '-B', '-c', CHILD, str(source),
                                 str(component), mode], cwd=directory, env=environment,
                                capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 0, (mode, result.stdout, result.stderr))
        value = json.loads(result.stdout)
        self.assertIs(value['passed'], True)
        self.assertEqual(value['mode'], mode)

    def test_actual_clean_git_compiler_receipt_and_public_native_owner(self):
        self.run_control('clean')

    def test_wrong_head_and_dirty_physical_source_are_refused(self):
        for mode in ('wrong_head', 'dirty_source'):
            with self.subTest(mode=mode):
                self.run_control(mode)

    def test_manifest_source_actual_compiler_and_complete_receipt_are_bound(self):
        for mode in ('manifest_source', 'compiler_bytes', 'receipt_result'):
            with self.subTest(mode=mode):
                self.run_control(mode)

    def test_terminal_source_bytes_modes_and_git_head_are_rechecked(self):
        for mode in ('late_source', 'late_mode', 'late_head'):
            with self.subTest(mode=mode):
                self.run_control(mode)

    def test_executing_receipt_reader_and_binding_metadata_cannot_be_replaced(self):
        for mode in ('receipt_reader', 'metadata'):
            with self.subTest(mode=mode):
                self.run_control(mode)

    def test_terminal_manifest_receipt_and_image_are_physically_rechecked(self):
        for mode in ('late_manifest', 'late_receipt', 'late_image'):
            with self.subTest(mode=mode):
                self.run_control(mode)


if __name__ == '__main__':
    unittest.main()
