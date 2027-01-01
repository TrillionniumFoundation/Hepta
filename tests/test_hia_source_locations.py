"""Independent, source-byte-labelled cases for the optional location projection."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import diagnose_assembly
from tools.hia_source_locations import locate_assembly


FIXTURE = Path(__file__).parent / "fixtures/hia_source_locations/cases.json"
CASES = json.loads(FIXTURE.read_bytes())["cases"]
COORDINATES = ("line", "column", "start_byte", "end_byte")


def coordinates(span):
    return tuple(span[key] for key in COORDINATES)


def projection(source):
    raw = source.encode("utf-8")
    return locate_assembly(raw, expected_sha256=sha256(raw).hexdigest())


class SourceLocationTests(unittest.TestCase):
    def test_independent_local_edit_positions(self):
        target = [case for case in CASES if not case["id"].startswith("A")]
        self.assertEqual(Counter(case["id"][0] for case in target), {"D": 8, "U": 8, "T": 8})
        for case in target:
            with self.subTest(case=case["id"]):
                result = projection(case["source"])
                self.assertEqual(result["status"], "located")
                expected, = case["labels"]["primary"]
                self.assertEqual(coordinates(result["primary"]), coordinates(expected))
                related = [coordinates(span) for span in result["related"]]
                for first in case["labels"].get("earlier", []):
                    self.assertIn(coordinates(first), related)

    def test_ambiguous_and_cross_scope_errors_do_not_misidentify_a_site(self):
        target = [case for case in CASES if case["id"].startswith("A")]
        self.assertEqual(len(target), 12)
        for case in target:
            with self.subTest(case=case["id"]):
                result = projection(case["source"])
                proposed = result["primary"]
                if case["id"] in {"A01", "A12"}:
                    # With two independent indistinguishable violations, the
                    # unscoped old message cannot designate a sole culprit.
                    self.assertEqual(result["status"], "unknown")
                    self.assertIsNone(proposed)
                if proposed is None:
                    self.assertEqual(result["status"], "unknown")
                else:
                    self.assertEqual(result["status"], "located")
                    allowed = [coordinates(span) for span in case["labels"]["allow"]]
                    self.assertIn(coordinates(proposed), allowed)

    def assert_bound_span(self, source, span):
        start, end = span["byte_start"], span["byte_end"]
        self.assertGreaterEqual(start, 0)
        self.assertLess(start, end)
        self.assertLessEqual(end, len(source))
        for offset, line_key, column_key in (
                (start, "line", "column"), (end, "end_line", "end_column")):
            self.assertEqual(span[line_key], source.count(b"\n", 0, offset) + 1)
            line_start = source.rfind(b"\n", 0, offset) + 1
            self.assertEqual(span[column_key],
                             len(source[line_start:offset].decode("utf-8")) + 1)

    def test_core_diagnostics_and_corrected_inputs_remain_unchanged(self):
        for case in CASES:
            with self.subTest(case=case["id"]):
                source = case["source"].encode()
                current = diagnose_assembly(source)
                diagnostic = current["diagnostic"]
                self.assertFalse(current["accepted"])
                self.assertEqual(diagnostic["code"], case["v1_code"])
                self.assertEqual(diagnostic["phase"], "core_verification")
                self.assertEqual(diagnostic["source_sha256"], sha256(source).hexdigest())
                self.assertEqual(diagnostic["source_bytes"], len(source))
                self.assertEqual(diagnostic["line"], diagnostic["span"]["line"])
                self.assertEqual(diagnostic["column"], diagnostic["span"]["column"])
                self.assert_bound_span(source, diagnostic["span"])
                for span in diagnostic["related"]:
                    self.assert_bound_span(source, span)
                self.assertEqual(projection(case["source"])["diagnostic"], diagnostic)
                corrected = diagnose_assembly(case["corrected"].encode())
                self.assertTrue(corrected["accepted"])
                good = projection(case["corrected"])
                self.assertEqual(good["status"], "accepted")
                self.assertIsNone(good["primary"])
                self.assertFalse(good["related"])

    def test_checker_context_survives_an_ambiguous_advisory_projection(self):
        for case in CASES:
            if case["id"] not in {"A01", "A12"}:
                continue
            with self.subTest(case=case["id"]):
                result = projection(case["source"])
                self.assertEqual(result["status"], "unknown")
                self.assertIsNone(result["primary"])
                diagnostic = result["diagnostic"]
                self.assertEqual(diagnostic["line"], case["labels"]["allow"][0]["line"])
                self.assertTrue(diagnostic["span"]["path"].startswith("/functions/0/"))
                self.assert_bound_span(case["source"].encode(), diagnostic["span"])

    def test_changed_source_bytes_invalidate_positions(self):
        case = next(case for case in CASES if case["id"] == "D6")
        original = case["source"].encode()
        original_sha = sha256(original).hexdigest()
        variants = (original.replace(b"\r\n", b"\n"), original + b"\n", case["corrected"].encode())
        for changed in variants:
            with self.subTest(sha=sha256(changed).hexdigest()):
                self.assertNotEqual(sha256(changed).hexdigest(), original_sha)
                result = locate_assembly(changed, expected_sha256=original_sha)
                self.assertEqual(result["status"], "stale")
                self.assertIsNone(result["primary"])
                self.assertFalse(result["related"])


if __name__ == "__main__":
    unittest.main()
