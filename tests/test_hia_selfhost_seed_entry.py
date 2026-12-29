"""Seed entry request, allocation and first scanner checks. No compiler entry call."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import test_hia_safe_core_compiler as previous
from tools import qualify_hia_selfhost_seed_entry as seed


class SeedEntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = previous.ActualCompilerTests
        fixture.setUpClass()
        cls.checked, cls.obj, cls.image = fixture.program, fixture.obj, fixture.final
        cls.driver = (seed.ROOT / seed.DRIVER).read_bytes()
        cls.child = (seed.ROOT / seed.CHILD).read_bytes()

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.q = seed.caller.Queries(self.base / "queries")

    def request(self, rebuild=False):
        return seed.caller_request(self.base / "caller", self.image, rebuild=rebuild)

    def test_original_seed_and_intercepted_request(self):
        request = self.request(rebuild=True)
        shape = seed.verify(self.checked, self.obj, self.image, request, self.q)
        self.assertEqual(len(self.q.results), 17)
        self.assertTrue(all(q["replay"] == q["result"] for q in self.q.results.values()))
        self.assertEqual(self.q.results["nonzero_arity_survives_prefix"]["result"], "sat")
        self.assertEqual(request["workspace_sha256"], seed.digest(bytes(1048576)))
        self.assertEqual(request["source_bytes"], 468872)
        self.assertEqual(len(shape["core_rejection_blocks"]), 8)
        self.assertEqual(shape["output_count_block"], "b65")
        self.assertEqual((self.base / "caller/B0.so").read_bytes(), self.image)
        self.assertFalse((self.base / "caller/B1.output.bin").exists())

    def test_supplied_path_without_encoder_or_subprocess(self):
        with patch("subprocess.run", side_effect=AssertionError("unexpected subprocess")):
            self.assertFalse(self.request()["seed_rebuilt"])

    def test_changed_b1_fill(self):
        edited = self.driver.replace(b'0x5a if label == "B3" else 0', b'0x5a if label == "B3" else 1')
        with self.assertRaisesRegex(ValueError, "different first bootstrap"):
            seed.reviewed(edited, self.child)

    def test_child_uses_output_in_workspace_slot(self):
        edited = self.child.replace(b"capacity, workspace, workspace_size)", b"capacity, output, workspace_size)")
        with self.assertRaisesRegex(ValueError, "different child allocation"):
            seed.reviewed(self.driver, edited)

    def test_child_changes_default_fill(self):
        edited = self.child.replace(b'get("workspace_fill", 0)', b'get("workspace_fill", 1)')
        with self.assertRaisesRegex(ValueError, "different child allocation"):
            seed.reviewed(self.driver, edited)

    def test_child_changed_elsewhere(self):
        with self.assertRaisesRegex(ValueError, "unreviewed caller"):
            seed.reviewed(self.driver, self.child + b"\n")

    def test_different_seed_identity(self):
        with self.assertRaisesRegex(ValueError, "seed identity"):
            seed.caller_request(self.base / "bad", self.image[:-1], rebuild=False)

    def test_wrong_profile(self):
        request = dict(self.request(), workspace_fill=90)
        with self.assertRaisesRegex(ValueError, "unsupported B1 entry"):
            seed.verify(self.checked, self.obj, self.image, request, self.q)

    def test_rejection_is_not_a_byte_count(self):
        doc = self.checked.as_dict()
        block = next(b for b in doc["functions"][0]["blocks"] if b["id"] == "b33")
        value, = [o for o in block["ops"] if o["op"] == "const"]
        value["attrs"]["value"] = 16
        request = self.request()
        with patch.object(type(self.checked), "as_dict", return_value=doc), \
             self.assertRaisesRegex(ValueError, "seed_b33_result returned sat"):
            seed.verify(self.checked, self.obj, self.image, request, self.q)
