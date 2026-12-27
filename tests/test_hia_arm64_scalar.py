"""Source controls for the hosted Apple arm64 scalar object APIs.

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


class IOSArm64ScalarSourceTests(unittest.TestCase):
    """Device objects only. No iOS invocation or SDK is used."""

    def setUp(self):
        selected = {key: value for key, value in os.environ.items()
                    if not key.startswith("HEPTA_HIA_")}
        environment = patch.dict(os.environ, selected, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def test_discovered_in_memory_api_emits_the_documented_program(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_core_api import BUILD_TARGETS, BUILD_BACKENDS
        from hepta.hia_ios_arm64_scalar import PROFILE as ios_profile, TARGET as ios_target
        row = next(row for row in route_inventory()["backends"]
                   if row["backend"] == "ios-arm64-scalar-object-hosted")
        self.assertNotIn(row["target"], BUILD_TARGETS)
        self.assertNotIn(row["backend"], BUILD_BACKENDS)
        self.assertNotIn("build_backend", row)
        for key in ("self_hosted", "mcp_producer_available", "backend_refinement_proved",
                    "native_execution_established", "whole_native_delivery_qualified",
                    "app_delivery_qualified", "external_linker_used", "fallback_used"):
            self.assertFalse(row[key])
        module, name = row["entry"].rsplit(".", 1)
        emit = getattr(importlib.import_module(module), name)
        document = Path(__file__).resolve().parents[1] / "docs/HIA_DIRECT_IOS_ARM64_SCALAR.md"
        source = document.read_text().split('source = """', 1)[1].split('"""', 1)[0]
        checked = assemble_program(source)
        with patch.object(subprocess, "Popen", side_effect=AssertionError("host process launched")):
            image = emit(checked, target=row["target"])
            self.assertEqual(image, emit(checked))
        self.assertEqual((image.profile, image.target), (ios_profile, ios_target))
        self.assertEqual(row["profile"], ios_profile)
        self.assertEqual(image.core_sha256, checked.sha256)
        self.assertEqual(image.input_sha256, checked.input_sha256)
        self.assertEqual(image.exports, ("increment",))
        self.assertEqual(image.sha256, "1859b7431fde82837025f73cbbeab11244bf4fd48adfde02657469677d191fb3")

    def test_one_assembly_source_per_fixture_emits_five_explicit_target_objects(self):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_program_native import emit_program_machine
        from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
        from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
        from hepta.hia_arm64_object_format import Arm64ObjectUnsupported, bind_arm64_scalar_object
        from hepta.hia_ios_arm64_scalar import emit_ios_arm64_scalar_object
        from tools.qualify_hia_macos_arm64_scalar import fixtures
        programs = fixtures()
        self.assertEqual(len(programs), 11)
        for fixture in programs:
            with self.subTest(name=fixture["name"]):
                core = verify_program(fixture["document"])
                checked = assemble_program(render_assembly(core))
                self.assertEqual(checked.sha256, core.sha256)
                image = emit_ios_arm64_scalar_object(checked)
                mac = emit_macos_arm64_scalar_object(checked)
                android = emit_android_arm64_scalar_object(checked)
                x64 = emit_program_machine(checked)
                linux_arm = emit_program_aarch64_direct(checked)
                self.assertEqual({obj.target for obj in (image, mac, android, x64, linux_arm)},
                                 {"arm64-apple-ios16", "arm64-apple-macos13", "aarch64-linux-android",
                                  "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu"})
                for obj, machine in ((android, 183), (linux_arm, 183), (x64, 62)):
                    self.assertEqual(inspect_object_symbols(obj.object_bytes, "ELF64", machine)["defined"],
                                     frozenset({fixture["name"]}))
                self.assertEqual(image.text_bytes, mac.text_bytes)
                self.assertEqual(image.text_bytes, android.text_bytes)
                self.assertEqual(image.object_bytes[:184], mac.object_bytes[:184])
                self.assertEqual(image.object_bytes[208:], mac.object_bytes[208:])
                self.assertEqual(struct.unpack_from("<6I", image.object_bytes, 184),
                                 (0x32, 24, 2, 16 << 16, 0, 0))
                self.assertEqual(inspect_object_symbols(image.object_bytes, "MACHO64", 0x0100000c),
                                 {"defined": frozenset({fixture["name"]}), "undefined": frozenset()})
                for target in (image.target, mac.target, android.target):
                    with self.assertRaises(Arm64ObjectUnsupported):
                        bind_arm64_scalar_object(image.object_bytes, fixture["name"], target)

    def test_register_operands_exclude_x18_at_maximum_frame(self):
        from hepta.hia_arm64_object_machine import decode_arm64_scalar
        from hepta.hia_ios_arm64_scalar import emit_ios_arm64_scalar_object
        # Inspect register operands only. An immediate value of 18 is legal.
        operands = {"stp_pre": 3, "ldp_post": 3, "add_imm": 2, "sub_imm": 2,
                    "mov": 2, "movz": 1, "movk": 1, "lsr": 2, "lsl": 2,
                    "adds": 3, "subs": 3, "mul": 3, "ldr": 2, "str": 2, "ret": 1}
        for typ in ("u8", "u32", "u64"):
            checked = verify_program(scalar_document(typ, count=6, operations=64))
            image = emit_ios_arm64_scalar_object(checked)
            self.assertEqual(image.frame_bytes, 560)
            for insn in decode_arm64_scalar(image.text_bytes):
                self.assertNotIn(18, insn.arguments[:operands[insn.operation]])

    def test_refuses_other_targets_unadmitted_core_and_selected_owners(self):
        from hepta.hia_ios_arm64_scalar import IOSArm64ScalarRejected, emit_ios_arm64_scalar_object
        checked = verify_program(scalar_document())
        with patch("hepta.hia_ios_arm64_scalar._source_snapshot",
                   side_effect=AssertionError("wrong target inspected package")):
            for target in ("arm64-apple-ios16-simulator", "arm64e-apple-ios16", TARGET,
                           "aarch64-linux-android", None):
                with self.subTest(target=target), self.assertRaises(IOSArm64ScalarRejected):
                    emit_ios_arm64_scalar_object(checked, target=target)
        for program in (scalar_document(), verify_program(scalar_document(count=7)),
                        verify_program(scalar_document(operations=65))):
            with self.assertRaises(IOSArm64ScalarRejected):
                emit_ios_arm64_scalar_object(program)
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "/unused"}):
            with self.assertRaises(IOSArm64ScalarRejected):
                emit_ios_arm64_scalar_object(checked)
        with patch("hepta.hia_ios_arm64_scalar._source_snapshot", side_effect=["a", "b"]):
            with self.assertRaises(IOSArm64ScalarRejected):
                emit_ios_arm64_scalar_object(checked)

    def test_rechecks_device_version_and_supplied_text(self):
        from hepta.hia_ios_arm64_scalar import IOSArm64ScalarRejected, emit_ios_arm64_scalar_object
        checked = verify_program(scalar_document())
        image = emit_ios_arm64_scalar_object(checked)
        for offset, value in ((192, 1), (192, 7), (196, 15 << 16), (200, 16 << 16),
                              (204, 1), (320, 0)):
            altered = bytearray(image.object_bytes)
            struct.pack_into("<I", altered, offset, value)
            with self.subTest(offset=offset, value=value), \
                    patch("hepta.hia_ios_arm64_scalar.write_macho_object", return_value=bytes(altered)), \
                    self.assertRaises(IOSArm64ScalarRejected):
                emit_ios_arm64_scalar_object(checked)


if __name__ == "__main__":
    unittest.main()
