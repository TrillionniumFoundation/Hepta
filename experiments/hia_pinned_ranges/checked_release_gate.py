"""Run the original release suite with the same pinned encoder in scalar mode."""
from hashlib import sha256
from pathlib import Path
import sys
import unittest
from tools.run_hia_unittest_gate import run_suite
from tests.test_hia_agent_checked_release import checked_encoding_case

manifest = Path(sys.argv[1]).resolve(strict=True)
if sha256(manifest.read_bytes()).hexdigest() != "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e":
    raise ValueError("manifest identity changed")


class ReleaseIsolation(checked_encoding_case(manifest)):
    def test_checked_scalar_execution_does_not_issue_borrowed_word(self):
        self.assertIn("validation_scalar_calls", self.session.profiles)
        self.assertNotIn("validation_borrowed_word", self.session.profiles)
        self.assertNotIn("validation_borrowed_ranges", self.session.profiles)


if not run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(ReleaseIsolation)):
    raise SystemExit(1)
