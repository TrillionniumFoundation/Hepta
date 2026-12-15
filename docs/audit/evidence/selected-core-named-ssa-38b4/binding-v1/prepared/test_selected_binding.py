"""Small source/data controls; no Core evaluation or native execution."""
from pathlib import Path
import copy
import json
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from selected_binding import BindingRejected, decode_projection

RAW = Path(__file__).resolve().parent / "source/formal/selected_u32_bias.core.hepta"

class SelectedBindingDataControls(unittest.TestCase):
    def test_real_source_names_and_distinct_operands(self):
        document, actual = decode_projection(RAW.read_bytes())
        self.assertEqual(actual, {
            "first": "left", "second": "right", "result": "restored",
            "code": [
                {"output": "sum", "operation": "add", "left": "left", "right": "right"},
                {"output": "bias", "operation": "literal", "value": 17},
                {"output": "biased", "operation": "add", "left": "sum", "right": "bias"},
                {"output": "restored", "operation": "sub", "left": "biased", "right": "bias"},
            ]})
        self.assertEqual(document["functions"][0]["name"], "add_with_cancelled_bias")

    def test_duplicate_source_key_is_rejected_before_projection(self):
        raw = RAW.read_bytes()
        repeated = raw.replace(b'"schema": "hepta.hia.program.v6",',
                               b'"schema": "hepta.hia.program.v6", "schema": "hepta.hia.program.v6",', 1)
        self.assertNotEqual(repeated, raw)
        with self.assertRaisesRegex(BindingRejected, "duplicate JSON key"):
            decode_projection(repeated)

    def test_boolean_constant_does_not_become_integer_one(self):
        document = json.loads(RAW.read_bytes())
        document["functions"][0]["blocks"][0]["ops"][1]["attrs"]["value"] = True
        with self.assertRaisesRegex(BindingRejected, "u32 integer"):
            decode_projection(json.dumps(document).encode())

    def test_unsupported_attribute_is_not_silently_dropped(self):
        document = json.loads(RAW.read_bytes())
        document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["saturating"] = True
        with self.assertRaisesRegex(BindingRejected, "arithmetic attributes"):
            decode_projection(json.dumps(document).encode())

if __name__ == "__main__":
    unittest.main(verbosity=2)
