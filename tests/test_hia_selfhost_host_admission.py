"""Ordinary compiler-host admission remains distinct from output-target support."""
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from hepta import hia_program_selfhost as native

ROOT = Path(__file__).resolve().parents[1]


class SelfhostHostAdmissionTests(unittest.TestCase):
    def test_unsupported_hosts_refuse_before_input_output_or_child_effects(self):
        hosts = [patch.object(native.sys, "platform", "win32"),
                 patch.object(native.sys, "platform", "darwin"),
                 patch.object(native.platform, "machine", return_value="aarch64"),
                 patch.object(native.os, "memfd_create", None),
                 patch.object(native.sys, "byteorder", "big"),
                 patch.object(native.ctypes, "sizeof", return_value=4),
                 patch.dict(sys.modules, {"fcntl": None})]
        with (patch.object(native, "_path", side_effect=AssertionError("output inspected")),
              patch.object(native, "_read", side_effect=AssertionError("manifest read")),
              patch("hepta.hia_program.verify_program", side_effect=AssertionError("input read")),
              patch("subprocess.Popen", side_effect=AssertionError("unexpected child"))):
            for index, host in enumerate(hosts):
                with self.subTest(host=index), host:
                    with self.assertRaises(native.SelfhostBuildRejected) as caught:
                        native.build_program_selfhost(None, "/missing/output",
                                   manifest="/missing/manifest", manifest_sha256="0" * 64)
                    self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_TARGET")
    def test_backend_import_and_public_refusal_without_fcntl(self):
        # A fresh process matters: an already imported backend hid the original
        # unconditional fcntl dependency from ordinary platform mocks.
        script = """
import sys
sys.modules['fcntl'] = None
from hepta import hia_program_selfhost as native
try:
    native.build_program_selfhost(None, '/missing/output',
               manifest='/missing/manifest', manifest_sha256='0' * 64)
except native.SelfhostBuildRejected as error:
    assert error.code == 'E_HIA_SELFHOST_TARGET', str(error)
else:
    raise AssertionError('unsupported host accepted')
"""
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))


if __name__ == "__main__":
    unittest.main()
