"""Strict historical-component projection; current A4 behavior has separate controls."""
from pathlib import Path
import unittest
from tools import hia_cold_archive_payload_readback as reader

ROOT = Path(__file__).resolve().parents[1]
F3 = "tests/fixtures/hia_cold_archive_validated_backref_original.py.txt"
F3_OID = "b68a8f9fca2a69b9e6ed68b082785dde0a71d298"
CURRENT_OID = "0c5b5e3f3da1130d899061bd3070be40bdf36930"
SOURCE_BYTES = None


def raw(path):
    if SOURCE_BYTES is not None:
        return SOURCE_BYTES[path]
    return reader.source_bytes(ROOT / path)


class ArchiveHistoricalComponentProjectionTests(unittest.TestCase):
    def test_whole_f3_author_is_preserved_and_current_inverse_is_exact(self):
        original, current = raw(F3), raw(reader.AUTHOR)
        self.assertEqual(reader.pin(original)["git_blob"], F3_OID)
        self.assertEqual(reader.pin(current)["git_blob"], CURRENT_OID)
        self.assertEqual(reader.component_author(original), original)
        self.assertEqual(reader.component_author(current), original)

    def test_unknown_or_changed_author_cannot_be_projected(self):
        current = raw(reader.AUTHOR)
        original = raw(F3)
        for changed in (current + b"\n", original + b"\n",
                        current.replace(b"if p == 24:", b"if p == 25:", 1),
                        current.replace(b"specialize_archive_validated_backref(", b"abs(", 1)):
            self.assertNotEqual(changed, current)
            self.assertNotEqual(changed, original)
            with self.subTest(pin=reader.pin(changed)), self.assertRaises(ValueError):
                reader.component_author(changed)

    def test_bound_inputs_retain_current_bytes_while_component_policy_matches_f3(self):
        from unittest.mock import patch
        names = set(reader.DEPENDENCIES) | {reader.ORIGINAL, reader.AUTHOR}
        complete = {path: raw(path) for path in names}
        def captured(path):
            return complete[path.relative_to(ROOT).as_posix()]
        with patch.object(reader, "source_bytes", side_effect=captured):
            actual, before, component = reader.bound_sources(ROOT)
        self.assertEqual(actual, complete)
        self.assertEqual(actual[reader.AUTHOR], raw(reader.AUTHOR))
        self.assertEqual(component, reader.policy_source(raw(F3), complete))
        relation = reader.source_relation(before, component)
        self.assertTrue(relation["scanner_whole_ast_inverse"])
        self.assertFalse(relation["native_execution_or_qualification"])


if __name__ == "__main__":
    unittest.main()
