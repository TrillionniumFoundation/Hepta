"""Keep the original Evaluate wire author reproducible without a native image."""
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_evaluate_reference_wire import SOURCE, program


ROOT = Path(__file__).resolve().parents[1]


class EvaluateReferenceWireSourceTests(unittest.TestCase):
    def test_checked_in_source_matches_original_author_expression(self):
        self.assertEqual(
            SOURCE, Path("examples/hia_bootstrap/evaluate_reference_wire.hepta")
        )
        self.assertEqual(
            (ROOT / SOURCE).read_bytes(),
            render_assembly(document(program(), SOURCE.stem)).encode("utf-8"),
        )


if __name__ == "__main__":
    unittest.main()
