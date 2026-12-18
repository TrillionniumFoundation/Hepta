"""Actual source-produced u32 calls, bounded instruction semantics and old scopes."""
from __future__ import annotations

import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.elf_shared_abi import ELFSharedABIRejected
from hepta.hia_program import verify_program
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, HIA_SOURCE_SCALAR_CALL_LAYOUT,
    HIA_SOURCE_STATIC_CALL_LAYOUT, HIA_SOURCE_U32_SCALAR_CALL_LAYOUT,
    HIA_SOURCE_U32_SCALAR_CALL_ARTIFACT_PROFILE, SafeCoreRejected,
    _checker_source_identity, validate_safe_core_artifact)
from hepta.hia_safe_core_elf import SafeCoreELFRejected
from hepta.hia_safe_core_source_calls_elf import (bind_hia_source_scalar_call_object,
    bind_hia_source_u32_scalar_call_object, bind_hia_source_u32_scalar_calls_artifact)
from hepta.hia_safe_core_x64 import SafeCoreMachineRejected, decode
from tools.check_hia_safe_core import check
from tools.qualify_hia_source_u32_arithmetic import decoder_controls, qualify

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_OBJECTS = {
    "repeated": "8f7a9d8a5dd2a3e33700ba21a9fc127f1073cd92ef8a760034627e958e4d039d",
    "depth4": "6547fda2d79a008d9d107ca3b03756b6f86001143cdaab702f2de615b829ef04",
}
EXPECTED_IMAGES = {
    "repeated": "7d5bb238f465dae0bb12095af359abaf2c7435f71149d06ab6aafabbc7b06ac7",
    "depth4": "0dbe65d68be05801df090f8a222bce5817bbacad003180404608e7a21dc43acf",
}


class HiaSourceU32CallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads((ROOT / "tests/fixtures/hia_source_u32_call_artifacts.json").read_bytes())
        cls.rows = {row["case"]: row for row in cls.fixture["cases"]}
        retained = os.environ.get("HIA_SOURCE_U32_CALL_EVIDENCE")
        if retained:
            cls.output = Path(retained)
            cls.output.mkdir(parents=False, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-source-u32-call-controls-")
            cls.addClassCleanup(temporary.cleanup)
            cls.output = Path(temporary.name)

    def inputs(self, name="repeated"):
        row = self.rows[name]
        return copy.deepcopy(row["core"]), bytes.fromhex(row["object_hex"]), bytes.fromhex(row["final_image_hex"])

    def validate(self, name, document, obj, final):
        output = self.output / name
        output.mkdir()
        (output / "source.core.hepta").write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
        (output / "original.o").write_bytes(obj)
        (output / "original.so").write_bytes(final)
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("emitter invoked")), \
                patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("linker invoked")):
            try:
                report = validate_safe_core_artifact(document, obj, final, profile_version=2,
                    artifact_layout=HIA_SOURCE_U32_SCALAR_CALL_LAYOUT, timeout_ms=60000,
                    query_directory=output / "queries")
            except SafeCoreRejected as error:
                if error.validation is not None:
                    (output / "validation.json").write_text(json.dumps(error.validation, indent=2) + "\n")
                raise
        (output / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
        return report

    def test_current_source_receipts_and_two_actual_five_obligation_proofs(self):
        producer = self.fixture["producer"]
        self.assertEqual(producer["source_head"], "0e494f6ef72109fd58cd4db07af5b072f92d1dfe")
        self.assertEqual(producer["source_tree"], "9344da92d89c1984c3c6e264c0306f8326bc56b2")
        self.assertEqual(producer["pipeline_manifest_sha256"],
                         "659c9feae9c22d10a0ea9c5d97916eaef4301a02b17460ff3ea84958de3e1dfc")
        self.assertEqual(producer["producer_executable_sha256"],
                         "745c2d7a07e7b52a0dfda477b687e05a08109641aa67ee2968ca7644b5ab90aa")
        self.assertFalse(producer["generated_program_executed"])
        for name, row in self.rows.items():
            with self.subTest(case=name):
                document, obj, final = self.inputs(name)
                self.assertEqual(verify_program(document).sha256, row["core_sha256"])
                self.assertEqual(sha256((ROOT / "examples/hia_safe_core" / row["source_name"]).read_bytes()).hexdigest(),
                                 row["source_sha256"])
                self.assertEqual(sha256(obj).hexdigest(), EXPECTED_OBJECTS[name])
                self.assertEqual(sha256(final).hexdigest(), EXPECTED_IMAGES[name])
                self.assertEqual(row["binary_inventory"], {"defined": document["exports"], "undefined": []})
                self.assertTrue(row["sealed_code_descriptor"])
                self.assertEqual(row["producer_capture"]["stdout_sha256"], EXPECTED_OBJECTS[name])
                self.assertEqual(row["producer_capture"]["returncode"], 0)
                self.assertEqual(row["producer_capture"]["stderr_bytes"], 0)
                self.assertTrue(row["producer_capture"]["leader_reaped"])
                self.assertTrue(row["producer_capture"]["stdout_complete"] and row["producer_capture"]["stderr_complete"])
                self.assertFalse(row["generated_program_executed"] or row["ordinary_mcp_qualified"])
                report = self.validate("proof-" + name, document, obj, final)
                self.assertEqual(report["profile"], HIA_SOURCE_U32_SCALAR_CALL_ARTIFACT_PROFILE)
                self.assertEqual([(r["name"], r["result"]) for r in report["obligations"]], list(ARTIFACT_OBLIGATIONS))
                self.assertEqual(report["checker"]["source_identity"], _checker_source_identity())
                self.assertEqual(report["subject"]["object_sha256"], EXPECTED_OBJECTS[name])
                self.assertEqual(report["subject"]["final_image_sha256"], EXPECTED_IMAGES[name])
                self.assertTrue(report["claims"]["full_rax_result_normalized_for_arbitrary_argument_high_bits"])
                self.assertFalse(report["claims"]["hia_producer_provenance_proved"])
                self.assertFalse(report["claims"]["serialized_receipt_authorizes_execution"])

    def test_exact_source_object_requires_both_new_instruction_gates(self):
        document, obj, _ = self.inputs()
        count = len(document["functions"])
        bound = bind_hia_source_u32_scalar_call_object(obj, document["exports"][0], count)
        for options in ({}, {"selfhost_scalar_forms": True},
                        {"selfhost_scalar_forms": True, "selfhost_u32_forms": True}):
            with self.subTest(options=options), self.assertRaises(SafeCoreMachineRejected):
                decode(bound["text"], **options)
        instructions = decode(bound["text"], selfhost_scalar_forms=True,
                              selfhost_u32_forms=True, selfhost_u32_arithmetic_forms=True)
        arithmetic = [(pc, op) for pc, op in instructions.items() if op.op == "alu_rax_u32"]
        self.assertEqual(len(arithmetic), 1)
        self.assertEqual(bound["text"][arithmetic[0][0]:arithmetic[0][0] + 2], bytes.fromhex("01c8"))
        with self.assertRaises(SafeCoreMachineRejected):
            bind_hia_source_scalar_call_object(obj, document["exports"][0], count)

    def test_u8_static_and_default_profiles_do_not_widen(self):
        document, obj, final = self.inputs()
        for layout in (None, HIA_SOURCE_SCALAR_CALL_LAYOUT, HIA_SOURCE_STATIC_CALL_LAYOUT):
            with self.subTest(layout=layout), self.assertRaises(SafeCoreRejected):
                validate_safe_core_artifact(document, obj, final, profile_version=2, artifact_layout=layout)

    def test_unreviewed_source_width_schema_and_operations_refuse_before_bytes(self):
        document, obj, final = self.inputs()
        candidates = [json.loads(json.dumps(document).replace('"u32"', '"' + typ + '"'))
                      for typ in ("u8", "u16", "u64")]
        v9 = copy.deepcopy(document)
        v9["schema"] = "hepta.hia.program.v9"
        multiply = copy.deepcopy(document)
        multiply["functions"][0]["blocks"][0]["ops"][1]["op"] = "int.mul.wrap"
        candidates.extend([v9, multiply])
        for candidate in candidates:
            verify_program(candidate)
            with self.subTest(schema=candidate["schema"], returns=candidate["functions"][0]["returns"]), \
                    patch("hepta.hia_safe_core.bind_hia_source_u32_scalar_calls_artifact",
                          side_effect=AssertionError("machine binder ran before source profile")), \
                    self.assertRaises(SafeCoreRejected):
                validate_safe_core_artifact(candidate, obj, final, profile_version=2,
                                            artifact_layout=HIA_SOURCE_U32_SCALAR_CALL_LAYOUT)

    def test_different_valid_source_is_refuted_by_original_fifth_obligation(self):
        document, obj, final = self.inputs()
        document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 2
        verify_program(document)
        with self.assertRaises(SafeCoreRejected) as context:
            self.validate("refuted-source", document, obj, final)
        report = context.exception.validation
        self.assertEqual(report["status"], "refuted")
        self.assertFalse(report["complete"])
        self.assertEqual(report["claims"], {})
        self.assertEqual([(r["name"], r["result"]) for r in report["obligations"]],
                         list(ARTIFACT_OBLIGATIONS[:-1]) + [(ARTIFACT_OBLIGATIONS[-1][0], "sat")])

    def test_different_real_object_and_image_cannot_be_combined(self):
        document, obj, _ = self.inputs()
        _, _, other = self.inputs("depth4")
        with self.assertRaises((SafeCoreELFRejected, ELFSharedABIRejected)):
            bind_hia_source_u32_scalar_calls_artifact(obj, other, document["exports"][0], len(document["functions"]))

    def test_original_cli_keeps_all_inputs_and_queries_without_execution(self):
        document, obj, final = self.inputs()
        source, object_path, final_path = (self.output / name for name in ("cli.hepta", "cli.o", "cli.so"))
        source.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
        object_path.write_bytes(obj)
        final_path.write_bytes(final)
        pins = {"source": sha256(source.read_bytes()).hexdigest(),
                "object": EXPECTED_OBJECTS["repeated"], "image": EXPECTED_IMAGES["repeated"]}
        report = check(source, object_path, final_path, self.output / "cli-evidence", timeout_ms=60000,
                       profile_version=2, artifact_layout=HIA_SOURCE_U32_SCALAR_CALL_LAYOUT, expected_sha256=pins)
        self.assertTrue(report["ok"])
        self.assertFalse(report["compiler_invoked"] or report["linker_invoked"])
        self.assertFalse(report["native_execution_observed"] or report["adopted"])
        self.assertEqual({k: v["sha256"] for k, v in report["inputs"].items()}, pins)
        self.assertEqual(len(list((self.output / "cli-evidence/queries").glob("*.smt2"))), 5)


class HiaSourceU32InstructionTests(unittest.TestCase):
    def test_only_exact_arithmetic_forms_have_the_new_gate(self):
        result = decoder_controls()
        for row in result.values():
            self.assertEqual(row["modrm_accepted"], [0xc8])
            self.assertEqual(len(row["modrm_refused"]), 255)

    def test_actual_executor_full_result_flags_and_other_registers(self):
        retained = os.environ.get("HIA_SOURCE_U32_ARITHMETIC_EVIDENCE")
        if retained:
            output = Path(retained)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-source-u32-arithmetic-")
            self.addCleanup(temporary.cleanup)
            output = Path(temporary.name) / "symbolic"
        report = qualify(output, native=False)
        self.assertEqual(report["status"], "PASS")
        rows = report["symbolic"]["obligations"]
        self.assertEqual(len(rows), 56)
        self.assertEqual(sum(row["result"] == "unsat" for row in rows), 50)
        self.assertEqual(sum(row["result"] == "sat" for row in rows), 6)
        self.assertFalse(report["whole_core_program_proved"] or report["ordinary_mcp_qualified"])


if __name__ == "__main__":
    unittest.main()
