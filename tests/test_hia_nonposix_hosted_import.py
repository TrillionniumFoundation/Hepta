"""Hosted portability never substitutes for descriptor-bound source identity."""
from pathlib import Path
import os
import subprocess
import sys
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
# Preload host stdlib before simulating missing capabilities only in new HIA
# imports. Linux shutil itself imports posix; this fixture is not a Windows OS
# emulator or Windows-execution evidence.
NO_POSIX = """
import os,sys,pathlib,json,tempfile,shutil,subprocess,ctypes,platform,importlib
for name in ('posix','fcntl','resource','pwd','grp','termios'):
    sys.modules[name] = None
"""


class HostedImportSourceIdentityTests(unittest.TestCase):
    def run_fresh(self, source):
        environment = {k: v for k, v in os.environ.items()
                       if not (k.startswith('HEPTA_HIA_') and k.endswith('_MANIFEST'))}
        result = subprocess.run([sys.executable, '-B', '-c', textwrap.dedent(source)], cwd=ROOT,
            env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def test_unavailable_capabilities_allow_hosted_objects_but_never_create_trusted_records(self):
        self.run_fresh(NO_POSIX + """
from hepta.hia_program import verify_program
from hepta.hia_windows_x64_scalar import emit_windows_x64_scalar_object, WindowsX64ScalarRejected
from hepta import hia_loaded_source as source
from hepta import hia_native_admission_io as admission
from tools.qualify_hia_windows_x64_scalar import fixtures
assert admission._ADMISSION is None and not source._SOURCE_CAPTURE_AVAILABLE
for row in fixtures():
    image = emit_windows_x64_scalar_object(verify_program(row['document']))
    assert image.verification.object_sha256 == image.sha256
    assert not image.verification.backend_refinement_proved
assert not source._MODULES and not source._VERIFIED and source._UNOBSERVED
for function, args in ((source.loaded_source_identity, ('hepta.hia_native_admission_io', ())),
        (source.loaded_checker_identity, ('hepta.hia_native_admission_io', (), ()))):
    try: function(*args)
    except source.VerifiedSourceRejected as error: assert 'unsupported' in str(error)
    else: raise AssertionError('unsupported source identity issued')
# Even an accidentally retained/forged record cannot bypass capability refusal.
source._MODULES['hepta.hia_loaded_source'] = object()
try: source.loaded_source_identity('hepta.hia_native_admission_io', ())
except source.VerifiedSourceRejected as error: assert 'unsupported' in str(error)
else: raise AssertionError('stale record issued an identity')
source._MODULES.clear()
for function, args in ((admission.resolve_path, ('.',)), (admission.regular_bytes, ('.', 1024))):
    try: function(*args)
    except RuntimeError as error: assert 'requires POSIX capabilities' in str(error)
    else: raise AssertionError('native Capture acquired a portable fallback')
checked = verify_program(fixtures()[0]['document'])
os.environ['HEPTA_HIA_CORE_ADMISSION_MANIFEST'] = '/unselected/unsupported.json'
try: emit_windows_x64_scalar_object(checked)
except WindowsX64ScalarRejected: pass
else: raise AssertionError('selected native owner was silently bypassed')
try: verify_program(fixtures()[0]['document'])
except FileNotFoundError: pass
else: raise AssertionError('invalid selected native Core owner acquired hosted fallback')
assert not source._MODULES and not source._VERIFIED
""")

    def test_unsupported_registration_still_rejects_wrong_caller_and_reload(self):
        self.run_fresh(NO_POSIX + """
from hepta import hia_native_admission_io as admission
from hepta import hia_loaded_source as source
try: source.register_loaded_module('hepta.hia_native_admission_io')
except source.VerifiedSourceRejected as error: assert 'actual module execution' in str(error)
else: raise AssertionError('wrong caller registered a module')
try: importlib.reload(admission)
except source.VerifiedSourceRejected as error: assert 'reload requires a new process' in str(error)
else: raise AssertionError('unsupported observation allowed a reload')
assert not source._MODULES and not source._VERIFIED
assert 'hepta.hia_native_admission_io' in source._TAINTED
""")

    @unittest.skipUnless(os.name == 'posix', 'actual POSIX descriptor capabilities required')
    def test_posix_identity_still_binds_actual_source_and_executed_module(self):
        self.run_fresh("""
from hashlib import sha256
from pathlib import Path
from hepta import hia_native_admission_io as admission
from hepta import hia_loaded_source as source
assert admission._ADMISSION is not None and source._SOURCE_CAPTURE_AVAILABLE
identity = source.loaded_source_identity(admission.__name__, ('hia_native_admission_io.py',))
assert identity['hia_native_admission_io.py'] == sha256(Path(admission.__file__).read_bytes()).hexdigest()
assert identity['hia_loaded_source.py'] == sha256(Path(source.__file__).read_bytes()).hexdigest()
assert identity == source.loaded_checker_identity(admission.__name__, ('hia_native_admission_io.py',), ())
assert not source._UNOBSERVED and source._MODULES and source._VERIFIED
""")

    @unittest.skipUnless(os.name == 'posix', 'actual POSIX descriptor capabilities required')
    def test_posix_reload_remains_tainted_and_refused(self):
        self.run_fresh("""
import importlib
from hepta import hia_native_admission_io as admission
from hepta import hia_loaded_source as source
source.loaded_source_identity(admission.__name__, ())
try: importlib.reload(admission)
except source.VerifiedSourceRejected as error: assert 'reload requires a new process' in str(error)
else: raise AssertionError('POSIX reload accepted')
try: source.loaded_source_identity(admission.__name__, ())
except source.VerifiedSourceRejected as error: assert 'reloaded module' in str(error)
else: raise AssertionError('tainted POSIX module obtained an identity')
""")

    @unittest.skipUnless(os.name == 'posix', 'actual POSIX descriptor capabilities required')
    def test_posix_changed_source_and_timestamp_valid_stale_bytecode_remain_refused(self):
        # Use tiny isolated packages; neither the live repository nor its source
        # records are rewritten. No large source-tree copy is necessary.
        self.run_fresh("""
import importlib,os,pathlib,py_compile,shutil,sys,tempfile
from hepta import hia_loaded_source as original
with tempfile.TemporaryDirectory(prefix='hia-source-portability-') as temporary:
    root = pathlib.Path(temporary)
    sys.path.insert(0, str(root))
    for package in ('fresh_source', 'stale_source'):
        folder = root / package
        folder.mkdir()
        (folder / '__init__.py').write_text('')
        shutil.copyfile(original.__file__, folder / 'hia_loaded_source.py')
        probe = folder / 'probe.py'
        text = 'value = 1\\nfrom .hia_loaded_source import register_loaded_module\\nregister_loaded_module(__name__)\\n'
        probe.write_text(text)
        if package == 'stale_source':
            timestamp = probe.stat().st_mtime_ns
            py_compile.compile(str(probe), doraise=True)
            probe.write_text(text.replace('value = 1', 'value = 2'))
            os.utime(probe, ns=(timestamp, timestamp))
        module = importlib.import_module(package + '.probe')
        source = importlib.import_module(package + '.hia_loaded_source')
        if package == 'fresh_source':
            source.loaded_source_identity(module.__name__, ('probe.py',))
            probe.write_text(text + '# changed source\\n')
            reason = 'source changed'
        else:
            assert module.value == 1
            reason = 'stale bytecode'
        try: source.loaded_source_identity(module.__name__, ('probe.py',))
        except source.VerifiedSourceRejected as error: assert reason in str(error), str(error)
        else: raise AssertionError('invalid POSIX source identity accepted')
""")


if __name__ == '__main__':
    unittest.main()
