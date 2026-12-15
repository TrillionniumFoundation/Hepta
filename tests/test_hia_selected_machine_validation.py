"""Separate Source controls and actual fixed-input Formal SMT qualification.

SelectedMachineBridgeSourceTests supplies explicitly mocked validator reports;
it checks orchestration only. SelectedMachineBridgeSmtTests uses the actual
compiler, linker and Z3 against the fixed fixture, never loading its output.
"""
from __future__ import annotations

import copy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta import hia_safe_core as safe
from tools import hia_selected_machine_validation as bridge
from tools import qualify_hia_selected_formal as exporter


class SelectedMachineBridgeSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (Path(__file__).resolve().parents[1] /
                      "formal/selected_u32_bias.core.hepta").read_bytes()
        cls.checked, cls.lean, cls.mapping = exporter.export_program(cls.source)
        cls.wire = json.dumps(cls.mapping, sort_keys=True).encode()
        cls.certificate = ((("add", 0, 1), ("literal", 17), ("add", 2, 3), ("sub", 4, 3)), 5)

    def test_actual_export_projects_closed_register_data(self):
        checked, lean, mapping, certificate = bridge._prepare(
            self.source, self.wire, exporter)
        self.assertEqual(checked.canonical_bytes, self.checked.canonical_bytes)
        self.assertEqual(lean, self.lean)
        self.assertEqual(mapping, self.mapping)
        self.assertEqual(certificate, (
            (("add", 0, 1), ("literal", 17), ("add", 2, 3), ("sub", 4, 3)), 5))
        self.assertEqual(sha256(self.source).hexdigest(), bridge.SOURCE_SHA256)
        self.assertEqual(checked.input_sha256, bridge.CORE_SHA256)
        self.assertNotEqual(bridge.SOURCE_SHA256, bridge.CORE_SHA256)

    def test_different_source_and_mapping_are_rejected(self):
        with self.assertRaises(safe.SafeCoreRejected):
            bridge._prepare(self.source.replace(b"17", b"18"), self.wire, exporter)
        changes = (
            lambda value: value["instructions"][0].update(operand_registers=[1, 1]),
            lambda value: value.update(result_register=0),
            lambda value: value["instructions"][1]["hia_operation"]["attrs"].update(value=18),
            lambda value: value.update(input_registers=[False, 1]),
            lambda value: value["instructions"][0].update(operation_index=0.0),
        )
        for change in changes:
            value = copy.deepcopy(self.mapping)
            change(value)
            with self.subTest(change=change), self.assertRaises(safe.SafeCoreRejected):
                bridge._prepare(self.source, json.dumps(value).encode(), exporter)
        repeated = b'{"function":"wrong",' + self.wire[1:]
        with self.assertRaises(safe.SafeCoreRejected):
            bridge._prepare(self.source, repeated, exporter)

    def test_register_reference_normalizes_high_bits_and_rejects_forward_reads(self):
        class Arithmetic:
            words = (0x12345678ffffffff, 0xabcdef0100000002)
            loan = None

            def check_time(self):
                pass

            def bv(self, value):
                return value & ((1 << 64) - 1)

            def normalized(self, value, typ):
                if typ != "u32":
                    raise AssertionError("unexpected type")
                return value & ((1 << 32) - 1)

        rows = (("add", 0, 1), ("literal", 17), ("add", 2, 3), ("sub", 4, 3))
        self.assertEqual(safe._selected_register_reference(Arithmetic(), (rows, 5)), 1)
        bad = (
            ((("add", 0, 2),) + rows[1:], 5),
            (rows, True), (list(rows), 5),
            ((("literal", True),) + rows[1:], 5),
        )
        for certificate in bad:
            with self.subTest(certificate=certificate), self.assertRaises(safe.SafeCoreRejected):
                safe._selected_register_reference(Arithmetic(), certificate)

    def _report(self):
        return {
            "schema": safe.SCHEMA, "profile": safe.ARTIFACT_PROFILE,
            "ok": True, "complete": True, "status": "smt_validated",
            "subject": {
                "input_sha256": self.checked.input_sha256,
                "core_sha256": self.checked.sha256,
                "entry_symbol": "add_with_cancelled_bias",
                "object_sha256": sha256(b"controlled object").hexdigest(),
                "final_image_sha256": sha256(b"controlled final").hexdigest(),
                "foreign_buffer_exports": [],
            },
            "obligations": [{"name": name, "expected": expected, "result": expected}
                            for name, expected in safe.ARTIFACT_OBLIGATIONS],
            "selected_register_certificate": {
                "input_sha256": self.checked.input_sha256,
                "core_sha256": self.checked.sha256,
                "instruction_count": 4, "result_register": 5,
                "register_certificate_sha256": sha256(bridge._canonical(self.certificate)).hexdigest(),
                "complete": True, "machine_model_equivalence_established": True,
                "lean_kernel_result_consumed": False, "isa_refinement_proved": False,
                "execution_authority": False,
                "obligation": {"name": safe._SELECTED_CERTIFICATE_OBLIGATION,
                               "expected": "unsat", "result": "unsat"},
            },
        }

    def test_one_deadline_and_original_five_obligations_are_retained(self):
        clock = {"now": 100.0}
        seen = {}

        def controlled(checked, object_bytes, final_bytes, **kwargs):
            seen.update(kwargs)
            self.assertEqual(checked.canonical_bytes, self.checked.canonical_bytes)
            self.assertEqual((object_bytes, final_bytes),
                             (b"controlled object", b"controlled final"))
            clock["now"] = 100.4
            return self._report()

        with patch.object(bridge.time, "monotonic", side_effect=lambda: clock["now"]), \
             patch.object(bridge, "_identity", return_value={"source": "fixed"}), \
             patch.object(safe, "_validate_safe_core_artifact", side_effect=controlled):
            result = bridge.validate_selected_certificate_artifact(
                self.source, self.wire, b"controlled object", b"controlled final")
        self.assertEqual(seen["_deadline"], 115.0)
        self.assertEqual(seen["timeout_ms"], 15000)
        self.assertEqual(seen["_selected_certificate"][1], 5)
        self.assertEqual(len(result["safe_core"]["obligations"]), 5)
        self.assertFalse(result["claims"]["lean_kernel_result_consumed"])
        self.assertFalse(result["claims"]["loaded_image_checked"])
        self.assertFalse(result["claims"]["execution_authority"])

    def test_unknown_incomplete_wrong_subject_or_missing_query_cannot_pass(self):
        changes = (
            lambda value: value.update(status="unknown"),
            lambda value: value.update(complete=False),
            lambda value: value["subject"].update(final_image_sha256="0" * 64),
            lambda value: value["obligations"].pop(),
            lambda value: value["obligations"][1].update(result="unknown"),
            lambda value: value["selected_register_certificate"]["obligation"].update(result="sat"),
            lambda value: value.pop("selected_register_certificate"),
        )
        for change in changes:
            value = self._report()
            change(value)
            with self.subTest(change=change), self.assertRaises(safe.SafeCoreRejected):
                bridge._accept(value, self.checked, b"controlled object", b"controlled final", self.certificate)

    def test_late_success_and_changed_sources_are_rejected(self):
        clock = {"now": 100.0}

        def late(*args, **kwargs):
            clock["now"] = kwargs["_deadline"]
            return self._report()

        with patch.object(bridge.time, "monotonic", side_effect=lambda: clock["now"]), \
             patch.object(bridge, "_identity", return_value={"source": "fixed"}), \
             patch.object(safe, "_validate_safe_core_artifact", side_effect=late), \
             self.assertRaises(safe.SafeCoreRejected):
            bridge.validate_selected_certificate_artifact(
                self.source, self.wire, b"controlled object", b"controlled final")
        count = {"reads": 0}

        def identity(_exporter):
            count["reads"] += 1
            return {"source": str(count["reads"])}

        with patch.object(bridge.time, "monotonic", return_value=100.0), \
             patch.object(bridge, "_identity", side_effect=identity), \
             patch.object(safe, "_validate_safe_core_artifact", return_value=self._report()), \
             self.assertRaises(safe.SafeCoreRejected):
            bridge.validate_selected_certificate_artifact(
                self.source, self.wire, b"controlled object", b"controlled final")


class SelectedMachineBridgeSmtTests(unittest.TestCase):
    """Two real-byte cases under the existing Formal job and solver limits."""

    @staticmethod
    def _json(path, value):
        with path.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")

    @staticmethod
    def _pin(path):
        data = path.read_bytes()
        return {"bytes": len(data), "sha256": sha256(data).hexdigest()}

    @classmethod
    def _identities(cls):
        return {"export_and_bridge": bridge._identity(exporter),
                "machine_sources": safe._source_identity(),
                "test_sha256": sha256(Path(__file__).read_bytes()).hexdigest()}

    @classmethod
    def _finish(cls):
        error = None
        try:
            after = cls._identities()
            cls._json(cls.root / "source-after.json", after)
            if after != cls.before:
                raise AssertionError("qualification source identities changed")
            for name, expected in cls.input_pins.items():
                if cls._pin(cls.root / name) != expected:
                    raise AssertionError("retained qualification input changed: " + name)
        except BaseException as exc:
            error = {"type": type(exc).__name__, "message": str(exc)}
        complete = (error is None and cls.build_status == "COMPILED_NOT_EXECUTED"
                    and cls.outcomes == {"positive": "SIX_QUERIES_VALIDATED_NOT_EXECUTED",
                                         "first_add_becomes_sub": "EXPECTED_FIFTH_QUERY_REFUTATION"})
        cls._json(cls.root / "qualification.json", {
            "schema": "hepta.hia.selected-machine-formal-qualification.v1",
            "scope": "only these two fixed-byte tests, not other tests in the Formal job",
            "status": "COMPLETE_FIXED_BYTE_CASES" if complete else "INCOMPLETE_OR_FAILED",
            "complete": complete, "build_status": cls.build_status,
            "cases": cls.outcomes, "input_pins": cls.input_pins, "identity_error": error,
            "solver_timeout_ms_per_validation": 15000,
            "original_five_obligations_required": True,
            "negative_sixth_query_executed": cls.negative_sixth_query_executed,
            "lean_kernel_result_consumed": False, "python_checker_soundness_proved": False,
            "complete_isa_refinement_proved": False, "loaded_image_checked": False,
            "native_execution_observed": False, "execution_authority": False,
            "composition_requirement": "Join the exact positive.lean SHA and instruction-map.json "
                "to the same-source selected_formal terminal result separately.",
        })
        cls._json(cls.root / "original-files.json", [
            {"path": str(path.relative_to(cls.root)), **cls._pin(path)}
            for path in sorted(cls.root.rglob("*")) if path.is_file()])
        if error is not None:
            raise AssertionError(error["message"])

    @classmethod
    def setUpClass(cls):
        import os
        import platform
        import shutil
        from tools import hia_selected_certificate as certificate

        retained = os.environ.get("HIA_SELECTED_MACHINE_EVIDENCE")
        if not retained:
            raise RuntimeError("HIA_SELECTED_MACHINE_EVIDENCE must name a fresh retained directory")
        cls.root = Path(retained).absolute()
        cls.root.mkdir(parents=False, exist_ok=False)
        cls.before, cls.input_pins, cls.outcomes = None, {}, {}
        cls.negative_sixth_query_executed = None
        cls.build_status = "NOT_COMPLETED"
        cls.addClassCleanup(cls._finish)
        command_log = []
        build = {"status": "NOT_COMPLETED", "native_execution_observed": False}
        try:
            if (platform.system() != "Linux" or platform.machine().lower() not in {"x86_64", "amd64"}
                    or shutil.which("ld") is None):
                raise RuntimeError("the existing Linux x86-64 and GNU ld route is required")
            cls.before = cls._identities()
            cls._json(cls.root / "source-before.json", cls.before)
            cls.source = (Path(__file__).resolve().parents[1] /
                          "formal/selected_u32_bias.core.hepta").read_bytes()
            (cls.root / "source.core.hepta").write_bytes(cls.source)
            cls.checked, lean, cls.mapping = exporter.export_program(cls.source)
            cls.wire = (json.dumps(cls.mapping, sort_keys=True, indent=2) + "\n").encode("utf-8")
            _, regenerated_lean, _, register_certificate = bridge._prepare(cls.source, cls.wire, exporter)
            if regenerated_lean != lean:
                raise AssertionError("the current exporter changed between preparations")
            data = certificate._render_data(cls.checked.as_dict(), {
                key: cls.mapping[key] for key in
                ("function", "input_registers", "instructions", "result_register")}).encode("utf-8")
            if sha256(data).hexdigest() != cls.mapping["ssa_certificate"]["data_sha256"]:
                raise AssertionError("rendered actual certificate data differs from the export")
            originals = {"program.core.hepta": cls.checked.canonical_bytes,
                         "instruction-map.json": cls.wire,
                         "actual-certificate-data.lean": data,
                         "register-certificate.json": bridge._canonical(register_certificate),
                         "positive.lean": lean.encode("utf-8")}
            for name, body in originals.items():
                (cls.root / name).write_bytes(body)
            cls._json(cls.root / "build-request.json", {
                "source_sha256": sha256(cls.source).hexdigest(),
                "core_sha256": cls.checked.sha256,
                "compiler": "hepta.hia_program_native.emit_program_machine",
                "linker": "hepta.hia_program_native.compile_program_machine",
                "linker_argument": "ld", "linker_timeout_seconds": 60,
                "parent_death_guard": True, "foreign_buffer_exports": [],
                "machine_plan": None, "output_kind": "shared", "execute_output": False,
            })
            from hepta.hia_program_native import emit_program_machine, compile_program_machine
            cls.image = emit_program_machine(cls.checked)
            (cls.root / "program.o").write_bytes(cls.image.object_bytes)
            (cls.root / "program.text.bin").write_bytes(cls.image.text_bytes)
            final = cls.root / "program.so"
            receipt = compile_program_machine(
                cls.image, program=cls.checked, output=final, linker="ld",
                command_log=command_log, parent_death_guard=True, timeout_seconds=60)
            cls.data = final.read_bytes()
            cls._json(cls.root / "compilation.json", receipt)
            if not (receipt["ok"] is True and receipt["status"] == "native_emitted_not_executed"
                    and receipt["core_sha256"] == cls.checked.sha256 == bridge.CORE_SHA256
                    and receipt["input_sha256"] == cls.checked.input_sha256
                    and receipt["object_sha256"] == sha256(cls.image.object_bytes).hexdigest()
                    and receipt["artifact_sha256"] == sha256(cls.data).hexdigest()
                    and receipt["exports"] == ["add_with_cancelled_bias"]
                    and receipt["foreign_buffer_exports"] == [] and receipt["machine_plan_sha256"] is None
                    and receipt["claims"]["native_execution_qualified"] is False):
                raise AssertionError("the actual compilation receipt does not bind the fixed inputs")
            cls.input_pins = {name: cls._pin(cls.root / name) for name in (
                "source.core.hepta", *originals, "program.o", "program.text.bin", "program.so")}
            cls.build_status = build["status"] = "COMPILED_NOT_EXECUTED"
        except BaseException as error:
            build["error"] = {"type": type(error).__name__, "message": str(error)}
            raise
        finally:
            cls._json(cls.root / "compiler-commands.json", command_log)
            cls._json(cls.root / "build-result.json", build)

    def _query_originals(self, directory, rows):
        expected_files, originals = set(), []
        for index, row in enumerate(rows):
            name = f"{index:02d}-{row['name']}.smt2"
            self.assertEqual(row["query_file"], name)
            expected_files.update((name, name + ".result.json"))
            query, terminal = directory / name, directory / (name + ".result.json")
            pin = self._pin(query)
            self.assertTrue(0 < pin["bytes"] <= 16 * 1024 * 1024)
            self.assertEqual(pin["sha256"], row["query_sha256"])
            self.assertEqual(json.loads(terminal.read_bytes()), row)
            self.assertIs(type(row["solver_timeout_ms"]), int)
            self.assertTrue(1 <= row["solver_timeout_ms"] <= 15000)
            originals.append({"query": {"path": name, **pin},
                              "terminal": {"path": terminal.name, **self._pin(terminal)}})
        self.assertEqual({path.name for path in directory.iterdir()}, expected_files)
        self.assertLessEqual(sum(row["query"]["bytes"] for row in originals), 5 * 16 * 1024 * 1024)
        return originals

    def _case(self, name, object_bytes, final_bytes):
        directory = self.root / name
        directory.mkdir()
        self._json(directory / "request.json", {
            "input_pins": self.input_pins,
            "object_sha256": sha256(object_bytes).hexdigest(),
            "final_image_sha256": sha256(final_bytes).hexdigest(),
            "timeout_ms": 15000, "one_absolute_deadline_including_preparation": True,
            "solver_terminal_interface": "in-process Z3 Solver.check result; no solver subprocess returncode",
            "execute_output": False,
        })
        return directory

    def test_01_actual_compilation_establishes_all_six_queries(self):
        directory = self._case("positive", self.image.object_bytes, self.data)
        outcome = {"status": "FAILED_OR_INCOMPLETE"}
        try:
            result = bridge.validate_selected_certificate_artifact(
                self.source, self.wire, self.image.object_bytes, self.data,
                timeout_ms=15000, query_directory=directory / "queries")
            self._json(directory / "validation.json", result)
            self.assertEqual(result["status"], "smt_validated_not_executed")
            self.assertEqual(result["mapping_sha256"], self.input_pins["instruction-map.json"]["sha256"])
            self.assertEqual(result["combined_lean_sha256"], self.input_pins["positive.lean"]["sha256"])
            self.assertEqual(result["certificate_data_sha256"], self.input_pins["actual-certificate-data.lean"]["sha256"])
            self.assertEqual(result["register_certificate_sha256"], self.input_pins["register-certificate.json"]["sha256"])
            rows = result["safe_core"]["obligations"] + [result["safe_core"]["selected_register_certificate"]["obligation"]]
            self.assertEqual(tuple((row["name"], row["expected"]) for row in rows),
                             safe.ARTIFACT_OBLIGATIONS + ((safe._SELECTED_CERTIFICATE_OBLIGATION, "unsat"),))
            self.assertEqual([row["result"] for row in rows], ["sat"] + ["unsat"] * 5)
            outcome["query_originals"] = self._query_originals(directory / "queries", rows)
            self.assertFalse(result["claims"]["lean_kernel_result_consumed"])
            self.assertFalse(result["claims"]["native_execution_observed"])
            self.assertFalse(result["claims"]["execution_authority"])
            outcome["status"] = "SIX_QUERIES_VALIDATED_NOT_EXECUTED"
        except BaseException as error:
            outcome["error"] = {"type": type(error).__name__, "message": str(error),
                                "counterexample": getattr(error, "counterexample", None),
                                "validation": getattr(error, "validation", None)}
            raise
        finally:
            self._json(directory / "result.json", outcome)
            self.outcomes["positive"] = outcome["status"]

    def test_02_actual_joint_byte_mutation_is_refuted_before_the_sixth_query(self):
        from hepta.hia_safe_core_elf import _ELF
        from hepta.hia_safe_core_x64 import decode

        arithmetic = [(offset, ins) for offset, ins in sorted(decode(self.image.text_bytes).items())
                      if ins.op in {"add", "sub"} and ins.args[:2] == (0, 1)]
        self.assertEqual([ins.op for _, ins in arithmetic], ["add", "add", "sub"])
        offset, instruction = arithmetic[0]
        self.assertEqual(instruction.size, 3)
        self.assertEqual(self.image.text_bytes[offset:offset + 3], b"\x48\x01\xc8")
        mutated, changes = [], []
        for name, data, kind in (("program.o", self.image.object_bytes, 1), ("program.so", self.data, 3)):
            location = _ELF(data, kind).section(".text")["offset"] + offset
            self.assertEqual(data[location:location + 3], b"\x48\x01\xc8")
            changed = data[:location + 1] + b"\x29" + data[location + 2:]
            self.assertEqual(len(changed), len(data))
            self.assertEqual([i for i, (left, right) in enumerate(zip(data, changed)) if left != right], [location + 1])
            mutated.append(changed)
            changes.append({"artifact": name, "text_offset": offset, "file_offset": location + 1,
                            "before_hex": "01", "after_hex": "29",
                            "original_sha256": sha256(data).hexdigest(), "mutated_sha256": sha256(changed).hexdigest()})
        obj, final = mutated
        directory = self._case("first_add_becomes_sub", obj, final)
        (directory / "program.o").write_bytes(obj)
        (directory / "program.so").write_bytes(final)
        self._json(directory / "mutation.json", {
            "changes": changes, "operation_index": 0, "original_operation": "int.add.wrap",
            "changed_instruction": "sub rax, rcx", "other_file_bytes_identical": True,
            "expected_refutation": safe.ARTIFACT_OBLIGATIONS[-1][0],
            "sixth_query_expected": "not reached: original fifth obligation fails first"})
        outcome = {"status": "FAILED_OR_INCOMPLETE"}
        try:
            try:
                unexpected = bridge.validate_selected_certificate_artifact(
                    self.source, self.wire, obj, final, timeout_ms=15000,
                    query_directory=directory / "queries")
            except safe.SafeCoreRejected as error:
                refusal = {"type": type(error).__name__, "message": str(error),
                           "counterexample": error.counterexample, "validation": error.validation}
                self._json(directory / "rejection.json", refusal)
                validation, witness = error.validation, error.counterexample
                self.assertIsNotNone(validation)
                self.assertIsNotNone(witness)
                self.assertFalse(validation["complete"])
                self.assertFalse(validation["ok"])
                self.assertEqual(validation["status"], "refuted")
                self.assertEqual(validation["claims"], {})
                subject = validation["subject"]
                self.assertEqual(subject["core_sha256"], self.checked.sha256)
                self.assertEqual(subject["object_sha256"], sha256(obj).hexdigest())
                self.assertEqual(subject["final_image_sha256"], sha256(final).hexdigest())
                rows = validation["obligations"]
                self.assertEqual(tuple((row["name"], row["expected"]) for row in rows), safe.ARTIFACT_OBLIGATIONS)
                self.assertEqual([row["result"] for row in rows], ["sat", "unsat", "unsat", "unsat", "sat"])
                self.assertIsNone(validation["selected_register_certificate"]["obligation"])
                self.assertFalse(validation["selected_register_certificate"]["complete"])
                self.assertEqual(witness["obligation"], safe.ARTIFACT_OBLIGATIONS[-1][0])
                self.assertEqual(len(witness["abi_words"]), 2)
                self.assertTrue(all(type(word) is int and 0 <= word < 2**64 for word in witness["abi_words"]))
                left, right = [word & 0xffffffff for word in witness["abi_words"]]
                self.assertNotEqual((left + right) & 0xffffffff, (left - right) & 0xffffffff)
                outcome["counterexample_check"] = {"left_u32": left, "right_u32": right,
                    "selected_return_u32": (left + right) & 0xffffffff,
                    "mutated_return_u32": (left - right) & 0xffffffff,
                    "execution": False, "explanation": "remaining +17 and -17 cancel modulo 2^32"}
                outcome["query_originals"] = self._query_originals(directory / "queries", rows)
                type(self).negative_sixth_query_executed = False
                outcome["status"] = "EXPECTED_FIFTH_QUERY_REFUTATION"
            else:
                type(self).negative_sixth_query_executed = True
                self._json(directory / "unexpected-validation.json", unexpected)
                self.fail("actual incorrect bytes unexpectedly validated")
        except BaseException as error:
            outcome["error"] = {"type": type(error).__name__, "message": str(error)}
            raise
        finally:
            self._json(directory / "result.json", outcome)
            self.outcomes["first_add_becomes_sub"] = outcome["status"]


if __name__ == "__main__":
    unittest.main()
