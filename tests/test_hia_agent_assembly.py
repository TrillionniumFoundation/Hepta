"""The compact view must keep the actual Core, traps and resource checks."""
from __future__ import annotations

import copy
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import (
    HIAAssemblyRejected, MAX_LINE_BYTES, MAX_SOURCE_BYTES,
    assemble_program, diagnose_assembly, render_assembly,
)
from hepta import cli
from hepta.hia_program import HIAProgramRejected, VerifiedProgram, verify_program
from hepta.hia_program_tools import verify_program_input
from hepta.hia_program_llvm import emit_program_llvm
from hepta.hia_program_runtime import HIAProgramTrap, execute_program
from tests.test_hia_program import arithmetic, joined_loan_program, resource_program
from tests.test_hia_agent_entry import fixture as cli_source_fixture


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


def integer_attribute_cases():
    """Retain syntax, host digit policy and whole-Core refusal ordering."""
    template = '''hia-asm.v1 hepta.hia.program.v8 digit_probe
exports(main)
fn main() -> (u64) effects() entry(entry)
block entry()
  value:u64 = const() {"value":REPLACE}
  ret(value)
end
'''
    cases = []
    for digits in (19, 20, 21, 639, 640, 641, 4299, 4300, 4301, 5000, 16000):
        for sign in ('', '-'):
            cases.append((f'integer-{digits}-' + ('negative' if sign else 'positive'),
                          template.replace('REPLACE', sign + '9' * digits)))
    for label, token in (
            ('zero', '0'), ('negative-zero', '-0'), ('one', '1'),
            ('u64-maximum', str((1 << 64) - 1)),
            ('long-string', json.dumps('9' * 5000)),
            ('escaped-string', json.dumps('\\"' + '9' * 5000)),
            ('string-followed-integer', '"' + '9' * 5000 + '","extra":' + '9' * 641),
            ('two-integers', '9' * 641 + ',"extra":' + '9' * 4301),
            ('duplicate-key', '9' * 4301 + ',"value":1'),
            ('nonfinite', 'NaN'), ('trailing-invalid', '9' * 4301 + ',"other":]')):
        cases.append((label, template.replace('REPLACE', token)))
    for label, old, new in (
            ('earlier-core-error-and-integer', 'effects()', 'effects(weird)'),
            ('earlier-syntax-error-and-integer', 'block entry()', 'block ???'),
            ('later-syntax-error-and-integer', 'ret(value)', 'not syntax')):
        cases.append((label, template.replace(old, new).replace('REPLACE', '9' * 4301)))
    # Each attribute object stays below its own 2048-node bound; their complete
    # generated Core tree crosses 262144 nodes. The original JSON integer
    # conversion still precedes Core's whole-document structural check.
    padding = '[' + ','.join(['0'] * 2040) + ']'
    operations = '\n'.join(f'  v{index}:u64 = const() {{"value":0,"padding":{padding}}}'
                           for index in range(130))
    large = template.replace('  value:u64 = const() {"value":REPLACE}', operations).replace('ret(value)', 'ret(v0)')
    cases.append(('whole-core-node-bound', large))
    cases.append(('integer-before-whole-core-node-bound', large.replace('"value":0', '"value":' + '9' * 641, 1)))
    return cases


class HIAAgentAssemblyTests(unittest.TestCase):
    def test_actual_mathematical_wide_sum_and_canonical_rerender(self):
        program = assemble_program(SOURCE)
        for a, b in ((0, 0), (2**32 - 1, 1), (2**32 - 1, 2**32 - 1)):
            self.assertEqual(execute_program(program, "total", [a, b])["result"], a + b)
        self.assertEqual(render_assembly(program), SOURCE)
        self.assertEqual(assemble_program(SOURCE.encode()).canonical_bytes, program.canonical_bytes)

    def test_package_syntax_document_still_requires_whole_core_admission(self):
        from hepta import hia_agent_assembly as assembly
        data = assembly._parse_assembly_document(SOURCE)
        data["functions"][0]["blocks"][0]["term"]["values"] = ["unbound"]
        with patch('hepta.hia_default_native.default_assembly_document', return_value=data) as syntax:
            with self.assertRaises(HIAAssemblyRejected) as caught:
                assemble_program(SOURCE)
            syntax.assert_called_once_with(SOURCE, verify=True)
        self.assertEqual(caught.exception.phase, 'core_verification')
        self.assertIsNone(caught.exception.line)
        self.assertIsInstance(caught.exception.__cause__, HIAProgramRejected)

    def test_package_renderer_keeps_independent_roundtrip_and_profile_errors(self):
        checked = assemble_program(SOURCE)
        with patch('hepta.hia_default_native.default_assembly_text', return_value=SOURCE) as owner:
            self.assertEqual(render_assembly(checked), SOURCE)
            owner.assert_called_once_with(checked.canonical_bytes)
        with patch('hepta.hia_default_native.default_assembly_text', return_value=SOURCE.replace('sums', 'changed')):
            with self.assertRaisesRegex(HIAAssemblyRejected, 'renderer changed canonical Core'):
                render_assembly(checked)
        with patch('hepta.hia_default_native.default_assembly_text', side_effect=AssertionError('image entered')):
            with self.assertRaisesRegex(HIAAssemblyRejected, 'requires explicit primitive'):
                render_assembly(arithmetic('int.add.checked', 'u8'))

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
        self.assertIsNone(diagnostic["diagnostic"]["line"])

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


class CliSourceInputTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-cli-source-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.assembly = render_assembly(cli_source_fixture())
        self.source = self.root / "input.hepta"
        self.core = self.root / "input.core.hepta"
        self.source.write_text(self.assembly)
        self.core.write_text(json.dumps(cli_source_fixture()))

    def invoke(self, *arguments):
        output, errors = io.StringIO(), io.StringIO()
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_HIA_")}
        with (patch.dict(os.environ, environment, clear=True),
              redirect_stdout(output), redirect_stderr(errors)):
            status = cli._reference_hia_main(list(map(str, arguments)))
        return status, output.getvalue(), errors.getvalue()

    def test_explicit_source_matches_core_for_user_actions(self):
        cases = [
            ("verify",), ("inspect",), ("normalize",), ("render-assembly",),
            ("edit-query", "--function", "calculate", "--block", "entry",
             "--value", "y", "--fields", "op"),
        ]
        for wire in (self.assembly, "\r\n \t\r\n" + self.assembly.replace("\n", "\r\n")):
            self.source.write_bytes(wire.encode())
            for action, *options in cases:
                with self.subTest(action=action, prefix=wire[:20]):
                    expected = self.invoke(action, self.core, *options)
                    actual = self.invoke(action, self.source, *options)
                    self.assertEqual(actual, expected)
                    self.assertEqual(actual[0], 0, actual)
        normalized = self.root / "normalized.core.hepta"
        self.assertEqual(self.invoke("normalize", self.source, "-o", normalized)[0], 0)
        self.assertEqual(verify_program(normalized.read_bytes()).sha256,
                         verify_program(cli_source_fixture()).sha256)

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64",
                         "the direct object backend is Linux x86_64")
    def test_assembly_build_emits_real_object_and_independent_c_caller(self):
        compiler = shutil.which("cc")
        if compiler is None:
            self.skipTest("independent C caller requires the system C compiler")
        obj = self.root / "program.o"
        # The HIA object build must not discover an external compiler/linker.
        with patch.dict(os.environ, {"PATH": ""}):
            result = self.invoke("build", self.source, "--backend", "native", "-o", obj)
        self.assertEqual(result[0], 0, result)
        original = obj.read_bytes()
        self.assertEqual(original[:4], b"\x7fELF")
        with patch.dict(os.environ, {"PATH": ""}):
            refused = self.invoke("build", self.source, "--backend", "native", "-o", obj)
        self.assertEqual(refused[0], 2, refused)
        self.assertEqual(obj.read_bytes(), original)
        caller = self.root / "caller.c"
        caller.write_text(
            "#include <stdint.h>\n"
            "extern uint32_t calculate(uint32_t);\n"
            "extern uint32_t caller(uint32_t);\n"
            "int main(void) {\n"
            " const uint32_t xs[] = {0, 1, 9, UINT32_MAX};\n"
            " for (unsigned i = 0; i < 4; ++i) {\n"
            "  const uint32_t expected = xs[i] + UINT32_C(1);\n"
            "  if (calculate(xs[i]) != expected || caller(xs[i]) != expected) return 1;\n"
            " }\n"
            " return 0;\n"
            "}\n")
        binary = self.root / "caller"
        linked = subprocess.run([compiler, str(caller), str(obj), "-o", str(binary)],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(linked.returncode, 0, linked.stderr)
        executed = subprocess.run([str(binary)], capture_output=True, timeout=10)
        self.assertEqual(executed.returncode, 0, executed.stderr)
        self.assertFalse(list(self.root.glob(".hia-direct-*")))

    def test_invalid_explicit_source_never_falls_back_or_publishes(self):
        cases = [
            self.assembly.replace("hia-asm.v1", "hia-asm.v99", 1),
            self.assembly.replace("int.add.wrap", "unknown.operation", 1),
            self.assembly.replace("int.add.wrap", "owner.drop", 1),
            self.assembly + "\nthis is not an instruction\n",
            "hia-asm.v1\n" + " " * (1024 * 1024),
        ]
        for index, source in enumerate(cases):
            with self.subTest(index=index):
                self.source.write_text(source)
                for action in ("normalize", "build"):
                    target = self.root / ("%s-%d.out" % (action, index))
                    outcome = self.invoke(action, self.source, "-o", target)
                    self.assertEqual(outcome[0], 2, outcome)
                    self.assertFalse(target.exists())
                selected = []
                with self.assertRaises(ValueError):
                    verify_program_input(source, verifier=lambda value: selected.append(value))
                self.assertEqual(selected, [])

    def test_input_selection_preserves_selected_verifier_and_core_api(self):
        captured = []
        sentinel = object()
        def selected(value):
            captured.append(value)
            return sentinel
        for value in (cli_source_fixture(), self.core.read_bytes(), self.core.read_text(), sentinel):
            self.assertIs(verify_program_input(value, verifier=selected), sentinel)
            self.assertIs(captured.pop(), value)
        for value in (self.assembly, self.assembly.encode()):
            self.assertIs(verify_program_input(value, verifier=selected), sentinel)
            program = captured.pop()
            self.assertIsInstance(program, VerifiedProgram)
            self.assertEqual(program.sha256, assemble_program(self.assembly).sha256)
            with self.assertRaises(HIAProgramRejected):
                verify_program(value)
        for value in ('{"module":"hia-asm.v1"}', b"hia-assembly.v1"):
            self.assertIs(verify_program_input(value, verifier=selected), sentinel)
            self.assertIs(captured.pop(), value)
        self.assertFalse(captured)


if __name__ == "__main__":
    unittest.main()
