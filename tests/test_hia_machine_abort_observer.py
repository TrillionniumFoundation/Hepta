"""Real subprocess and source-bound controls for the versioned abort observer."""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from tools import hia_machine_abort_observer as observer

ROOT = Path(__file__).resolve().parents[1]


class AbortObserverSourceTests(unittest.TestCase):
    def test_original_whole_method_and_script_are_retained(self):
        raw = (ROOT / observer.TEST_PATH).read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), observer.TEST_SHA256)
        tree = ast.parse(raw)
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'DirectExecutionTests')
        method = next(n for n in cls.body if isinstance(n, ast.FunctionDef)
                      and n.name == observer.TARGET.rsplit('.', 1)[1])
        script = next(n.value.value for n in ast.walk(method)
                      if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)
                      and any(isinstance(t, ast.Name) and t.id == 'script' for t in n.targets))
        self.assertEqual(script, observer.SCRIPT)
        self.assertEqual(observer.CHILD_SCRIPT[len(observer.PREFIX):], script)
        original = ROOT / 'tools/qualify_hia_machine_object_callers.py'
        self.assertEqual(sha256(original.read_bytes()).hexdigest(),
                         '8c345d59cb08b126efc53a2f79cea238447081c249a05cb551a23b0f313aa131')

    def test_argument_refusals_do_not_change_original_request(self):
        with tempfile.TemporaryDirectory(prefix='hia-abort-observer-args-') as temporary:
            root = Path(temporary).resolve()
            library = root / 'scalar_0.so'
            library.write_bytes(b'explicit argument fixture; never loaded')
            active = types.SimpleNamespace(root=root, paths={'f': library})
            args = [sys.executable, '-c', observer.SCRIPT, str(library), 'f', '["c_uint"]', '[1]']
            opts = {'capture_output': True, 'text': True, 'timeout': 10}
            before = list(args)
            actual = observer.child_arguments(args, opts, active, sys.executable)
            self.assertEqual(args, before)
            self.assertEqual(actual[:2] + actual[3:], args[:2] + args[3:])
            self.assertEqual(actual[2], observer.PREFIX + args[2])
            mutations = []
            for position, replacement in ((0, '/other/python'), (1, '-m'),
                                           (2, observer.SCRIPT + '\n'),
                                           (3, str(root / 'other.so')), (4, 'other')):
                value = list(args); value[position] = replacement
                mutations.append((value, dict(opts)))
            for key, replacement in (('timeout', 11), ('timeout', 10.0),
                                     ('capture_output', 1), ('text', 1)):
                value = dict(opts); value[key] = replacement
                mutations.append((list(args), value))
            mutations.extend(((tuple(args), dict(opts)), (list(args), {**opts, 'shell': False})))
            for changed, keywords in mutations:
                with self.subTest(arguments=changed, keywords=keywords):
                    with self.assertRaises(ValueError):
                        observer.child_arguments(changed, keywords, active, sys.executable)

    def test_other_calls_delegate_without_rewrite_or_result_substitution(self):
        state = types.SimpleNamespace(active=None)
        view = observer._SubprocessView(state)
        args = ['unchanged', '-c', 'complete original body']
        result = object()
        with patch.object(subprocess, 'run', return_value=result) as original:
            returned = view.run(args, capture_output=True, text=True, timeout=10)
        self.assertIs(returned, result)
        self.assertIs(original.call_args.args[0], args)
        self.assertEqual(original.call_args.kwargs,
                         {'capture_output': True, 'text': True, 'timeout': 10})
        self.assertIs(view.TimeoutExpired, subprocess.TimeoutExpired)


@unittest.skipUnless(sys.platform == 'linux', 'Linux-owned QA child core reporting')
class AbortObserverNativeTests(unittest.TestCase):
    def child(self, script, **overrides):
        options = {'capture_output': True, 'text': True, 'timeout': 10}
        options.update(overrides)
        return subprocess.run([sys.executable, '-I', '-B', '-c', observer.PREFIX + script], **options)

    def test_real_normal_exit_codes_are_preserved(self):
        for status in (0, 17, 42):
            with self.subTest(status=status):
                result = self.child('import sys\nsys.exit(' + str(status) + ')\n')
                self.assertEqual(result.returncode, status)
                self.assertEqual((result.stdout, result.stderr), ('', ''))

    def test_real_stdout_stderr_and_arguments_are_preserved(self):
        command = [sys.executable, '-I', '-B', '-c',
                   observer.PREFIX + 'import sys\nprint(repr(sys.argv))\nprint("error-channel",file=sys.stderr)\n',
                   'argument one', '', '\u00e9']
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, repr(['-c', 'argument one', '', '\u00e9']) + '\n')
        self.assertEqual(result.stderr, 'error-channel\n')

    def test_real_abort_remains_sigabrt(self):
        result = self.child('import os\nos.abort()\n')
        self.assertEqual(result.returncode, -signal.SIGABRT)
        self.assertEqual((result.stdout, result.stderr), ('', ''))

    def test_different_real_signal_is_not_reported_as_abort(self):
        result = self.child('import os,signal\nos.kill(os.getpid(),signal.SIGTERM)\n')
        self.assertEqual(result.returncode, -signal.SIGTERM)

    def test_real_exception_is_not_reported_as_abort(self):
        result = self.child('raise RuntimeError("original-child-failure")\n')
        self.assertEqual(result.returncode, 1)
        self.assertIn('RuntimeError: original-child-failure', result.stderr)
        self.assertEqual(result.stdout, '')

    def test_original_subprocess_timeout_still_raises(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            self.child('import time\ntime.sleep(5)\n', timeout=0.15)

    def test_late_physical_source_change_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='hia-abort-observer-late-') as temporary:
            root = Path(temporary)
            extra = root / 'captured'
            extra.write_bytes(b'initial complete bytes')
            item = observer.OwnedAbortObserver(ROOT, root)
            with item:
                item.before[extra] = observer.snapshot(extra)
                extra.write_bytes(b'changed complete bytes')
                with self.assertRaisesRegex(ValueError, 'source changed'):
                    item.verify_sources()
                extra.write_bytes(b'initial complete bytes')
                item.before.pop(extra)
            self.assertIsNone(item.active)

    def test_matrix_activation_waits_for_the_original_test_lifecycle(self):
        import importlib
        module = importlib.import_module('tests.test_hia_program_native')
        original_subprocess = module.subprocess
        with tempfile.TemporaryDirectory(prefix='hia-abort-observer-order-') as temporary:
            item = observer.OwnedAbortObserver(ROOT, Path(temporary))
            with item:
                self.assertIsNone(item.module)
                self.assertIs(module.subprocess, original_subprocess)
                case = module.DirectExecutionTests(observer.TARGET.rsplit('.', 1)[1])
                item.begin_matrix(case)
                self.assertIs(item.active, case)
                self.assertIs(module.subprocess, item.view)
                item.end_matrix(case)
                self.assertIsNone(item.active)
                self.assertIs(module.subprocess, original_subprocess)
            with self.assertRaisesRegex(ValueError, '66-child'):
                item.finish()

    def test_hook_interference_is_rejected_and_original_hooks_restored(self):
        with tempfile.TemporaryDirectory(prefix='hia-abort-observer-hooks-') as temporary:
            item = observer.OwnedAbortObserver(ROOT, Path(temporary))
            initial_start, initial_stop = unittest.TextTestResult.startTest, unittest.TextTestResult.stopTest
            item.__enter__()
            unittest.TextTestResult.stopTest = lambda *args: None
            with self.assertRaisesRegex(ValueError, 'binding changed'):
                item.__exit__(None, None, None)
            self.assertIs(unittest.TextTestResult.startTest, initial_start)
            self.assertIs(unittest.TextTestResult.stopTest, initial_stop)
            self.assertIsNone(item.module)


if __name__ == '__main__':
    unittest.main()
