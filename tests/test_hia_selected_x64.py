"""Source/ELF checks for the selected arithmetic proof. Run the Lean gate separately."""
from __future__ import annotations

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from tools import qualify_hia_selected_x64 as x64

AVAILABLE = (platform.system() == "Linux" and platform.machine() in {"x86_64", "amd64"}
             and shutil.which("ld") and importlib.util.find_spec("z3") is not None)


class CertificateControls(unittest.TestCase):
    def test_model_is_pinned_before_inclusion(self):
        model = x64.proof_model()
        self.assertIn("theorem bytes_refine_named ", model)
        with patch.object(x64, "read", return_value=(model + "\n").encode()):
            with self.assertRaisesRegex(ValueError, "unreviewed x64 model"):
                x64.proof_model()

    def test_bounded_immutable_body_becomes_decimal_data(self):
        for value in (b"", b"x" * 1025, bytearray([1]), memoryview(b"x")):
            with self.subTest(typ=type(value)), self.assertRaisesRegex(ValueError, "body extent"):
                x64.certificate(b"", "", value)
        body = bytes(range(256))
        data = x64.certificate(b"source\n", x64.proof_model(), body).decode()
        self.assertIn("def linkedBody : Bytes := " + str(list(body)) + "\n", data)
        for name in x64.THEOREMS:
            self.assertEqual(data.count("#print axioms " + name + "\n"), 1)

    def test_original_named_sources_and_projection_remain_required(self):
        models, names = x64.named.proof_sources()
        self.assertEqual(len(names), 28)
        raw = x64.named.SELECTED.read_bytes()
        doc = json.loads(raw)
        doc["functions"][0]["blocks"][0]["ops"][0]["op"] = "int.mul.wrap"
        with tempfile.TemporaryDirectory() as path:
            with self.assertRaisesRegex(ValueError, "unsupported operation"):
                x64.build_subject(json.dumps(doc).encode(), Path(path), models)
            self.assertFalse(list(Path(path).iterdir()))


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned z3-solver are required")
class LinkedBodyControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        doc = json.loads(x64.named.SELECTED.read_bytes())
        # An interior C3 byte in a MOVABS immediate is data, never a RET boundary.
        doc["functions"][0]["blocks"][0]["ops"][1]["attrs"]["value"] = 0xff01c302
        models, _ = x64.named.proof_sources()
        cls.files = x64.build_subject(json.dumps(doc).encode(), Path(temporary.name), models)
        cls.proof = json.loads(cls.files["validation.json"])

    def extract(self, proof):
        return x64.linked_body(self.files["candidate.o"], self.files["candidate.so"],
                               self.proof["function"], proof)

    def test_body_is_exact_final_image_region_with_embedded_c3(self):
        body = self.extract(self.proof)
        binding = self.proof["image_binding"]
        offset = binding["linked_text_file_offset"]
        self.assertEqual(body, self.files["candidate.so"][offset:offset + len(body)])
        self.assertIn(b"\x02\xc3\x01\xff", body)
        self.assertTrue(body.endswith(b"\xc9\xc3"))
        self.assertEqual(len(body) + 7, binding["entry_offset"])
        self.assertEqual([row["result"] for row in self.proof["obligations"]],
                         ["sat", "unsat", "unsat", "unsat", "unsat"])

    def test_every_solver_obligation_and_image_identity_are_required(self):
        for i in range(len(self.proof["obligations"])):
            partial = deepcopy(self.proof)
            del partial["obligations"][i]
            with self.subTest(index=i), self.assertRaisesRegex(ValueError, "incomplete"):
                self.extract(partial)
        wrong = deepcopy(self.proof)
        wrong["image_binding"]["entry_offset"] += 1
        with self.assertRaisesRegex(ValueError, "SMT image binding differs"):
            self.extract(wrong)


if __name__ == "__main__":
    unittest.main()
