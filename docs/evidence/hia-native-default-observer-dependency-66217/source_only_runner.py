"""Run only the four new observer dependency checks, with guards before project imports."""
from contextlib import ExitStack
import ctypes
import json
import mmap
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import patch


def main():
    sys.path.insert(0, str(Path.cwd()))
    target = 'tests.test_hia_native_default_observer_dependency_successor'
    guards = {}
    started = time.monotonic()
    with ExitStack() as stack:
        blocked = [(subprocess, 'Popen'), (ctypes, 'CDLL'), (ctypes, 'PyDLL'),
                   (ctypes, '_dlopen'), (mmap, 'mmap')]
        blocked.extend((os, name) for name in (
            'system', 'fork', 'forkpty', 'posix_spawn', 'posix_spawnp',
            'execl', 'execle', 'execlp', 'execlpe', 'execv', 'execve', 'execvp',
            'execvpe', 'spawnl', 'spawnle', 'spawnlp', 'spawnlpe', 'spawnv',
            'spawnve', 'spawnvp', 'spawnvpe') if hasattr(os, name))
        for module, name in blocked:
            guards[module.__name__ + '.' + name] = stack.enter_context(patch.object(
                module, name, side_effect=AssertionError('source checks forbid child/native entry')))
        suite = unittest.defaultTestLoader.loadTestsFromName(target)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        counts = {name: mocked.call_count for name, mocked in guards.items()}
        for mocked in guards.values():
            mocked.assert_not_called()
    report = {'target': target, 'tests_run': result.testsRun,
              'failures': len(result.failures), 'errors': len(result.errors),
              'skips': len(result.skipped), 'passed': result.wasSuccessful(),
              'elapsed_seconds': time.monotonic() - started,
              'guards_installed_before_project_import': True,
              'outer_guard_call_counts': counts,
              'inner_body_guards_asserted_zero_by_each_test': True,
              'original_eleven_controls_executed': False,
              'original_six_child_controls_executed': False,
              'original_thirteen_observer_controls_executed': False,
              'native_execution_qualified': False,
              'installed_product_qualified': False}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if result.wasSuccessful() and result.testsRun == 4 and not result.skipped else 1


if __name__ == '__main__':
    raise SystemExit(main())
