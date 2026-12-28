"""Fault injection into the retained arena receipts without a device."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit

ROLE = "mcp_job_bridge_process"


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first, cls.second = audit.retained()

    def test_mutations(self):
        for path, value in (
            (("room",), 1048576), (("sector",), 4096),
            (("host_process_requests", "adb"), 1),
            (("kit", "native"), "1"*64),
            (("sources", "arena.c"), "1"*64),
            (("device", "cleanup_confirmed"), False),
            (("device", "pin_rechecked"), False),
            (("device", "runs", 0, "rows", 2, "output_sha256"), "1"*64),
            (("device", "runs", 2, "rows", 1, "output_sha256"), "1"*64),
            (("device", "runs", 4, "status"), 1),
            (("device", "runs", 4, "loaded_after"), "1"*64),
            (("device", "runs", 8, "loaded_before"), "1"*64),
            (("device", "runs", 8, "rows", 0, "rc"), 6),
            (("device", "runs", 8, "rows", 1, "elapsed_ns"), -1),
            (("images", ROLE, "executable_sha256"), "1"*64),
            (("images", ROLE, "text_sha256"), "1"*64),
            (("records", ROLE, 0, "first_guard", 2), 0),
            (("records", ROLE, 0, "sectors"), [0, 4096]),
            (("records", ROLE, 0, "sectors"), [512, 512]),
            (("records", ROLE, 0, "sectors"), [512, 0]),
            (("records", ROLE, 0, "workspace_sha256"), "1"*64),
            (("records", ROLE, 0, "value"), 0),
        ):
            with self.subTest(path=path):
                doc = deepcopy(self.first)
                record = doc
                for part in path[:-1]:
                    record = record[part]
                self.assertNotEqual(record[path[-1]], value)
                record[path[-1]] = value
                with self.assertRaises(ValueError):
                    audit.verify(doc)

    def test_exact_second(self):
        replay = audit.recover(self.first, audit.delta(self.second))
        self.assertEqual(audit.pin(audit.canonical(replay)), audit.SECOND)
        with self.assertRaises(ValueError):
            audit.recover(self.first, audit.delta(self.first))


if __name__ == "__main__":
    unittest.main()
