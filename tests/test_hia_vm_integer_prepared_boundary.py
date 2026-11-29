"""Current integer derivation boundaries and captured-helper custody controls.

These controls add to the unchanged original source and native suites. Source
controls do not claim native execution; native controls require the explicit
current standalone div/rem manifest used by the original native suite.
"""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
from types import FunctionType
import unittest
from unittest.mock import patch

from hepta import hia_program_runtime as original
from hepta import hia_reference_runtime_sources as history
from hepta import hia_vm_integer_divrem_runtime as selected
from tests.test_hia_program import arithmetic

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ((False, False), (True, False), (True, True))


class _ConstructionReached(Exception):
    pass


class _GuardRejected(Exception):
    pass


class _BoundaryFactory:
    def __init__(self):
        self.events = []
        self.constructor_arguments = None
        self.reject = False

    def evaluate(self, *args):
        raise AssertionError("source boundary control must not execute arithmetic")

    def guard(self, *args):
        raise AssertionError("source boundary control must not execute a machine")

    def check(self):
        self.events.append("guard")
        if self.reject:
            raise _GuardRejected("post-verification guard rejected")

    def __call__(self, *args):
        self.events.append("construct")
        self.constructor_arguments = args
        raise _ConstructionReached("original constructor site reached")


class VmIntegerPreparedBoundarySourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / "hepta/hia_program_runtime.py").read_bytes()
        if sha256(cls.raw).hexdigest() != history.CURRENT_OPCODE_MEMBERSHIP_SHA256:
            raise ValueError("controls require the actual pinned current runtime")

    def test_00_three_profiles_keep_public_and_private_source_boundaries(self):
        old = (original.execute_program, original._execute_verified_program,
               original._Machine.operation, original._Machine.invoke)
        for arithmetic_profile, scalar_profile in PROFILES:
            with self.subTest(arithmetic=arithmetic_profile, scalar=scalar_profile):
                factory = _BoundaryFactory()
                operation, invoke, public, helpers = selected._derive(
                    self.raw, factory, integer_arithmetic=arithmetic_profile,
                    integer_scalar=scalar_profile, return_helpers=True)
                self.assertEqual(len(helpers), 1)
                self.assertEqual(factory.events, [])
                self.assertIn("_hia_factory", public.__code__.co_freevars)
                self.assertIn("_hia_execute_verified", public.__code__.co_freevars)
                self.assertIn("_hia_factory", helpers[0].__code__.co_freevars)
                self.assertEqual(public.__kwdefaults__, original.execute_program.__kwdefaults__)
                self.assertEqual(helpers[0].__kwdefaults__,
                                 original._execute_verified_program.__kwdefaults__)
                for fn in (operation, invoke, public, *helpers):
                    self.assertIs(fn.__globals__, original.__dict__)
                bindings = dict(zip(public.__code__.co_freevars, public.__closure__))
                self.assertIs(bindings["_hia_execute_verified"].cell_contents, helpers[0])
                self.assertIs(bindings["_hia_factory"].cell_contents, factory)
                legacy_shape = selected._derive(self.raw, factory,
                    integer_arithmetic=arithmetic_profile, integer_scalar=scalar_profile)
                self.assertEqual(len(legacy_shape), 3)
        self.assertEqual(old, (original.execute_program, original._execute_verified_program,
                              original._Machine.operation, original._Machine.invoke))

    def test_01_each_complete_pinned_predecessor_retains_its_derivation(self):
        versions = []
        raw = self.raw
        while True:
            digest = sha256(raw).hexdigest()
            versions.append((digest, raw))
            if digest not in history._PACKAGE_PREDECESSORS:
                break
            previous, inverse = history._PACKAGE_PREDECESSORS[digest]
            lines = raw.splitlines(keepends=True)
            for start, stop, replacement in reversed(inverse):
                lines[start:stop] = [replacement]
            raw = b"".join(lines)
            self.assertEqual(sha256(raw).hexdigest(), previous)
        word = selected.word_runtime_source(self.raw)
        retained = selected._retained_runtime_source(self.raw)
        versions.extend(((selected.V9_RUNTIME_SHA256, word),
                         (selected.RUNTIME_SHA256, retained)))
        # Recover the independently pinned earlier opcode-membership source
        # from its complete graph predecessor and the actual five current lines.
        graph = next(raw for digest, raw in versions if digest == history.PACKAGE_GRAPH_SHA256)
        old_line = b'        elif op in {f"int.{a}.{m}" for a in ("add", "sub", "mul") for m in ("checked", "wrap")}:\n'
        current_lines = self.raw.splitlines(keepends=True)[300:305]
        self.assertEqual(graph.count(old_line), 1)
        membership = graph.replace(old_line, b"".join(current_lines))
        self.assertEqual(sha256(membership).hexdigest(), history.OPCODE_MEMBERSHIP_SHA256)
        versions.append((history.OPCODE_MEMBERSHIP_SHA256, membership))
        seen = set()
        for digest, raw in versions:
            if digest in seen:
                continue
            seen.add(digest)
            self.assertEqual(sha256(raw).hexdigest(), digest)
            for arithmetic_profile, scalar_profile in PROFILES:
                with self.subTest(source=digest, arithmetic=arithmetic_profile, scalar=scalar_profile):
                    factory = _BoundaryFactory()
                    operation, invoke, public, helpers = selected._derive(
                        raw, factory, integer_arithmetic=arithmetic_profile,
                        integer_scalar=scalar_profile, return_helpers=True)
                    self.assertEqual(factory.events, [])
                    self.assertEqual(len(helpers), int(digest in (
                        history.CURRENT_PREPARED_RUNTIME_SHA256,
                        history.CURRENT_OPCODE_MEMBERSHIP_SHA256)))
                    self.assertIs(public.__globals__, original.__dict__)
                    self.assertEqual(selected._retained_runtime_source(raw), retained)
        self.assertGreaterEqual(len(seen), 10)

    def test_02_helper_inventory_option_requires_an_exact_boolean(self):
        for value in (None, 0, 1, (), [], "true"):
            with self.subTest(value=repr(value)), self.assertRaisesRegex(ValueError, "must be explicit"):
                selected._derive(self.raw, _BoundaryFactory(), return_helpers=value)

    def test_03_unreviewed_public_private_and_opcode_sources_are_refused(self):
        changes = (
            self.raw + b"\n",
            self.raw.replace(b"checked = verify_program(program)",
                             b"checked = verify_program(None)", 1),
            self.raw.replace(b"not 1 <= max_steps <= 10_000_000",
                             b"not 0 <= max_steps <= 10_000_000", 1),
            self.raw.replace(b'elif op == "bool.not":', b'elif op == "bool.or":', 1),
            self.raw.replace(b'if ().__class__.__class__(op) is "".__class__ else',
                             b'if isinstance(op, str) else', 1),
        )
        for raw in changes:
            self.assertNotEqual(raw, self.raw)
            with self.subTest(source=sha256(raw).hexdigest()), self.assertRaises(ValueError):
                selected._derive(raw, _BoundaryFactory(), integer_arithmetic=True,
                                 integer_scalar=True, return_helpers=True)

    def test_04_public_verifies_once_before_guard_and_private_construction(self):
        factory = _BoundaryFactory()
        public = selected._derive(self.raw, factory)[2]
        verify = original.verify_program
        captured = []

        def observe_verify(program):
            factory.events.append("verify")
            checked = verify(program)
            captured.append(checked)
            return checked

        with patch.object(original, "verify_program", observe_verify):
            with self.assertRaises(_ConstructionReached):
                public(arithmetic("int.div.checked", "i8"), "calculate", [-7, 3],
                       max_steps=91, max_heap_bytes=113, max_call_depth=17)
        self.assertEqual(factory.events, ["verify", "guard", "construct"])
        self.assertEqual(len(captured), 1)
        self.assertIs(factory.constructor_arguments[0], captured[0])
        self.assertEqual(factory.constructor_arguments[1:], (91, 113, None, 17))

    def test_05_invalid_program_is_refused_before_guard_or_construction(self):
        factory = _BoundaryFactory()
        public = selected._derive(self.raw, factory)[2]
        with self.assertRaises(original.HIAProgramRejected):
            public({"invalid": True}, "calculate", [])
        self.assertEqual(factory.events, [])
        self.assertIsNone(factory.constructor_arguments)

    def test_06_post_verification_guard_rejects_before_private_body(self):
        factory = _BoundaryFactory()
        factory.reject = True
        public = selected._derive(self.raw, factory)[2]
        verify = original.verify_program

        def observe_verify(program):
            factory.events.append("verify")
            return verify(program)

        with patch.object(original, "verify_program", observe_verify):
            with self.assertRaises(_GuardRejected):
                public(arithmetic("int.div.checked", "i8"), "calculate", [-7, 3])
        self.assertEqual(factory.events, ["verify", "guard"])
        self.assertIsNone(factory.constructor_arguments)


class VmIntegerDerivedHelperNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = os.environ.get("HEPTA_HIA_VM_INTEGER_DIVREM_MANIFEST")
        cls.digest = os.environ.get("HEPTA_HIA_VM_INTEGER_DIVREM_SHA256")
        if not cls.manifest or not cls.digest:
            raise unittest.SkipTest("explicit current standalone native div/rem manifest required")

    def setUp(self):
        self.executor = selected.NativeDivRemExecutor(self.manifest, self.digest)
        self.factory = self.executor._factory
        self.assertEqual(len(self.factory._derived_helpers), 1)
        self.helper = self.factory._derived_helpers[0]
        self.program = arithmetic("int.div.checked", "i8")

    def invoke(self):
        return self.executor(self.program, "calculate", [-7, 3])

    def test_00_actual_native_result_matches_the_original_complete_report(self):
        self.assertEqual(self.invoke(), original.execute_program(self.program, "calculate", [-7, 3]))

    def test_01_private_helper_code_and_keyword_defaults_are_guarded(self):
        code = self.helper.__code__
        self.helper.__code__ = code.replace(co_name=code.co_name + "_changed")
        try:
            with self.assertRaises(selected.NativeDivRemUnknown):
                self.invoke()
        finally:
            self.helper.__code__ = code
        defaults = self.helper.__kwdefaults__
        old = defaults["max_steps"]
        defaults["max_steps"] = old + 1
        try:
            with self.assertRaises(selected.NativeDivRemUnknown):
                self.invoke()
        finally:
            defaults["max_steps"] = old
        self.factory.check()

    def test_02_private_helper_factory_cell_is_guarded(self):
        cells = dict(zip(self.helper.__code__.co_freevars, self.helper.__closure__))
        cell = cells["_hia_factory"]
        old = cell.cell_contents
        cell.cell_contents = object()
        try:
            with self.assertRaises(selected.NativeDivRemUnknown):
                self.invoke()
        finally:
            cell.cell_contents = old
        self.factory.check()

    def test_03_public_helper_cell_replacement_is_guarded(self):
        cells = dict(zip(self.factory.execute.__code__.co_freevars,
                         self.factory.execute.__closure__))
        cell = cells["_hia_execute_verified"]
        old = cell.cell_contents
        replacement = FunctionType(old.__code__, old.__globals__, old.__name__,
                                   old.__defaults__, old.__closure__)
        replacement.__kwdefaults__ = dict(old.__kwdefaults__)
        cell.cell_contents = replacement
        try:
            with self.assertRaises(selected.NativeDivRemUnknown):
                self.invoke()
        finally:
            cell.cell_contents = old
        self.factory.check()

    def test_04_helper_inventory_replacement_or_truncated_stamps_are_guarded(self):
        old = self.factory._derived_helpers
        self.factory._derived_helpers = ()
        try:
            with self.assertRaises(selected.NativeDivRemUnknown):
                self.invoke()
        finally:
            self.factory._derived_helpers = old
        stamps = self.factory.derived_stamps
        self.factory.derived_stamps = stamps[:-1]
        try:
            with self.assertRaises(selected.NativeDivRemUnknown):
                self.invoke()
        finally:
            self.factory.derived_stamps = stamps
        self.factory.check()


if __name__ == "__main__":
    unittest.main()
