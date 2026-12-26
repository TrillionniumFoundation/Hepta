"""Native-field caller selection must fail before any qualification output."""
from contextlib import redirect_stderr
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import qualify_hia_machine_object_callers as callers


class NativeFieldCallerAdmission(unittest.TestCase):
    def test_development_selection_cannot_claim_native_field_callers(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            cases = (
                ['--development-manifest', str(root / 'unqualified.json')],
                ['--development-manifest', str(root / 'unqualified.json'),
                 '--development-group', 'original-machine'],
                ['--cold-report', str(root / 'cold.json'),
                 '--development-group', 'original-core'],
            )
            for index, selection in enumerate(cases):
                with self.subTest(selection=selection):
                    evidence = root / str(index)
                    argv = ['qualify_hia_machine_object_callers.py', *selection,
                            '--with-object-fields', '--evidence', str(evidence)]
                    stderr = io.StringIO()
                    with patch('sys.argv', argv), redirect_stderr(stderr):
                        with self.assertRaises(SystemExit) as error:
                            callers.main()
                    self.assertEqual(error.exception.code, 2)
                    self.assertIn('native object fields require a matching cold report', stderr.getvalue())
                    self.assertFalse(evidence.exists())
