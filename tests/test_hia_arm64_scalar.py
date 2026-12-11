"""Source controls for the hosted macOS arm64 scalar object API.

These controls emit/inspect objects; they do not execute A64 or qualify a Mac.
Actual ABI and semantic execution belong to the separate native qualifier.
"""
from copy import deepcopy
import importlib
import os
from pathlib import Path
import subprocess
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_arm64_scalar import (
    PROFILE, TARGET, MacOSArm64ScalarRejected, build_macos_arm64_scalar_object,
    emit_macos_arm64_scalar_object, macos_arm64_scalar_object_profile,
)
from hepta.hia_program import HIAProgramRejected, execute_program, verify_program
from hepta.hia_routes import route_inventory
from hepta.object_symbols import inspect_object_symbols


def scalar_document(typ="u8", *, count=1, operations=6, name="macos_scalar"):
    value = lambda name: {"name": name, "type": typ}
    params = [value("p" + str(i)) for i in range(count)]
    maximum = (1 << int(typ[1:])) - 1
    rows = [{"op": "const", "args": [], "out": [value("v0")],
             "attrs": {"value": maximum}}]
    previous = "v0"
    for index in range(1, operations):
        argument = params[(index - 1) % count]["name"] if count else "v0"
        output = "v" + str(index)
        rows.append({"op": ("int.add.wrap", "int.sub.wrap", "int.mul.wrap")[(index-1) % 3],
                     "args": [previous, argument], "out": [value(output)], "attrs": {}})
        previous = output
    return {"schema": "hepta.hia.program.v8", "module": "macos_scalar_fixture",
            "functions": [{"name": name, "params": params, "returns": [typ],
                           "effects": [], "entry": "entry", "blocks": [
                               {"id": "entry", "params": deepcopy(params), "ops": rows,
                                "term": {"op": "ret", "values": [previous]}}]}]}


class MacOSArm64ScalarSourceTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {
            k: v for k, v in os.environ.items()
            if not (k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST"))
        }, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.temporary = tempfile.TemporaryDirectory(prefix="macos-scalar-source-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()

    def test_public_discovery_resolves_actual_hosted_object_builder(self):
        entries = {x["backend"]: x for x in route_inventory()["backends"]}
        row = entries["macos-arm64-scalar-object-hosted"]
        module, name = row["entry"].rsplit(".", 1)
        builder = getattr(importlib.import_module(module), name)
        self.assertEqual(row["target"], TARGET)
        self.assertEqual(row["producer"], "hosted-python")
        self.assertEqual(row["profile"], PROFILE)
        self.assertFalse(row["self_hosted"])
        self.assertFalse(row["mcp_producer_available"])
        self.assertFalse(row["backend_refinement_proved"])
        self.assertEqual(entries["direct-machine"]["entry"],
                         "hepta.hia_program_native.build_program_machine")
        for typ in ("u8", "u32", "u64"):
            with self.subTest(typ=typ), patch.object(subprocess, "Popen",
                    side_effect=AssertionError("object builder invoked a host tool")):
                path = self.root / (typ + ".o")
                result = builder(scalar_document(typ), path)
                self.assertTrue(result["ok"])
                self.assertEqual(result["profile"], PROFILE)
                self.assertEqual(result["target"], TARGET)
                self.assertFalse(result["native_execution_established"])
                self.assertFalse(result["loaded_python_correspondence_proved"])
                self.assertEqual(inspect_object_symbols(path.read_bytes(), "MACHO64", 0x0100000c),
                                 {"defined": frozenset({"macos_scalar"}), "undefined": frozenset()})

    def test_reverified_immutable_core_and_parameter_frame_boundaries(self):
        for typ in ("u8", "u32", "u64"):
            for count in (0, 1, 6):
                with self.subTest(typ=typ, count=count):
                    verified = verify_program(scalar_document(typ, count=count, operations=64))
                    one = emit_macos_arm64_scalar_object(verified)
                    two = emit_macos_arm64_scalar_object(verified)
                    self.assertEqual(one, two)
                    self.assertEqual(one.core_sha256, verified.sha256)
                    self.assertEqual(one.input_sha256, verified.input_sha256)
                    self.assertLessEqual(one.frame_bytes, 560)
                    self.assertEqual(one.frame_bytes % 16, 0)
                    self.assertEqual(one.text_bytes[-12:], bytes.fromhex("bf030091fd7bc1a8c0035fd6"))
                    self.assertLessEqual(len(one.object_bytes), 65536)

    def test_invalid_core_is_rejected_by_current_checker(self):
        document = scalar_document()
        document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 256
        with self.assertRaises(HIAProgramRejected):
            build_macos_arm64_scalar_object(document, self.root / "invalid.o")
        self.assertFalse((self.root / "invalid.o").exists())
        document = scalar_document()
        document["functions"][0]["blocks"][0]["ops"][1]["args"][0] = "undefined"
        with self.assertRaises(HIAProgramRejected):
            build_macos_arm64_scalar_object(document, self.root / "invalid2.o")
        self.assertFalse((self.root / "invalid2.o").exists())

    def test_admitted_core_outside_finite_profile_is_not_lowered(self):
        cases = []
        old_schema = scalar_document()
        old_schema["schema"] = "hepta.hia.program.v1"
        cases.append(old_schema)
        cases += [scalar_document(count=7), scalar_document(operations=65)]
        functions = scalar_document()
        extra = deepcopy(functions["functions"][0])
        extra["name"] = "extra"
        functions["functions"].append(extra)
        cases.append(functions)
        branches = scalar_document()
        fn = branches["functions"][0]
        returned = fn["blocks"][0]["term"]["values"][0]
        fn["blocks"][0]["term"] = {"op": "jump", "target": "exit", "args": [returned]}
        fn["blocks"].append({"id": "exit", "params": [{"name": "result", "type": "u8"}],
                            "ops": [], "term": {"op": "ret", "values": ["result"]}})
        cases.append(branches)
        for index, document in enumerate(cases):
            with self.subTest(index=index):
                checked = verify_program(document)
                with self.assertRaises(MacOSArm64ScalarRejected):
                    emit_macos_arm64_scalar_object(checked)
        signed = scalar_document("u32")
        fn = signed["functions"][0]
        fn["params"][0]["type"] = fn["returns"][0] = "i32"
        fn["blocks"][0]["params"][0]["type"] = "i32"
        for operation in fn["blocks"][0]["ops"]:
            operation["out"][0]["type"] = "i32"
        fn["blocks"][0]["ops"][0]["attrs"]["value"] = 7
        with self.assertRaises(MacOSArm64ScalarRejected):
            emit_macos_arm64_scalar_object(verify_program(signed))

    def test_explicit_target_and_unsupported_requests_keep_refusals(self):
        checked = verify_program(scalar_document())
        for target in ("arm64-apple-ios16", "aarch64-unknown-linux-gnu",
                       "x86_64-unknown-linux-gnu", "arm64-apple-macos12"):
            with self.subTest(target=target), self.assertRaises(MacOSArm64ScalarRejected):
                emit_macos_arm64_scalar_object(checked, target=target)
        with self.assertRaises(MacOSArm64ScalarRejected):
            emit_macos_arm64_scalar_object(checked, machine_plan={})
        with self.assertRaises(MacOSArm64ScalarRejected):
            emit_macos_arm64_scalar_object(checked, foreign_buffer_exports=[])
        with self.assertRaises(MacOSArm64ScalarRejected):
            emit_macos_arm64_scalar_object(scalar_document())
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "/unused/selected.json"}):
            with self.assertRaises(MacOSArm64ScalarRejected):
                emit_macos_arm64_scalar_object(checked)

    def test_source_change_refuses_and_publication_preserves_existing_files(self):
        checked = verify_program(scalar_document())
        with patch("hepta.hia_arm64_scalar._source_snapshot", side_effect=["before", "after"]):
            with self.assertRaises(MacOSArm64ScalarRejected):
                emit_macos_arm64_scalar_object(checked)
        target = self.root / "existing.o"
        target.write_bytes(b"retain original")
        with self.assertRaises(MacOSArm64ScalarRejected):
            build_macos_arm64_scalar_object(checked, target)
        self.assertEqual(target.read_bytes(), b"retain original")
        absent = self.root / "withdraw.o"
        with patch("hepta.hia_arm64_scalar._source_snapshot",
                   side_effect=["before", "before", "before", "after"]):
            with self.assertRaises(MacOSArm64ScalarRejected):
                build_macos_arm64_scalar_object(checked, absent)
        self.assertFalse(absent.exists())

    def test_profile_description_is_detached_and_does_not_grant_qualification(self):
        first = macos_arm64_scalar_object_profile()
        first["core_schemas"].clear()
        second = macos_arm64_scalar_object_profile()
        self.assertEqual(second["core_schemas"], ["hepta.hia.program.v8"])
        self.assertEqual(second["scalar_types"], ["u32", "u64", "u8"])
        self.assertEqual(second["opcodes"],
                         ["const", "int.add.wrap", "int.mul.wrap", "int.sub.wrap"])
        self.assertFalse(second["self_hosted"])
        self.assertFalse(second["backend_refinement_proved"])
        self.assertFalse(second["native_execution_established"])

    def test_every_narrow_parameter_operation_and_return_is_normalized(self):
        for typ in ("u8", "u32", "u64"):
            document = scalar_document(typ, count=6, operations=64)
            image = emit_macos_arm64_scalar_object(verify_program(document))
            words = struct.unpack("<" + "I" * (len(image.text_bytes) // 4), image.text_bytes)
            width = int(typ[1:])
            expected = 0 if width == 64 else 2 * (6 + 64 + 1)
            # This closed emitter uses UBFM only for explicit zero-extension.
            self.assertEqual(sum(word & 0xffc00000 == 0xd3400000 for word in words), expected)
            if width < 64:
                for register, count in ((9, 70), (0, 1)):
                    left = 0xd3400000 | (width << 16) | ((width - 1) << 10) | (register << 5) | register
                    right = 0xd3400000 | ((64 - width) << 16) | (63 << 10) | (register << 5) | register
                    self.assertEqual(sum(pair == (left, right) for pair in zip(words, words[1:])), count)

    def test_portable_native_fixtures_match_independent_current_core_execution(self):
        from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files, macho_function
        workload = fixtures()
        self.assertEqual(len(workload), 11)
        self.assertEqual(len(fixture_files()), 22)
        self.assertEqual(sum(len(fixture["cases"]) for fixture in workload), 868)
        for fixture in workload:
            with self.subTest(fixture=fixture["name"]):
                program = verify_program(fixture["document"])
                image = emit_macos_arm64_scalar_object(program)
                self.assertEqual(macho_function(image.object_bytes, fixture["name"], len(image.text_bytes)),
                                 image.text_bytes)
                for case in fixture["cases"]:
                    observed = execute_program(program, fixture["name"], case["arguments"], max_steps=128)
                    self.assertEqual(observed["status"], "returned")
                    self.assertEqual(observed["values"], [case["expected"]])

    def test_native_observer_parser_requires_complete_actual_evidence(self):
        from tools.qualify_hia_macos_arm64_scalar import validate_observer
        workload = [{"cases": [{"expected": 7}]}]
        # Synthetic parser controls are not passed to the native qualifier and
        # cannot create a real source/tool/executable-bound qualification.
        with self.assertRaises(ValueError):
            validate_observer("", workload, [b"x"], True)
        with self.assertRaises(ValueError):
            validate_observer("case 0 07\n", workload, [b"x"], True)
        with self.assertRaises(ValueError):
            validate_observer("case 0 08\n", workload, [b""], False)
        with self.assertRaises(ValueError):
            validate_observer("case 0 07\ncase 0 07\n", workload, [b""], False)


if __name__ == "__main__":
    unittest.main()
