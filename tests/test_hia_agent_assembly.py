"""The compact view must keep the actual Core, traps and resource checks."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from hepta import hia_agent_assembly as assembly
from hepta.hia_agent_assembly import (
    HIAAssemblyRejected, MAX_LINE_BYTES, MAX_SOURCE_BYTES,
    assemble_program, diagnose_assembly, render_assembly,
)
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_llvm import emit_program_llvm
from hepta.hia_program_runtime import HIAProgramTrap, execute_program
from hepta.hia_program_tools import HIAEditRejected, decode_json
from tests.test_hia_program import arithmetic, joined_loan_program, resource_program


ROOT = Path(__file__).resolve().parents[1]
SOURCE = """hia-asm.v1 hepta.hia.program.v6 sums
exports(total)
fn total(a:u32,b:u32) -> (u64) effects() entry(entry)
block entry(a:u32,b:u32)
  a64:u64 = int.cast(a) {"mode":"wrap"}
  b64:u64 = int.cast(b) {"mode":"wrap"}
  answer:u64 = int.add.wrap(a64,b64)
  ret(answer)
end
"""


def v6(program):
    result = copy.deepcopy(program)
    result["schema"] = "hepta.hia.program.v6"
    return result


class HIAAgentAssemblyTests(unittest.TestCase):
    def test_actual_mathematical_wide_sum_and_canonical_rerender(self):
        program = assemble_program(SOURCE)
        for a, b in ((0, 0), (2**32 - 1, 1), (2**32 - 1, 2**32 - 1)):
            self.assertEqual(execute_program(program, "total", [a, b])["result"], a + b)
        self.assertEqual(render_assembly(program), SOURCE)
        self.assertEqual(assemble_program(SOURCE.encode()).canonical_bytes, program.canonical_bytes)

    def test_checked_overflow_and_declared_trap_are_not_dropped(self):
        original = verify_program(v6(arithmetic("int.add.checked", "u8")))
        restored = assemble_program(render_assembly(original))
        self.assertEqual(original.canonical_bytes, restored.canonical_bytes)
        reports = []
        for program in (original, restored):
            with self.assertRaises(HIAProgramTrap) as caught:
                execute_program(program, "calculate", [255, 1])
            reports.append(caught.exception.report)
        self.assertEqual(reports[0], reports[1])
        self.assertEqual(reports[0]["error"]["code"], "overflow")

    def test_owner_move_loans_and_cleanup_execute_in_existing_vm(self):
        original = verify_program(v6(resource_program()))
        restored = assemble_program(render_assembly(original))
        for n in (1, 7, 32):
            left = execute_program(original, "owned", [n, 231])
            right = execute_program(restored, "owned", [n, 231])
            self.assertEqual(left, right)
            self.assertEqual(right["result"], 231)
        self.assertEqual(emit_program_llvm(original).text, emit_program_llvm(restored).text)

    def test_real_joined_loans_cfg_parameters_preserve_origin(self):
        original = verify_program(v6(joined_loan_program()))
        restored = assemble_program(render_assembly(original))
        for branch in (False, True):
            self.assertEqual(execute_program(original, "join", [branch]),
                             execute_program(restored, "join", [branch]))
        self.assertEqual(original.canonical_bytes, restored.canonical_bytes)

    def test_recursive_chain_v7_roundtrip_and_failure_paths(self):
        original = verify_program((ROOT / "examples/hia_recursive_chain/core_v7.hepta").read_bytes())
        restored = assemble_program(render_assembly(original))
        self.assertEqual(original.canonical_bytes, restored.canonical_bytes)
        for count in (0, 1, 7):
            for failure in (None, 1, 3):
                self.assertEqual(
                    execute_program(original, "chain_checksum", [count], allocation_fail_at=failure),
                    execute_program(restored, "chain_checksum", [count], allocation_fail_at=failure))

    def test_explicit_empty_exports_and_absence_are_distinct(self):
        full = assemble_program(SOURCE).as_dict()
        for exports in (None, [], ["total"]):
            document = copy.deepcopy(full)
            if exports is None:
                document.pop("exports")
            else:
                document["exports"] = exports
            checked = verify_program(document)
            self.assertEqual(assemble_program(render_assembly(checked)).canonical_bytes,
                             checked.canonical_bytes)

    def test_dropped_owner_is_not_synthesized_to_repair_a_leak(self):
        source = render_assembly(v6(resource_program()))
        with self.assertRaises(HIAProgramRejected) as caught:
            assemble_program(source.replace("  _ = owner.drop(moved)\n", ""))
        self.assertEqual(caught.exception.code, "E_HIA_RESOURCE")

    def test_use_after_move_is_rejected_by_original_verifier(self):
        source = render_assembly(v6(resource_program()))
        with self.assertRaises(HIAProgramRejected):
            assemble_program(source.replace("owner.drop(moved)", "owner.drop(owner)"))

    def test_unsafe_loan_overlap_is_rejected_by_original_verifier(self):
        source = render_assembly(v6(resource_program()))
        with self.assertRaises(HIAProgramRejected):
            assemble_program(source.replace("  _ = loan.end(writer)\n", ""))

    def test_wrong_signature_unknown_operation_and_missing_attribute_reject(self):
        variants = (
            SOURCE.replace("block entry(a:u32,b:u32)", "block entry(a:u64,b:u32)"),
            SOURCE.replace("int.add.wrap", "int.add.guess"),
            SOURCE.replace(' {"mode":"wrap"}', ""),
            SOURCE.replace("answer:u64", "answer:u32"),
        )
        for source in variants:
            with self.subTest(source=source), self.assertRaises(HIAProgramRejected):
                assemble_program(source)

    def test_duplicate_ssa_keeps_core_error_without_guessing_a_location(self):
        diagnostic = diagnose_assembly(SOURCE.replace("b64:u64", "a64:u64"))
        self.assertFalse(diagnostic["accepted"])
        self.assertEqual(diagnostic["diagnostic"]["code"], "E_HIA_SSA")
        self.assertEqual(diagnostic["diagnostic"]["phase"], "core_verification")
        self.assertEqual(diagnostic["diagnostic"]["line"], 6)
        self.assertEqual(diagnostic["diagnostic"]["column"], 3)
        self.assertTrue(any(row["line"] == 5 for row in diagnostic["diagnostic"]["related"]))

    def test_unknown_header_historical_and_nominal_profiles_reject(self):
        for schema in ("hepta.hia.program.v2", "hepta.hia.composite.v1", "hepta.hia.program.v99"):
            with self.subTest(schema=schema), self.assertRaises(HIAAssemblyRejected):
                assemble_program(SOURCE.replace("hepta.hia.program.v6", schema))
        with self.assertRaises(HIAAssemblyRejected):
            render_assembly(arithmetic())
        composite = (ROOT / "examples/hia_recursive_chain/composite_v2.hepta").read_bytes()
        with self.assertRaises(HIAAssemblyRejected):
            render_assembly(composite)

    def test_duplicate_json_keys_nonfinite_and_nesting_are_not_accepted(self):
        for attrs in ('{"mode":"wrap","mode":"checked"}',
                      '{"mode":NaN}', '["wrap"]',
                      '{"mode":' + '[' * 17 + '0' + ']' * 17 + '}'):
            with self.subTest(attrs=attrs), self.assertRaises(HIAProgramRejected):
                assemble_program(SOURCE.replace('{"mode":"wrap"}', attrs, 1))

    def test_utf8_controls_and_explicit_line_diagnostic(self):
        for bad in (b"\xff", "\ufeff" + SOURCE, SOURCE + "\x00", SOURCE.replace("a64:u64", "a64\ru64")):
            with self.subTest(bad=str(bad)[:20]), self.assertRaises(HIAAssemblyRejected):
                assemble_program(bad)
        source = SOURCE.replace("a64:u64 =", "a64 =")
        diagnostic = diagnose_assembly(source)
        self.assertEqual(diagnostic["diagnostic"]["line"], 5)
        self.assertEqual(diagnostic["diagnostic"]["phase"], "syntax")
        self.assertEqual(assemble_program(SOURCE.replace("\n", "\r\n")).sha256,
                         assemble_program(SOURCE).sha256)

    def test_missing_terminator_end_extra_text_and_duplicate_exports_reject(self):
        variants = (SOURCE.replace("  ret(answer)\n", ""), SOURCE.removesuffix("end\n"),
                    SOURCE + "garbage\n", SOURCE.replace("exports(total)", "exports(total)\nexports(total)"),
                    SOURCE.replace("  ret(answer)", "  ret(answer)\n  ret(answer)"),
                    SOURCE.replace("block entry(a:u32,b:u32)", "block entry(a:u32,b:u32,)"))
        for source in variants:
            with self.subTest(source=source), self.assertRaises(HIAProgramRejected):
                assemble_program(source)

    def test_byte_line_and_inventory_limits_apply_before_core_verification(self):
        with patch("hepta.hia_agent_assembly.verify_program") as verifier:
            for source in (" " * (MAX_SOURCE_BYTES + 1), " " * (MAX_LINE_BYTES + 1),
                           "\n" * 16384, SOURCE.replace("a64:u64", "x" * 129 + ":u64")):
                with self.subTest(length=len(source)), self.assertRaises(HIAProgramRejected):
                    assemble_program(source)
            verifier.assert_not_called()
        with patch("hepta.hia_agent_assembly.MAX_OPERATIONS", 1):
            with self.assertRaisesRegex(HIAAssemblyRejected, "operation inventory"):
                assemble_program(SOURCE)
        with patch("hepta.hia_agent_assembly.MAX_FUNCTIONS", 0):
            with self.assertRaisesRegex(HIAAssemblyRejected, "function inventory"):
                assemble_program(SOURCE)
        with patch("hepta.hia_agent_assembly.MAX_BLOCKS", 0):
            with self.assertRaisesRegex(HIAAssemblyRejected, "block inventory"):
                assemble_program(SOURCE)

    def test_atomic_cross_function_interface_upgrade_needs_both_changes(self):
        source = SOURCE.replace("exports(total)", "exports(caller)") + """fn caller(x:u32,y:u32) -> (u64) effects() entry(start)
block start(x:u32,y:u32)
  value:u64 = call(x,y) {"function":"total"}
  ret(value)
end
"""
        self.assertEqual(execute_program(assemble_program(source), "caller", [2**32 - 1, 1])["result"], 2**32)
        changed = source.replace("fn total(a:u32,b:u32)", "fn total(a:u64,b:u64)").replace(
            "block entry(a:u32,b:u32)", "block entry(a:u64,b:u64)")
        with self.assertRaises(HIAProgramRejected):
            assemble_program(changed)
        changed = changed.replace('  value:u64 = call(x,y)',
            '  x64:u64 = int.cast(x) {"mode":"wrap"}\n'
            '  y64:u64 = int.cast(y) {"mode":"wrap"}\n  value:u64 = call(x64,y64)')
        self.assertEqual(execute_program(assemble_program(changed), "caller", [2**32 - 1, 1])["result"], 2**32)

    def test_accepted_diagnostic_is_not_a_deployment_receipt(self):
        diagnostic = diagnose_assembly(SOURCE)
        self.assertTrue(diagnostic["accepted"])
        for field in ("deployment_authority", "safety_certificate", "native_artifact_created"):
            self.assertFalse(diagnostic[field])
        self.assertEqual(diagnostic["core_sha256"], assemble_program(SOURCE).sha256)
        with self.assertRaises(HIAProgramRejected):
            assemble_program(json.dumps(diagnostic))


class AssemblyAttributeReferenceTests(unittest.TestCase):
    """Reference equivalence and owner dispatch; no native qualification claim."""

    def setUp(self):
        self.enterContext(patch.dict("os.environ", {
            "HEPTA_HIA_JSON_PREFLIGHT_MANIFEST": "",
            "HEPTA_HIA_JSON_DECODE_MANIFEST": "",
        }))
        self.enterContext(patch("hepta.hia_native_helpers._CORE_ARM64_BINDING", None))

    @staticmethod
    def previous_attrs(value, line):
        """The original two-gate path, kept as an independent regression oracle."""
        if value is None:
            return {}
        try:
            assembly.preflight_hia_json(value, max_nodes=assembly.MAX_ATTRIBUTE_NODES,
                                        max_depth=assembly.MAX_ATTRIBUTE_DEPTH)
            attrs = decode_json(value)
        except (ValueError, OverflowError, HIAEditRejected) as exc:
            raise HIAAssemblyRejected("attributes require bounded strict JSON", line=line) from exc
        if type(attrs) is not dict:
            assembly._reject("attributes must be one JSON object", line=line)
        return attrs

    @staticmethod
    def outcome(operation):
        try:
            return ("accepted", operation())
        except Exception as error:
            chain = []
            while error is not None:
                chain.append((type(error), str(error), getattr(error, "code", None),
                              getattr(error, "phase", None), getattr(error, "line", None)))
                error = error.__cause__
            return ("rejected", tuple(chain))

    def test_fresh_strict_preflight_runs_once_per_reference_attribute(self):
        from hepta.hia_json_preflight import _preflight_hia_json_reference
        first, changed = '{"value":[7]}', '{"value":[8]}'
        with (patch("hepta.hia_json_preflight._preflight_hia_json_reference",
                    wraps=_preflight_hia_json_reference) as scan,
              patch.object(assembly, "decode_json", side_effect=AssertionError("duplicate scan"))):
            value = assembly._attrs(first, 5)
            value["value"].append(99)
            self.assertEqual(assembly._attrs(first, 5), {"value": [7]})
            self.assertEqual(assembly._attrs(changed, 5), {"value": [8]})
            self.assertEqual(assembly._attrs(None, 5), {})
        self.assertEqual([item.args[0] for item in scan.call_args_list], [first, first, changed])
        self.assertTrue(all(item.kwargs == {"max_nodes": 2048, "max_depth": 16}
                            for item in scan.call_args_list))

    def test_values_and_actual_canonical_core_match_previous_path(self):
        samples = ['{}', '{"value":-0}', '{"nested":[true,null,{"Ω":"𐐷"}]}',
                   r'{"\u0061":"escaped \\ and \""}',
                   '{"value":' + str(2 ** 128) + '}']
        for text in samples:
            with self.subTest(text=text):
                self.assertEqual(assembly._attrs(text, 5), self.previous_attrs(text, 5))
        sources = [SOURCE, render_assembly(v6(arithmetic())),
                   (ROOT / "examples/hia_bootstrap/bytesum.hepta").read_bytes()]
        for source in sources:
            with self.subTest(source=str(source)[:40]):
                with patch.object(assembly, "_attrs", self.previous_attrs):
                    before = assemble_program(source).canonical_bytes
                self.assertEqual(assemble_program(source).canonical_bytes, before)

    def test_strict_budgets_and_grammar_still_precede_materialization(self):
        at_nodes = '{"v":[' + ','.join(['0'] * 2046) + ']}'
        at_depth = '{"v":' + '[' * 15 + '0' + ']' * 15 + '}'
        for text in (at_nodes, at_depth):
            self.assertEqual(assembly._attrs(text, 5), self.previous_attrs(text, 5))
        rejected = [at_nodes.replace(']}', ',0]}'),
                    '{"v":' + '[' * 16 + '0' + ']' * 16 + '}',
                    '{"v":1,"v":2}', r'{"v":1,"\u0076": [}',
                    '{"v":1.5}', '{"v":NaN}', r'{"v":"\ud800"}', '{"v":1} extra']
        original_loads = json.loads
        for text in rejected:
            expected = self.outcome(lambda: self.previous_attrs(text, 5))

            def no_value_tree(payload, *args, **kwargs):
                if payload == text:
                    raise AssertionError("value materialized before strict admission")
                return original_loads(payload, *args, **kwargs)

            with self.subTest(text=text[:40]), patch("json.loads", side_effect=no_value_tree):
                self.assertEqual(self.outcome(lambda: assembly._attrs(text, 5)), expected)
        for text in ('[]', 'null', '7'):
            self.assertEqual(self.outcome(lambda: assembly._attrs(text, 5)),
                             self.outcome(lambda: self.previous_attrs(text, 5)))
        for text in rejected[:2] + ['[]']:
            source = SOURCE.replace('{"mode":"wrap"}', text, 1)
            with patch.object(assembly, "_attrs", self.previous_attrs):
                expected = diagnose_assembly(source)
            self.assertEqual(diagnose_assembly(source), expected)

    def test_materialization_error_types_messages_and_causes_match(self):
        text = '{"value":7}'
        for error_type in (OverflowError, ValueError, RecursionError):
            with self.subTest(error=error_type.__name__), patch(
                    "json.loads", side_effect=error_type("materialization refused")):
                expected = self.outcome(lambda: self.previous_attrs(text, 5))
                observed = self.outcome(lambda: assembly._attrs(text, 5))
            self.assertEqual(observed, expected)
            self.assertEqual([row[0] for row in observed[1]],
                             [HIAAssemblyRejected, HIAEditRejected, error_type])
        old_limit = sys.get_int_max_str_digits()
        try:
            sys.set_int_max_str_digits(640)
            text = '{"value":' + '9' * 641 + '}'
            expected = self.outcome(lambda: self.previous_attrs(text, 5))
            observed = self.outcome(lambda: assembly._attrs(text, 5))
            self.assertEqual(observed, expected)
            self.assertEqual([row[0] for row in observed[1]],
                             [HIAAssemblyRejected, HIAEditRejected, ValueError])
        finally:
            sys.set_int_max_str_digits(old_limit)

    def test_utf8_line_bound_retains_original_larger_input_route(self):
        at_limit = '{"v":"' + 'x' * (MAX_LINE_BYTES - len('{"v":""}')) + '"}'
        self.assertEqual(len(at_limit.encode()), MAX_LINE_BYTES)
        for text, calls in ((at_limit, 0), (at_limit + ' ', 1),
                            ('{"v":"' + 'Ω' * (MAX_LINE_BYTES // 2) + '"}', 1)):
            with self.subTest(bytes=len(text.encode())), patch.object(
                    assembly, "decode_json", wraps=decode_json) as original:
                self.assertEqual(assembly._attrs(text, 5), json.loads(text))
                self.assertEqual(original.call_count, calls)

    def test_native_environment_owners_keep_original_entry_and_refusals(self):
        from hepta.hia_json_preflight import _preflight_hia_json_reference
        text = '{"value":7}'
        for preflight_selected, decoder_selected in ((True, False), (False, True), (True, True)):
            preflight, decoder = Mock(), Mock()
            preflight.admit.side_effect = lambda raw, **limits: _preflight_hia_json_reference(
                raw.decode(), **limits)
            decoder.decode.return_value = {"value": 7}
            with (self.subTest(preflight=preflight_selected, decoder=decoder_selected),
                  patch.dict("os.environ", {
                    "HEPTA_HIA_JSON_PREFLIGHT_MANIFEST": "selected-preflight" if preflight_selected else "",
                    "HEPTA_HIA_JSON_DECODE_MANIFEST": "selected-decoder" if decoder_selected else ""}),
                  patch("hepta.hia_json_preflight_native.installed_preflight", return_value=preflight),
                  patch("hepta.hia_json_decode_native.installed_decoder", return_value=decoder),
                  patch.object(assembly, "decode_json", wraps=decode_json) as original):
                self.assertEqual(assembly._attrs(text, 5), {"value": 7})
                original.assert_called_once_with(text)
                expected = ([{"max_nodes": 2048, "max_depth": 16}]
                            if preflight_selected else [])
                if preflight_selected and not decoder_selected:
                    expected.append({"max_nodes": 262144, "max_depth": 128})
                self.assertEqual([item.kwargs for item in preflight.admit.call_args_list], expected)
                self.assertEqual(decoder.decode.call_count, int(decoder_selected))
                owner = decoder.decode if decoder_selected else preflight.admit
                owner.side_effect = ValueError("selected owner refused")
                expected = self.outcome(lambda: self.previous_attrs(text, 5))
                observed = self.outcome(lambda: assembly._attrs(text, 5))
                self.assertEqual(observed, expected)
                self.assertEqual(observed[0], "rejected")
                self.assertIs(observed[1][-1][0], ValueError)

    def test_core_binding_preserves_original_owner_checks_and_broken_cause(self):
        from hepta import hia_native_helpers
        intake = SimpleNamespace(check=Mock(), decode_submitted=Mock(return_value={"value": 7}))
        binding = SimpleNamespace(profile=hia_native_helpers._CoreArm64ObjectOwnerBinding.JSON_PROFILE,
                                  check=Mock(), _json_intake=intake)
        text = '{"value":7}'
        with (patch.object(hia_native_helpers, "_CORE_ARM64_BINDING", binding),
              patch.object(hia_native_helpers, "_check_scope_owner"),
              patch.object(assembly, "decode_json", wraps=decode_json) as original):
            self.assertEqual(assembly._attrs(text, 5), {"value": 7})
            original.assert_called_once_with(text)
            binding.check.assert_called_once_with()
            intake.check.assert_called_once_with()
            self.assertEqual(intake.decode_submitted.call_args.kwargs["max_nodes"], 262144)
            self.assertEqual(intake.decode_submitted.call_args.kwargs["max_depth"], 128)
            for check in (binding.check, intake.check):
                with self.subTest(check="binding" if check is binding.check else "intake"):
                    check.side_effect = ValueError("selected Core owner refused")
                    expected = self.outcome(lambda: self.previous_attrs(text, 5))
                    check.reset_mock()
                    observed = self.outcome(lambda: assembly._attrs(text, 5))
                    self.assertEqual(observed, expected)
                    self.assertEqual([row[0] for row in observed[1]],
                                     [HIAAssemblyRejected, HIAEditRejected, ValueError])
                    check.assert_called_once_with()
                    check.side_effect = None
            binding.profile = "non-json-core-profile"
            original.reset_mock()
            self.assertEqual(assembly._attrs(text, 5), {"value": 7})
            original.assert_called_once_with(text)


if __name__ == "__main__":
    unittest.main()
