"""Source controls for the explicit rebuilt reference; no protocol run here."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from tools import qualify_hia_mcp_service_protocol_source_reference as selected

ROOT = Path(__file__).resolve().parents[1]


class SourceReferenceProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = selected.checked_originals(ROOT)
        cls.projected = selected.select_sources(cls.originals)

    def test_historical_sources_and_two_corpora_remain_exact(self):
        self.assertEqual(selected.checked_originals(ROOT), self.originals)
        for path in (selected.CASES, selected.STREAM):
            self.assertEqual(self.projected[path], self.originals[path])
        self.assertEqual(len(json.loads(self.projected[selected.CASES])), 1050)
        self.assertFalse(selected.PROFILE["historical_binary_identity"])

    def test_complete_qualifier_has_only_two_identity_and_one_scope_edits(self):
        restored = self.projected[selected.QUALIFIER]
        restored = restored.replace(selected.PROFILE["reference_sha256"].encode(),
                                    selected.PROFILE["historical_reference_sha256"].encode())
        restored = restored.replace(sha256(self.projected[selected.PROFILES]).hexdigest().encode(),
                                    selected.ORIGINALS[selected.PROFILES].encode())
        restored = restored.replace(b"HIA_MCP_SERVICE_PROTOCOL_SOURCE_REFERENCE_V1",
                                    b"HIA_MCP_SERVICE_PROTOCOL_V1")
        self.assertEqual(restored, self.originals[selected.QUALIFIER])
        # Exact source equality includes all comparisons, timeouts, and workers.
        self.assertEqual(ast.dump(ast.parse(restored)),
                         ast.dump(ast.parse(self.originals[selected.QUALIFIER])))

    def test_independent_reader_only_changes_its_report_scope(self):
        restored = self.projected[selected.READER].replace(
            b"hepta.hia.mcp-protocol-source-reference-independent-readback.v1",
            b"hepta.hia.mcp-protocol-independent-readback.v1")
        self.assertEqual(restored, self.originals[selected.READER])

    def test_frozen_expected_wire_values_do_not_change(self):
        original = json.loads(self.originals[selected.PROFILES])
        projected = json.loads(self.projected[selected.PROFILES])
        self.assertEqual(projected.pop("reference_runtime_sha256"),
                         selected.PROFILE["reference_sha256"])
        self.assertEqual(original.pop("reference_runtime_sha256"),
                         selected.PROFILE["historical_reference_sha256"])
        self.assertEqual(projected, original)

    def test_complete_original_corpus_still_has_1146_cases(self):
        gate = {"__name__": "frozen_protocol_gate_source_control",
                "__file__": str(ROOT / selected.QUALIFIER)}
        stream = {"__name__": "frozen_stream_source_control"}
        exec(compile(self.originals[selected.QUALIFIER], str(ROOT / selected.QUALIFIER), "exec"), gate)
        exec(compile(self.originals[selected.STREAM], str(ROOT / selected.STREAM), "exec"), stream)
        count = (1050 + sum(1 for _ in gate["framing_cases"]())
                 + sum(1 for _ in gate["control_cases"]())
                 + sum(1 for _ in stream["cases"]()))
        self.assertEqual(count, 1146)

    def test_modified_comparison_fixture_and_corpus_each_refuse(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name, raw in self.originals.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            for name in (selected.QUALIFIER, selected.PROFILES, selected.CASES, selected.STREAM):
                with self.subTest(name=name):
                    target = root / name
                    target.write_bytes(self.originals[name] + b"\n")
                    with self.assertRaisesRegex(ValueError, "original source or fixture changed"):
                        selected.checked_originals(root)
                    target.write_bytes(self.originals[name])

    def test_unknown_reference_bytes_are_not_an_admitted_successor(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "other-runtime"
            path.write_bytes(b"unqualified reference")
            with self.assertRaisesRegex(ValueError, "reference bytes differ"):
                selected.admit_reference(path)

    def test_missing_or_ambiguous_source_edit_is_refused(self):
        for original, before, after in [(b"a", b"b", b"c"),
                                        (b"aa", b"a", b"b"),
                                        (b"ab", b"a", b"b")]:
            with self.subTest(original=original):
                with self.assertRaisesRegex(ValueError, "nonunique"):
                    selected.exact_edits(original, [(before, after)])

    def test_child_is_fresh_and_uses_the_selected_qualified_source(self):
        root = Path("/explicit-selection")
        command = selected.child_command(root, selected.READER, ["--evidence", "/evidence"])
        self.assertEqual(command[1:4], ["-I", "-B", "-c"])
        self.assertEqual(command[5:], [str(root), str(root / selected.READER),
                                       "--evidence", "/evidence"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
