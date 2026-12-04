"""Ordinary-file retention memory control; no package or native execution."""
from pathlib import Path
import gc
import json
import os
import sys
import tempfile
import time
import tracemalloc
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hia_kernel_package_profile as subject


class RetentionMemoryControl(unittest.TestCase):
    def test_retained_original_file_does_not_require_a_second_complete_copy(self):
        extent = 16 * 1024 * 1024
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ordinary-data"
            block = b"neutral ordinary data; no executable code\n"
            block = (block * (65536 // len(block) + 1))[:65536]
            with path.open("xb") as stream:
                for unused in range(extent // len(block)):
                    stream.write(block)
            os.chmod(path, 0o400)
            reader = subject._Physical()
            try:
                gc.collect()
                tracemalloc.start()
                raw = reader.capture(path, extent, time.monotonic_ns() + 5_000_000_000, retain=True)
                current, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                self.assertEqual(len(raw), extent)
                print(json.dumps({"ordinary_file_bytes": extent, "traced_peak_bytes": peak,
                                  "bound_bytes": extent * 3 // 2, "package_capability": False}, sort_keys=True))
                self.assertLessEqual(peak, extent * 3 // 2)
            finally:
                if tracemalloc.is_tracing():
                    tracemalloc.stop()
                reader.close()


if __name__ == "__main__":
    unittest.main()
