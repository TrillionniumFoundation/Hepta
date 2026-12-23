"""Both explicit AArch64 layout policies retain separate admission and publication gates."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_aarch64_machine_plan as owned
from hepta import hia_machine_plan_aarch64 as captured
from hepta import hia_program_aarch64_direct as backend
from hepta.hia_core_api import build_core
from hepta.hia_machine_plan import MachinePlanRejected
from hepta.hia_program import verify_program
from tests.test_hia_aarch64_machine_plan import object_inventory

ROOT = Path(__file__).resolve().parents[1]


def plan_pair(checked, alignment=64, reverse=True):
    functions = checked.as_dict()["functions"]
    names = [fn["name"] for fn in functions]
    orders = {fn["name"]: [b["id"] for b in fn["blocks"]] for fn in functions}
    if reverse:
        names.reverse()
        for order in orders.values():
            order.reverse()
    common = {"target": owned.TARGET, "core_sha256": checked.sha256,
              "function_order": names, "block_order": orders,
              "function_alignment": alignment}
    return ({**deepcopy(common), "schema": owned.SCHEMA, "abi": owned.SCALAR_ABI},
            {**deepcopy(common), "schema": captured.SCHEMA})


class AArch64PlanInteroperabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = json.loads((ROOT / "tests/fixtures/hia_aarch64_plan_baseline.json").read_bytes())["rows"]
        cls.document = rows[-1]["document"]

    def setUp(self):
        self.checked = verify_program(self.document)

    def test_exact_schema_selects_one_validator_without_field_inference(self):
        left, right = plan_pair(self.checked)
        old_validate = owned.validate_aarch64_plan
        new_validate = captured.validate_plan
        with patch.object(owned, "validate_aarch64_plan", wraps=old_validate) as old, \
                patch.object(captured, "validate_plan", wraps=new_validate) as new:
            backend.emit_program_aarch64_direct(self.checked, machine_plan=left)
            self.assertEqual((old.call_count, new.call_count), (1, 0))
            backend.emit_program_aarch64_direct(self.checked, machine_plan=right)
            self.assertEqual((old.call_count, new.call_count), (1, 1))
        del left["abi"]
        right["abi"] = owned.SCALAR_ABI
        with self.assertRaises(MachinePlanRejected):
            backend.emit_program_aarch64_direct(self.checked, machine_plan=left)
        with self.assertRaises(captured.AArch64MachinePlanRejected):
            backend.emit_program_aarch64_direct(self.checked, machine_plan=right)

    def test_partial_owned_block_map_does_not_weaken_full_captured_map(self):
        left, right = plan_pair(self.checked, reverse=False)
        left["block_order"] = {}
        right["block_order"] = {}
        image = backend.emit_program_aarch64_direct(self.checked, machine_plan=left)
        self.assertIsNone(image.machine_plan_bytes)
        self.assertIsNone(image.machine_layout_bytes)
        with self.assertRaisesRegex(captured.AArch64MachinePlanRejected, "every Core function"):
            backend.emit_program_aarch64_direct(self.checked, machine_plan=right)
        actual = [b["id"] for b in self.checked.as_dict()["functions"][0]["blocks"]]
        left["block_order"] = {"sum": actual[::-1]}
        backend.emit_program_aarch64_direct(self.checked, machine_plan=left)
        left["block_order"]["sum"][-1] = left["block_order"]["sum"][0]
        with self.assertRaises(MachinePlanRejected):
            backend.emit_program_aarch64_direct(self.checked, machine_plan=left)

    def test_both_schemas_preserve_real_elf_alignment_bytes_and_private_symbols(self):
        original = backend.emit_program_aarch64_direct(self.checked)
        for alignment in (4, 16, 32, 64):
            with self.subTest(alignment=alignment):
                left, right = plan_pair(self.checked, alignment)
                a = backend.emit_program_aarch64_direct(self.checked, machine_plan=left)
                b = backend.emit_program_aarch64_direct(self.checked, machine_plan=right)
                self.assertEqual(a.object_bytes, b.object_bytes)
                self.assertEqual(a.text_bytes, b.text_bytes)
                self.assertEqual(dict(a.function_frames), dict(original.function_frames))
                self.assertNotEqual(a.machine_plan_sha256, b.machine_plan_sha256)
                for image in (a, b):
                    text, section_alignment, symbols = object_inventory(image.object_bytes)
                    self.assertEqual(text, image.text_bytes)
                    self.assertEqual(section_alignment, max(16, alignment))
                    self.assertTrue(all(row["offset"] % alignment == 0 for row in symbols))
                layout = json.loads(b.machine_layout_bytes)
                self.assertEqual(layout["object_sha256"], sha256(a.object_bytes).hexdigest())
                self.assertEqual(layout["machine_plan_sha256"], b.machine_plan_sha256)

    def test_borrowed_abi_keeps_explicit_owned_binding_and_both_actual_wrappers(self):
        document = json.loads((ROOT / "examples/hia_safe_core/read_byte.core.hepta").read_bytes())
        checked = verify_program(document)
        left, right = plan_pair(checked)
        foreign = (("read_byte", 64),)
        with self.assertRaisesRegex(MachinePlanRejected, "ABI"):
            backend.emit_program_aarch64_direct(checked, machine_plan=left,
                                                foreign_buffer_exports=foreign)
        left["abi"] = owned.BORROWED_ABI
        a = backend.emit_program_aarch64_direct(checked, machine_plan=left,
                                                foreign_buffer_exports=foreign)
        b = backend.emit_program_aarch64_direct(checked, machine_plan=right,
                                                foreign_buffer_exports=foreign)
        self.assertEqual(a.object_bytes, b.object_bytes)
        self.assertEqual(a.profile, b.profile)
        self.assertEqual(a.foreign_buffer_exports, b.foreign_buffer_exports)

    def test_publication_preserves_explicit_owned_and_immutable_captured_contracts(self):
        left, right = plan_pair(self.checked)
        a = backend.emit_program_aarch64_direct(self.checked, machine_plan=left)
        b = backend.emit_program_aarch64_direct(self.checked, machine_plan=right)
        with tempfile.TemporaryDirectory(prefix="hia-a64-plan-interop-") as temporary:
            root = Path(temporary)
            missing = root / "owned-missing.o"
            with self.assertRaisesRegex(backend.HIAProgramAArch64DirectRejected, "E_HIA_PROGRAM_ORIGIN"):
                backend.compile_program_aarch64_direct(a, program=self.checked, output=missing)
            self.assertFalse(missing.exists())
            own_receipt = backend.compile_program_aarch64_direct(
                a, program=self.checked, output=root / "owned.o", machine_plan=left)
            new_receipt = backend.compile_program_aarch64_direct(
                b, program=self.checked, output=root / "captured.o")
            self.assertNotIn("machine_plan", own_receipt)
            self.assertNotIn("machine_layout", own_receipt)
            self.assertEqual(new_receipt["machine_plan"], right)
            self.assertEqual((root / "owned.o").read_bytes(), (root / "captured.o").read_bytes())
            for image, plan in ((a, right), (b, left)):
                wrong = root / "cross-policy.o"
                with self.assertRaises(ValueError):
                    backend.compile_program_aarch64_direct(
                        image, program=self.checked, output=wrong, machine_plan=plan)
                self.assertFalse(wrong.exists())
            old_raw = captured.canonical(left)
            forged = replace(b, machine_plan_bytes=old_raw,
                             machine_plan_sha256=sha256(old_raw).hexdigest())
            with self.assertRaisesRegex(captured.AArch64MachinePlanRejected, "full-layout schema"):
                backend.compile_program_aarch64_direct(
                    forged, program=self.checked, output=root / "forged.o")
            self.assertFalse((root / "forged.o").exists())

    def test_captured_schema_never_uses_a_selected_native_policy_or_core_fallback(self):
        _, plan = plan_pair(self.checked)
        with tempfile.TemporaryDirectory(prefix="hia-a64-plan-selection-") as temporary:
            output = Path(temporary) / "refused.o"
            with patch.dict(os.environ, {"HEPTA_HIA_MACHINE_PLAN_MANIFEST": "selected"}), \
                    patch("hepta.hia_program.verify_program",
                          side_effect=AssertionError("Core entered before selection refusal")) as core, \
                    patch("hepta.hia_machine_plan.native_implementation_identity",
                          side_effect=AssertionError("native layout owner entered")) as owner:
                for action in (
                        lambda: backend.emit_program_aarch64_direct(self.checked, machine_plan=plan),
                        lambda: build_core(self.checked.canonical_bytes, output,
                                           backend="aarch64-direct", machine_plan=plan)):
                    with self.assertRaisesRegex(backend.HIAProgramAArch64DirectRejected,
                                                "native helper selections"):
                        action()
                core.assert_not_called()
                owner.assert_not_called()
            self.assertFalse(output.exists())

    def test_late_selected_owner_does_not_rebind_captured_publication(self):
        _, plan = plan_pair(self.checked)
        image = backend.emit_program_aarch64_direct(self.checked, machine_plan=plan)
        with tempfile.TemporaryDirectory(prefix="hia-a64-plan-late-owner-") as temporary:
            output = Path(temporary) / "refused.o"
            with patch.dict(os.environ, {"HEPTA_HIA_MACHINE_PLAN_MANIFEST": "selected"}):
                with self.assertRaisesRegex(backend.HIAProgramAArch64DirectRejected,
                                            "native helper selections"):
                    backend.compile_program_aarch64_direct(image, program=self.checked, output=output)
            self.assertFalse(output.exists())

    def test_explicit_captured_argument_cannot_mutate_the_returned_receipt(self):
        _, plan = plan_pair(self.checked)
        image = backend.emit_program_aarch64_direct(self.checked, machine_plan=plan)
        expected = deepcopy(plan)
        emit = backend.emit_program_aarch64_direct
        def changed_after_emit(*args, **kwargs):
            result = emit(*args, **kwargs)
            plan["schema"] = owned.SCHEMA
            plan["function_order"].clear()
            return result
        with tempfile.TemporaryDirectory(prefix="hia-a64-plan-mutable-") as temporary:
            output = Path(temporary) / "image.o"
            with patch.object(backend, "emit_program_aarch64_direct", side_effect=changed_after_emit):
                receipt = backend.compile_program_aarch64_direct(
                    image, program=self.checked, output=output, machine_plan=plan)
            self.assertNotEqual(plan, expected)
            self.assertEqual(receipt["machine_plan"], expected)
            self.assertEqual(receipt["machine_plan_sha256"], sha256(captured.canonical(expected)).hexdigest())
            self.assertEqual(output.read_bytes(), image.object_bytes)

    def test_unknown_schema_refuses_in_both_original_error_families(self):
        left, _ = plan_pair(self.checked)
        for value in ({}, {"schema": "hepta.hia.agent.machine-plan.v4"}, [], "unknown"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError) as refusal:
                    backend.emit_program_aarch64_direct(self.checked, machine_plan=value)
                self.assertIsInstance(refusal.exception, MachinePlanRejected)
                self.assertIsInstance(refusal.exception, captured.AArch64MachinePlanRejected)
        left["target"] = "aarch64-linux-android"
        with self.assertRaises(MachinePlanRejected):
            backend.emit_program_aarch64_direct(self.checked, machine_plan=left)


class AArch64PlanLinkerTests(unittest.TestCase):
    """Explicit tool-bearing gate; source-only selectors do not run this class."""
    def test_real_relocatable_link_preserves_both_alignments_after_short_input_text(self):
        from hepta.clang_capture import run_bounded
        from hepta.hia_machine_aarch64_elf import write_elf_object
        linker = os.environ.get("HIA_AARCH64_PLAN_LINKER")
        if not linker or not Path(linker).is_absolute() or not Path(linker).is_file():
            raise RuntimeError("HIA_AARCH64_PLAN_LINKER requires the selected absolute ld.lld path")
        rows = json.loads((ROOT / "tests/fixtures/hia_aarch64_plan_baseline.json").read_bytes())["rows"]
        checked = verify_program(rows[-1]["document"])
        # This single RET is a preceding input section, not an executed caller.
        prefix = write_elf_object(b"\xc0\x03\x5f\xd6", [
            {"name": "alignment_prefix", "offset": 0, "size": 4, "global": True}], [])
        controls = [(None, 4)]
        for alignment in (4, 16, 32, 64):
            controls.extend((plan, alignment) for plan in plan_pair(checked, alignment))
        with tempfile.TemporaryDirectory(prefix="hia-a64-plan-linker-") as temporary:
            root = Path(temporary)
            first = root / "prefix.o"
            first.write_bytes(prefix)
            for index, (plan, alignment) in enumerate(controls):
                with self.subTest(schema=None if plan is None else plan["schema"],
                                  alignment=alignment):
                    image = backend.emit_program_aarch64_direct(checked, machine_plan=plan)
                    original_text, original_alignment, original_symbols = object_inventory(image.object_bytes)
                    self.assertEqual(original_alignment, max(16, alignment))
                    source, output = root / f"input-{index}.o", root / f"linked-{index}.o"
                    source.write_bytes(image.object_bytes)
                    result = run_bounded([linker, "-r", str(first), str(source), "-o", str(output)],
                                         cwd=ROOT, timeout=45,
                                         stdout_limit=65536, stderr_limit=262144)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    text, combined_alignment, symbols = object_inventory(output.read_bytes())
                    self.assertEqual(combined_alignment, max(16, alignment))
                    combined = {row["name"]: row for row in symbols}
                    offsets = set()
                    for row in original_symbols:
                        actual = combined[row["name"]]
                        self.assertEqual(actual["size"], row["size"])
                        self.assertEqual(actual["offset"] % alignment, 0)
                        offsets.add(actual["offset"] - row["offset"])
                    self.assertEqual(len(offsets), 1)
                    shift, = offsets
                    self.assertGreaterEqual(shift, 4)
                    self.assertEqual(shift % max(16, alignment), 0)
                    self.assertEqual(text[shift:shift + len(original_text)], original_text)


if __name__ == "__main__":
    unittest.main()
