"""Actual A64 layout bytes, binding refusals and independently executed HIA policy."""
from __future__ import annotations

from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import ctypes
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_aarch64_machine_plan as plans
from hepta.hia_core_api import build_core, build_profiles
from hepta.hia_machine_plan import MachinePlanRejected, validate_plan
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import (
    emit_program_aarch64_direct, compile_program_aarch64_direct,
    HIAProgramAArch64DirectRejected)
from tests.test_hia_machine_plan import call_document, explicit_plan as x64_plan
from tools.qualify_hia_machine_registers import fixture

ROOT = Path(__file__).resolve().parents[1]


def explicit_plan(checked, *, borrowed=False, **changes):
    plan = {"schema": plans.SCHEMA, "target": plans.TARGET,
            "abi": plans.BORROWED_ABI if borrowed else plans.SCALAR_ABI,
            "core_sha256": checked.sha256, "block_order": {},
            "function_order": [fn["name"] for fn in checked.as_dict()["functions"]],
            "function_alignment": 4}
    plan.update(changes)
    return plan


def object_inventory(raw):
    """Independent finite ELF table observation, without the production writer."""
    header = struct.unpack_from("<16sHHIQQQIHHHHHH", raw)
    if header[2] != 183:
        raise AssertionError("expected actual AArch64 ELF")
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, header[6] + i * 64)
                for i in range(header[12])]
    def data(row):
        return raw[row[4]:row[4] + row[5]]
    def string(table, offset):
        return table[offset:table.index(b"\0", offset)].decode("ascii")
    names = data(sections[header[13]])
    named = {string(names, row[0]): row for row in sections}
    symtab = named[".symtab"]
    strings = data(sections[symtab[6]])
    symbols = []
    for at in range(symtab[4], symtab[4] + symtab[5], symtab[9]):
        name, info, other, section, offset, size = struct.unpack_from("<IBBHQQ", raw, at)
        if info & 15 == 2 and section == 1:
            symbols.append({"name": string(strings, name), "offset": offset,
                            "size": size, "public": bool(info >> 4)})
    return data(named[".text"]), named[".text"][8], symbols


class AArch64LayoutSourceTests(unittest.TestCase):
    def test_none_retains_four_original_ec05_objects_and_canonical_plan_bytes(self):
        # Captured from pristine ec05, before the implementation was changed.
        cases = [
            (call_document(), (), "d38df1ad5ef1c3955779256f69dcc0cf712f0bb1cc4e771d029d968e3dc5f574"),
            (fixture()[0], (), "29a537cdeb13341fd9bb700558d36c0167bb28c6b2cbc42c1fd367501801d856"),
            (json.loads((ROOT / "examples/hia_safe_core/read_byte.core.hepta").read_bytes()),
             (("read_byte", 64),), "063892b9c72c492b658ec6722549d7706980a7ffa4dec87a2a6ba679dc8a427d"),
            (json.loads((ROOT / "examples/hia_safe_core/guarded_update.core.hepta").read_bytes()),
             (("update_byte", 64),), "2219d1fa22e1c4998b56081ffc21b72e0fb48ac3f0e829759167e47b9495ccea"),
        ]
        for document, foreign, expected in cases:
            checked = verify_program(document)
            with self.subTest(core=checked.sha256):
                original = emit_program_aarch64_direct(checked, foreign_buffer_exports=foreign)
                planned = emit_program_aarch64_direct(checked, foreign_buffer_exports=foreign,
                    machine_plan=explicit_plan(checked, borrowed=bool(foreign)))
                self.assertEqual(original.sha256, expected)
                self.assertEqual(original.object_bytes, planned.object_bytes)
                self.assertEqual(original.text_bytes, planned.text_bytes)
                self.assertEqual(original.function_frames, planned.function_frames)
                self.assertIsNone(original.machine_plan_sha256)
                self.assertIsNotNone(planned.machine_plan_sha256)

    def test_generated_owner_fits_original_native_block_limits(self):
        # The installed policy is compiled by the bounded native bootstrap.
        # A hosted Core VM accepts larger functions and cannot establish this.
        from hepta.hia_agent_assembly import assemble_program
        source = (ROOT / "examples/hia_bootstrap/machine_plan.hepta").read_bytes()
        policy = assemble_program(source).as_dict()
        limits = json.loads((ROOT / "docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())["limits"]
        self.assertEqual(limits["blocks_per_function"], 256)
        self.assertLessEqual(len(policy["functions"]), limits["functions"])
        self.assertLessEqual(sum(len(fn["blocks"]) for fn in policy["functions"]),
                             limits["blocks_total"])
        for fn in policy["functions"]:
            with self.subTest(function=fn["name"]):
                self.assertLessEqual(len(fn["blocks"]), limits["blocks_per_function"])

    def test_requested_permutations_and_alignment_reach_actual_elf_bytes(self):
        checked = verify_program(fixture()[0])
        document = checked.as_dict()
        canonical = emit_program_aarch64_direct(checked)
        for alignment in (4, 16, 32, 64):
            plan = explicit_plan(checked,
                function_order=[fn["name"] for fn in reversed(document["functions"])],
                block_order={fn["name"]: [b["id"] for b in reversed(fn["blocks"])]
                             for fn in document["functions"]},
                function_alignment=alignment)
            with self.subTest(alignment=alignment):
                image = emit_program_aarch64_direct(checked, machine_plan=plan)
                text, actual_alignment, symbols = object_inventory(image.object_bytes)
                self.assertEqual(text, image.text_bytes)
                self.assertEqual(actual_alignment, max(16, alignment))
                self.assertNotEqual(text, canonical.text_bytes)
                self.assertEqual(dict(image.function_frames), dict(canonical.function_frames))
                ordered = sorted(symbols, key=lambda row: row["offset"])
                actual_private = [row["name"] for row in ordered if not row["public"]]
                expected_private = ["__hia_aarch64_fn_" + str(i)
                                    for i in reversed(range(len(document["functions"])))]
                self.assertEqual(actual_private, expected_private)
                cursor = 0
                for symbol in ordered:
                    start, end = symbol["offset"], symbol["offset"] + symbol["size"]
                    self.assertEqual(start % alignment, 0, symbol["name"])
                    self.assertEqual(text[cursor:start], b"\x1f\x20\x03\xd5" * ((start - cursor) // 4))
                    for at in range(start, end, 4):
                        instruction, = struct.unpack_from("<I", text, at)
                        if instruction & 0xfc000000 == 0x14000000:
                            displacement = instruction & 0x03ffffff
                            if displacement & 0x02000000:
                                displacement -= 0x04000000
                            self.assertTrue(start <= at + 4 * displacement < end)
                    cursor = end
                self.assertEqual(text[cursor:], b"\x1f\x20\x03\xd5" * ((len(text) - cursor) // 4))

    def test_target_core_abi_and_finite_choice_refusals(self):
        checked = verify_program(call_document())
        base = explicit_plan(checked)
        changes = [
            {"schema": "hepta.hia.agent.machine-plan.v2"},
            {"target": "arm64-apple-macos13"}, {"target": "aarch64-linux-android"},
            {"core_sha256": "0" * 64}, {"abi": plans.BORROWED_ABI},
            {"block_order": []}, {"block_order": {"missing": []}},
            {"block_order": {"answer": ["entry", "entry"]}},
            {"function_order": ["answer", "answer"]}, {"function_order": ["answer"]},
            {"function_alignment": True}, {"function_alignment": 1}, {"function_alignment": 8},
            {"function_alignment": 128}, {"function_alignment": 16.0},
            {"value_registers": {}}, {"instruction_selection": {}}, {"raw_bytes": "c0035fd6"},
        ]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(MachinePlanRejected):
                emit_program_aarch64_direct(checked, machine_plan={**base, **change})
        with self.assertRaises(MachinePlanRejected):
            validate_plan(checked, base)
        with self.assertRaises(MachinePlanRejected):
            emit_program_aarch64_direct(checked, machine_plan=x64_plan(checked))
        forged_document = checked.as_dict()
        forged_document["functions"][0]["blocks"][0]["term"]["values"] = ["undefined_value"]
        forged = replace(checked, canonical_bytes=json.dumps(
            forged_document, sort_keys=True, separators=(",", ":")).encode())
        with self.assertRaisesRegex(ValueError, "E_HIA_SSA"):
            emit_program_aarch64_direct(forged,
                                        machine_plan={**base, "core_sha256": forged.sha256})

    def test_v2_authoring_keeps_exact_core_identity_for_aarch64_layout(self):
        from hepta.hia_agent_assembly import assemble_program, canonicalize_assembly
        source = """hia-asm.v2 hepta.hia.program.v8 aarch64_layout_author
exports(transform)
fn helper(x:u8) -> (u8) effects() entry(start)
block start(*)
  three:u8 = const 3
  result:u8 = int.add.wrap(x,three)
  ret(result)
end
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
  result:u8 = call helper(x)
  ret(result)
end
"""
        original = assemble_program(source)
        normalized = canonicalize_assembly(source, include_provenance=True)
        canonical = assemble_program(normalized["source"])
        self.assertEqual(canonical.canonical_bytes, original.canonical_bytes)
        self.assertEqual(canonical.sha256, original.sha256)
        self.assertFalse(normalized["implicit_core_version_upgrade"])
        baseline = emit_program_aarch64_direct(original)
        plan = explicit_plan(original, function_order=["transform", "helper"],
                             function_alignment=32)
        planned = emit_program_aarch64_direct(canonical, machine_plan=plan)
        self.assertEqual(planned.core_sha256, original.sha256)
        self.assertEqual(planned.exports, ("transform",))
        self.assertNotEqual(planned.object_bytes, baseline.object_bytes)
        text, alignment, symbols = object_inventory(planned.object_bytes)
        self.assertEqual(text, planned.text_bytes)
        self.assertEqual(alignment, 32)
        self.assertTrue(all(row["offset"] % 32 == 0 for row in symbols))

    def test_mutable_and_foreign_plan_data_are_not_authority(self):
        checked = verify_program(call_document())
        original = explicit_plan(checked)
        frozen = plans.validate_aarch64_plan(checked, original,
                                             target=plans.TARGET, abi=plans.SCALAR_ABI)
        original["function_order"].reverse()
        original["block_order"]["answer"] = ["invalid"]
        self.assertEqual(frozen, explicit_plan(checked))
        called = []
        class Hook(dict):
            def __deepcopy__(self, memo):
                called.append("deepcopy")
                return {}
        for value in (Hook(explicit_plan(checked)),
                      {**explicit_plan(checked), "block_order": Hook()}):
            with self.assertRaises(MachinePlanRejected):
                plans.validate_aarch64_plan(checked, value, target=plans.TARGET, abi=plans.SCALAR_ABI)
        cyclic = explicit_plan(checked)
        cyclic["block_order"]["cycle"] = cyclic
        with self.assertRaises(MachinePlanRejected):
            plans.validate_aarch64_plan(checked, cyclic, target=plans.TARGET, abi=plans.SCALAR_ABI)
        self.assertEqual(called, [])

    def test_publication_rebinds_plan_and_other_arm_profiles_still_refuse(self):
        checked = verify_program(call_document())
        plan = explicit_plan(checked, function_alignment=32)
        image = emit_program_aarch64_direct(checked, machine_plan=plan)
        with tempfile.TemporaryDirectory(prefix="hia-aarch64-plan-publish-") as temporary:
            output = Path(temporary) / "program.o"
            with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, "E_HIA_PROGRAM_ORIGIN"):
                compile_program_aarch64_direct(image, program=checked, output=output,
                                                machine_plan={**plan, "function_alignment": 64})
            self.assertFalse(output.exists())
            result = build_core(checked.canonical_bytes, output, backend="aarch64-direct",
                                machine_plan=plan)
            self.assertEqual(output.read_bytes(), image.object_bytes)
            self.assertEqual(result["machine_plan_sha256"], image.machine_plan_sha256)
            self.assertTrue(all(row["checked"] for row in result["machine_plan_preservation_checks"]))
            self.assertFalse(result["claims"]["native_execution_qualified"])
            for backend in ("macos-arm64-scalar-object-hosted", "android-arm64-scalar-object-hosted"):
                unused = Path(temporary) / (backend + ".o")
                with self.subTest(backend=backend), self.assertRaises(ValueError):
                    build_core(checked.canonical_bytes, unused, backend=backend, machine_plan=plan)
                self.assertFalse(unused.exists())
        declared = build_profiles()["aarch64-direct"]["machine_plan"]
        self.assertEqual(declared["schema"], plans.SCHEMA)
        self.assertEqual(declared["function_alignments"], sorted(plans.ALIGNMENTS))
        self.assertFalse(declared["instruction_selection"])
        self.assertFalse(declared["value_registers"])

    def test_unsupported_native_owner_combinations_refuse_before_core_or_publication(self):
        checked = verify_program(call_document())
        plan = explicit_plan(checked)
        with tempfile.TemporaryDirectory(prefix="hia-aarch64-plan-selection-") as temporary:
            output = Path(temporary) / "unused.o"
            for selector, selected_plan in (
                ("HEPTA_HIA_MACHINE_PLAN_MANIFEST", None),
                ("HEPTA_HIA_CORE_ADMISSION_MANIFEST", plan),
                ("HEPTA_HIA_UNREVIEWED_MANIFEST", plan)):
                with self.subTest(selector=selector), patch.dict(os.environ, {selector: "selected"}):
                    with patch("hepta.hia_program.verify_program",
                               side_effect=AssertionError("unselected Core owner reached")) as admission:
                        with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, "native helper selections"):
                            build_core(checked.canonical_bytes, output, backend="aarch64-direct",
                                        machine_plan=selected_plan)
                        admission.assert_not_called()
                self.assertFalse(output.exists())


    def test_independent_core_vm_executes_hia_layout_admission_and_refusals(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_machine_plan_native import SOURCE, NativeMachinePlan
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        interpreted = assemble_program(SOURCE.read_bytes())
        code = interpreted.as_dict()["functions"][0]
        entries, resources = [], []
        def entry(source, source_size, output, output_size, workspace, workspace_size):
            raw = ctypes.string_at(source, source_size)
            owners = [_Owner(-1, bytearray(raw)),
                      _Owner(-2, bytearray(ctypes.string_at(output, output_size))),
                      _Owner(-3, bytearray(ctypes.string_at(workspace, workspace_size)))]
            machine = _Machine(interpreted, 12_000_000, 64 << 20, None, 128)
            entries.append(struct.unpack_from("<Q", owners[2].data)[0])
            result = machine.invoke(code, [_View(owners[0], False),
                _View(owners[1], True), _View(owners[2], True)])[0]
            self.assertEqual(bytes(owners[0].data), raw)
            for destination, owner in ((output, owners[1]), (workspace, owners[2])):
                ctypes.memmove(destination, bytes(owner.data), len(owner.data))
            resources.append(machine.resources())
            return result
        owner = NativeMachinePlan.__new__(NativeMachinePlan)
        owner._entry = entry  # Explicit VM policy observation, not a native mapping.
        checked = verify_program(call_document())
        plan = explicit_plan(checked, function_order=["twice", "answer"], function_alignment=64)
        with patch.object(plans, "_reference_validate_aarch64_plan",
                          side_effect=AssertionError("reference policy entered")):
            self.assertEqual(owner.validate_aarch64(checked, plan,
                target=plans.TARGET, abi=plans.SCALAR_ABI), plan)
            self.assertEqual(entries, [0, 1, 3, 32, 4])
            for update, reason in (({"target": "aarch64-linux-android"}, "target"),
                                   ({"abi": plans.BORROWED_ABI}, "ABI")):
                with self.subTest(update=update), self.assertRaisesRegex(MachinePlanRejected, reason):
                    owner.validate_aarch64(checked, {**plan, **update},
                                            target=plans.TARGET, abi=plans.SCALAR_ABI)
            with self.assertRaisesRegex(MachinePlanRejected, "unknown plan schema"):
                owner.validate(checked, plan, owner.witness)
            with self.assertRaisesRegex(MachinePlanRejected, "unknown plan schema"):
                owner.validate_aarch64(checked, x64_plan(checked),
                                        target=plans.TARGET, abi=plans.SCALAR_ABI)
        self.assertTrue(all(row["live_owners"] == row["live_local_loans"] == 0 for row in resources))


class AArch64LayoutNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The original builder requires an explicit matching-source cold receipt
        # (or explicitly labelled development fixture); no implicit compilation.
        from tests.test_hia_machine_plan_native import MachinePlanNativeTests
        MachinePlanNativeTests.setUpClass.__func__(cls)

    def selected(self):
        from hepta.hia_machine_plan_native import SELECTOR
        stack = ExitStack()
        stack.enter_context(patch.dict(os.environ, {SELECTOR: str(self.manifest)}))
        stack.enter_context(patch.object(plans, "_reference_validate_aarch64_plan",
            side_effect=AssertionError("reference AArch64 plan owner entered")))
        return stack

    def test_actual_hia_owner_emits_identical_finite_choices_and_rejects_wrong_bindings(self):
        plan = explicit_plan(self.program,
            function_order=[fn["name"] for fn in reversed(self.program.as_dict()["functions"])],
            block_order={fn["name"]: [b["id"] for b in reversed(fn["blocks"])]
                         for fn in self.program.as_dict()["functions"]},
            function_alignment=64)
        expected = emit_program_aarch64_direct(self.program, machine_plan=plan)
        with self.selected():
            actual = emit_program_aarch64_direct(self.program, machine_plan=plan)
            self.assertEqual(actual.object_bytes, expected.object_bytes)
            self.assertEqual(actual.text_bytes, expected.text_bytes)
            self.assertEqual(actual.machine_plan_sha256, expected.machine_plan_sha256)
            self.assertNotEqual(actual.implementation_sha256, expected.implementation_sha256)
            for changes, reason in (
                ({"target": "aarch64-linux-android"}, "target"),
                ({"abi": plans.BORROWED_ABI}, "ABI"),
                ({"core_sha256": "0" * 64}, "different Core"),
                ({"function_alignment": True}, "alignment"),
                ({"function_order": []}, "function order"),
                ({"block_order": {"swap_loop": ["entry", "loop", "body", "body"]}}, "block order"),
                ({"value_registers": {}}, "unreviewed fields")):
                with self.subTest(changes=changes), self.assertRaisesRegex(MachinePlanRejected, reason):
                    emit_program_aarch64_direct(self.program, machine_plan={**plan, **changes})
            with self.assertRaisesRegex(MachinePlanRejected, "unknown plan schema"):
                self.native.validate(self.program, plan, self.native.witness)
            with self.assertRaisesRegex(MachinePlanRejected, "unknown plan schema"):
                self.native.validate_aarch64(self.program, x64_plan(self.program),
                                              target=plans.TARGET, abi=plans.SCALAR_ABI)

    def test_actual_hia_capture_is_consumed_after_caller_mutates_original_plan(self):
        from hepta.hia_machine_plan_native import NativeMachinePlan
        original = NativeMachinePlan.validate_aarch64
        plan = explicit_plan(self.program)
        frozen = deepcopy(plan)
        expected = emit_program_aarch64_direct(self.program, machine_plan=frozen)
        def mutate(owner, checked, incoming, *, target, abi):
            result = original(owner, checked, incoming, target=target, abi=abi)
            incoming["function_order"].reverse()
            incoming["function_alignment"] = 64
            incoming["block_order"]["missing"] = []
            return result
        with self.selected(), patch.object(NativeMachinePlan, "validate_aarch64", mutate):
            actual = emit_program_aarch64_direct(self.program, machine_plan=plan)
        self.assertNotEqual(plan, frozen)
        self.assertEqual(actual.object_bytes, expected.object_bytes)
        self.assertEqual(actual.machine_plan_sha256, expected.machine_plan_sha256)

    def test_selected_native_owner_cannot_disappear_during_emission(self):
        from hepta.hia_machine_plan_native import NativeMachinePlan, SELECTOR
        original = NativeMachinePlan.validate_aarch64
        def drop_selector(owner, checked, incoming, *, target, abi):
            result = original(owner, checked, incoming, target=target, abi=abi)
            os.environ.pop(SELECTOR)
            return result
        with tempfile.TemporaryDirectory(prefix="hia-aarch64-native-owner-drift-") as temporary:
            output = Path(temporary) / "unused.o"
            with self.selected(), patch.object(NativeMachinePlan, "validate_aarch64", drop_selector):
                with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, "E_HIA_PROGRAM_STALE"):
                    build_core(self.program.canonical_bytes, output, backend="aarch64-direct",
                                machine_plan=explicit_plan(self.program))
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
