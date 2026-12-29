"""Offline refusal controls for the d458514 split observer generator."""

import argparse
import json
from pathlib import Path
import runpy
import tempfile
import unittest


API = runpy.run_path(str(Path(__file__).resolve().with_name("prepare.py")))


class SplitControls(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name).resolve()
        self.prior, self.left, self.right = (self.path / name for name in ("prior", "left", "right"))
        for p in (self.prior, self.left, self.right):
            p.mkdir(mode=0o700)
        paths = sorted(set(json.loads((ROOT / "docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json").read_bytes())
                           ["author_closure"]["roles"].values()))
        # These synthetic keys test source scheduling only. There are no accepted
        # child receipts here, and the generated program is never launched.
        self.keys = paths
        self.input = dict(status="HOLD", services_executed=0, driver_sha256=API["BUILDER"],
                          head=API["HEAD"], tree=API["TREE"], receipts=dict.fromkeys(paths[:30]),
                          failures=dict.fromkeys(paths[30:]))

    def issue(self, expected=None):
        data = json.dumps(self.input).encode()
        (self.prior / "build.json").write_bytes(data)
        return API["generate"](ROOT, self.prior, expected or API["digest"](data), [self.left, self.right])

    def test_scheduler_only(self):
        names = self.issue()
        script = names["split-builder.py"]
        old = (ROOT / "experiments/hia_mcp_native_rebuild/build.py").read_bytes()
        start, end = old.split(API["TOKEN"].encode())
        self.assertTrue(script.startswith(start) and script.endswith(end))
        self.assertIn(b"==30 and len(before['failures'])==32", script)
        self.assertIn(API["digest"](script).encode(), names["current-readmit.py"])
        self.assertEqual(list(self.left.iterdir()) + list(self.right.iterdir()), [])

    def test_receipt_pin(self):
        with self.assertRaises(ValueError):
            self.issue("0" * 64)

    def test_stale_or_changed_original(self):
        for key, changed in (("head", API["ORIGINAL"]), ("tree", API["ORIGINAL_TREE"]),
                             ("status", "PASSED"), ("services_executed", 1), ("driver_sha256", "0" * 64)):
            saved = self.input[key]
            self.input[key] = changed
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.issue()
            self.input[key] = saved

    def test_overlap_or_missing_source(self):
        self.input["failures"][self.keys[0]] = None
        with self.assertRaises(ValueError):
            self.issue()
        del self.input["failures"][self.keys[0]], self.input["receipts"][self.keys[0]]
        with self.assertRaises(ValueError):
            self.issue()

    def test_directory_separation(self):
        for folders in ([self.left, self.left], [self.path, self.left], [self.left, Path("relative")]):
            with self.assertRaises(ValueError):
                API["separated"](folders)
        (self.left / "occupied").touch()
        with self.assertRaises(ValueError):
            self.issue()

    def test_historical_admission_refused(self):
        prior = ROOT / "docs/evidence/hia-native-f94386a/package.json"
        builder = ROOT / "experiments/hia_mcp_native_rebuild/build.py"
        with self.assertRaisesRegex(ValueError, "re-admission differs"):
            API["discovery"](ROOT, prior, API["digest"](prior.read_bytes()), builder, API["BUILDER"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--root", type=Path, required=True)
    ROOT = cli.parse_args().root.resolve(strict=True)
    API["source"](ROOT)
    unittest.main(argv=["test_prepare.py"], verbosity=2)
