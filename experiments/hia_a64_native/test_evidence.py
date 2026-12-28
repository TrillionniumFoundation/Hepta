"""Falsification checks over both retained native Android trials."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first, cls.second = audit.retained()

    def mutation(self, keys, value):
        changed = deepcopy(self.first)
        record = changed
        for k in keys[:-1]:
            record = record[k]
        self.assertNotEqual(record[keys[-1]], value)
        record[keys[-1]] = value
        with self.assertRaises(ValueError):
            audit.verify(changed)

    def test_boot_and_sources(self):
        for path, value in (
            (("files", "native"), "1"*64),
            (("files", "runtime.o"), "1"*64),
            (("sources", "native.hepta"), "1"*64),
            (("host_process_requests", "adb"), 1),
            (("images", "generation3", "text_sha256"), "1"*64),
            (("images", "restored", "executable_sha256"), "1"*64),
            (("images", "agent_response_schema", "rx_bytes"), 0),
            (("images", "mcp_input_diagnostic", "rw_bytes"), 1),
            (("images", "mcp_sdk_request", "entry_offset"), 0),
            (("phases", 4, "edited"), False),
            (("phases", 3, "tool"), "kit"),
            (("phases", 9, "sources", "mcp_service_session"), "1"*64),
            (("workload", "target"), "Android arm64"),
        ):
            with self.subTest(path=path):
                self.mutation(path, value)

    def test_responses(self):
        for path, value in (
            (("cleanup_confirmed",), False),
            (("pin_rechecked",), False),
            (("runs", 0, "rows", 0, "rc"), 0),
            (("runs", 2, "rows", 2, "output_sha256"), "0"*64),
            (("runs", 3, "rows", 3, "output_sha256"), "1"*64),
            (("runs", 11, "rows", 0, "output_sha256"), "1"*64),
            (("runs", 17, "rows", 0, "rc"), 0),
            (("runs", 25, "rows", -1, "output_sha256"), "1"*64),
            (("runs", 27, "status"), 1),
            (("runs", 29, "loaded_after"), "1"*64),
            (("runs", 34, "rows", 1, "rc"), 0),
            (("runs", 35, "rows", 3, "elapsed_ns"), -1),
            (("runs", 45, "rows", 0, "input_sha256"), "1"*64),
            (("runs", 46, "loaded_before"), "1"*64),
            (("runs", 48, "loaded_after"), "1"*64),
            (("runs", -1, "rows", -1, "output_sha256"), "1"*64),
        ):
            with self.subTest(path=path):
                self.mutation(("device", *path), value)

    def test_trace(self):
        observed = audit.load("trace.json", audit.TRACE)
        observed["counts"]["clang"] = 1
        with self.assertRaises(ValueError):
            audit.host(self.first, observed)

    def test_lossless_timing_replay(self):
        base = self.first
        with self.assertRaises(ValueError):
            audit.recover(base, audit.delta(base))
        update = audit.delta(self.second)
        self.assertEqual(audit.pin(audit.canonical(audit.recover(base, update))), audit.FULL_SECOND)
        update[0][1][0] = 0
        with self.assertRaises(ValueError):
            audit.recover(base, update)
        with self.assertRaises(ValueError):
            audit.recover(base, audit.delta(self.second)[:-1])


if __name__ == "__main__":
    unittest.main()
