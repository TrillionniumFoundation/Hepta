"""Resource/identity controls for the explicit direct AArch64 reference backend.

These are independent instruction-emulator controls. They neither execute an
ARM Linux process nor certify an installed device or a complete refinement.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_program import verify_program, native_verified_program_scope
from hepta.hia_program_runtime import execute_program, HIAProgramTrap
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct_with_native_inputs
from tests.hia_aarch64_direct_emulator import A64Emulator, EmulatedAbort
from tests.test_hia_program_native import minimal_document

ROOT = Path(__file__).resolve().parents[1]


class A64InputIdentityControls(unittest.TestCase):
    def test_input_execution_is_separate_from_declared_source_identity(self):
        image = emit_program_aarch64_direct_with_native_inputs(verify_program(minimal_document()))
        route = json.loads(image.input_execution_bytes)
        self.assertIs(type(image.input_execution_bytes), bytes)
        self.assertEqual(route["profile"], "hia.primitive-input-execution.v1")
        self.assertTrue({"hia_program.py", "hia_json_decode.py",
                         "hia_json_canonical_native.py", "hia_sha256_native.py",
                         "hia_instruction_policy_native.py", "hia_core_admission_native.py"}
                        <= set(route["python_sources"]))
        self.assertEqual(route["native_helpers"], [])
        self.assertIn("not independently refined", route["native_helper_semantics"])
        self.assertEqual(image.source_identity_scope,
                         "declared-primitive-policy-a64-emitter-and-object-checkers.v1")

    def test_unbound_admission_callable_is_refused_before_it_runs(self):
        checked = verify_program(minimal_document())
        called = []
        def other_admission(raw):
            called.append(raw)
            return checked
        with native_verified_program_scope(other_admission):
            with self.assertRaisesRegex(ValueError, "admission callable"):
                emit_program_aarch64_direct_with_native_inputs(checked)
        self.assertEqual(called, [])

    def test_actual_checker_source_drift_is_refused_in_a_fresh_process(self):
        script = r"""
import json,pathlib,sys
sys.path.insert(0,sys.argv[1])
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct_with_native_inputs
from hepta.hia_loaded_source import VerifiedSourceRejected
checked=verify_program(json.loads(sys.argv[3]))
first=emit_program_aarch64_direct_with_native_inputs(checked)
path=pathlib.Path(sys.argv[1])/"hepta"/sys.argv[2]
with path.open("ab") as handle:
    handle.write(b"\n# drift after executing the admitted checker\n")
try:
    emit_program_aarch64_direct_with_native_inputs(checked)
except VerifiedSourceRejected as error:
    assert "source changed" in str(error),str(error)
    print(json.dumps({"source":sys.argv[2],"rejected":True,
                      "prior_object_sha256":first.sha256,"error":str(error)}))
else:
    raise AssertionError("modified executing checker was accepted")
"""
        for name in ("object_symbols.py", "object_structure.py",
                     "hia_json_decode.py", "hia_default_native.py"):
            with self.subTest(source=name), tempfile.TemporaryDirectory(
                    prefix="hia-a64-checker-drift-") as directory:
                copied = Path(directory) / "checkout"
                copied.mkdir()
                shutil.copytree(ROOT / "hepta", copied / "hepta",
                                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                shutil.copy2(ROOT / "pyproject.toml", copied / "pyproject.toml")
                result = subprocess.run([sys.executable, "-B", "-c", script,
                    str(copied), name, json.dumps(minimal_document())],
                    capture_output=True, text=True, timeout=30, cwd=copied)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue(json.loads(result.stdout)["rejected"])


class A64RecursiveResourceControls(unittest.TestCase):
    checked_calls = 0
    checked_traps = 0

    @classmethod
    def setUpClass(cls):
        cls.checked = verify_program((ROOT / "examples/hia_recursive_chain/core_v7.hepta").read_bytes())
        cls.functions = {fn["name"]: fn for fn in cls.checked.as_dict()["functions"]}
        cls.image = emit_program_aarch64_direct_with_native_inputs(cls.checked)
        cls.runner = A64Emulator(cls.image.object_bytes)

    def compare(self, name, args, *, failure=None):
        oracle = execute_program(self.checked, name, args, allocation_fail_at=failure,
                                 max_call_depth=4)
        typ = self.functions[name]["returns"][0]
        actual = self.runner.call(name, args, typ, fail_alloc_on=failure,
                                  instruction_limit=15000000)
        self.assertEqual(actual["result"], oracle["result"], (name, args, failure))
        self.assertEqual(actual["live_owners"], 0)
        self.assertEqual(actual["allocations"], actual["releases"])
        self.assertEqual(actual["allocations"], oracle["resources"]["allocations"])
        self.assertEqual(oracle["resources"]["live_chains"], 0)
        self.assertEqual(oracle["resources"]["live_chain_nodes"], 0)
        type(self).checked_calls += 1

    def test_long_iterative_chains_pop_drop_reborrow_and_empty_payloads(self):
        for count in (0, 1, 2, 17, 255, 256, 257, 4097):
            for name in ("chain_checksum", "chain_cancel", "chain_head_update",
                         "chain_empty_payloads"):
                with self.subTest(name=name, count=count): self.compare(name, [count])
        self.compare("chain_empty_pop", [])

    def test_each_header_payload_refusal_preserves_and_releases_its_prefix(self):
        for failure in range(1, 35):
            for name in ("chain_checksum", "chain_cancel"):
                with self.subTest(name=name, failure=failure):
                    self.compare(name, [17], failure=failure)
        for count in (0, 1, 17, 257):
            for failure in (None, 2 * count + 2):
                with self.subTest(count=count, failure=failure):
                    self.compare("chain_recover", [count], failure=failure)
        for failure in range(1, 18):
            self.compare("chain_empty_payloads", [17], failure=failure)

    def test_empty_chain_head_traps(self):
        with self.assertRaises(HIAProgramTrap):
            execute_program(self.checked, "chain_empty_head", [])
        with self.assertRaises(EmulatedAbort):
            self.runner.call("chain_empty_head", [], "u8")
        type(self).checked_traps += 1


class A64ReturnedLoanControls(unittest.TestCase):
    checked_calls = 0
    checked_traps = 0

    def compare(self, document, arguments, *, failure=None):
        checked = verify_program(document)
        name, = checked.as_dict()["exports"]
        fn = next(fn for fn in checked.as_dict()["functions"] if fn["name"] == name)
        oracle = execute_program(checked, name, arguments, allocation_fail_at=failure)
        image = emit_program_aarch64_direct_with_native_inputs(checked)
        actual = A64Emulator(image.object_bytes).call(
            name, arguments, fn["returns"][0], fail_alloc_on=failure)
        self.assertEqual(actual["result"], oracle["result"])
        self.assertEqual(actual["live_owners"], 0)
        self.assertEqual(actual["allocations"], actual["releases"])
        self.assertEqual(oracle["resources"]["live_local_loans"], 0)
        type(self).checked_calls += 1

    def test_forward_child_cfg_recursive_and_multiple_returned_loans(self):
        from tests.test_hia_returned_loans import loan_program, multiple_shared, swapped_mutable
        for mode in ("read", "mut"):
            for construction in ("forward", "child", "cfg", "recursive"):
                for byte in (0, 127, 255):
                    with self.subTest(mode=mode, construction=construction, byte=byte):
                        self.compare(loan_program(mode, construction), [17, byte])
        for construction in ("forward", "children", "mixed"):
            for byte in (0, 127, 255):
                self.compare(multiple_shared(construction), [byte])
        self.compare(swapped_mutable(), [])

    def test_fallible_call_retains_borrowed_origin_and_cleans_owned_temporary(self):
        from tests.test_hia_returned_loans import fallible_return_program
        self.compare(fallible_return_program(), [], failure=None)
        self.compare(fallible_return_program(), [], failure=2)


class A64ShippingSHA256Controls(unittest.TestCase):
    checked_calls = 0
    checked_traps = 0

    def test_complete_shipping_hash_all_output_bits_bytewise_and_word_memory(self):
        # Fixture authorship only. This imports no old replay child and never
        # invokes the x86 native/loaded-object qualification entrypoints.
        from tests.test_hia_core_workspace_pipeline import sha256_project
        cases = ((0, 0), (0, 1), (0xa5, 55), (0xa5, 56), (0xff, 63),
                 (0x61, 64), (0x61, 65), (0x7f, 127), (0x31, 128))
        for word_memory in (False, True):
            workspace, checked = sha256_project(word_memory=word_memory)
            self.assertEqual(len(workspace["modules"]), 3)
            self.assertIn("digest", checked.scalar_entrypoints)
            document = checked.as_dict()
            document["exports"] = ["digest"]
            checked = verify_program(document)
            image = emit_program_aarch64_direct_with_native_inputs(checked)
            runner = A64Emulator(image.object_bytes)
            for byte, length in cases:
                digest = sha256(bytes([byte]) * length).digest()
                actual = bytearray()
                for word in range(4):
                    result = runner.call("digest", [byte, length, word], "u64",
                                         instruction_limit=15000000)
                    self.assertEqual(result["live_owners"], 0)
                    self.assertEqual(result["allocations"], result["releases"])
                    actual += result["result"].to_bytes(8, "little")
                    type(self).checked_calls += 1
                self.assertEqual(bytes(actual), digest, (word_memory, byte, length))


if __name__ == "__main__":
    unittest.main(verbosity=2)
