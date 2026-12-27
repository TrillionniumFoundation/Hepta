"""Offline checks of the evidence consumer. No build or image execution."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_chain import LocalInputs, inventory, owner_ok
from check_repeats import compare


class ChainTests(unittest.TestCase):
    def test_owner(self):
        ok = dict(status="OWNED_PROCESS_COMPLETED", returncode=0, timed_out=False,
                  exit_observed_before_deadline=True, cleanup=dict(complete=True, observed_echild=True))
        self.assertTrue(owner_ok(ok))
        for field in (dict(status="QUALIFICATION_FAILED"), dict(returncode=False), dict(returncode=-15),
                      dict(timed_out=True), dict(exit_observed_before_deadline=False),
                      dict(cleanup=dict(complete=True, observed_echild=False))):
            self.assertFalse(owner_ok({**ok, **field}))

    def test_inventory(self):
        checks = json.loads((HERE / "chain.json").read_bytes())["worker_checks"]
        inventory(checks)
        key = next(iter(checks))
        for value in [1, False, "True"]:
            with self.assertRaises(ValueError):
                inventory({**checks, key: value})
        del checks[key]
        with self.assertRaises(ValueError):
            inventory(dict(checks, unrelated=True))

    def test_repeat_aliases(self):
        with self.assertRaisesRegex(ValueError, "three distinct"):
            compare([("one", "a"), ("two", "b"), ("three", "a")])
        with self.assertRaisesRegex(ValueError, "three distinct"):
            compare([("one", "a"), ("two", "b"), ("one", "c")])

    def test_stale_bytes(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            record = root / "report"
            record.write_bytes(b"first")
            source = LocalInputs(root)
            self.assertEqual(source.read("report"), b"first")
            record.write_bytes(b"other")
            with self.assertRaisesRegex(ValueError, "file changed"):
                source.check()


if __name__ == "__main__":
    unittest.main()
