"""Current B3 capability ABI controls, separate from the original v1 profile."""
from copy import deepcopy
import ctypes
import _ctypes
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from hepta.hia_agent_store import AgentRejected
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_safe_core import SafeCoreRejected, SELFHOST_CURRENT_SCALAR_ARTIFACT_PROFILE, validate_safe_core_artifact
from hepta.hia_safe_core_elf import _ELF
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_safe_core_selfhost_elf import (SELFHOST_SCALAR_LAYOUT, SELFHOST_CURRENT_SCALAR_LAYOUT,
    bind_selfhost_scalar_artifact, bind_current_selfhost_scalar_artifact)
from hepta.hia_safe_core_x64 import SafeCoreMachineRejected, decode
from hepta.hia_selfhost_shared_proof import METHOD, consume_execution_validation

FIXTURE_RAW = (Path(__file__).with_name("fixtures") / "hia_selfhost_current_scalar_v2.json").read_bytes()
if sha256(FIXTURE_RAW).hexdigest() != '284abdddbf45d3e7407c6cadd1d6c4d00f76e7e98b132f03c5911969fc562cc1':
    raise AssertionError("complete current B3 object fixture changed")
FIXTURE = json.loads(FIXTURE_RAW)
CORE = FIXTURE["core"]
OBJECT = bytes.fromhex(FIXTURE["object_hex"])


class CurrentSelfhostDecoderTests(unittest.TestCase):
    def test_current_forms_are_explicit_and_original_profiles_still_refuse(self):
        cases = (("f7c2ff010000", "immediate_alu", ("test", 2, 511)),
                 ("7400c3", "jcc", (4, 2)), ("7300c3", "jcc", (3, 2)),
                 ("488b45ff", "load", (0, 5, -1)), ("488d75c0", "lea", (6, 5, -64)),
                 ("488945b0", "store", (5, -80, 0)))
        for spelling, operation, arguments in cases:
            raw = bytes.fromhex(spelling)
            with self.subTest(spelling=spelling):
                for options in ({}, {"selfhost_scalar_forms": True}):
                    with self.assertRaises(SafeCoreMachineRejected):
                        decode(raw, **options)
                first = decode(raw, selfhost_capability_forms=True)[0]
                self.assertEqual((first.op, first.args), (operation, arguments))

    def test_neighboring_encodings_truncations_and_selector_aliases_refuse(self):
        for spelling in ("f7c1ff010000", "f7c2ff0100", "f7c2ff020000", "48f7c2ff010000",
                         "7500c3", "7200c3", "487400c3", "488b45", "408b4500", "488b442500"):
            with self.subTest(spelling=spelling), self.assertRaises(SafeCoreMachineRejected):
                decode(bytes.fromhex(spelling), selfhost_capability_forms=True)
        for options in ({"selfhost_capability_forms": 1}, {"selfhost_capability_forms": None},
                        {"selfhost_capability_forms": True, "selfhost_scalar_forms": True}):
            with self.subTest(options=options), self.assertRaises(SafeCoreMachineRejected):
                decode(b"\xc3", **options)

    def test_every_disp8_value_matches_the_original_disp32_address(self):
        for opcode, narrow, wide in ((0x8b, 0x45, 0x85), (0x8d, 0x75, 0xb5), (0x89, 0x45, 0x85)):
            for displacement in range(-128, 128):
                short = bytes((0x48, opcode, narrow, displacement & 255))
                long = bytes((0x48, opcode, wide)) + displacement.to_bytes(4, "little", signed=True)
                a = decode(short, selfhost_capability_forms=True)[0]
                b = decode(long, selfhost_scalar_forms=True)[0]
                self.assertEqual((a.op, a.args, a.size), (b.op, b.args, b.size - 3))

    def test_selected_native_decoder_cannot_fall_back_for_the_new_profile(self):
        with patch("hepta.hia_safe_core_x64_decode_native.selected_safe_core_x64_decode", return_value=object()), \
             patch("hepta.hia_safe_core_x64._reference_decode", side_effect=AssertionError("host fallback")):
            with self.assertRaisesRegex(SafeCoreMachineRejected, "cannot fall back"):
                decode(bytes.fromhex("f7c2ff010000"), selfhost_capability_forms=True)


AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None and importlib.util.find_spec("z3") is not None)


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class CurrentSelfhostArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sha256(OBJECT).hexdigest() != FIXTURE["object_sha256"]:
            raise AssertionError("complete actual B3 object fixture changed")
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-current-selfhost-scalar-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        obj = cls.root / "program.o"
        cls.path = cls.root / "program.so"
        obj.write_bytes(OBJECT)
        subprocess.run([str(Path(shutil.which("ld")).resolve()), "-m", "elf_x86_64", "-shared",
            "-z", "defs", "-z", "noexecstack", "-z", "relro", "-z", "now", "--build-id=none",
            "--hash-style=both", str(obj), "-o", str(cls.path)], check=True, capture_output=True, timeout=10)
        cls.final = cls.path.read_bytes()
        cls.bound = bind_current_selfhost_scalar_artifact(OBJECT, cls.final, "transform")
        cls.validation = validate_safe_core_artifact(CORE, OBJECT, cls.final,
            artifact_layout=SELFHOST_CURRENT_SCALAR_LAYOUT, query_directory=cls.root / "queries")

    def test_exact_current_guard_partition_and_five_complete_proof_obligations(self):
        binding = self.bound["binding"]
        self.assertEqual(binding["internal_body_range"], [0, 141])
        self.assertEqual(binding["public_wrapper_range"], [141, 195])
        self.assertEqual(self.bound["calls"], {178: 0})
        self.assertEqual(binding["capability_guard"], {"bytes": 26, "frame_bytes": 736,
            "threshold": 385025, "wrapper_word": 0xc0000100, "proved_by_shape": False})
        self.assertEqual(self.validation["profile"], SELFHOST_CURRENT_SCALAR_ARTIFACT_PROFILE)
        self.assertEqual(self.validation["subject"]["artifact_layout"], SELFHOST_CURRENT_SCALAR_LAYOUT)
        self.assertEqual([row["result"] for row in self.validation["obligations"]], ["sat"] + ["unsat"] * 4)
        self.assertEqual(self.validation["image_binding"], binding)
        self.assertEqual(consume_execution_validation(self.validation, self.validation["subject"],
                                                     deadline_met=True), METHOD)

    def test_original_v1_binding_and_checker_still_refuse_current_b3(self):
        with self.assertRaises(SafeCoreMachineRejected):
            bind_selfhost_scalar_artifact(OBJECT, self.final, "transform")
        with self.assertRaises(SafeCoreMachineRejected):
            validate_safe_core_artifact(CORE, OBJECT, self.final, artifact_layout=SELFHOST_SCALAR_LAYOUT)

    def test_changed_guard_wrapper_or_frame_cannot_hide_in_matching_object_and_final(self):
        object_offset = _ELF(OBJECT, 1).section(".text")["offset"]
        final_offset = self.bound["binding"]["linked_text_file_offset"]
        for offset in (2, 7, 11, 16, 18, 22, 33, 174, 179):
            obj, final = bytearray(OBJECT), bytearray(self.final)
            obj[object_offset + offset] ^= 1
            final[final_offset + offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                bind_current_selfhost_scalar_artifact(bytes(obj), bytes(final), "transform")

    def test_wrong_core_result_is_refuted_after_the_guard_shape_passes(self):
        core = deepcopy(CORE)
        core["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 7
        with self.assertRaises(SafeCoreRejected) as caught:
            validate_safe_core_artifact(core, OBJECT, self.final, artifact_layout=SELFHOST_CURRENT_SCALAR_LAYOUT)
        self.assertEqual(caught.exception.validation["status"], "refuted")
        self.assertIsNotNone(caught.exception.counterexample)

    def test_current_receipt_cannot_drop_input_execution_or_relabel_guard_proof(self):
        changes = []
        altered = deepcopy(self.validation)
        del altered["checker"]["input_execution"]
        changes.append(altered)
        altered = deepcopy(self.validation)
        altered["image_binding"]["capability_guard"]["proved_by_shape"] = True
        changes.append(altered)
        altered = deepcopy(self.validation)
        altered["image_binding"]["capability_guard"]["frame_bytes"] += 16
        changes.append(altered)
        altered = deepcopy(self.validation)
        altered["subject"]["artifact_layout"] = SELFHOST_SCALAR_LAYOUT
        changes.append(altered)
        for altered in changes:
            with self.assertRaises(AgentRejected):
                consume_execution_validation(altered, altered["subject"], deadline_met=True)

    def test_actual_sealed_complete_text_executes_all_low_bytes_and_arbitrary_high_bits(self):
        raw, _, descriptor = _pin_native_artifact(self.path)
        self.assertEqual(raw, self.final)
        library = None
        try:
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            function = library.transform
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            before = bind_loaded_safe_core_artifact(OBJECT, self.final, "transform", descriptor, function,
                                                    artifact_layout=SELFHOST_CURRENT_SCALAR_LAYOUT)
            self.assertEqual(before["image_binding"], self.validation["image_binding"])
            self.assertEqual(before["loaded_executable_bytes"], 195)
            for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                for low in range(256):
                    self.assertEqual(function(high | low), (low + 7) & 255)
            after = bind_loaded_safe_core_artifact(OBJECT, self.final, "transform", descriptor, function,
                                                   artifact_layout=SELFHOST_CURRENT_SCALAR_LAYOUT)
            self.assertEqual(before, after)
        finally:
            try:
                if library is not None:
                    _ctypes.dlclose(library._handle)
            finally:
                os.close(descriptor)


if __name__ == "__main__":
    unittest.main()
