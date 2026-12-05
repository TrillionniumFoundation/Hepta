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
        record = factory.operations.reference_blocks["f0"]["b0"]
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
        handler, code, defaults, keywords = record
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
        self.assertEqual(seen, ["original", "original", "original"])
        self.assertNotIn("invoke", vars(machine))

    def test_changed_compiled_handler_code_uses_actual_original_operation(self):
        def changed(self, prepared, environment, depth, *unused):
            raise AssertionError("changed derived body executed")
        self.mutation_falls_back("__code__", changed.__code__)

    def test_changed_handler_defaults_use_actual_original_operation(self):
        self.mutation_falls_back("__defaults__", (None,) * 6)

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

    def captured_block(self):
        captured = []
        original = dispatch._ReferenceBlockProof.check

        def capture(proof, actual, block, metadata, ordinals, block_index):
            captured.append((proof, copy.deepcopy(actual), block, metadata, ordinals, block_index))
            return original(proof, actual, block, metadata, ordinals, block_index)

        with patch.object(dispatch._ReferenceBlockProof, "check", capture):
            self.simple()
        self.assertEqual(len(captured), 1)
        return captured[0]

    def reject_block(self, captured, mutate):
        proof, actual, block, metadata, ordinals, block_index = captured
        arguments = [copy.deepcopy(actual), block, metadata, ordinals, block_index]
        mutate(arguments)
        with self.assertRaises(ValueError):
            proof.check(*arguments)

    def test_block_inverse_retains_whole_invoke_and_rejects_boundary_changes(self):
        original = ast.parse(dispatch._TREES["invoke"]).body[0]
        records = "_entry.operations.reference_blocks[fn['name']][block['id']]"
        transform = dispatch._ReferenceBlocks(records)
        derived = transform.visit(copy.deepcopy(original))

        def checked(function):
            restored = transform.restore(function)
            if dispatch._ast_bytes([restored]) != dispatch._ast_bytes([original]):
                raise ValueError("complete original invocation differs")
            return restored

        self.assertEqual(dispatch._ast_bytes([checked(derived)]),
                         dispatch._ast_bytes([original]))
        for target in ("lookup", "guard", "fast_call", "fallback_tick",
                       "fallback_call", "extra_effect", "terminator"):
            with self.subTest(target=target):
                changed = copy.deepcopy(derived)
                loop = next(node for node in ast.walk(changed) if isinstance(node, ast.While))
                position = next(index for index, node in enumerate(loop.body)
                                if isinstance(node, ast.Assign)
                                and isinstance(node.targets[0], ast.Tuple))
                lookup, guard = loop.body[position:position + 2]
                if target == "lookup":
                    lookup.value = ast.parse("()", mode="eval").body
                elif target == "guard":
                    guard.test = ast.Constant(value=True)
                elif target == "fast_call":
                    guard.body = ast.parse("_ref_block(self, env, depth + 1)").body
                elif target == "fallback_tick":
                    del guard.orelse[0].body[0]
                elif target == "fallback_call":
                    guard.orelse[0].body[-1] = ast.parse(
                        "self.operation(ins, {}, depth)").body[0]
                elif target == "extra_effect":
                    loop.body.insert(position + 1, ast.parse("env.clear()").body[0])
                else:
                    terminal = next(node for node in loop.body if isinstance(node, ast.Assign)
                                    and ast.unparse(node.targets[0]) == "term")
                    terminal.value = ast.parse("{}", mode="eval").body
                with self.assertRaises(ValueError):
                    checked(changed)

    def test_block_relation_rejects_tick_metadata_and_order_changes(self):
        captured = self.captured_block()
        for target in ("tick", "metadata_index", "order", "lost", "extra"):
            def mutate(arguments, target=target):
                actual = arguments[0]
                if target == "tick":
                    actual.body[0] = ast.parse("self.tick(); self.tick()").body[0]
                    actual.body.insert(1, ast.parse("self.tick()").body[0])
                elif target == "metadata_index":
                    actual.body[2].body[0].value.args[0].id = "_ref_meta_1_original"
                elif target == "order":
                    actual.body[:8] = actual.body[4:8] + actual.body[:4]
                elif target == "lost":
                    del actual.body[:4]
                else:
                    actual.body.extend(copy.deepcopy(actual.body[:4]))
            with self.subTest(target=target):
                self.reject_block(captured, mutate)

    def test_block_relation_rejects_live_guard_and_semantic_changes(self):
        captured = self.captured_block()
        for target in ("current", "guard", "fallback", "semantic", "validation"):
            def mutate(arguments, target=target):
                actual, guard = arguments[0], arguments[0].body[2]
                if target == "current":
                    actual.body[1] = ast.parse(
                        "current = (env.clear(), self.operation)[1]").body[0]
                elif target == "guard":
                    guard.test = ast.Constant(value=False)
                elif target == "fallback":
                    guard.body = ast.parse("current(original, {}, depth)").body
                elif target == "semantic":
                    guard.orelse.insert(-1, ast.parse("env.clear()").body[0])
                else:
                    del guard.orelse[-2]
            with self.subTest(target=target):
                self.reject_block(captured, mutate)

    def test_block_relation_rejects_operation_local_lifetime_changes(self):
        captured = self.captured_block()
        for target in ("initialize", "release", "foreign_release", "current_release"):
            def mutate(arguments, target=target):
                actual, guard = arguments[0], arguments[0].body[2]
                if target == "initialize":
                    guard.orelse[0] = ast.parse("env.clear()").body[0]
                elif target == "release":
                    del guard.orelse[-1]
                elif target == "foreign_release":
                    guard.orelse[-1] = ast.parse("del env").body[0]
                else:
                    actual.body[3] = ast.Pass()
            with self.subTest(target=target):
                self.reject_block(captured, mutate)

    def test_block_relation_rejects_signature_branch_and_actual_metadata_changes(self):
        captured = self.captured_block()
        for target in ("signature", "ordinal", "instruction", "opcode", "count"):
            def mutate(arguments, target=target):
                if target == "signature":
                    arguments[0].args.args.append(ast.arg(arg="extra"))
                elif target == "ordinal":
                    arguments[3] = (1,) + arguments[3][1:]
                else:
                    rows = list(arguments[2])
                    row = list(rows[0])
                    if target == "instruction":
                        row[0] = dict(row[0])
                    elif target == "opcode":
                        row[1] = "int.add.wrap"
                    else:
                        arguments[2] = arguments[2][1:]
                        return
                    rows[0] = tuple(row)
                    arguments[2] = tuple(rows)
            with self.subTest(target=target):
                self.reject_block(captured, mutate)

    def test_midblock_operation_replacement_resumes_exact_next_instruction(self):
        program, factory, machine, record = self.simple()
        original, tick = runtime._Machine.operation, runtime._Machine.tick
        seen = []

        def replacement(current, instruction, environment, depth):
            seen.append((instruction["op"], current.steps, dict(environment)))
            result = original(current, instruction, environment, depth)
            runtime._Machine.operation = original
            return result

        def changing_tick(current):
            tick(current)
            if current.steps == 3:
                runtime._Machine.operation = replacement

        try:
            with patch.object(runtime._Machine, "tick", changing_tick):
                self.assertEqual(machine.invoke(machine.functions["f0"], []), [5])
            self.assertEqual(seen, [("const", 3, {"v0": 2})])
            self.assertEqual(machine.steps, 5)
            self.assertNotIn("invoke", vars(machine))
        finally:
            runtime._Machine.operation = original

    def test_late_operation_exception_keeps_completed_prefix_and_identity(self):
        program, factory, machine, record = self.simple()
        original, tick = runtime._Machine.operation, runtime._Machine.tick
        sentinel = LookupError("second operation stopped at the original position")
        seen = []

        def replacement(current, instruction, environment, depth):
            seen.append((instruction["op"], current.steps, dict(environment)))
            raise sentinel

        def changing_tick(current):
            tick(current)
            if current.steps == 3:
                runtime._Machine.operation = replacement

        try:
            with patch.object(runtime._Machine, "tick", changing_tick):
                with self.assertRaises(LookupError) as caught:
                    machine.invoke(machine.functions["f0"], [])
            self.assertIs(caught.exception, sentinel)
            self.assertEqual(seen, [("const", 3, {"v0": 2})])
            self.assertEqual(machine.steps, 3)
            self.assertNotIn("invoke", vars(machine))
        finally:
            runtime._Machine.operation = original

    def test_midblock_derived_changes_affect_only_later_entries(self):
        def changed(*arguments, **keywords):
            raise AssertionError("replaced derived code executed")
        for attribute, replacement in (
                ("__code__", changed.__code__),
                ("__defaults__", (None,) * 6),
                ("__kwdefaults__", {"unexpected": None})):
            with self.subTest(attribute=attribute):
                program, factory, machine, record = self.simple()
                handler, code, defaults, keywords = record
                before = getattr(handler, attribute)
                tick = runtime._Machine.tick
                seen = []

                def changing_tick(current):
                    tick(current)
                    if current is machine and current.steps == 2:
                        setattr(handler, attribute, replacement)

                original = runtime._Machine.operation
                def observe(current, instruction, environment, depth):
                    seen.append((instruction["op"], current.steps))
                    return original(current, instruction, environment, depth)

                try:
                    with patch.object(runtime._Machine, "tick", changing_tick):
                        self.assertEqual(machine.invoke(machine.functions["f0"], []), [5])
                    self.assertEqual(machine.steps, 5)
                    later = factory(program, *LIMITS)
                    with patch.object(runtime._Machine, "operation", observe):
                        self.assertEqual(later.invoke(later.functions["f0"], []), [5])
                    self.assertEqual(seen, [("const", 2), ("const", 3), ("int.add.wrap", 4)])
                    self.assertEqual(later.steps, 5)
                    self.assertNotIn("invoke", vars(machine))
                    self.assertNotIn("invoke", vars(later))
                finally:
                    setattr(handler, attribute, before)

    def test_operation_temporary_is_released_before_the_next_original_tick(self):
        document = m(f("load", [("s", "readbuf")], ["u8"], ["read", "trap"], [
            b("entry", [("s", "readbuf")],
              [c("index", "usize", 0),
               i("buffer.load", ["s", "index"], [("value", "u8")]),
               c("later", "u8", 1)], ret("value"))]))
        program, factory = prepare_independent_runtime(verify_program(document))
        all_events = []
        tick = runtime._Machine.tick

        for constructor in (IndependentMachine, factory):
            events = []
            machine = constructor(program, *LIMITS)

            class ByteOperation:
                def __call__(self, operation, data, *, offset):
                    events.append(("byte", operation, offset, machine.steps))
                    return data[offset]
                def __del__(self):
                    events.append(("released", machine.steps))

            def borrowed(current, *, bounded=False):
                self.assertIs(current, machine)
                return ByteOperation()

            def observe_tick(current):
                tick(current)
                events.append(("tick", current.steps))

            owner = runtime._Owner(-1, bytearray([9]))
            with patch.object(runtime._Machine, "borrowed_byte_operation", borrowed), \
                    patch.object(runtime._Machine, "tick", observe_tick):
                self.assertEqual(machine.invoke(machine.functions["load"],
                                 [runtime._View(owner, False)]), [9])
            self.assertEqual(machine.steps, 5)
            all_events.append(events)
        self.assertEqual(all_events[0], all_events[1])
        self.assertEqual(all_events[0], [
            ("tick", 1), ("tick", 2), ("tick", 3),
            ("byte", "load", 0, 3), ("released", 3), ("tick", 4), ("tick", 5)])

    def test_empty_and_multi_block_step_boundaries_match(self):
        sources = (
            b"""hia-asm.v1 hepta.hia.program.v8 empty_block_reference
fn f0(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  ret(v0)
end
""",
            b"""hia-asm.v1 hepta.hia.program.v8 loop_block_reference
fn f0(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":0}
  jump b1(v1,v0)
block b1(v2:u64,v3:u64)
  v4:u64 = const() {"value":1}
  v5:u64 = int.add.wrap(v2,v4)
  v6:bool = compare.lt(v5,v3)
  branch v6 b1(v5,v3) b2(v5)
block b2(v7:u64)
  ret(v7)
end
""")
        for source in sources:
            program, factory = prepare_independent_runtime(
                original_independence.assemble_program(source))
            for limit in range(19):
                with self.subTest(source=source.splitlines()[0], max_steps=limit):
                    actual = factory(program, limit, 1 << 20, None, 128)
                    prior = IndependentMachine(program, limit, 1 << 20, None, 128)
                    self.assertEqual(
                        original_independence.IndependentBlockControls.result(
                            actual, actual.functions["f0"], [3]),
                        original_independence.IndependentBlockControls.result(
                            prior, prior.functions["f0"], [3]))
                    self.assertNotIn("invoke", vars(actual))

    def test_nested_calls_keep_return_steps_and_depth_precedence(self):
        source = b"""hia-asm.v1 hepta.hia.program.v8 call_block_reference
fn f0(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = call(v0) {"function":"f1"}
  ret(v1)
end
fn f1(v2:u64) -> (u64) effects(read,write,trap) entry(b1)
block b1(v2:u64)
  v3:u64 = const() {"value":1}
  v4:u64 = int.add.wrap(v2,v3)
  ret(v4)
end
"""
        program, factory = prepare_independent_runtime(
            original_independence.assemble_program(source))
        for limit in range(10):
            for depth in range(4):
                with self.subTest(max_steps=limit, max_depth=depth):
                    actual = factory(program, limit, 1 << 20, None, depth)
                    prior = IndependentMachine(program, limit, 1 << 20, None, depth)
                    self.assertEqual(
                        original_independence.IndependentBlockControls.result(
                            actual, actual.functions["f0"], [4]),
                        original_independence.IndependentBlockControls.result(
                            prior, prior.functions["f0"], [4]))
                    self.assertNotIn("invoke", vars(actual))

    def test_foreign_comparison_effects_and_errors_match_actual_blocks(self):
        events = []
        sentinel = RuntimeError("original nonselected comparison in a block")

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
            program, factory, _, _ = self.comparison("compare." + suffix)
            captures = []
            for constructor in (IndependentMachine, factory):
                machine = constructor(program, *LIMITS)
                events.clear()
                value = machine.invoke(machine.functions["compare"], [Number(2), 3])
                captures.append((value, machine.steps, tuple(events)))
            self.assertEqual(captures[0], captures[1])
            self.assertEqual(captures[0][2], ("eq", "ne", "lt", "le", "gt", "ge"))
            for constructor in (IndependentMachine, factory):
                machine = constructor(program, *LIMITS)
                events.clear()
                with self.assertRaises(RuntimeError) as caught:
                    machine.invoke(machine.functions["compare"], [FailingNumber(2), 3])
                self.assertIs(caught.exception, sentinel)
                self.assertEqual(events, ["eq", "ne", "lt"])
                self.assertEqual(machine.steps, 2)

    def test_compiled_block_defaults_bind_each_fixed_field_by_identity(self):
        captured = []
        original = dispatch._ReferenceBlockProof.bind

        def capture(proof, actual, metadata, index):
            captured.append((proof, actual, metadata, index))
            return original(proof, actual, metadata, index)

        with patch.object(dispatch._ReferenceBlockProof, "bind", capture):
            self.simple()
        self.assertEqual(len(captured), 1)
        proof, actual, metadata, index = captured[0]
        defaults = actual.__defaults__
        self.assertIs(defaults[5], type)
        self.assertEqual(len(defaults), 6 + 7 * len(metadata))
        for position, expected in enumerate(
                value for record in metadata for value in record):
            self.assertIs(defaults[6 + position], expected)
        for position in range(len(defaults)):
            changed = list(defaults)
            changed[position] = object()
            try:
                actual.__defaults__ = tuple(changed)
                with self.subTest(parameter=position):
                    with self.assertRaisesRegex(ValueError, "actual parameter binding"):
                        proof.bind(actual, metadata, index)
            finally:
                actual.__defaults__ = defaults
        proof.bind(actual, metadata, index)

    def test_block_alias_inverse_rejects_each_field_and_cross_instruction_reads(self):
        captured = self.captured_block()
        for field in ("original", "op", "attrs", "names", "outputs", "typ", "scalar_op"):
            def mutate(arguments, field=field):
                node = next(node for node in ast.walk(arguments[0].body[2])
                            if isinstance(node, ast.Name)
                            and node.id == "_ref_meta_0_" + field)
                node.id = "_ref_meta_1_" + field
            with self.subTest(field=field):
                self.reject_block(captured, mutate)
        for replacement in ("op", "_ref_meta_999_op"):
            def mutate(arguments, replacement=replacement):
                node = next(node for node in ast.walk(arguments[0].body[2])
                            if isinstance(node, ast.Name) and node.id == "_ref_meta_0_op")
                node.id = replacement
            with self.subTest(unbound_or_foreign=replacement):
                self.reject_block(captured, mutate)
        def written(arguments):
            arguments[0].body[2].orelse.insert(
                -1, ast.parse("_ref_meta_0_op = 'const'").body[0])
        self.reject_block(captured, written)

    def test_bound_builtin_type_ignores_the_mutable_runtime_name(self):
        program, factory, actual, record = self.simple()
        prior = IndependentMachine(program, *LIMITS)
        with patch.object(runtime, "type", create=True,
                          side_effect=AssertionError("mutable runtime type was consulted")) as changed:
            self.assertEqual(prior.invoke(prior.functions["f0"], []), [5])
            self.assertEqual(actual.invoke(actual.functions["f0"], []), [5])
        changed.assert_not_called()
        self.assertEqual((prior.steps, actual.steps), (5, 5))
        self.assertIs(record[2][5], type)
        self.assertNotIn("invoke", vars(actual))

    def test_changed_alias_name_producer_is_rejected_before_execution(self):
        original = dispatch._block_metadata_names
        def changed(index):
            names = list(original(index))
            names[0] += "_different"
            return tuple(names)
        with patch.object(dispatch, "_block_metadata_names", changed):
            with self.assertRaisesRegex(ValueError, "signature"):
                self.simple()

    def test_many_fixed_parameters_preserve_original_step_boundaries(self):
        operations = [c("v" + str(index), "u64", index) for index in range(36)]
        document = m(f("many", [], ["u64"], [], [
            b("entry", [], operations, ret("v35"))]))
        program, factory = prepare_independent_runtime(verify_program(document))
        record = factory.operations.reference_blocks["many"]["entry"]
        self.assertGreater(record[0].__code__.co_argcount, 255)
        for limit in (0, 1, 2, 18, 37, 38, 39):
            with self.subTest(max_steps=limit):
                actual = factory(program, limit, 1 << 20, None, 128)
                prior = IndependentMachine(program, limit, 1 << 20, None, 128)
                self.assertEqual(
                    original_independence.IndependentBlockControls.result(
                        actual, actual.functions["many"], []),
                    original_independence.IndependentBlockControls.result(
                        prior, prior.functions["many"], []))
                self.assertNotIn("invoke", vars(actual))


if __name__ == "__main__":
    unittest.main()
