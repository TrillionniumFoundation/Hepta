"""Source/observer refusal controls; these tests make no phone-execution claim."""
from hashlib import sha256
from pathlib import Path
import os
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_android_arm64_direct import (
    PROFILE, TARGET, AndroidArm64DirectRejected, android_arm64_direct_object_profile,
    build_android_arm64_direct_object, emit_android_arm64_direct_object,
)
from hepta.hia_core_api import build_core, build_profiles
from hepta.hia_machine_aarch64_direct import A64Code
from hepta.hia_program import verify_program
from hepta.hia_routes import route_inventory
from tools.hia_android_word_elf import relocated_text
from tools.hia_android_word_fixtures import scenarios, observed_caller, fixture_files, wrappers
from tools.hia_aarch64_word_memory_fixtures import owned_case, borrowed_case, borrowed_rows, bounds_case, bounds_rows
from tools.qualify_hia_android_arm64_word_memory import WHOLE_SECONDS, CLEANUP_RESERVE_SECONDS, validate_observer
from tools.hia_word_memory_cases import WORD_OPS, foreign_program, owned_program


class AndroidArm64DirectSourceTests(unittest.TestCase):
    def setUp(self):
        self.selection = patch.dict(os.environ, {k: v for k, v in os.environ.items()
            if not (k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST"))}, clear=True)
        self.selection.start()
        self.addCleanup(self.selection.stop)
        temporary = tempfile.TemporaryDirectory(prefix="android-word-source-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def test_public_android_profile_produces_actual_word_objects(self):
        with patch("subprocess.Popen", side_effect=AssertionError("external codegen")), \
             patch("hepta.hia_program_aarch64_direct.emit_program_aarch64_direct",
                   side_effect=AssertionError("Linux producer is not Android production")):
            receipt = build_core(owned_program(), self.root / "word.o", backend="android-arm64-direct-object-hosted")
        self.assertEqual((receipt["target"], receipt["profile"]), (TARGET, PROFILE))
        self.assertEqual(receipt["artifact_sha256"], sha256((self.root / "word.o").read_bytes()).hexdigest())
        self.assertTrue(set(WORD_OPS) <= set(receipt["opcodes"]))
        self.assertEqual(struct.unpack_from("<H", (self.root / "word.o").read_bytes(), 18)[0], 183)
        for claim in ("native_execution_qualified", "bionic_jni_or_app_delivery_qualified", "self_hosted_compiler"):
            self.assertFalse(receipt[claim])
        for name in ("hia_android_arm64_direct.py", "hia_program_aarch64_direct.py"):
            self.assertIn(name, receipt["source_identity"])

    def test_explicit_borrowed_bytes_have_their_actual_android_descriptor(self):
        receipt = build_core(foreign_program(), self.root / "borrowed.o",
            backend="android-arm64-direct-object-hosted", foreign_buffer_exports=(("f0", 64),))
        self.assertEqual(receipt["foreign_buffer_exports"], [["f0", 64]])
        self.assertEqual(receipt["exports"], ["f0"])
        self.assertEqual(receipt["profile"], PROFILE)
        self.assertEqual(build_profiles()["android-arm64-direct-object-hosted"]["target"], TARGET)
        route = next(r for r in route_inventory()["backends"] if r["backend"] == "android-arm64-direct-object-hosted")
        self.assertFalse(route["mcp_producer_available"])
        descriptor = android_arm64_direct_object_profile()
        descriptor["opcodes"].clear()
        self.assertTrue(android_arm64_direct_object_profile()["opcodes"])

    def test_wrong_target_plan_and_helper_refuse_before_admission(self):
        with patch("hepta.hia_android_arm64_direct.verify_program", side_effect=AssertionError("admission occurred")):
            for options in ({"target": "aarch64-unknown-linux-gnu"}, {"target": "arm64-apple-macos13"}, {"machine_plan": {}}):
                with self.subTest(options=options), self.assertRaises(AndroidArm64DirectRejected):
                    build_android_arm64_direct_object(b"invalid", self.root / "no.o", **options)
            with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "/unselected"}), \
                 self.assertRaises(AndroidArm64DirectRejected):
                build_android_arm64_direct_object(b"invalid", self.root / "no.o")
        self.assertFalse((self.root / "no.o").exists())

    def test_existing_and_symlink_destinations_remain_unchanged(self):
        existing = self.root / "owned.o"
        existing.write_bytes(b"existing exact owner")
        with self.assertRaises(AndroidArm64DirectRejected):
            build_android_arm64_direct_object(owned_program(), existing)
        self.assertEqual(existing.read_bytes(), b"existing exact owner")
        link = self.root / "alias.o"
        link.symlink_to(existing)
        with self.assertRaises(AndroidArm64DirectRejected):
            build_android_arm64_direct_object(owned_program(), link)
        self.assertTrue(link.is_symlink())

    def test_source_change_during_publication_withdraws_only_own_output(self):
        from hepta import hia_android_arm64_direct as module
        original, publication = module._source_identity, module.publish_verified
        changed = False
        def publish(*args):
            nonlocal changed
            value = publication(*args)
            changed = True
            return value
        def identity():
            result = original()
            return result + (("changed", "0" * 64),) if changed else result
        with patch.object(module, "publish_verified", side_effect=publish), \
             patch.object(module, "_source_identity", side_effect=identity), \
             self.assertRaisesRegex(AndroidArm64DirectRejected, "during.*publication"):
            build_android_arm64_direct_object(owned_program(), self.root / "stale.o")
        self.assertFalse((self.root / "stale.o").exists())

    def test_reserved_and_callee_saved_scratch_registers_cannot_be_selected(self):
        for register in ("x18", *["x" + str(i) for i in range(19, 29)]):
            with self.subTest(register=register), self.assertRaises(ValueError):
                A64Code().mov_imm(register, 123)
        image = emit_android_arm64_direct_object(verify_program(owned_program()))
        self.assertTrue(all(frame % 16 == 0 for _, frame in image.function_frames))


class AndroidWordObserverControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs = scenarios()

    def test_original_word_documents_callers_and_full_denominator_are_preserved(self):
        old = [owned_case(), borrowed_case(borrowed_rows())]
        old += [bounds_case(i, row) for i, row in enumerate(bounds_rows())]
        for actual, original in zip(self.specs, old):
            for key in ("name", "document", "caller", "expected_lines", "foreign"):
                self.assertEqual(actual[key], original[key])
        self.assertEqual(len(self.specs), 48)
        self.assertEqual(sum(len(s["rows"]) for s in self.specs), 720)
        self.assertEqual(sum(s["trap"] for s in self.specs), 45)
        self.assertEqual(sum(len(s["rows"]) for s in self.specs if not s["trap"]), 675)
        self.assertEqual(len(fixture_files(self.specs)), 145)
        self.assertEqual((WHOLE_SECONDS, CLEANUP_RESERVE_SECONDS), (240, 45))

    def test_only_independent_caller_entry_exit_and_calls_are_observed(self):
        for spec in self.specs:
            caller, definitions = observed_caller(spec)
            recovered = caller.removeprefix("extern void hia_observer_finish(__UINT32_TYPE__);\n").replace(
                "\n    hia_observer_finish(code);", "", 1)
            self.assertEqual(recovered, spec["caller"])
            self.assertIn("-D_start=hia_case_start", definitions)
            self.assertTrue(wrappers(spec["document"], spec["foreign"]))

    def output(self, *, trap=False):
        text, address = b"\xc0\x03\x5f\xd6", 0x400100
        state = [7, 0x1000, 0x1000, *[0x13579bdf24680000 | i for i in range(19, 30)], 0x9876, 0x9876]
        spec = {"trap": trap, "rows": [{"expected": 134 if trap else 7}],
                "expected_lines": ["HIA_DIRECT_AARCH64 case 0 " + ("134" if trap else "7"), "HIA_AARCH64 resources 0 0 0 0"]}
        def mapped(phase):
            return ["mapping 0 " + phase + " 0000000000400100 0000000000000004 0000000000400000 0000000000410000 r-xp",
                    "text 0 " + phase + " " + text.hex()]
        lines = mapped("before") + ["enter 0"]
        if not trap:
            lines += ["abi 0 " + " ".join(f"{value:016x}" for value in state)]
        return "\n".join(lines + spec["expected_lines"] + mapped("after")) + "\n", spec, text, address

    def test_protocol_distinguishes_return_from_terminal_abort(self):
        for trap in (False, True):
            output, spec, text, address = self.output(trap=trap)
            observation = validate_observer(output, spec, text, address)
            self.assertEqual(observation["normal_return_abi_observations"], 0 if trap else 1)
            self.assertEqual(observation["native_abort_observed"], trap)
            self.assertFalse(observation["trap_return_abi_claimed"])

    def test_text_rx_sp_x18_saved_registers_and_order_are_fail_closed(self):
        output, spec, text, address = self.output()
        variants = [output.replace("c0035fd6", "c1035fd6", 1), output.replace("r-xp", "rwxp", 1),
            output.replace("0000000000000004", "0000000000000003", 1), output.replace("enter 0\n", ""),
            output.replace("0000000000009876", "0000000000009877", 1),
            output.replace("0000000000001000", "0000000000001001", 1),
            output.replace("13579bdf24680013", "13579bdf24680012", 1), output + "extra\n"]
        for index, altered in enumerate(variants):
            with self.subTest(index=index), self.assertRaises(ValueError):
                validate_observer(altered, spec, text, address)
        trapped, _, text, address = self.output(trap=True)
        with self.assertRaises(ValueError):
            validate_observer(trapped, spec, text, address)

    def test_call26_patches_only_exact_forward_and_backward_calls(self):
        text = b"\0\0\0\x94\x1f\x20\x03\xd5\0\0\0\x94"
        relocations = [(0, "ahead", 283, 0), (8, "behind", 283, 0)]
        expected = struct.pack("<I", 0x94000004) + text[4:8] + struct.pack("<I", 0x97fffffe)
        self.assertEqual(relocated_text(text, relocations, {"ahead": 0x1010, "behind": 0x1000}, 0x1000), expected)
        self.assertEqual(text[:4], b"\0\0\0\x94")

    def test_invalid_call_relocations_refuse(self):
        text = b"\0\0\0\x94\x1f\x20\x03\xd5"
        for relocations, symbols in (
            ([(0, "missing", 283, 0)], {}), ([(0, "ok", 282, 0)], {"ok": 0x1000}),
            ([(0, "ok", 283, 1)], {"ok": 0x1000}), ([(1, "ok", 283, 0)], {"ok": 0x1000}),
            ([(4, "ok", 283, 0)], {"ok": 0x1000}), ([(0, "ok", 283, 0)] * 2, {"ok": 0x1000}),
            ([(0, "ok", 283, 0)], {"ok": 0x1000 + (1 << 27)}),
            ([(0, "ok", 283, 0)], {"ok": 0x1001}),
        ):
            with self.subTest(relocations=relocations), self.assertRaises(ValueError):
                relocated_text(text, relocations, symbols, 0x1000)


if __name__ == "__main__":
    unittest.main()
