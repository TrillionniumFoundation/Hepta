"""Source controls for the hosted macOS arm64 scalar object API.

These controls emit/inspect objects; they do not execute A64 or qualify a Mac.
Actual ABI and semantic execution belong to the separate native qualifier.
"""
from contextlib import contextmanager
from copy import deepcopy
import errno
from hashlib import sha256
import json
import importlib
import os
from pathlib import Path
import subprocess
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_arm64_scalar as scalar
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
        self.assertTrue(row["mcp_producer_available"])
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




class DarwinMappingObservationSourceTests(unittest.TestCase):
    """Mutated observation controls; these synthetic rows never qualify a Mac."""

    def setUp(self):
        from tools.qualify_hia_macos_arm64_scalar import validate_observer
        self.validate = validate_observer
        self.workload = [{"cases": [{"expected": value}]} for value in (7, 9)]
        self.texts = [bytes.fromhex("c0035fd6"), bytes.fromhex("c0035fd6")]

    def rows(self):
        result = []
        for phase in ("before", "after"):
            for index, code in enumerate(self.texts):
                result += [
                    ["mapping", str(index), phase, str(4100 + index * 4), "4096",
                     "4096", "4096", "5", "7", "0", "1", "0", "1"],
                    ["text", str(index), phase, code.hex()],
                ]
            if phase == "before":
                for index, value in enumerate((7, 9)):
                    registers = [value, 0x8000, 0x8000,
                                 *[0x13579bdf24680000 | i for i in range(19, 30)],
                                 0x1234, 0x1234]
                    result.append(["case", str(index), f"{value:016x}",
                                   *[f"{word:016x}" for word in registers]])
        return result

    def check(self, rows):
        return self.validate("\n".join(" ".join(row) for row in rows) + "\n",
                             self.workload, self.texts, True)

    def test_reports_actual_darwin_fields_without_page_privacy_claim(self):
        result = self.check(self.rows())
        self.assertTrue(result["mac_loaded_mapping_permissions_observed"])
        mapping = result["mac_mapping_observation"]
        self.assertTrue(mapping["complete_function_ranges"])
        self.assertTrue(mapping["current_read_execute_nonwritable"])
        self.assertTrue(mapping["basic_shared_false"])
        self.assertEqual(mapping["inheritance"], "VM_INHERIT_COPY")
        self.assertTrue(mapping["region_identity_equal_before_after"])
        self.assertTrue(mapping["maximum_protection_can_include_write"])
        self.assertFalse(mapping["physical_page_exclusivity_proved"])
        self.assertFalse(mapping["linux_proc_maps_private_equivalence_claimed"])
        self.assertEqual(mapping["records"]["before"][0]["object_offset"], 0)
        self.assertEqual(mapping["records"]["before"][0]["extended_share_mode_name"], "SM_COW")

    def test_refuses_wrong_actual_permissions_sharing_inheritance_or_range(self):
        mutations = [(3, "0"), (3, "4101"), (4, "0"), (5, "4108"),
                     (6, "0"), (6, "4"), (7, "3"), (7, "7"),
                     (8, "1"), (8, "15"), (9, "1"), (10, "0"),
                     (10, "2"), (12, "0"), (12, "9"),
                     (3, str(1 << 64)), (6, str((1 << 64) - 1)),
                     (11, "-1"), (11, "00"), (11, "+0")]
        for column, value in mutations:
            with self.subTest(column=column, value=value):
                rows = self.rows()
                for row in rows:
                    if row[:2] == ["mapping", "0"]:
                        row[column] = value
                with self.assertRaises(ValueError):
                    self.check(rows)

    def test_refuses_changed_region_identity_even_when_both_ranges_are_rx(self):
        for column, value in [(3, "4104"), (4, "8192"), (5, "4092"),
                              (6, "8192"), (8, "5"), (11, "4096")]:
            with self.subTest(column=column):
                rows = self.rows()
                next(row for row in rows if row[:3] == ["mapping", "0", "after"])[column] = value
                with self.assertRaisesRegex(ValueError, "same actual Mach region"):
                    self.check(rows)

    def test_keeps_dynamic_extended_object_sharing_as_a_separate_fact(self):
        rows = self.rows()
        next(row for row in rows if row[:3] == ["mapping", "0", "after"])[12] = "4"
        mapping = self.check(rows)["mac_mapping_observation"]
        self.assertEqual(mapping["records"]["before"][0]["extended_share_mode_name"], "SM_COW")
        self.assertEqual(mapping["records"]["after"][0]["extended_share_mode_name"], "SM_SHARED")
        self.assertTrue(mapping["basic_shared_false"])
        self.assertFalse(mapping["physical_page_exclusivity_proved"])

    def test_refuses_legacy_missing_duplicate_or_reordered_observations(self):
        original = self.rows()
        variants = []
        legacy = deepcopy(original)
        for row in legacy:
            if row[0] == "mapping":
                del row[9:]
        variants.append(legacy)
        variants.append(original[1:])
        variants.append(original + [original[0]])
        swapped = deepcopy(original)
        swapped[0], swapped[1] = swapped[1], swapped[0]
        variants.append(swapped)
        moved = deepcopy(original)
        moved.insert(0, moved.pop(6))
        variants.append(moved)
        swapped_cases = deepcopy(original)
        swapped_cases[4], swapped_cases[5] = swapped_cases[5], swapped_cases[4]
        variants.append(swapped_cases)
        for index, rows in enumerate(variants):
            with self.subTest(index=index), self.assertRaises(ValueError):
                self.check(rows)

    def test_refuses_changed_loaded_bytes_and_noncanonical_register_output(self):
        for row_index, column, value in [(1, 3, "c0035fd7"), (1, 3, "C0035FD6"),
                                          (4, 2, "7"), (4, 3, "-000000000000007"),
                                          (4, 4, "0000000000008001")]:
            rows = self.rows()
            rows[row_index][column] = value
            with self.subTest(row=row_index, column=column), self.assertRaises(ValueError):
                self.check(rows)

    def test_linux_reference_does_not_acquire_mach_observation_claims(self):
        output = "case 0 0000000000000007\ncase 1 0000000000000009\n"
        result = self.validate(output, self.workload, [b"", b""], False)
        self.assertFalse(result["mac_loaded_mapping_permissions_observed"])
        self.assertIsNone(result["mac_mapping_observation"])


class CoreObjectTargetDispatchSourceTests(unittest.TestCase):
    """Public explicit dispatch emits real objects without executing ARM code."""

    @staticmethod
    def routes():
        from hepta.hia_program_native import emit_program_machine
        from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
        from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
        return (
            ("native", "x86_64-unknown-linux-gnu", emit_program_machine, "ELF64", 62),
            ("aarch64-direct", "aarch64-unknown-linux-gnu",
             emit_program_aarch64_direct, "ELF64", 183),
            ("macos-arm64-scalar-object-hosted", "arm64-apple-macos13",
             emit_macos_arm64_scalar_object, "MACHO64", 0x0100000c),
            ("android-arm64-scalar-object-hosted", "aarch64-linux-android",
             emit_android_arm64_scalar_object, "ELF64", 183),
        )

    def setUp(self):
        self.environment = patch.dict(os.environ, {
            k: v for k, v in os.environ.items()
            if not (k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST"))
        }, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        temporary = tempfile.TemporaryDirectory(prefix="core-target-dispatch-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def test_four_explicit_routes_publish_the_selected_producers_bytes(self):
        from hepta.hia_core_api import BUILD_TARGETS, build_core
        routes = self.routes()
        self.assertEqual(set(BUILD_TARGETS), {row[1] for row in routes})
        for backend, target, emitter, object_format, machine in routes:
            for typ in ("u8", "u32", "u64"):
                with self.subTest(backend=backend, target=target, typ=typ):
                    program = verify_program(scalar_document(typ))
                    expected = emitter(program)
                    destination = self.root / (target + "-" + typ + ".o")
                    with patch.object(subprocess, "Popen",
                                      side_effect=AssertionError("object emission started a host tool")):
                        result = build_core(program, destination, backend=backend, target=target)
                    self.assertIs(result["ok"], True)
                    self.assertEqual(result["target"], target)
                    self.assertEqual(destination.read_bytes(), expected.object_bytes)
                    inventory = inspect_object_symbols(destination.read_bytes(), object_format, machine)
                    self.assertEqual(inventory, inspect_object_symbols(
                        expected.object_bytes, object_format, machine))
                    self.assertIn("macos_scalar", inventory["defined"])
                    if backend in ("macos-arm64-scalar-object-hosted",
                                   "android-arm64-scalar-object-hosted"):
                        self.assertEqual(inventory["undefined"], frozenset())
                        self.assertFalse(result["fallback_used"])
                        self.assertFalse(result["self_hosted"])
                        self.assertFalse(result["native_execution_established"])

    def test_hosted_cli_builds_exact_selected_bytes_without_x86_fallback(self):
        import io
        import json
        from contextlib import redirect_stdout, redirect_stderr
        from hepta import cli
        document = scalar_document()
        source = self.root / "scalar.core.json"
        source.write_text(json.dumps(document))
        program = verify_program(document)
        for backend, target, emitter, _object_format, _machine in self.routes():
            expected = emitter(program).object_bytes
            output = self.root / (target + "-cli.o")
            out, err = io.StringIO(), io.StringIO()
            arguments = ["build", str(source), "-o", str(output),
                         "--backend", backend, "--target=" + target]
            with self.subTest(backend=backend), redirect_stdout(out), redirect_stderr(err), \
                    patch.object(subprocess, "Popen",
                                 side_effect=AssertionError("CLI object emission started a host tool")):
                if backend == "native":
                    status = cli.hia_main(arguments)
                else:
                    with patch("hepta.hia_program_native.build_program_machine",
                               side_effect=AssertionError("ARM request fell back to x86")):
                        status = cli.hia_main(arguments)
            self.assertEqual(status, 0, (out.getvalue(), err.getvalue()))
            report = json.loads(out.getvalue())
            self.assertEqual(report["target"], target)
            self.assertEqual(output.read_bytes(), expected)

    def test_invalid_or_mismatched_targets_and_arm_options_refuse_before_input(self):
        from hepta import hia_arm64_scalar as macos_scalar
        from hepta import hia_android_arm64_scalar as android_scalar
        from hepta.hia_core_api import build_core
        routes = self.routes()
        cases = [{"backend": backend, "target": target}
                 for backend, selected, *_ in routes
                 for target in (None, "", [], True, "arm64-apple-ios16",
                                "x86_64-unknown-linux-gnu" if selected !=
                                "x86_64-unknown-linux-gnu" else "aarch64-unknown-linux-gnu")]
        for backend, target, *_ in routes[2:]:
            cases += [{"backend": backend, "target": target, **option} for option in (
                {"kind": "shared"}, {"linker": "ld"}, {"command_log": []},
                {"machine_plan": {}}, {"foreign_buffer_exports": ()},
                {"bounded_resource_limits": {}}, {"manifest": "unused"},
            )]
        destination = self.root / "never-created" / "program.o"
        with patch.object(macos_scalar, "verify_program",
                          side_effect=AssertionError("rejected option read the input")), \
                patch.object(android_scalar, "verify_program",
                             side_effect=AssertionError("rejected option read the input")), \
                patch("hepta.hia_core_api.verify_core",
                      side_effect=AssertionError("rejected option read the input")), \
                patch("hepta.hia_program.verify_program",
                      side_effect=AssertionError("rejected option read the input")), \
                patch.object(subprocess, "Popen",
                             side_effect=AssertionError("rejected option started a process")):
            for options in cases:
                with self.subTest(options=options), self.assertRaises(ValueError):
                    build_core(None, destination, **options)
        self.assertFalse(destination.parent.exists())
        self.assertIs(macos_scalar.verify_program, verify_program)
        self.assertIs(android_scalar.verify_program, verify_program)

    def test_narrow_arm_dispatch_keeps_selected_helpers_and_selfhost_refusals(self):
        # Patch actual consumers after imports, so no lazy import retains a mock.
        from hepta import hia_arm64_scalar as macos_scalar
        from hepta import hia_android_arm64_scalar as android_scalar
        from hepta.hia_core_api import build_core
        from hepta.hia_program_selfhost import SelfhostBuildRejected
        destination = self.root / "never-created" / "program.o"
        for backend, target, *_ in self.routes()[2:]:
            for selector in ("HEPTA_HIA_CLI_MANIFEST", "HEPTA_HIA_CORE_ADMISSION_MANIFEST",
                             "HEPTA_HIA_JSON_WIRE_MANIFEST"):
                with self.subTest(backend=backend, selector=selector), \
                        patch.dict(os.environ, {selector: "/unused/operator-selection.json"}), \
                        patch.object(macos_scalar, "verify_program",
                                     side_effect=AssertionError("selected ARM helper read input")), \
                        patch.object(android_scalar, "verify_program",
                                     side_effect=AssertionError("selected ARM helper read input")), \
                        self.assertRaisesRegex(ValueError, "native helper selections"):
                    build_core(None, destination, backend=backend, target=target)
            with self.subTest(selfhost_target=target), \
                    patch.object(subprocess, "Popen",
                                 side_effect=AssertionError("selfhost ARM request started a process")), \
                    self.assertRaises(SelfhostBuildRejected) as caught:
                build_core(None, destination, backend="selfhost", target=target,
                           manifest="/unused/compiler.json", manifest_sha256="0" * 64)
            self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_PROFILE")
        self.assertFalse(destination.parent.exists())
        self.assertIs(macos_scalar.verify_program, verify_program)
        self.assertIs(android_scalar.verify_program, verify_program)

    def test_help_distinguishes_backends_and_unknown_target_is_not_reinterpreted(self):
        import io
        from contextlib import redirect_stdout, redirect_stderr
        from hepta import cli
        from hepta.hia_core_api import BUILD_TARGETS, BUILD_TARGET_HELP
        discovery = cli.agent_capabilities()["build"]
        self.assertEqual(discovery["target_choices"], list(BUILD_TARGETS))
        self.assertEqual(discovery["native_cli_emission_targets"], ["x86_64-unknown-linux-gnu"])
        self.assertEqual(set(discovery["hosted_arm_object_targets"]),
                         {row[1] for row in self.routes()[1:]})
        self.assertTrue(discovery["arm_objects_require_no_native_helpers"])
        scalar_adapter = discovery["hosted_arm64_scalar"]
        self.assertTrue(scalar_adapter["mcp_producer_available"])
        self.assertFalse(scalar_adapter["mcp_default_selected"])
        self.assertFalse(scalar_adapter["mcp_evaluate_adopt_supported"])
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as caught:
            cli.hia_main(["build", "--help"])
        self.assertEqual(caught.exception.code, 0)
        rendered = " ".join(out.getvalue().split())
        self.assertIn(BUILD_TARGET_HELP, rendered)
        for target in BUILD_TARGETS:
            self.assertIn(target, out.getvalue())
        for backend, *_ in self.routes():
            self.assertIn(backend, out.getvalue())
        destination = self.root / "unknown.o"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                patch("hepta.hia_program_tools.read_bounded",
                      side_effect=AssertionError("invalid target read input")), \
                self.assertRaises(SystemExit) as caught:
            cli.hia_main(["build", "missing.json", "-o", str(destination),
                          "--target", "arm64-apple-ios16"])
        self.assertEqual(caught.exception.code, 2)
        self.assertFalse(destination.exists())
        # Known targets must still match their explicitly selected backend.
        for backend, selected, *_ in self.routes():
            mismatched = ("aarch64-unknown-linux-gnu" if
                          selected == "x86_64-unknown-linux-gnu" else
                          "x86_64-unknown-linux-gnu")
            with self.subTest(backend=backend, target=mismatched), \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                    patch("hepta.hia_program_tools.read_bounded",
                          side_effect=AssertionError("mismatched selection read input")):
                status = cli.hia_main(["build", "missing.json", "-o", str(destination),
                                       "--backend", backend, "--target", mismatched])
            self.assertEqual(status, 2)
            self.assertFalse(destination.exists())


@contextmanager
def package_fixture():
    with tempfile.TemporaryDirectory(prefix="arm64-source-identity-") as temporary:
        root = Path(temporary) / "hepta"
        root.mkdir()
        with patch.object(scalar, "__file__", str(root / "hia_arm64_scalar.py")):
            yield root


def put(path, raw=b"# source identity fixture\n"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def digest_paths(root, names):
    rows = {name: sha256((root / name).read_bytes()).hexdigest() for name in names}
    return sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Arm64SourceSnapshotTests(unittest.TestCase):
    def test_exact_original_identity_for_nested_hidden_and_similar_names(self):
        with package_fixture() as root:
            names = ("normal.py", "nested/child.py", ".hidden/source.py",
                     "nested/_data/retained.py", "_data_extra/source.py", "_data.py")
            for index, name in enumerate(names):
                put(root / name, ("# source " + str(index) + "\n").encode())
            put(root / "_data" / "excluded.py")
            put(root / "readme.txt")
            original_names = [path.relative_to(root).as_posix()
                              for path in sorted(root.rglob("*.py"))
                              if path.relative_to(root).parts[0] != "_data"]
            self.assertEqual(set(original_names), set(names))
            self.assertEqual(scalar._package_source_snapshot(), digest_paths(root, original_names))

    def test_root_data_is_pruned_before_scandir_and_classification(self):
        with package_fixture() as root:
            put(root / "normal.py")
            put(root / "_data" / "deep" / "excluded.py")
            put(root / "nested" / "_data" / "retained.py")
            original = os.scandir
            visited = []
            def scan(path):
                candidate = Path(path)
                if candidate == root / "_data" or root / "_data" in candidate.parents:
                    self.fail("root resource tree was traversed")
                visited.append(candidate)
                return original(path)
            with patch.object(os, "scandir", side_effect=scan):
                result = scalar._package_source_snapshot()
            self.assertIn(root / "nested" / "_data", visited)
            self.assertEqual(result, digest_paths(root, ("normal.py", "nested/_data/retained.py")))

    def test_extension_matching_keeps_platform_case_and_hidden_name_rules(self):
        with package_fixture() as root:
            candidates = ("normal.py", ".py", ".hidden.py", "CAPITAL.PY", "mixed.Py",
                          "suffix.py.extra", "x\n.py", "nonascii_\u03c0.py")
            for name in candidates:
                put(root / name)
            selected = [name for name in candidates if Path(name).match("*.py")]
            self.assertEqual(scalar._package_source_snapshot(), digest_paths(root, selected))

    def test_same_size_same_mtime_mutation_and_new_files_are_fresh(self):
        with package_fixture() as root:
            path = root / "normal.py"
            put(path, b"# AAAA\n")
            original_stat = path.stat()
            before = scalar._package_source_snapshot()
            path.write_bytes(b"# BBBB\n")
            os.utime(path, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
            after = scalar._package_source_snapshot()
            self.assertNotEqual(before, after)
            self.assertEqual(after, digest_paths(root, ("normal.py",)))
            put(root / "nested" / "new.py")
            added = scalar._package_source_snapshot()
            self.assertNotEqual(after, added)
            (root / "nested" / "new.py").unlink()
            self.assertEqual(scalar._package_source_snapshot(), after)

    def test_every_selected_file_is_read_again_on_each_snapshot(self):
        with package_fixture() as root:
            names = ("normal.py", "nested/child.py", "nested/_data/retained.py")
            for name in names:
                put(root / name)
            put(root / "_data" / "excluded.py")
            original = Path.read_bytes
            reads = []
            def read(path):
                reads.append(path.relative_to(root).as_posix())
                return original(path)
            with patch.object(Path, "read_bytes", read):
                first = scalar._package_source_snapshot()
                second = scalar._package_source_snapshot()
            self.assertEqual(first, second)
            self.assertEqual(reads, sorted(names) * 2)

    def test_python_leaf_symlink_and_matching_directory_still_refuse(self):
        with package_fixture() as root:
            put(root / "normal.py")
            target = root.parent / "outside.py"
            put(target)
            link = root / "leaf.py"
            link.symlink_to(target)
            with self.assertRaises(scalar.MacOSArm64ScalarRejected):
                scalar._package_source_snapshot()
            link.unlink()
            (root / "directory.py").mkdir()
            with self.assertRaises(scalar.MacOSArm64ScalarRejected):
                scalar._package_source_snapshot()

    def test_directory_alias_is_not_followed_and_dangling_python_link_refuses(self):
        with package_fixture() as root:
            put(root / "normal.py")
            outside = root.parent / "external"
            put(outside / "ignored.py")
            (root / "alias").symlink_to(outside, target_is_directory=True)
            self.assertEqual(scalar._package_source_snapshot(), digest_paths(root, ("normal.py",)))
            (root / "dangling.py").symlink_to(root.parent / "missing.py")
            with self.assertRaises(scalar.MacOSArm64ScalarRejected):
                scalar._package_source_snapshot()

    def test_unreadable_python_directory_refuses_but_root_data_is_excluded(self):
        self.assertNotEqual(os.geteuid(), 0, "real EACCES control requires an ordinary uid")
        with package_fixture() as root:
            put(root / "normal.py")
            hidden = root / "unreadable"
            put(hidden / "child.py")
            hidden.chmod(0)
            try:
                with self.assertRaises(PermissionError) as caught:
                    scalar._package_source_snapshot()
                self.assertEqual(caught.exception.errno, errno.EACCES)
            finally:
                hidden.chmod(0o700)
            hidden.rename(root / "_data")
            (root / "_data").chmod(0)
            try:
                self.assertEqual(scalar._package_source_snapshot(), digest_paths(root, ("normal.py",)))
            finally:
                (root / "_data").chmod(0o700)

    def test_root_and_nested_io_errors_are_not_silently_omitted(self):
        with package_fixture() as root:
            put(root / "normal.py")
            nested = root / "nested"
            put(nested / "child.py")
            original = os.scandir
            for broken in (root, nested):
                with self.subTest(directory=broken.name):
                    failure = OSError(errno.EIO, "controlled directory read error", str(broken))
                    def scan(path):
                        if Path(path) == broken:
                            raise failure
                        return original(path)
                    with patch.object(os, "scandir", side_effect=scan):
                        with self.assertRaises(OSError) as caught:
                            scalar._package_source_snapshot()
                    self.assertIs(caught.exception, failure)

    def test_empty_or_missing_package_cannot_yield_an_identity(self):
        with package_fixture() as root:
            put(root / "_data" / "excluded.py")
            with self.assertRaises(scalar.MacOSArm64ScalarRejected):
                scalar._package_source_snapshot()
        with package_fixture() as root:
            root.rmdir()
            with self.assertRaises(FileNotFoundError):
                scalar._package_source_snapshot()

    def test_entry_classification_failure_cannot_omit_a_subtree(self):
        with package_fixture() as root:
            put(root / "normal.py")
            put(root / "nested" / "child.py")
            original = os.scandir
            failure = OSError(errno.EIO, "controlled classification error")
            class Entry:
                def __init__(self, entry):
                    self.entry = entry
                    self.name = entry.name
                def is_dir(self, *, follow_symlinks=True):
                    if self.name == "nested":
                        raise failure
                    return self.entry.is_dir(follow_symlinks=follow_symlinks)
            @contextmanager
            def scan(path):
                with original(path) as entries:
                    yield (Entry(entry) for entry in entries)
            with patch.object(os, "scandir", side_effect=scan):
                with self.assertRaises(OSError) as caught:
                    scalar._package_source_snapshot()
            self.assertIs(caught.exception, failure)

    def test_file_read_failure_cannot_produce_a_partial_digest(self):
        with package_fixture() as root:
            put(root / "normal.py")
            put(root / "nested" / "child.py")
            original = Path.read_bytes
            failure = OSError(errno.EIO, "controlled source read error")
            def read(path):
                if path == root / "nested" / "child.py":
                    raise failure
                return original(path)
            with patch.object(Path, "read_bytes", read):
                with self.assertRaises(OSError) as caught:
                    scalar._package_source_snapshot()
            self.assertIs(caught.exception, failure)


if __name__ == "__main__":
    unittest.main()
