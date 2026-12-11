"""Ordinary schema comparisons preserve the selected JSON wire semantics."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

from hepta import hia_agent_contract as contract
from hepta.hia_agent_store import AgentRejected
from tools.hia_agent_native_qualification import exhaustive_u8_workload


class SchemaLiteralComparisonTests(unittest.TestCase):
    def test_existing_256_case_workload_keeps_schema_result_without_literal_wire_calls(self):
        workload = exhaustive_u8_workload()
        original = deepcopy(workload)
        self.assertEqual(len(workload["cases"]), 256)
        Draft202012Validator(contract.WORKLOAD_SCHEMA).validate(workload)
        with patch.object(contract, "wire", wraps=contract.wire) as wire:
            contract.validate(workload, contract.WORKLOAD_SCHEMA, "workload")
        self.assertEqual(wire.call_count, 0)
        self.assertEqual(workload, original)

    def test_short_ascii_literals_match_selected_wire_equality(self):
        literals = ("", "returned", "trapped", 'a"b', "a\\b", "\n\t\r",
                    "\0", "".join(chr(value) for value in range(128)), "x" * 256)
        for left in literals:
            for right in literals:
                with self.subTest(left=left, right=right):
                    expected = contract.wire(left) == contract.wire(right)
                    with patch.object(contract, "wire", wraps=contract.wire) as wire:
                        self.assertEqual(contract._schema_literal_equal(left, right), expected)
                    self.assertEqual(wire.call_count, 0)

    def test_const_and_enum_keep_acceptance_and_rejection(self):
        with patch.object(contract, "wire", wraps=contract.wire) as wire:
            contract.validate("returned", {"const": "returned"})
            contract.validate("artifact_bytes", {"enum": ["latency_ns", "artifact_bytes"]})
            with self.assertRaisesRegex(AgentRejected, "constant differs"):
                contract.validate("trapped", {"const": "returned"})
            with self.assertRaisesRegex(AgentRejected, "not in the declared choices"):
                contract.validate("unknown", {"enum": ["latency_ns", "artifact_bytes"]})
        self.assertEqual(wire.call_count, 0)

    def test_tagged_union_still_reports_the_matching_branch_field(self):
        schema = {"oneOf": [
            contract.obj({"kind": {"const": "scalar"}, "count": {"type": "integer"}}),
            contract.obj({"kind": {"const": "text"}, "text": {"type": "string"}}),
        ]}
        contract.validate({"kind": "scalar", "count": 1}, schema)
        contract.validate({"kind": "text", "text": "ordinary"}, schema)
        with patch.object(contract, "wire", wraps=contract.wire) as wire:
            with self.assertRaisesRegex(AgentRejected, "missing fields count"):
                contract.validate({"kind": "scalar"}, schema)
        self.assertEqual(wire.call_count, 0)

    def test_other_ordinary_values_keep_selected_wire_comparison(self):
        pairs = (("中文", "中文"), ("café", "cafe"), ("x" * 257, "x" * 257),
                 ("x" * 257, "x" * 256), (None, None), (True, 1), (1, 1.0),
                 (1.0, 1.0), (["returned"], ["returned"]),
                 ({"status": "returned"}, {"status": "returned"}))
        for left, right in pairs:
            with self.subTest(left=left, right=right):
                expected = contract.wire(left) == contract.wire(right)
                with patch.object(contract, "wire", wraps=contract.wire) as wire:
                    self.assertEqual(contract._schema_literal_equal(left, right), expected)
                self.assertEqual(wire.call_args_list, [unittest.mock.call(left), unittest.mock.call(right)])

    def test_string_subclasses_keep_wire_admission(self):
        class NamedString(str):
            pass

        value = NamedString("returned")
        with patch.object(contract, "wire", wraps=contract.wire) as wire:
            with self.assertRaises(ValueError):
                contract.validate(value, {"const": "returned"})
        wire.assert_called_once_with(value)


if __name__ == "__main__":
    unittest.main()
