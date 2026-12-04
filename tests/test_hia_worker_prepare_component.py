"""Root custody and real native construction controls for the CI component."""
from __future__ import annotations

from hashlib import sha256
import importlib.util
import json
import marshal
import os
from pathlib import Path
import shutil
import subprocess
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest

from tools import build_hia_worker_prepare_component as component
from tools.construct_hia_native_distribution_frontend import ORIGINAL_ROOT_PINS, ROOT_NAMES
from tools.export_hia_native_cold_bootstrap import Capture


class WorkerPrepareComponentAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.document = {
            'schema': 'hepta.hia.native-cold-bootstrap-inputs.v1',
            'historical_qualification_reused': False,
            'bootstrap': [{'name': name, 'path': str(self.root / name),
                           **ORIGINAL_ROOT_PINS[name]} for name in ROOT_NAMES],
        }

    def admit(self, raw=None, digest=None):
        raw = (json.dumps(self.document) + '\n').encode() if raw is None else raw
        receipt = self.root / 'roots.json'
        receipt.write_bytes(raw)
        return component.admit_roots(receipt, sha256(raw).hexdigest() if digest is None else digest,
                                     Capture())

    def test_external_receipt_pin_and_original_scope_are_required(self):
        with self.assertRaisesRegex(ValueError, 'receipt identity differs'):
            self.admit(digest='0' * 64)
        self.document['historical_qualification_reused'] = True
        with self.assertRaisesRegex(ValueError, 'receipt scope differs'):
            self.admit()
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            self.admit(raw=b'{"schema":"one","schema":"two"}')

    def test_all_seven_original_roots_are_required_in_the_original_order(self):
        original = self.document['bootstrap']
        for rows in (original[:-1], original[::-1], original + original[:1],
                     original[:1] * len(original)):
            self.document['bootstrap'] = rows
            with self.subTest(names=[row['name'] for row in rows]):
                with self.assertRaisesRegex(ValueError, 'seven-root order/domain'):
                    self.admit()

    def test_receipt_cannot_self_authorize_a_replacement_root(self):
        row = self.document['bootstrap'][0]
        raw = b'another executable is not an original native root'
        Path(row['path']).write_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'input pin differs'):
            self.admit()
        row.update(bytes=len(raw), sha256=sha256(raw).hexdigest())
        with self.assertRaisesRegex(ValueError, 'original native root identity differs'):
            self.admit()

    def test_correct_bytes_do_not_authorize_symlink_or_hardlink_inputs(self):
        name = ROOT_NAMES[0]
        original = component.ROOT / 'native/bootstrap/linux-x86_64/bin' / name
        raw = original.read_bytes()
        self.assertEqual({'bytes': len(raw), 'sha256': sha256(raw).hexdigest()},
                         ORIGINAL_ROOT_PINS[name])
        other, selected = self.root / 'owned-original', self.root / name
        other.write_bytes(raw)
        selected.symlink_to(other)
        with self.assertRaisesRegex(ValueError, 'owned single regular file'):
            self.admit()
        selected.unlink()
        os.link(other, selected)
        with self.assertRaisesRegex(ValueError, 'owned single regular file'):
            self.admit()

    def test_wrong_current_source_identity_fails_before_creating_output(self):
        output = self.root / 'component'
        run = subprocess.run(
            [sys.executable, '-I', '-B', str(component.ROOT / component.SELF),
             '--output', str(output), '--root-receipt', str(self.root / 'absent-receipt'),
             '--root-receipt-sha256', '0' * 64, '--expected-head', '0' * 40,
             '--expected-tree', '0' * 40], capture_output=True, timeout=10)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b'source HEAD/tree/clean state differs', run.stderr)
        self.assertFalse(output.exists())

    def test_executed_support_buffer_survives_a_transient_disk_source_replacement(self):
        # This is an actual source replacement, not a changed origin string:
        # the pathname contains executable poison while the admitted buffer
        # runs, then is restored before its later source readback.
        raw = (component.ROOT / 'tools/export_hia_native_cold_bootstrap.py').read_bytes()
        path, marker = self.root / 'observer.py', self.root / 'source-poison-executed'
        path.write_bytes(raw)
        loader = component.GitSourceLoader(path, raw)
        module = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
            'tools.component_buffer_control', path, loader=loader))
        path.write_text('from pathlib import Path\nPath(' + repr(str(marker))
                        + ').write_text("wrong bytes executed")\nraise SystemExit(97)\n')
        loader.exec_module(module)
        self.assertTrue(loader.executed)
        self.assertFalse(marker.exists())
        self.assertEqual(module.pin(b'admitted'),
                         {'bytes': 8, 'sha256': sha256(b'admitted').hexdigest()})
        self.assertEqual((module.__name__, module.__package__, module.__file__),
                         ('tools.component_buffer_control', 'tools', str(path)))
        path.write_bytes(raw)
        self.assertEqual(Capture().read(path), loader.raw)


@unittest.skipUnless(os.environ.get('HIA_TEST_NATIVE_COMPONENT_ROOT_RECEIPT'),
                     'requires the actual original seven native root executables')
class WorkerPrepareComponentNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This is a small committed fixture of the exact current component
        # inputs. Its own Git identity is reported; it is not called the full
        # repository source revision or a production/cold qualification.
        cls.temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name).resolve()
        cls.source, cls.output = cls.directory / 'source', cls.directory / 'component'
        cls.source.mkdir()
        for name in (*component.OBSERVER_INPUTS, *component.NATIVE_INPUTS):
            target = cls.source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(component.ROOT / name, target)
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith(('GIT_', 'PYTHON'))}
        environment.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
                           GIT_TERMINAL_PROMPT='0', LC_ALL='C')

        def git(*words):
            return subprocess.check_output(
                ['/usr/bin/git', '-c', 'core.hooksPath=/dev/null', '-c', 'commit.gpgsign=false',
                 '-c', 'user.name=HIA component test', '-c', 'user.email=component@example.invalid',
                 '-C', str(cls.source), *words], env=environment, stderr=subprocess.PIPE)

        git('init', '-q')
        git('add', '--', *component.OBSERVER_INPUTS, *component.NATIVE_INPUTS)
        git('commit', '-q', '-m', 'Freeze the current native component test inputs')
        cls.head = git('rev-parse', 'HEAD').decode().strip()
        cls.tree = git('rev-parse', 'HEAD^{tree}').decode().strip()
        cls.poisoned = []
        for module in component.SUPPORT_MODULES:
            path = cls.source / (module.replace('.', '/') + '.py')
            marker = cls.directory / (module.rsplit('.', 1)[-1] + '.executed')
            payload = ('from pathlib import Path\nPath(' + repr(str(marker))
                       + ').write_text("timestamp-valid pyc executed")\nraise SystemExit(96)\n')
            code = compile(payload, str(path), 'exec', dont_inherit=True, optimize=0)
            info = path.stat()
            cache = Path(importlib.util.cache_from_source(str(path)))
            cache.parent.mkdir(parents=True, exist_ok=True)
            raw = (importlib.util.MAGIC_NUMBER + struct.pack('<III', 0,
                   int(info.st_mtime) & 0xffffffff, info.st_size & 0xffffffff)
                   + marshal.dumps(code))
            cache.write_bytes(raw)
            # The unprotected control proves this is a valid accepted cache,
            # not a corrupt pyc which Python would ignore on its own.
            probe = subprocess.run(
                [sys.executable, '-I', '-B', '-c',
                 'import sys;sys.path.insert(0,' + repr(str(cls.source)) + ');import ' + module],
                capture_output=True, timeout=10, env=environment)
            if probe.returncode != 96 or not marker.is_file():
                raise AssertionError('timestamp-valid pyc control was not executed: ' + module)
            evidence = marker.with_suffix('.unprotected-control')
            marker.rename(evidence)
            cls.poisoned.append((cache, raw, marker, evidence))
        receipt = Path(os.environ['HIA_TEST_NATIVE_COMPONENT_ROOT_RECEIPT']).absolute()
        run = subprocess.run(
            [sys.executable, '-I', '-B', str(cls.source / component.SELF),
             '--output', str(cls.output), '--root-receipt', str(receipt),
             '--root-receipt-sha256', sha256(receipt.read_bytes()).hexdigest(),
             '--expected-head', cls.head, '--expected-tree', cls.tree],
            capture_output=True, timeout=90, env=environment)
        (cls.directory / 'build.stdout').write_bytes(run.stdout)
        (cls.directory / 'build.stderr').write_bytes(run.stderr)
        if run.returncode:
            raise AssertionError(run.stdout.decode(errors='replace') + run.stderr.decode(errors='replace'))
        cls.report = json.loads((cls.output / 'component.json').read_bytes())

    def test_actual_sixteen_call_construction_is_current_and_component_only(self):
        report = self.report
        self.assertTrue(report['passed'])
        self.assertTrue(report['component_only'])
        for name in ('whole_cold_qualified', 'whole_native_delivery_qualified',
                     'target_or_successor_compiler_used', 'historical_qualification_reused',
                     'production_activated', 'rust_differential_executed'):
            self.assertIs(report[name], False, name)
        self.assertEqual(report['source_identity'],
                         {'head': self.head, 'tree': self.tree, 'tracked_status': ''})
        self.assertEqual(report['native_invocations'], 16)
        self.assertEqual(set(report['component_source_inputs']),
                         set(component.OBSERVER_INPUTS + component.NATIVE_INPUTS))
        raw = Path(report['executable']['path']).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (report['executable']['bytes'], report['executable']['sha256']))
        self.assertFalse(report['executable']['inspection']['dynamic_loader'])
        self.assertFalse(report['executable']['inspection']['libc'])
        self.assertEqual(set(report['compiled_observer_buffers']), set(component.SUPPORT_MODULES))
        for module, row in report['compiled_observer_buffers'].items():
            raw = Path(row['snapshot']).read_bytes()
            self.assertEqual(raw, (self.source / row['source']).read_bytes())
            self.assertEqual({'bytes': len(raw), 'sha256': sha256(raw).hexdigest()},
                             {key: row[key] for key in ('bytes', 'sha256')})
            self.assertEqual(row['git_blob'], report['component_source_inputs'][row['source']]['git_blob'])
            self.assertEqual((row['compile_flags'], row['dont_inherit'], row['optimize']), (0, True, 0))

    def test_timestamp_valid_support_pycs_do_not_execute_in_component_cli(self):
        for cache, raw, marker, evidence in self.poisoned:
            with self.subTest(cache=cache.name):
                self.assertEqual(cache.read_bytes(), raw)
                self.assertEqual(evidence.read_text(), 'timestamp-valid pyc executed')
                self.assertFalse(marker.exists())
        guard = self.report['source_import_guard']
        self.assertTrue(guard['isolated_python'])
        self.assertTrue(guard['bytecode_writes_disabled'])
        self.assertTrue(guard['cache_empty_before_and_after'])
        self.assertTrue(guard['no_support_module_preloaded'])
        self.assertEqual(guard['current_source_module_origins'], list(component.SUPPORT_MODULES))

    def test_changed_physical_call_output_cannot_pass_readback(self):
        construction = self.output / 'construction'
        record = json.loads((construction / 'report.json').read_bytes())
        original = construction / 'calls'
        copied = self.directory / 'changed-calls'
        shutil.copytree(original, copied)
        row = record['invocations'][0]
        path = (copied / ('000-' + row['label'])).with_suffix('.stdout.bin')
        raw = bytearray(path.read_bytes())
        raw[len(raw) // 2] ^= 1
        path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'input pin differs'):
            component.readback_calls(SimpleNamespace(record=record, calls=copied), Capture())


if __name__ == '__main__':
    unittest.main()
