"""Closed selfhost body/wrapper profile with independent byte and live checks."""
from copy import deepcopy
import ctypes
import _ctypes
from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.elf_shared_abi import ELFSharedABIRejected
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_safe_core import (
    SELFHOST_LEAF_ARTIFACT_PROFILE as SELFHOST_SCALAR_ARTIFACT_PROFILE, SafeCoreRejected, validate_safe_core_artifact,
)
from hepta.hia_safe_core_elf import SafeCoreELFRejected, bind_final_artifact
from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_safe_core_selfhost_leaf_elf import SELFHOST_SCALAR_LAYOUT, bind_selfhost_scalar_artifact
from hepta.hia_safe_core_x64 import SafeCoreMachineRejected, decode
from hepta.hia_selfhost_scalar_shared import build_verified_selfhost_scalar_shared

# Original native compiler stdout retained by the audited 8f4939d/d03dc0f2
# Rust stdio MCP qualification, independently executed by its C consumer.
# This is a fixed object fixture, not a newly qualified compiler/source claim.
IDENTITY_CORE = {"functions":[{"blocks":[{"id":"entry","ops":[],"params":[{"name":"value","type":"u8"}],"term":{"op":"ret","values":["value"]}}],"effects":[],"entry":"entry","name":"identity","params":[{"name":"value","type":"u8"}],"returns":["u8"]}],"module":"discovery_identity","schema":"hepta.hia.program.v8"}
IDENTITY_OBJECT = bytes.fromhex("7f454c4602010100000000000000000001003e000100000000000000000000000000000000000000480100000000000000000000400000000000400007000400554889e54881ec60020000488b04244889b5f8ffffff488b8700000000488985e0ffffff488b85e0ffffff488b95f8ffffff48898200000000c9c3554889e54881ec500000004889f84825ff000000488985b0ffffff488dbdb0ffffff488db5c0ffffffe897ffffff488b85c0ffffff4825ff000000c9c300000000000000000000000000000000000000000000000000000000030001000000000000000000000000000000000001000000120001003b000000000000003d00000000000000006964656e7469747900002e74657874002e73796d746162002e737472746162002e7368737472746162002e6e6f74652e474e552d737461636b002e72656c612e746578740000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000000010000000600000000000000000000000000000040000000000000007800000000000000000000000000000010000000000000000000000000000000070000000200000000000000000000000000000000000000b80000000000000048000000000000000300000002000000080000000000000018000000000000000f000000030000000000000000000000000000000000000000010000000000000a000000000000000000000000000000010000000000000000000000000000001700000003000000000000000000000000000000000000000a010000000000003c000000000000000000000000000000010000000000000000000000000000002100000001000000000000000000000000000000000000004601000000000000000000000000000000000000000000000100000000000000000000000000000031000000040000000000000000000000000000000000000048010000000000000000000000000000020000000100000008000000000000001800000000000000")
IDENTITY_SHA = "9762a259b44cc956d823729782824e7b46246ef6c72b833d1cd89214efad75ee"


class SelfhostScalarInstructionTests(unittest.TestCase):
    def test_exact_spellings_are_gated_without_expanding_the_old_decoder(self):
        forms = (
            (bytes.fromhex("488b0424"), "load", (0, 4, 0)),
            (bytes.fromhex("4825ff000000"), "immediate_alu", ("and", 0, 255)),
            (bytes.fromhex("4825ffffffff"), "immediate_alu", ("and", 0, -1)),
        )
        for raw, operation, arguments in forms:
            with self.subTest(raw=raw.hex()):
                with self.assertRaises(SafeCoreMachineRejected):
                    decode(raw)
                instruction = decode(raw, selfhost_scalar_forms=True)[0]
                self.assertEqual((instruction.op, instruction.args, instruction.size),
                                 (operation, arguments, len(raw)))

    def test_neighboring_unreviewed_register_forms_and_nonboolean_selector_refuse(self):
        for raw in (bytes.fromhex("4c8b0424"), bytes.fromhex("488b0425"),
                    bytes.fromhex("4425ff000000"), bytes.fromhex("4825ff")):
            with self.subTest(raw=raw.hex()), self.assertRaises(SafeCoreMachineRejected):
                decode(raw, selfhost_scalar_forms=True)
        with self.assertRaises(SafeCoreMachineRejected):
            decode(bytes.fromhex("488b0424"), selfhost_scalar_forms=1)

    def test_public_api_admits_scope_and_budget_before_compiler_selection(self):
        variants = []
        wide = deepcopy(IDENTITY_CORE)
        fn = wide["functions"][0]
        fn["params"][0]["type"] = fn["blocks"][0]["params"][0]["type"] = fn["returns"][0] = "u32"
        variants.append((wide, {}))
        old_schema = deepcopy(IDENTITY_CORE)
        old_schema["schema"] = "hepta.hia.program.v7"
        variants.append((old_schema, {}))
        variants.extend((IDENTITY_CORE, fields) for fields in (
            {"timeout_seconds": float("nan")}, {"timeout_seconds": 0},
            {"timeout_seconds": True}, {"timeout_ms": 99}, {"target": "aarch64-linux-android"},
        ))
        with patch("hepta.hia_selfhost_scalar_shared.SelfhostProducer",
                   side_effect=AssertionError("unsupported request must not select a compiler")):
            for core, fields in variants:
                with self.subTest(fields=fields), self.assertRaises(ValueError):
                    build_verified_selfhost_scalar_shared(core, "/nonexistent-output/subject.so",
                        manifest="/not-a-manifest", manifest_sha256="0" * 64, **fields)


AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None and importlib.util.find_spec("z3") is not None)


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and the pinned Z3 are required")
class SelfhostScalarSuppliedArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-selfhost-scalar-proof-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        if sha256(IDENTITY_OBJECT).hexdigest() != IDENTITY_SHA:
            raise AssertionError("retained original object fixture changed")
        obj = cls.root / "identity.o"
        cls.path = cls.root / "identity.so"
        obj.write_bytes(IDENTITY_OBJECT)
        command = [str(Path(shutil.which("ld")).resolve()), "-m", "elf_x86_64", "-shared",
            "-z", "defs", "-z", "noexecstack", "-z", "relro", "-z", "now",
            "--build-id=none", "--hash-style=both", str(obj), "-o", str(cls.path)]
        linked = subprocess.run(command, capture_output=True, timeout=10, check=False)
        if linked.returncode:
            raise AssertionError(linked.stderr)
        cls.final = cls.path.read_bytes()
        cls.bound = bind_selfhost_scalar_artifact(IDENTITY_OBJECT, cls.final, "identity")
        cls.validation = validate_safe_core_artifact(IDENTITY_CORE, IDENTITY_OBJECT, cls.final,
            artifact_layout=SELFHOST_SCALAR_LAYOUT, query_directory=cls.root / "queries")

    def test_original_object_partition_and_closed_loader_binding(self):
        self.assertEqual(self.bound["entry"], 59)
        self.assertEqual(len(self.bound["text"]), 120)
        self.assertEqual(self.bound["calls"], {100: 0})
        self.assertEqual(self.bound["binding"]["internal_body_range"], [0, 59])
        self.assertEqual(self.bound["binding"]["public_wrapper_range"], [59, 120])
        self.assertEqual(self.bound["binding"]["relocations"], [])
        self.assertEqual(self.bound["binding"]["dynamic_imports"], [])

    def test_full_fresh_obligations_and_scope_are_retained(self):
        result = self.validation
        self.assertTrue(result["ok"])
        self.assertEqual(result["profile"], SELFHOST_SCALAR_ARTIFACT_PROFILE)
        self.assertEqual(result["subject"]["artifact_layout"], SELFHOST_SCALAR_LAYOUT)
        self.assertEqual([r["result"] for r in result["obligations"]], ["sat"] + ["unsat"] * 4)
        self.assertEqual(result["image_binding"], self.bound["binding"])
        self.assertTrue(result["claims"]["full_rax_result_normalized_for_arbitrary_argument_high_bits"])
        self.assertFalse(result["claims"]["python_checker_soundness_proved"])
        self.assertFalse(result["claims"]["machine_checked_isa_refinement_proved"])
        self.assertFalse(result["claims"]["serialized_receipt_authorizes_execution"])
        self.assertEqual(len(list((self.root / "queries").glob("*.smt2"))), 5)

    def test_old_profiles_and_unknown_layout_do_not_accept_the_new_partition(self):
        with self.assertRaises(SafeCoreELFRejected):
            bind_final_artifact(IDENTITY_OBJECT, self.final, "identity")
        with self.assertRaises(SafeCoreELFRejected):
            bind_scalar_leaf_artifact(IDENTITY_OBJECT, self.final, "identity")
        with self.assertRaises(SafeCoreRejected):
            validate_safe_core_artifact(IDENTITY_CORE, IDENTITY_OBJECT, self.final,
                                       artifact_layout="unreviewed-profile")
        with self.assertRaises(ELFSharedABIRejected):
            bind_selfhost_scalar_artifact(IDENTITY_OBJECT, self.final, "different_export")

    def test_independent_validation_never_reemits_or_runs_the_compiler(self):
        with patch("hepta.hia_program_native.emit_program_machine",
                   side_effect=AssertionError("hosted emitter must not run")), \
             patch("hepta.hia_compiler_producer.SelfhostProducer.build",
                   side_effect=AssertionError("native compiler must not run")):
            result = validate_safe_core_artifact(IDENTITY_CORE, IDENTITY_OBJECT, self.final,
                                                 artifact_layout=SELFHOST_SCALAR_LAYOUT)
        self.assertTrue(result["ok"])
        self.assertFalse(result["checker"]["producer_reemission_used"])

    def test_a_different_core_result_is_refuted_without_native_execution(self):
        wrong = deepcopy(IDENTITY_CORE)
        block = wrong["functions"][0]["blocks"][0]
        block["ops"] = [{"op": "const", "args": [], "attrs": {"value": 0},
                         "out": [{"name": "zero", "type": "u8"}]}]
        block["term"]["values"] = ["zero"]
        with self.assertRaises(SafeCoreRejected) as observed:
            validate_safe_core_artifact(wrong, IDENTITY_OBJECT, self.final,
                                         artifact_layout=SELFHOST_SCALAR_LAYOUT)
        self.assertEqual(observed.exception.validation["status"], "refuted")
        self.assertIsNotNone(observed.exception.counterexample)

    def test_v7_or_wider_core_cannot_relabel_the_selfhost_profile(self):
        old = deepcopy(IDENTITY_CORE)
        old["schema"] = "hepta.hia.program.v7"
        with self.assertRaises(SafeCoreRejected):
            validate_safe_core_artifact(old, IDENTITY_OBJECT, self.final,
                                         artifact_layout=SELFHOST_SCALAR_LAYOUT)

    def test_actual_sealed_whole_text_and_full_rax_for_all_u8_and_high_bits(self):
        raw, _, descriptor = _pin_native_artifact(self.path)
        self.assertEqual(raw, self.final)
        library = None
        try:
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor),
                                  mode=os.RTLD_LOCAL | os.RTLD_NOW)
            function = library.identity
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            before = bind_loaded_safe_core_artifact(IDENTITY_OBJECT, self.final, "identity",
                descriptor, function, artifact_layout=SELFHOST_SCALAR_LAYOUT)
            self.assertEqual(before["image_binding"], self.validation["image_binding"])
            self.assertEqual(before["loaded_executable_bytes"], 120)
            self.assertEqual(before["entry_file_offset"],
                             before["image_binding"]["linked_text_file_offset"] + 59)
            for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                for low in range(256):
                    self.assertEqual(function(high | low), low)
            after = bind_loaded_safe_core_artifact(IDENTITY_OBJECT, self.final, "identity",
                descriptor, function, artifact_layout=SELFHOST_SCALAR_LAYOUT)
            self.assertEqual(before, after)
        finally:
            try:
                if library is not None:
                    _ctypes.dlclose(library._handle)
            finally:
                os.close(descriptor)


if __name__ == "__main__":
    unittest.main()
