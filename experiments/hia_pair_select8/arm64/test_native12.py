"""Rejection controls and receipt consistency. No Linux encoder is executed."""
from copy import deepcopy
import json
from pathlib import Path
from subprocess import CompletedProcess
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native12 as n


def child(out, code=0, err=b""):
    return CompletedProcess([], code, out, err)


class NativeArmTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior, cls.source, cls.ref, _ = n._fixtures()
        cls.base = (n.cold.ROOT / n.cold.BASE).read_bytes()
        cls.key = "0200"
        cls.prev = cls.prior["subjects"][cls.key]
        cls.code = bytes.fromhex(cls.ref["lt:0"])

    def test_receipt_matches_every_original_subject(self):
        receipt = json.loads((HERE / "native12-195.json").read_bytes())
        self.assertEqual(receipt["status"], "PASS")
        self.assertEqual(receipt["prior_matrix_sha256"], n.MATRIX_SHA)
        self.assertEqual(receipt["script_sha256"], n.digest(Path(n.__file__).read_bytes()))
        self.assertEqual(receipt["cold_helper_sha256"], n.digest(Path(n.cold.__file__).read_bytes()))
        self.assertEqual(receipt["encoder_source_sha256"], n.digest(self.source))
        self.assertEqual(receipt["encoder_elf_sha256"], n.ELF_SHA)
        self.assertEqual(receipt["refused"], [bad.hex() for bad in n.cold.INVALID])
        self.assertEqual(receipt["sealed_encoder_execs"], 20)
        self.assertIs(receipt["encoder_core_vm_used"], False)
        self.assertEqual(receipt["libraries_relinked"], 0)
        self.assertEqual(receipt["hardware_target_executions"], 0)
        self.assertEqual(receipt["subjects"].keys(), n.KEYS)
        for key, row in receipt["subjects"].items():
            old = self.prior["subjects"][key]
            self.assertEqual(row["core_sha256"], old["x64"]["core_sha256"])
            self.assertEqual(row["assembly_sha256"], old["x64"]["source_sha256"])
            self.assertEqual(row["text"], old["a64_text"])
            self.assertEqual(row["objects"], {k: d["object"] for k, d in old["arm_targets"].items()})
        expected = sorted([c["core"], c["arm"], c["different_output"]] for c in self.prior["matrix"])
        self.assertEqual(receipt["matrix"]["classification_sha256"], n.cold._json_sha(expected))

    def test_unreviewed_images_are_refused_before_execution(self):
        with patch.object(n.cold, "execute") as execute:
            with self.assertRaisesRegex(ValueError, "B3"):
                n._build(None, bytes(628108), None, self.source, 0)
            with self.assertRaisesRegex(ValueError, "encoder ELF"):
                n._emit(None, bytes(2475), bytes(2), self.ref, self.prior)
            execute.assert_not_called()

    def test_observer_frame_and_pin(self):
        header = b"HIAOBR02" + n.struct.pack("<QQ", 2475, 0)
        start = len(header) + len(self.source)
        raw = header + self.source + bytes(2475) + b"\xa5" * (n.cold.LIMIT - 2475) + bytes(n.cold.LIMIT)
        for pos, why in ((0, "observer"), (8, "extent"), (24, "observer"),
                         (start, "encoder ELF"), (start + 2475, "extent")):
            buf = bytearray(raw)
            buf[pos] ^= 1
            with self.subTest(pos), self.assertRaisesRegex(ValueError, why):
                n._image(child(bytes(buf)), self.source)
        for result in (child(raw, 1), child(raw, err=b"x"), child(raw[:-1]), child(raw + b"x")):
            with self.assertRaisesRegex(ValueError, "observer"):
                n._image(result, self.source)

    def test_swapped_descriptors_or_sources(self):
        request = bytes.fromhex(self.key)
        old = self.prev["x64"]
        core, actual = n._request(self.base, request, old)
        self.assertEqual((core.sha256, actual), (old["core_sha256"], request))
        for field, value in (("reverse", 0), ("relation", "gt"), ("source_sha256", "a"),
                             ("core_sha256", "a"), ("input_sha256", "b")):
            with self.subTest(field), self.assertRaisesRegex(ValueError, "descriptor"):
                n._request(self.base, request, {**old, field: value})
        with self.assertRaisesRegex(ValueError, "descriptor"):
            n._request(self.base, bytes.fromhex("0201"), old)

    def test_all_single_bit_alterations_and_same_function_substitution(self):
        # Le and lt with this operand order both implement min. The bytes must still differ.
        self.assertNotEqual(self.ref["le:0"], self.ref["lt:0"])
        with patch.object(n.cold, "_pin"), patch.object(n.cold, "execute") as execute:
            for i in range(96):
                raw = bytearray(self.code)
                raw[i // 8] ^= 1 << (i % 8)
                execute.return_value = child(bytes(raw))
                with self.subTest(i), self.assertRaisesRegex(ValueError, "encoding"):
                    n._emit(None, None, bytes.fromhex(self.key), self.ref, self.prior)
            for case in (child(bytes.fromhex(self.ref["le:0"])), child(self.code, 1),
                         child(self.code, err=b"x"), child(self.code + b"x"), child(self.code[:-1])):
                execute.return_value = case
                with self.assertRaisesRegex(ValueError, "encoding"):
                    n._emit(None, None, bytes.fromhex(self.key), self.ref, self.prior)

    def test_reference_and_matrix_are_separate_constraints(self):
        wrong = deepcopy(self.prior)
        wrong["subjects"][self.key]["a64_text"] = self.ref["le:0"]
        with patch.object(n.cold, "_pin"), patch.object(n.cold, "execute", return_value=child(self.code)):
            for ref, prior in ((self.ref, wrong), ({**self.ref, "lt:0": self.ref["le:0"]}, self.prior)):
                with self.assertRaisesRegex(ValueError, "encoding"):
                    n._emit(None, None, bytes.fromhex(self.key), ref, prior)

    def test_malformed_response_and_unlisted_requests(self):
        with patch.object(n.cold, "_pin"), patch.object(n.cold, "execute") as execute:
            for request in (bytearray(2), b"x" * 4, b"\xff\x11"):
                with self.assertRaisesRegex(ValueError, "unlisted"):
                    n._emit(None, None, request, self.ref, self.prior)
            execute.assert_not_called()
            for response in (child(b"", 0), child(b"x", 2), child(b"", 2, b"x")):
                execute.return_value = response
                with self.assertRaisesRegex(ValueError, "malformed"):
                    n._emit(None, None, b"", self.ref, self.prior)

    def test_object_platform_and_identity(self):
        originals = self.prev["arm_targets"]
        self.assertEqual(set(n._objects(self.code, originals)), set(n.TARGETS))
        for target in originals:
            changed = deepcopy(originals)
            changed[target]["object"] = "0" * 64
            with self.subTest(target), self.assertRaisesRegex(ValueError, "object disagrees"):
                n._objects(self.code, changed)
            del changed[target]
            with self.assertRaisesRegex(ValueError, "inventory"):
                n._objects(self.code, changed)


if __name__ == "__main__":
    unittest.main()
