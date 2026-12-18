"""Actual HIA object fixtures checked through the independent supplied-byte API.

The shared fixtures retain a historical native HIA pipeline identity. Static
fixtures retain the exact 0e494f6e source/cold/pipeline/linker chain separately.
Neither fixture grants execution authority or qualifies a different checkout.
These controls execute no generated machine code and use no emitter.
"""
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
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, HIA_SOURCE_SCALAR_CALL_ARTIFACT_PROFILE,
    HIA_SOURCE_STATIC_CALL_ARTIFACT_PROFILE,
    HIA_SOURCE_SCALAR_CALL_LAYOUT, HIA_SOURCE_STATIC_CALL_LAYOUT, SCALAR_CALL_LAYOUT,
    SafeCoreRejected, _checker_source_identity, validate_safe_core_artifact)
from hepta.hia_safe_core_elf import SafeCoreELFRejected, bind_scalar_calls_artifact
from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
from hepta.hia_safe_core_selfhost_elf import bind_selfhost_scalar_artifact
from hepta.hia_safe_core_source_calls_elf import (bind_hia_source_scalar_call_object,
                                                 bind_hia_source_scalar_calls_artifact)
from hepta.hia_safe_core_x64 import SafeCoreMachineRejected
from tools.check_hia_safe_core import check

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/hia_source_scalar_call_artifacts.json"
EXPECTED_OBJECTS = {
    "repeated": "76f9249bbb01569d1a03739c53aa64a89775637291b6d3f9abea1c1b4f2c002a",
    "depth4": "0fe51206958b865161034166fbcb30563682fd2379ec33fa43fdf7edf0296399",
}
EXPECTED_IMAGES = {
    "repeated": "9b1fdc5772a6ab4bf00653fa13f1887900737624d0f96b4f532f0f7d08281cfd",
    "depth4": "ed9da4f979cc180fc0bf0b82c166631c442392a7f7d912923f87111dd8f3a1f1",
}
EXPECTED_STATIC_OBJECTS = {
    "static_repeated": "b02f23780d19d6eac6c4f6be8e44f96d18d91c3a85a7fe6db864ae5abe8a3a30",
    "static_depth4": "5ddd1c79698a285e5564f22b418c3c75f5e7963b29398e81be5f4045c920f9ce",
}
EXPECTED_STATIC_IMAGES = {
    "static_repeated": "ddf9ccb073ed2ed632e1a83c4f6812ccbf8b9eaa6d26e723dd34401a12233c14",
    "static_depth4": "f3ef600903e69a87c03b974bae3b0150bbae9beb77c9895961c40744d8ff202c",
}
STATIC_OBLIGATIONS = (
    ("static_startup_contract_nonvacuous", "sat"),
    ("static_startup_establishes_sysv_stack_contract", "unsat"),
    ("static_return_restores_aligned_startup_stack", "unsat"),
    ("static_exit_status_preserves_normalized_u8_result", "unsat"),
)


class HiaSourceScalarCallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_bytes())
        cls.rows = {row["case"]: row for row in cls.fixture["cases"]}
        retained = os.environ.get("HIA_SOURCE_CALL_EVIDENCE")
        if retained:
            cls.output = Path(retained)
            cls.output.mkdir(parents=False, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-source-call-controls-")
            cls.addClassCleanup(temporary.cleanup)
            cls.output = Path(temporary.name)

    def inputs(self, name="repeated"):
        row = self.rows[name]
        return copy.deepcopy(row["core"]), bytes.fromhex(row["object_hex"]), bytes.fromhex(row["final_image_hex"])

    def validate(self, name, document, obj, final):
        target = self.output / name
        target.mkdir()
        for file, raw in (("source.core.hepta", json.dumps(document, sort_keys=True).encode()),
                          ("original.o", obj), ("original.so", final)):
            (target / file).write_bytes(raw)
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("emitter invoked")), \
                patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("linker invoked")):
            try:
                report = validate_safe_core_artifact(document, obj, final, profile_version=2,
                    artifact_layout=HIA_SOURCE_SCALAR_CALL_LAYOUT, timeout_ms=60000,
                    query_directory=target / "queries")
            except SafeCoreRejected as error:
                if error.validation is not None:
                    (target / "validation.json").write_text(json.dumps(error.validation, indent=2) + "\n")
                raise
        (target / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
        return report

    def test_actual_fixture_custody_preserves_historical_producer_identity(self):
        producer = self.fixture["producer"]
        self.assertEqual(producer["historical_hepta_head"], "56e63a0c062fa8af01bbc4aff57def7eda91da76")
        self.assertFalse(producer["current_head_producer_qualification"])
        self.assertFalse(producer["ordinary_mcp_qualification"])
        self.assertEqual(next(row["sha256"] for row in producer["files"] if row["file"] == "hia-workspace-compile"),
                         "fa3a1a75ab3d9147106169820989a4539e04b14425a5f461588f926602bc7204")
        for name, row in self.rows.items():
            with self.subTest(case=name):
                document, obj, final = self.inputs(name)
                self.assertEqual(sha256(obj).hexdigest(), EXPECTED_OBJECTS[name])
                self.assertEqual(sha256(final).hexdigest(), EXPECTED_IMAGES[name])
                self.assertEqual(verify_program(document).sha256, row["core_sha256"])
                self.assertEqual(row["compiler_process"]["stdout_sha256"], EXPECTED_OBJECTS[name])
                self.assertEqual(row["compiler_process"]["returncode"], 0)
                self.assertEqual(row["compiler_process"]["stderr_bytes"], 0)
                self.assertTrue(row["compiler_process"]["stdout_complete"])
                self.assertTrue(row["compiler_process"]["stderr_complete"])
                self.assertTrue(row["compiler_process"]["leader_reaped"])
                self.assertTrue(row["compiler_bytes_same_before_after"])
                self.assertEqual(row["historical_compiler_seals"], 15)
                self.assertTrue(row["gnu_ld_used"])
                self.assertFalse(row["new_program_executed"])

    def test_complete_anonymous_partition_and_nonfirst_export(self):
        for name in self.rows:
            document, obj, final = self.inputs(name)
            count = len(document["functions"])
            bound = bind_hia_source_scalar_calls_artifact(obj, final, document["exports"][0], count)
            ranges = bound["binding"]["internal_body_ranges"] + [bound["binding"]["public_wrapper_range"]]
            self.assertEqual(len(ranges), count + 1)
            self.assertEqual(ranges[0][0], 0)
            self.assertEqual(ranges[-1][1], len(bound["text"]))
            self.assertTrue(all(a[1] == b[0] for a, b in zip(ranges, ranges[1:])))
            self.assertEqual(len(bound["binding"]["machine_call_graph"]), count + 1)
            self.assertEqual(bound["binding"]["dynamic_imports"], [])
            self.assertEqual(bound["binding"]["relocations"], [])
        self.assertEqual(self.rows["repeated"]["core"]["functions"][1]["name"], "entry")

    def test_original_five_obligations_cover_repeated_and_depth4_calls(self):
        for name in self.rows:
            with self.subTest(case=name):
                report = self.validate("proof-" + name, *self.inputs(name))
                self.assertEqual(report["profile"], HIA_SOURCE_SCALAR_CALL_ARTIFACT_PROFILE)
                self.assertEqual([(row["name"], row["result"]) for row in report["obligations"]],
                                 list(ARTIFACT_OBLIGATIONS))
                self.assertEqual(report["subject"]["object_sha256"], EXPECTED_OBJECTS[name])
                self.assertEqual(report["subject"]["final_image_sha256"], EXPECTED_IMAGES[name])
                self.assertTrue(report["complete"])
                self.assertTrue(report["claims"]["exact_nested_call_return_sites_checked"])
                self.assertTrue(report["claims"]["full_rax_result_normalized_for_arbitrary_argument_high_bits"])
                self.assertFalse(report["claims"]["hia_producer_provenance_proved"])
                self.assertFalse(report["claims"]["whole_language_soundness_proved"])
                self.assertFalse(report["claims"]["serialized_receipt_authorizes_execution"])
                for filename in ("hia_safe_core_source_calls_elf.py", "hia_safe_core_static_elf.py"):
                    self.assertEqual(report["checker"]["source_identity"][filename],
                                     sha256((ROOT / "hepta" / filename).read_bytes()).hexdigest())
                self.assertEqual(report["checker"]["source_identity"], _checker_source_identity())

    def test_original_binders_and_default_layout_keep_their_scope(self):
        document, obj, final = self.inputs()
        for binder, args in ((bind_scalar_leaf_artifact, (obj, final, "entry")),
                             (bind_selfhost_scalar_artifact, (obj, final, "entry")),
                             (bind_scalar_calls_artifact, (obj, final, "entry", 2))):
            with self.subTest(binder=binder.__name__), \
                    self.assertRaises((SafeCoreELFRejected, SafeCoreMachineRejected)):
                binder(*args)
        with self.assertRaises(SafeCoreRejected):
            validate_safe_core_artifact(document, obj, final)
        with self.assertRaises(SafeCoreELFRejected):
            validate_safe_core_artifact(document, obj, final, profile_version=2,
                                        artifact_layout=SCALAR_CALL_LAYOUT)

    def test_function_count_is_exact_and_not_a_boolean(self):
        _, obj, _ = self.inputs()
        for count in (None, True, 1, 3, 5, 2.0):
            with self.subTest(count=count), self.assertRaises(SafeCoreELFRejected):
                bind_hia_source_scalar_call_object(obj, "entry", count)

    def test_v9_and_unmodelled_u32_are_refused_before_machine_semantics(self):
        document, obj, final = self.inputs()
        v9 = copy.deepcopy(document)
        v9["schema"] = "hepta.hia.program.v9"
        u32 = json.loads(json.dumps(document).replace('"u8"', '"u32"'))
        for candidate in (v9, u32):
            verify_program(candidate)
            with self.subTest(schema=candidate["schema"]), self.assertRaises(SafeCoreRejected):
                validate_safe_core_artifact(candidate, obj, final, profile_version=2,
                    artifact_layout=HIA_SOURCE_SCALAR_CALL_LAYOUT)

    def test_static_profile_requires_zero_argument_source_entry(self):
        document, obj, final = self.inputs()
        with patch("hepta.hia_safe_core.bind_hia_source_static_calls_artifact",
                   side_effect=AssertionError("static bytes admitted before source signature")), \
                self.assertRaisesRegex(SafeCoreRejected, "entry/callee signatures"):
            validate_safe_core_artifact(document, obj, final, profile_version=2,
                                        artifact_layout=HIA_SOURCE_STATIC_CALL_LAYOUT)

    def test_valid_but_different_source_is_refuted_against_original_machine_bytes(self):
        document, obj, final = self.inputs()
        document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 2
        verify_program(document)
        with self.assertRaises(SafeCoreRejected) as context:
            self.validate("refuted-source", document, obj, final)
        report = context.exception.validation
        self.assertEqual(report["status"], "refuted")
        self.assertEqual(report["claims"], {})
        self.assertFalse(report["complete"])
        self.assertEqual(report["obligations"][-1]["name"], ARTIFACT_OBLIGATIONS[-1][0])
        self.assertEqual(report["obligations"][-1]["result"], "sat")

    def test_different_real_object_and_final_images_do_not_bind(self):
        _, obj, _ = self.inputs("repeated")
        _, _, final = self.inputs("depth4")
        with self.assertRaisesRegex(ELFSharedABIRejected, "public ABI symbols differ"):
            bind_hia_source_scalar_calls_artifact(obj, final, "entry", 2)

    def test_actual_hia_static_image_cannot_be_used_as_shared_image(self):
        _, obj, _ = self.inputs()
        row = self.fixture["historical_static_container"]
        final = bytes.fromhex(row["image_hex"])
        self.assertEqual(sha256(final).hexdigest(), row["image_sha256"])
        with self.assertRaisesRegex(SafeCoreELFRejected, "ELF identity"):
            bind_hia_source_scalar_calls_artifact(obj, final, "entry", 2)

    def test_existing_artifact_cli_preserves_inputs_queries_and_nonexecution(self):
        document, obj, final = self.inputs()
        source = self.output / "cli-source.core.hepta"
        source.write_text(json.dumps(document, sort_keys=True) + "\n")
        object_path, final_path = self.output / "cli.o", self.output / "cli.so"
        object_path.write_bytes(obj)
        final_path.write_bytes(final)
        pins = {"source": sha256(source.read_bytes()).hexdigest(),
                "object": EXPECTED_OBJECTS["repeated"], "image": EXPECTED_IMAGES["repeated"]}
        report = check(source, object_path, final_path, self.output / "cli-evidence",
            profile_version=2, artifact_layout=HIA_SOURCE_SCALAR_CALL_LAYOUT,
            timeout_ms=60000, expected_sha256=pins)
        self.assertTrue(report["ok"])
        self.assertFalse(report["compiler_invoked"])
        self.assertFalse(report["linker_invoked"])
        self.assertFalse(report["native_execution_observed"])
        self.assertFalse(report["adopted"])
        self.assertEqual({key: value["sha256"] for key, value in report["inputs"].items()}, pins)
        self.assertEqual(len(list((self.output / "cli-evidence/queries").glob("*.smt2"))), 5)


class HiaSourceStaticCallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_bytes())
        cls.rows = {row["case"]: row for row in cls.fixture["static_cases_0e494f6e"]}
        retained = os.environ.get("HIA_SOURCE_STATIC_CALL_EVIDENCE")
        if retained:
            cls.output = Path(retained)
            cls.output.mkdir(parents=False, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-source-static-call-controls-")
            cls.addClassCleanup(temporary.cleanup)
            cls.output = Path(temporary.name)

    def inputs(self, name="static_repeated"):
        row = self.rows[name]
        return copy.deepcopy(row["core"]), bytes.fromhex(row["object_hex"]), bytes.fromhex(row["final_image_hex"])

    def validate(self, name, document, obj, final):
        target = self.output / name
        target.mkdir()
        for file, raw in (("source.core.hepta", json.dumps(document, sort_keys=True).encode()),
                          ("original.o", obj), ("original.elf", final)):
            (target / file).write_bytes(raw)
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("emitter invoked")), \
                patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("linker invoked")):
            try:
                report = validate_safe_core_artifact(document, obj, final, profile_version=2,
                    artifact_layout=HIA_SOURCE_STATIC_CALL_LAYOUT, timeout_ms=60000,
                    query_directory=target / "queries")
            except SafeCoreRejected as error:
                if error.validation is not None:
                    (target / "validation.json").write_text(json.dumps(error.validation, indent=2) + "\n")
                raise
        (target / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
        return report

    def test_original_source_chain_and_body_then_startup_obligations(self):
        producer = self.fixture["static_producer_0e494f6e"]
        self.assertEqual(producer["source_checkout"], {
            "head": "0e494f6ef72109fd58cd4db07af5b072f92d1dfe",
            "tree": "9344da92d89c1984c3c6e264c0306f8326bc56b2", "status": ""})
        self.assertEqual(producer["compiler_sha256"],
                         "cbaab3c5077d46bd1b7466e3b35571da473efc48147fa1e9893a0b321e718e91")
        self.assertEqual(producer["static_linker_sha256"],
                         "9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4")
        self.assertFalse(producer["fixture_is_execution_authority"])
        self.assertFalse(producer["ordinary_mcp_qualification"])
        for name, row in self.rows.items():
            with self.subTest(case=name):
                document, obj, final = self.inputs(name)
                self.assertEqual(sha256(obj).hexdigest(), EXPECTED_STATIC_OBJECTS[name])
                self.assertEqual(sha256(final).hexdigest(), EXPECTED_STATIC_IMAGES[name])
                self.assertEqual(verify_program(document).sha256, row["canonical_core_sha256"])
                self.assertEqual(sha256((ROOT / "examples/hia_safe_core" / row["source"]).read_bytes()).hexdigest(),
                                 row["source_sha256"])
                self.assertEqual(document["exports"], [row["entry"]])
                self.assertEqual(row["binary_inventory"], {"defined": [row["entry"]], "undefined": []})
                self.assertTrue(row["sealed_code_descriptor"])
                for capture, expected in ((row["compiler_process"], EXPECTED_STATIC_OBJECTS[name]),
                                          (row["linker_process"], EXPECTED_STATIC_IMAGES[name])):
                    self.assertEqual(capture["stdout_sha256"], expected)
                    self.assertEqual(capture["returncode"], 0)
                    self.assertEqual(capture["stderr_bytes"], 0)
                    self.assertTrue(capture["stdout_complete"] and capture["stderr_complete"])
                    self.assertTrue(capture["leader_reaped"])
                self.assertEqual(row["linker_process"]["seals"], 15)
                self.assertTrue(row["linker_process"]["sealed_bytes_before_after"])
                self.assertFalse(row["generated_program_executed"])
                report = self.validate("proof-" + name, document, obj, final)
                self.assertEqual(report["profile"], HIA_SOURCE_STATIC_CALL_ARTIFACT_PROFILE)
                self.assertEqual([(r["name"], r["result"]) for r in report["obligations"]],
                                 list(ARTIFACT_OBLIGATIONS) + list(STATIC_OBLIGATIONS))
                self.assertTrue(report["complete"])
                self.assertEqual(report["subject"]["object_sha256"], EXPECTED_STATIC_OBJECTS[name])
                self.assertEqual(report["subject"]["final_image_sha256"], EXPECTED_STATIC_IMAGES[name])
                self.assertEqual(report["checker"]["source_identity"], _checker_source_identity())
                self.assertEqual(report["image_binding"]["process_result_bits"], 8)
                for claim in ("whole_static_file_and_permissions_bound",
                              "zero_argument_static_startup_composition_checked",
                              "normalized_u8_to_linux_exit8_relation_checked"):
                    self.assertTrue(report["claims"][claim])
                for claim in ("live_mapping_observed", "kernel_loader_or_syscall_proved",
                              "shared_object_callable", "hia_producer_provenance_proved",
                              "serialized_receipt_authorizes_execution"):
                    self.assertFalse(report["claims"][claim])

    def test_refuted_body_cannot_be_replaced_by_startup_proofs(self):
        document, obj, final = self.inputs()
        entry = next(fn for fn in document["functions"] if fn["name"] == "entry")
        entry["blocks"][0]["ops"][0]["attrs"]["value"] = 252
        verify_program(document)
        with self.assertRaises(SafeCoreRejected) as context:
            self.validate("refuted-static-source", document, obj, final)
        report = context.exception.validation
        self.assertEqual(report["status"], "refuted")
        self.assertEqual(report["claims"], {})
        self.assertFalse(report["complete"])
        self.assertEqual([(row["name"], row["result"]) for row in report["obligations"]],
                         list(ARTIFACT_OBLIGATIONS[:-1]) + [(ARTIFACT_OBLIGATIONS[-1][0], "sat")])
        queries = list((self.output / "refuted-static-source/queries").glob("*.smt2"))
        self.assertEqual(len(queries), 5)
        self.assertFalse(any("static_" in path.name for path in queries))

    def test_u32_source_is_not_admitted_by_a_small_exit_value(self):
        document, obj, final = self.inputs()
        candidate = json.loads(json.dumps(document).replace('"u8"', '"u32"'))
        verify_program(candidate)
        with patch("hepta.hia_safe_core.bind_hia_source_static_calls_artifact",
                   side_effect=AssertionError("static image bound before u8 source admission")), \
                self.assertRaises(SafeCoreRejected):
            validate_safe_core_artifact(candidate, obj, final, profile_version=2,
                                        artifact_layout=HIA_SOURCE_STATIC_CALL_LAYOUT)

    def test_existing_static_cli_retains_nine_queries_and_exact_original_image(self):
        document, obj, final = self.inputs()
        source = self.output / "cli-source.core.hepta"
        source.write_text(json.dumps(document, sort_keys=True) + "\n")
        object_path, final_path = self.output / "cli.o", self.output / "cli.elf"
        object_path.write_bytes(obj)
        final_path.write_bytes(final)
        pins = {"source": sha256(source.read_bytes()).hexdigest(),
                "object": EXPECTED_STATIC_OBJECTS["static_repeated"],
                "image": EXPECTED_STATIC_IMAGES["static_repeated"]}
        target = self.output / "cli-evidence"
        report = check(source, object_path, final_path, target, profile_version=2,
            artifact_layout=HIA_SOURCE_STATIC_CALL_LAYOUT, timeout_ms=60000, expected_sha256=pins)
        self.assertTrue(report["ok"])
        self.assertFalse(report["compiler_invoked"] or report["linker_invoked"])
        self.assertFalse(report["native_execution_observed"] or report["adopted"])
        self.assertEqual({key: value["sha256"] for key, value in report["inputs"].items()}, pins)
        self.assertEqual(report["inputs"]["image"]["snapshot"], "candidate.elf")
        self.assertEqual((target / "candidate.elf").read_bytes(), final)
        self.assertEqual(len(list((target / "queries").glob("*.smt2"))), 9)


if __name__ == "__main__":
    unittest.main()
