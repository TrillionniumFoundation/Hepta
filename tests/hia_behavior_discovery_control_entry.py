"""Keep fixed behavior-control methods intact in an explicit reference child.

The public current entry authenticates its actual source before each child.
The child executes the original methods in the complete admitted D data view;
this is historical regression coverage, not current behavior qualification.
"""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import sys
import unittest

from tests.hia_bootstrap_fixed_controls import fixed_source_view
from tools import hia_bootstrap_source_history as fixed


def bind_fixed_controls(namespace, class_name):
    root = namespace['ROOT']
    physical = (root / fixed.SOURCE).read_bytes()
    if fixed.identity(physical) == fixed.CURRENT_SERVICE:
        # A child still runs every original assertion against the fixed reader.
        return
    original = namespace[class_name]
    methods = {}
    for name in unittest.defaultTestLoader.getTestCaseNames(original):
        identifier = original.__module__ + '.' + original.__name__ + '.' + name
        def invoke(self, identifier=identifier):
            with fixed_source_view(root) as stage:
                env = {key: value for key, value in os.environ.items()
                       if not key.startswith(('HEPTA_HIA_', 'PYTHON'))}
                command = [sys.executable, '-I', '-B',
                           str(stage / 'tools/run_hia_unittest_gate.py'), identifier]
                result = subprocess.run(command, cwd=stage, env=env,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        timeout=None)
                self.assertEqual(result.returncode, 0,
                                 result.stderr.decode(errors='replace')[-16000:])
        invoke.__name__ = name
        methods[name] = invoke
    methods['__module__'] = original.__module__
    methods['__doc__'] = 'Complete fixed D reference controls, authenticated from current sources.'
    namespace[class_name] = type(original.__name__, (unittest.TestCase,), methods)
