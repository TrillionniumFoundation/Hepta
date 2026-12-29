"""Change the decoded records to exercise the checker beyond whole-file digests."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify import audit, HERE


class ReleaseRecheck(unittest.TestCase):
    def test_reject_inconsistent_reports(self):
        name = "d133a71-builder.json"
        source = json.loads((HERE / name).read_bytes())["report"]
        audit(name, source)
        for fields, bad in [
            (("stages", 1, "borrowed", 0, "fresh_solver_replays"), 49),
            (("stages", 1, "borrowed", 1, "released_lease_rejected"), None),
            (("stages", 1, "borrowed", 0, "target_buffer_sha256"), "0" * 64),
            (("stages", 1, "borrowed", 1, "restored", "epoch"), "1"),
            (("stages", 1, "borrowed"), []),
            (("stages", 2, "cases", 0, "native_image_sha256"), "1" * 64),
            (("stages", 1, "cases", 1, "complete"), False),
            (("native_release_calls", 5, "returncode"), 0),
            (("native_release_calls", 8, "kernel_seals"), 7),
            (("native_release_calls", 9, "receipt", "sequence"), 2),
            (("native_release_calls", 16, "expected_exit"), 0),
            (("build_records", "encoder", "python_compiler_children_started"), 1),
            (("build_records", "selector", "source_builder_manifest_sha256"), "2" * 64),
            (("worker_calls",), 126),
            (("system_default_changed",), True),
        ]:
            report = deepcopy(source)
            target = report
            for field in fields[:-1]:
                target = target[field]
            target[fields[-1]] = bad
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                audit(name, report)


if __name__ == "__main__":
    unittest.main()
