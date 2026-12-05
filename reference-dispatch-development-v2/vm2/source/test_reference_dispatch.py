"""Semantic and rejection controls for explicit independent reference dispatch."""
from __future__ import annotations

import ast
import copy
import sys
import unittest
from types import MappingProxyType
from unittest.mock import patch

from hepta import hia_program_runtime as runtime
from hepta import hia_program_runtime_dispatch as dispatch
from hepta.hia_program import verify_program
from tests.hia_independent_vm import IndependentMachine, prepare_independent_runtime
from tests.test_hia_program import b, c, f, i, m, ret
from tests import test_hia_slot_vm_oracle_independence as original_independence

LIMITS = (4_000_000, 16 << 20, None, 128)


class ReferenceDispatchControls(unittest.TestCase):
    def setUp(self):
        self.package = self.enterContext(patch(
            "hepta.hia_default_native.default_integer_image",
            side_effect=AssertionError("independent reference consulted a package image")))
        self.mapping = self.enterContext(patch(
            "hepta.hia_slot_operations_native.NativeSlotOperations.__init__",
            side_effect=AssertionError("independent reference mapped a native controller")))

    def tearDown(self):
        self.package.assert_not_called()
        self.mapping.assert_not_called()

    def simple(self):
        program, factory = prepare_independent_runtime(original_independence.IndependentBlockControls.program())
        self.assertIsNotNone(factory.operations)
        self.assertIs(factory.operations.reference, True)
        machine = factory(program, *LIMITS)
        record = factory.operations.functions["f0"][1]["b0"][0]
        return program, factory, machine, record

    def captured_relation(self, ordinal=0):
        parts = dispatch._operation_parts()
        branches, fallback = parts[-2:]
        branch = branches[ordinal][1] if ordinal < len(branches) else fallback
        captured = []
        relation = dispatch._reference_handler_relation

        def capture(*arguments):
            captured.append(copy.deepcopy(arguments))
            return relation(*arguments)

        with patch.object(dispatch, "_reference_handler_relation", capture):
            handler, receipt = dispatch._handler(parts, ordinal, branch, reference=True)
        self.assertEqual(len(captured), 1)
        return captured[0], handler, receipt

    def test_every_original_branch_has_a_complete_unfolded_reference_relation(self):
        parts = dispatch._operation_parts()
        for ordinal in range(len(parts[-2]) + 1):
            with self.subTest(ordinal=ordinal):
                arguments, handler, receipt = self.captured_relation(ordinal)
                self.assertIs(receipt["reference"]["scalar_specializations"], False)
                self.assertEqual(
                    dispatch._ast_bytes([arguments[0]]),
                    dispatch._ast_bytes([ast.parse(dispatch._TREES["operation"]).body[0]]))
                self.assertEqual(receipt["body_sha256"],
                                 receipt["reference"]["original_selected_body_sha256"])
                self.assertEqual(receipt["tail_sha256"],
                                 receipt["reference"]["original_result_tail_sha256"])
                self.assertNotIn("specialization", receipt)
                with self.assertRaises(ValueError):
                    dispatch._handler(parts, ordinal, arguments[6],
                                      "int.add.wrap", reference=True)

    def test_same_length_metadata_side_effect_is_rejected(self):
        arguments, _, _ = self.captured_relation()
        actual = arguments[1]
        count = len(actual.body)
        actual.body[1] = ast.parse(
            "current = (env.clear(), self.operation)[1]").body[0]
        self.assertEqual(len(actual.body), count)
        with self.assertRaisesRegex(ValueError, "metadata unpack or live-method guard"):
            dispatch._reference_handler_relation(*arguments)

    def test_changed_live_method_guard_is_rejected(self):
        for replacement in ("False", "True", "current is None"):
            with self.subTest(replacement=replacement):
                arguments, _, _ = self.captured_relation()
                arguments[1].body[2].test = ast.parse(replacement, mode="eval").body
                with self.assertRaisesRegex(ValueError, "metadata unpack or live-method guard"):
                    dispatch._reference_handler_relation(*arguments)

    def test_extra_prefix_statement_is_rejected(self):
        arguments, _, _ = self.captured_relation()
        arguments[1].body.insert(3, ast.parse("env.clear()").body[0])
        with self.assertRaises(ValueError):
            dispatch._reference_handler_relation(*arguments)

    def test_changed_original_semantics_and_ordinal_are_rejected(self):
        for target in ("native", "package", "selected", "tail", "ordinal"):
            with self.subTest(target=target):
                arguments, _, _ = self.captured_relation()
                arguments = list(arguments)
                actual, kept = arguments[1], arguments[3]
                selected = actual.body[3 + len(kept)]
                if target == "native":
                    selected.body.append(ast.parse("env.clear()").body[0])
                elif target == "package":
                    selected.orelse[0].body.append(ast.parse("env.clear()").body[0])
                elif target == "selected":
                    selected.orelse[0].orelse.append(ast.parse("env.clear()").body[0])
                elif target == "tail":
                    actual.body.append(ast.parse("env.clear()").body[0])
                else:
                    arguments[-1] = 1
                with self.assertRaises(ValueError):
                    dispatch._reference_handler_relation(*arguments)

    def mutation_falls_back(self, attribute, replacement):
        program, factory, machine, record = self.simple()
        handler, code, defaults, keywords, metadata = record
        original = getattr(handler, attribute)
        seen = []
        prior_profile = sys.getprofile()
        original_code = runtime._Machine.operation.__code__

        def profile(frame, event, argument):
            if event == "call" and frame.f_code in (code, original_code):
                seen.append("derived" if frame.f_code is code else "original")

        try:
            setattr(handler, attribute, replacement)
            sys.setprofile(profile)
            self.assertEqual(machine.invoke(machine.functions["f0"], []), [5])
        finally:
            sys.setprofile(prior_profile)
            setattr(handler, attribute, original)
        self.assertEqual(machine.steps, 5)
        self.assertEqual(seen, ["original", "original"])
        self.assertNotIn("invoke", vars(machine))

    def test_changed_compiled_handler_code_uses_actual_original_operation(self):
        def changed(self, prepared, environment, depth, *unused):
            raise AssertionError("changed derived body executed")
        self.mutation_falls_back("__code__", changed.__code__)

    def test_changed_handler_defaults_use_actual_original_operation(self):
        self.mutation_falls_back("__defaults__", (None,) * 5)

    def test_changed_handler_keywords_use_actual_original_operation(self):
        self.mutation_falls_back("__kwdefaults__", {"unexpected": None})

    def test_operation_replacement_at_first_tick_keeps_exception_identity(self):
        program, factory, machine, record = self.simple()
        expected = LookupError("actual operation changed during this entry")
        original, tick = runtime._Machine.operation, runtime._Machine.tick
        seen = []

        def changed(current, instruction, environment, depth):
            seen.append((instruction["op"], current.steps))
            raise expected

        def changing_tick(current):
            tick(current)
            if current.steps == 2:
                runtime._Machine.operation = changed

        try:
            with patch.object(runtime._Machine, "tick", changing_tick):
                with self.assertRaises(LookupError) as caught:
                    machine.invoke(machine.functions["f0"], [])
            self.assertIs(caught.exception, expected)
            self.assertEqual(seen, [("const", 2)])
            self.assertEqual(machine.steps, 2)
            self.assertNotIn("invoke", vars(machine))
        finally:
            runtime._Machine.operation = original

    def comparison(self, opcode):
        parameters = [("a", "i32"), ("b", "i32")]
        document = m(f("compare", parameters, ["bool"], [], [
            b("entry", parameters, [i(opcode, ["a", "b"], [("value", "bool")])],
              ret("value"))]))
        program, factory = prepare_independent_runtime(verify_program(document))
        self.assertIs(factory.operations.reference, True)
        record = factory.operations.functions["compare"][1]["entry"][0]
        return program, factory, record[0], record[-1]

    def test_complete_comparison_effects_and_nonselected_exception_are_retained(self):
        events = []
        sentinel = RuntimeError("original nonselected rich comparison")

        class Number(int):
            def __eq__(self, other): events.append("eq"); return int(self) == int(other)
            def __ne__(self, other): events.append("ne"); return int(self) != int(other)
            def __lt__(self, other): events.append("lt"); return int(self) < int(other)
            def __le__(self, other): events.append("le"); return int(self) <= int(other)
            def __gt__(self, other): events.append("gt"); return int(self) > int(other)
            def __ge__(self, other): events.append("ge"); return int(self) >= int(other)

        class FailingNumber(Number):
            def __lt__(self, other): events.append("lt"); raise sentinel

        for suffix in ("eq", "ne", "lt", "le", "gt", "ge"):
            program, factory, handler, metadata = self.comparison("compare." + suffix)
            machine = IndependentMachine(program, *LIMITS)
            for left, right in ((0, 0), (-2, 3), (3, -2), (Number(2), 3)):
                with self.subTest(opcode=suffix, left=left, right=right):
                    before, after = {"a": left, "b": right}, {"a": left, "b": right}
                    events.clear()
                    expected = machine.operation(metadata[0], before, 0)
                    prior_events = list(events)
                    events.clear()
                    actual = handler(machine, metadata, after, 0)
                    self.assertEqual(actual, expected)
                    self.assertEqual(after, before)
                    self.assertEqual(events, prior_events)
            for invoke in (lambda env: machine.operation(metadata[0], env, 0),
                           lambda env: handler(machine, metadata, env, 0)):
                events.clear()
                with self.assertRaises(RuntimeError) as caught:
                    invoke({"a": FailingNumber(2), "b": 3})
                self.assertIs(caught.exception, sentinel)
                self.assertEqual(events, ["eq", "ne", "lt"])

    def test_live_scalar_prefixes_and_late_word_map_are_retained(self):
        program, factory, handler, metadata = self.comparison("compare.lt")
        calls = []

        class Scalar:
            def operation(self, opcode, typ, args):
                calls.append(("native", opcode, typ, args))
                return False
            def package_integer_operation(self, opcode, typ, args):
                calls.append(("package", opcode, typ, args))
                return False

        machine = IndependentMachine(program, *LIMITS)
        machine.scalar_reference = Scalar()
        environment = {"a": 2, "b": 3}
        handler(machine, metadata, environment, 0)
        self.assertIs(environment["value"], False)
        machine.scalar_reference = None
        machine.package_scalar_reference = lambda: Scalar()
        environment = {"a": 2, "b": 3}
        handler(machine, metadata, environment, 0)
        self.assertIs(environment["value"], False)
        self.assertEqual(calls, [
            ("native", "compare.lt", "bool", [2, 3]),
            ("package", "compare.lt", "bool", [2, 3])])

        document = m(f("word", [("s", "readbuf")], ["u64"], ["read", "trap"], [
            b("entry", [("s", "readbuf")],
              [c("zero", "usize", 0),
               i("buffer.load.u64.le", ["s", "zero"], [("n", "u64")])], ret("n"))]))
        document["schema"] = "hepta.hia.program.v9"
        program, factory = prepare_independent_runtime(verify_program(document))
        machine = factory(program, *LIMITS)
        changed = MappingProxyType(dict(runtime.WORD_LOADS, **{"buffer.load.u64.le": "big"}))
        with patch.object(runtime, "WORD_LOADS", changed):
            owner = runtime._Owner(-1, bytearray(range(8)))
            self.assertEqual(machine.invoke(machine.functions["word"],
                             [runtime._View(owner, False)]),
                             [int.from_bytes(bytes(range(8)), "big")])
        self.assertNotIn("invoke", vars(machine))

    def test_instruction_inverse_rejects_changed_guard_call_and_metadata_source(self):
        original = ast.parse(dispatch._TREES["invoke"]).body[0]
        records = "self._dispatch_functions[fn['name']][1][block['id']]"
        transform = dispatch._ReferenceInstructions(records)
        derived = transform.visit(copy.deepcopy(original))
        self.assertEqual(dispatch._ast_bytes([transform.restore(derived)]),
                         dispatch._ast_bytes([original]))
        for target in ("guard", "call", "records"):
            with self.subTest(target=target):
                changed = copy.deepcopy(derived)
                loop = next(node for node in ast.walk(changed)
                            if isinstance(node, ast.For) and isinstance(node.target, ast.Tuple)
                            and any(isinstance(item, ast.Name) and item.id == "_ref_handler"
                                    for item in node.target.elts))
                guard = next(node for node in loop.body if isinstance(node, ast.If))
                if target == "guard":
                    guard.test = ast.Constant(value=True)
                elif target == "call":
                    guard.orelse = ast.parse("self.operation(ins[0], {}, depth)").body
                else:
                    loop.iter = ast.parse("()", mode="eval").body
                with self.assertRaises(ValueError):
                    transform.restore(changed)


if __name__ == "__main__":
    unittest.main()
