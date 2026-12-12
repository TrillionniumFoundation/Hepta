"""Source/object controls for the explicit unsigned-scalar XOR v2 APIs.

These tests never run generated A64, a linker, ADB or a phone. The v1 Android
object hashes come from the retained public-6774 native archive, independently
reviewed before this change. Native v2 qualification is a separate gate.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import hepta.hia_arm64_scalar as mac
import hepta.hia_android_arm64_scalar as android
from hepta.hia_program import HIAProgramRejected, execute_program, verify_program
from hepta.object_symbols import inspect_object_symbols
from tests.test_hia_arm64_scalar import scalar_document
from tests.test_hia_android_arm64_scalar import FROZEN_MAC
from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files, macho_function
from tools.qualify_hia_android_arm64_scalar import elf_function

FIXTURES = Path(__file__).resolve().parents[1] / "examples" / "hia_portable_scalar_xor_v2"
FRESH_SHA256 = "5d2a4740f61d881aa90e4cbbaea25cecb60281242da9ef50ab22c33cc91cab00"


def fresh_document(typ="u8"):
    document = json.loads((FIXTURES / "fresh_agent.core.hepta").read_bytes())
    if typ != "u8":
        function = document["functions"][0]
        function["returns"] = [typ]
        for parameter in function["params"] + function["blocks"][0]["params"]:
            parameter["type"] = typ
        for operation in function["blocks"][0]["ops"]:
            operation["out"][0]["type"] = typ
    return document


BACKENDS = (
    ("macos", mac, mac.emit_macos_arm64_scalar_object,
     mac.emit_macos_arm64_scalar_xor_v2_object,
     mac.build_macos_arm64_scalar_object, mac.build_macos_arm64_scalar_xor_v2_object,
     mac.macos_arm64_scalar_object_profile, mac.macos_arm64_scalar_xor_v2_object_profile,
     mac.MacOSArm64ScalarRejected, "MACHO64", 0x0100000c),
    ("android", android, android.emit_android_arm64_scalar_object,
     android.emit_android_arm64_scalar_xor_v2_object,
     android.build_android_arm64_scalar_object, android.build_android_arm64_scalar_xor_v2_object,
     android.android_arm64_scalar_object_profile, android.android_arm64_scalar_xor_v2_object_profile,
     android.AndroidArm64ScalarRejected, "ELF64", 183),
)


class Arm64ScalarXorV2SourceTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {
            key: value for key, value in os.environ.items()
            if not (key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST"))
        }, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        temporary = tempfile.TemporaryDirectory(prefix="scalar-xor-v2-source-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def test_fresh_agent_original_bytes_and_all_256_core_inputs(self):
        raw = (FIXTURES / "fresh_agent.core.hepta").read_bytes()
        self.assertEqual(len(raw), 637)
        self.assertEqual(sha256(raw).hexdigest(), FRESH_SHA256)
        provenance = json.loads((FIXTURES / "provenance.json").read_bytes())
        self.assertEqual(provenance["fresh_core"]["sha256"], FRESH_SHA256)
        checked = verify_program(json.loads(raw))
        self.assertEqual(checked.scalar_entrypoints, frozenset({"hia_audit_transform"}))
        for value in range(256):
            result = execute_program(checked, "hia_audit_transform", [value], max_steps=128)
            self.assertEqual((result["status"], result["values"]),
                             ("returned", [((value ^ 90) + 17) & 255]))

    def test_original_v1_entries_reject_xor_without_publication(self):
        checked = verify_program(fresh_document())
        for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
            with self.subTest(target=name):
                self.assertNotIn("bit.xor", describe_v1()["opcodes"])
                with self.assertRaises(rejected):
                    emit_v1(checked)
                path = self.root / (name + "-v1.o")
                with self.assertRaises(rejected):
                    build_v1(checked, path)
                self.assertFalse(path.exists())

    def test_v2_discovery_is_detached_and_keeps_all_authority_flags_false(self):
        for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
            one = describe_v2()
            self.assertEqual(one["profile"], module.XOR_V2_PROFILE)
            self.assertEqual(set(one["opcodes"]), set(describe_v1()["opcodes"]) | {"bit.xor"})
            one["opcodes"].clear()
            one["core_schemas"].clear()
            two = describe_v2()
            self.assertEqual(two["core_schemas"], ["hepta.hia.program.v8"])
            self.assertIn("bit.xor", two["opcodes"])
            self.assertNotIn("bit.xor", describe_v1()["opcodes"])
            for field in ("self_hosted", "mcp_producer_available", "backend_refinement_proved",
                          "native_execution_established", "whole_native_delivery_qualified",
                          "external_assembler_used", "external_linker_used", "fallback_used"):
                self.assertIs(two[field], False)

    def test_v2_actual_objects_and_receipts_have_the_v2_profile(self):
        checked = verify_program(fresh_document())
        images = []
        with patch.object(subprocess, "Popen", side_effect=AssertionError("unexpected external tool")):
            for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
                image = emit_v2(checked)
                images.append(image)
                self.assertEqual(image.profile, module.XOR_V2_PROFILE)
                self.assertEqual(image.target, module.TARGET)
                self.assertEqual((image.core_sha256, image.input_sha256),
                                 (checked.sha256, checked.input_sha256))
                self.assertEqual(inspect_object_symbols(image.object_bytes, fmt, machine),
                                 {"defined": frozenset({"hia_audit_transform"}), "undefined": frozenset()})
                path = self.root / (name + "-v2.o")
                receipt = build_v2(checked, path)
                self.assertEqual(receipt["profile"], module.XOR_V2_PROFILE)
                self.assertEqual(receipt["schema"], "hepta.hia." + name + "-arm64-scalar-xor-object-build.v2")
                self.assertEqual(path.read_bytes(), image.object_bytes)
                self.assertEqual(receipt["artifact_sha256"], sha256(path.read_bytes()).hexdigest())
                self.assertEqual(receipt["text_sha256"], sha256(image.text_bytes).hexdigest())
                self.assertFalse(receipt["loaded_python_correspondence_proved"])
                self.assertFalse(receipt["native_execution_established"])
        self.assertEqual(images[0].text_bytes, images[1].text_bytes)
        self.assertNotEqual(images[0].object_bytes, images[1].object_bytes)

    def test_original_v1_all_11_object_bytes_match_both_retained_formats(self):
        frozen = json.loads((FIXTURES / "android_v1_objects.json").read_bytes())
        self.assertEqual(frozen["public_commit"], "6774d3f836d5b48f653fd31dee26d31c56e8c912")
        self.assertEqual(frozen["archive_sha256"],
                         "d06b88008090ed364d494e607ee92bc9f5de043c59eaf501dfc6e0e5495ea01e")
        workload = fixtures()
        self.assertEqual(len(workload), 11)
        self.assertEqual(len(fixture_files()), 22)
        self.assertEqual(sum(len(row["cases"]) for row in workload), 868)
        self.assertEqual(set(frozen["objects"]), {row["name"] + ".o" for row in workload})
        for row in workload:
            checked = verify_program(row["document"])
            mac_image = mac.emit_macos_arm64_scalar_object(checked)
            android_image = android.emit_android_arm64_scalar_object(checked)
            with self.subTest(name=row["name"]):
                self.assertEqual((sha256(mac_image.object_bytes).hexdigest(),
                                  sha256(mac_image.text_bytes).hexdigest()), FROZEN_MAC[row["name"]])
                expected = frozen["objects"][row["name"] + ".o"]
                self.assertEqual((len(android_image.object_bytes), sha256(android_image.object_bytes).hexdigest()),
                                 (expected["bytes"], expected["sha256"]))
                self.assertEqual(android_image.text_bytes, mac_image.text_bytes)
                self.assertEqual(mac_image.profile, mac.PROFILE)
                self.assertEqual(android_image.profile, android.PROFILE)

    def test_eor_instruction_and_extracted_text_match_for_all_three_widths(self):
        # Independent fixed A64 vector: EOR X9, X9, X10 with LSL #0.
        encoded_eor = bytes.fromhex("29010aca")
        for typ in ("u8", "u32", "u64"):
            checked = verify_program(fresh_document(typ))
            one = mac.emit_macos_arm64_scalar_xor_v2_object(checked)
            two = android.emit_android_arm64_scalar_xor_v2_object(checked)
            with self.subTest(typ=typ):
                self.assertEqual(one.text_bytes, two.text_bytes)
                self.assertEqual(macho_function(one.object_bytes, "hia_audit_transform",
                                                len(one.text_bytes)), one.text_bytes)
                self.assertEqual(elf_function(two.object_bytes, "hia_audit_transform",
                                              len(two.text_bytes)), two.text_bytes)
                words = [one.text_bytes[i:i+4] for i in range(0, len(one.text_bytes), 4)]
                self.assertEqual(words.count(encoded_eor), 1)
                value, = struct.unpack("<I", encoded_eor)
                self.assertEqual((value >> 31, (value >> 29) & 3, (value >> 22) & 3,
                                  (value >> 21) & 1, (value >> 16) & 31,
                                  (value >> 10) & 63, (value >> 5) & 31, value & 31),
                                 (1, 2, 0, 0, 10, 0, 9, 9))
                width = int(typ[1:])
                test_values = (0, 1, 17, 90, (1 << width) - 1, 1 << (width - 1))
                for argument in test_values:
                    observed = execute_program(checked, "hia_audit_transform", [argument], max_steps=128)
                    self.assertEqual(observed["values"], [((argument ^ 90) + 17) & ((1 << width) - 1)])

    def test_xor_keeps_every_parameter_result_and_return_width_normalization(self):
        for typ in ("u8", "u32", "u64"):
            document = scalar_document(typ, count=6, operations=64)
            for operation in document["functions"][0]["blocks"][0]["ops"][1:]:
                operation["op"] = "bit.xor"
            checked = verify_program(document)
            for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
                image = emit_v2(checked)
                words = struct.unpack("<" + "I" * (len(image.text_bytes) // 4), image.text_bytes)
                width = int(typ[1:])
                with self.subTest(typ=typ, target=name):
                    self.assertEqual(words.count(0xca0a0129), 63)
                    self.assertLessEqual(image.frame_bytes, 560)
                    self.assertEqual(image.frame_bytes % 16, 0)
                    expected = 0 if width == 64 else 2 * (6 + 64 + 1)
                    self.assertEqual(sum(word & 0xffc00000 == 0xd3400000 for word in words), expected)
                    if width < 64:
                        pair = (0xd3400000 | (width << 16) | ((width - 1) << 10) | (9 << 5) | 9,
                                0xd3400000 | ((64 - width) << 16) | (63 << 10) | (9 << 5) | 9)
                        for position, word in enumerate(words):
                            if word == 0xca0a0129:
                                self.assertEqual(words[position+1:position+3], pair)

    def test_exact_closed_profile_selection_rejects_unknown_and_non_string_values(self):
        class StringAlias(str):
            pass
        checked = verify_program(fresh_document())
        for unknown in (None, False, 1, {}, [], "", "xor", StringAlias(mac.XOR_V2_PROFILE)):
            with self.subTest(profile=repr(unknown)):
                with self.assertRaises(mac.MacOSArm64ScalarRejected):
                    mac._checked_scalar_profile(checked, unknown)
                with self.assertRaises(android.AndroidArm64ScalarRejected):
                    android._emit_android_arm64_scalar_object(checked, unknown)
        with self.assertRaises(mac.MacOSArm64ScalarRejected):
            mac._checked_scalar_profile(checked, android.XOR_V2_PROFILE)
        with self.assertRaises(android.AndroidArm64ScalarRejected):
            android._emit_android_arm64_scalar_object(checked, mac.XOR_V2_PROFILE)

    def test_extension_does_not_accept_other_current_bit_operations(self):
        for opcode in ("bit.and", "bit.or"):
            document = fresh_document()
            document["functions"][0]["blocks"][0]["ops"][1]["op"] = opcode
            checked = verify_program(document)
            for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
                with self.subTest(opcode=opcode, target=name), self.assertRaises(rejected):
                    emit_v2(checked)

    def test_invalid_xor_arity_and_types_never_publish(self):
        documents = []
        for arguments in (["x"], ["x", "c90", "c17"], ["x", "missing"]):
            document = fresh_document()
            document["functions"][0]["blocks"][0]["ops"][1]["args"] = arguments
            documents.append(document)
        document = fresh_document()
        document["functions"][0]["blocks"][0]["ops"][1]["out"][0]["type"] = "u32"
        documents.append(document)
        document = fresh_document()
        document["functions"][0]["blocks"][0]["ops"][1]["attrs"] = {"unexpected": True}
        documents.append(document)
        for index, document in enumerate(documents):
            for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
                output = self.root / (name + "-invalid-" + str(index) + ".o")
                with self.subTest(index=index, target=name), self.assertRaises(HIAProgramRejected):
                    build_v2(document, output)
                self.assertFalse(output.exists())

    def test_v2_keeps_closed_shape_effect_and_unsigned_type_limits(self):
        from hepta.hia_program import EFFECTS
        documents = [scalar_document(count=7), scalar_document(operations=65)]
        old_schema = fresh_document()
        old_schema["schema"] = "hepta.hia.program.v1"
        documents.append(old_schema)
        effectful = fresh_document()
        effectful["functions"][0]["effects"] = [sorted(EFFECTS)[0]]
        documents.append(effectful)
        multiple = fresh_document()
        extra = deepcopy(multiple["functions"][0])
        extra["name"] = "extra_scalar"
        multiple["functions"].append(extra)
        documents.append(multiple)
        branch = fresh_document()
        fn = branch["functions"][0]
        fn["blocks"][0]["term"] = {"op": "jump", "target": "exit", "args": ["answer"]}
        fn["blocks"].append({"id": "exit", "params": [{"name": "result", "type": "u8"}],
                             "ops": [], "term": {"op": "ret", "values": ["result"]}})
        documents.append(branch)
        for index, document in enumerate(documents):
            checked = verify_program(document)
            for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
                with self.subTest(index=index, target=name), self.assertRaises(rejected):
                    emit_v2(checked)
        for typ in ("i32", "bool"):
            document = fresh_document(typ)
            if typ == "bool":
                document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = True
                document["functions"][0]["blocks"][0]["ops"][2]["attrs"]["value"] = False
            for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
                path = self.root / (name + "-" + typ + ".o")
                with self.subTest(typ=typ, target=name), self.assertRaises((HIAProgramRejected, rejected)):
                    build_v2(document, path)
                self.assertFalse(path.exists())

    def test_v2_target_resource_and_native_helper_requests_keep_refusals(self):
        checked = verify_program(fresh_document())
        for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
            for target in (None, False, "x86_64-unknown-linux-gnu", "arm64-apple-ios16"):
                with self.subTest(target=target, backend=name), self.assertRaises(rejected):
                    emit_v2(checked, target=target)
            for keyword in ({"machine_plan": {}}, {"foreign_buffer_exports": []},
                            {"foreign_buffer_exports": ("hia_audit_transform",)}):
                with self.subTest(keyword=keyword, backend=name), self.assertRaises(rejected):
                    emit_v2(checked, **keyword)
            with self.assertRaises(rejected):
                emit_v2(fresh_document())
            with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "/unused/selected.json"}):
                output = self.root / (name + "-selected.o")
                with self.assertRaises(rejected):
                    build_v2(checked, output)
                self.assertFalse(output.exists())

    def test_v2_source_drift_rejects_and_withdraws_own_publication(self):
        checked = verify_program(fresh_document())
        for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
            with patch.object(module, "_source_snapshot", side_effect=["before", "after"]):
                with self.assertRaises(rejected):
                    emit_v2(checked)
            output = self.root / (name + "-withdraw.o")
            with patch.object(module, "_source_snapshot", side_effect=["before", "before", "before", "after"]):
                with self.assertRaises(rejected):
                    build_v2(checked, output)
            self.assertFalse(output.exists())

    def test_v2_publication_retains_existing_files_and_rejects_symlink_parents(self):
        checked = verify_program(fresh_document())
        parent_link = self.root / "linked-parent"
        parent_link.symlink_to(self.root, target_is_directory=True)
        for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
            existing = self.root / (name + "-existing.o")
            existing.write_bytes(b"retained existing bytes")
            with self.assertRaises(rejected):
                build_v2(checked, existing)
            self.assertEqual(existing.read_bytes(), b"retained existing bytes")
            via_link = parent_link / (name + "-via-link.o")
            with self.assertRaises(rejected):
                build_v2(checked, via_link)
            self.assertFalse(via_link.exists())

    def test_original_source_gates_remain_and_v2_has_an_explicit_gate(self):
        workflow = (FIXTURES.parents[1] / ".github" / "workflows" / "hia-core.yml").read_text()
        old_mac = "python -B tools/run_hia_unittest_gate.py tests.test_hia_arm64_scalar\n"
        old_android = "python -B tools/run_hia_unittest_gate.py tests.test_hia_android_arm64_scalar\n"
        v2 = "python -B tools/run_hia_unittest_gate.py tests.test_hia_arm64_scalar_xor_v2\n"
        self.assertEqual(workflow.count(old_mac), 1)
        self.assertEqual(workflow.count(old_android), 1)
        self.assertEqual(workflow.count(v2), 1)
        self.assertLess(workflow.index(old_mac), workflow.index(old_android))
        self.assertLess(workflow.index(old_android), workflow.index(v2))


    def test_common_api_v2_emits_exact_objects_without_external_tools(self):
        from hepta.hia_core_api import build_core
        expected = {
            "macos": (534, "cb47300e5fef74fa084494a406399e12c206ca250d17d2a7203d67aa384fbe4c"),
            "android": (872, "997937db914723c40e1d5bde39fdd40cc6889b27ace659fb681c0af2e0d727ad"),
        }
        with patch.object(subprocess, "Popen", side_effect=AssertionError("unexpected external tool")), \
                patch.object(mac, "build_macos_arm64_scalar_object",
                             side_effect=AssertionError("v1 selected for v2")), \
                patch.object(android, "build_android_arm64_scalar_object",
                             side_effect=AssertionError("v1 selected for v2")):
            for name, module, *_ in BACKENDS:
                output = self.root / (name + "-common-v2.o")
                receipt = build_core(fresh_document(), output,
                    backend=name + "-arm64-scalar-xor-object-hosted-v2", target=module.TARGET)
                with self.subTest(target=name):
                    self.assertEqual((len(output.read_bytes()), sha256(output.read_bytes()).hexdigest()),
                                     expected[name])
                    self.assertEqual(receipt["profile"], module.XOR_V2_PROFILE)
                    self.assertEqual(receipt["target"], module.TARGET)
                    self.assertEqual(receipt["artifact_sha256"], expected[name][1])
                    self.assertFalse(receipt["self_hosted"])
                    self.assertFalse(receipt["native_execution_established"])
                    self.assertFalse(receipt["backend_refinement_proved"])

    def test_common_api_preserves_v1_scope_and_complete_object_bytes(self):
        from hepta.hia_core_api import build_core
        plain = verify_program(scalar_document())
        for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
            selected = name + "-arm64-scalar-object-hosted"
            output = self.root / (name + "-common-v1.o")
            receipt = build_core(plain, output, backend=selected, target=module.TARGET)
            self.assertEqual(output.read_bytes(), emit_v1(plain).object_bytes)
            self.assertEqual(receipt["profile"], module.PROFILE)
            refused = self.root / (name + "-common-v1-xor.o")
            with self.assertRaises(rejected):
                build_core(fresh_document(), refused, backend=selected, target=module.TARGET)
            self.assertFalse(refused.exists())

    def test_common_api_v2_refuses_incompatible_options_without_publication(self):
        from hepta.hia_core_api import build_core
        variants = (
            {"kind": "shared"}, {"kind": None}, {"linker": "ld"},
            {"manifest": ""}, {"manifest_sha256": "0" * 64},
            {"machine_plan": {}}, {"foreign_buffer_exports": ("hia_audit_transform",)},
            {"target": "x86_64-unknown-linux-gnu"}, {"target": None},
        )
        for name, module, *_ in BACKENDS:
            for index, options in enumerate(variants):
                output = self.root / (name + "-common-refused-" + str(index) + ".o")
                kwargs = {"backend": name + "-arm64-scalar-xor-object-hosted-v2",
                          "target": module.TARGET, **options}
                with self.subTest(target=name, options=options), self.assertRaises((ValueError, TypeError)):
                    build_core(fresh_document(), output, **kwargs)
                self.assertFalse(output.exists())
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "/unused/selected.json"}):
            for name, module, *_ in BACKENDS:
                output = self.root / (name + "-common-helper-refused.o")
                with self.assertRaises(ValueError):
                    build_core(fresh_document(), output,
                        backend=name + "-arm64-scalar-xor-object-hosted-v2", target=module.TARGET)
                self.assertFalse(output.exists())

    def _invoke_hosted_cli(self, *arguments):
        import sys
        from tests.test_hia_agent_entry import CHILD
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_") and key != "PYTHONPATH"}
        environment.update(PATH="", PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, "-B", "-c", CHILD,
                               json.dumps(list(map(str, arguments)))],
                              cwd=FIXTURES.parents[1], env=environment,
                              capture_output=True, text=True, timeout=30)

    def test_hosted_cli_discovers_v2_without_changing_the_default(self):
        result = self._invoke_hosted_cli("capabilities")
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        caps = json.loads(result.stdout)
        self.assertEqual((caps["build"]["backend"], caps["build"]["target"], caps["build"]["kind"]),
                         ("native", "x86_64-unknown-linux-gnu", "object"))
        available = caps["build"]["available_backends"]
        for name in ("macos", "android"):
            self.assertIn(name + "-arm64-scalar-object-hosted", available)
            self.assertIn(name + "-arm64-scalar-xor-object-hosted-v2", available)
        profile = caps["build"]["hosted_arm64_scalar_xor_v2"]
        self.assertEqual(set(profile["opcodes"]),
                         {"const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.xor"})
        self.assertEqual((profile["max_parameters"], profile["max_operations"]), (6, 64))
        for field in ("self_hosted", "native_execution_qualified", "backend_refinement_proved"):
            self.assertIs(profile[field], False)
        self.assertIs(caps["native_only_delivery_qualified"], False)

    def test_hosted_cli_v2_builds_exact_objects_with_no_foreign_backend(self):
        for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
            output = self.root / (name + "-cli-v2.o")
            result = self._invoke_hosted_cli("build", FIXTURES / "fresh_agent.core.hepta",
                "--backend", name + "-arm64-scalar-xor-object-hosted-v2",
                "--target", module.TARGET, "--output", output)
            with self.subTest(target=name):
                self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
                receipt = json.loads(result.stdout)
                self.assertIs(receipt["ok"], True)
                self.assertEqual(receipt["profile"], module.XOR_V2_PROFILE)
                self.assertEqual(receipt["target"], module.TARGET)
                self.assertEqual(output.read_bytes(), emit_v2(verify_program(fresh_document())).object_bytes)
                self.assertEqual(receipt["artifact_sha256"], sha256(output.read_bytes()).hexdigest())
                self.assertIs(receipt["native_execution_established"], False)

    def test_hosted_cli_v2_keeps_v1_target_kind_and_helper_refusals(self):
        source = FIXTURES / "fresh_agent.core.hepta"
        for name, module, *_ in BACKENDS:
            v2 = name + "-arm64-scalar-xor-object-hosted-v2"
            variants = (
                ("--backend", name + "-arm64-scalar-object-hosted", "--target", module.TARGET),
                ("--backend", v2),
                ("--backend", v2, "--target", "x86_64-unknown-linux-gnu"),
                ("--backend", v2, "--target", module.TARGET, "--kind", "shared"),
                ("--backend", v2, "--target", module.TARGET, "--selfhost-manifest", "/unused"),
            )
            for index, options in enumerate(variants):
                output = self.root / (name + "-cli-refused-" + str(index) + ".o")
                result = self._invoke_hosted_cli("build", source, *options, "--output", output)
                with self.subTest(target=name, options=options):
                    self.assertEqual(result.returncode, 2, (result.stdout, result.stderr))
                    self.assertFalse(output.exists())


    def test_route_discovery_resolves_actual_v2_entries_and_detaches_values(self):
        import importlib
        from hepta.hia_routes import route_inventory
        original = route_inventory()
        rows = {row["backend"]: row for row in original["backends"]}
        for name, module, emit_v1, emit_v2, build_v1, build_v2, describe_v1, describe_v2, rejected, fmt, machine in BACKENDS:
            selected = name + "-arm64-scalar-xor-object-hosted-v2"
            row = rows[selected]
            module_name, member = row["entry"].rsplit(".", 1)
            self.assertIs(getattr(importlib.import_module(module_name), member), build_v2)
            self.assertEqual((row["profile"], row["target"], row["format"]),
                             (module.XOR_V2_PROFILE, module.TARGET, fmt))
            self.assertEqual((row["kinds"], row["max_parameters"], row["max_operations"]),
                             (["object"], 6, 64))
            self.assertEqual(row["agent_worker_selector"], selected)
            for field in ("self_hosted", "backend_refinement_proved", "native_execution_established",
                          "whole_native_delivery_qualified", "llvm_ir_used", "assembler_used",
                          "external_linker_used", "fallback_used"):
                self.assertIs(row[field], False)
            self.assertEqual(rows[name + "-arm64-scalar-object-hosted"]["profile"], module.PROFILE)
            row["kinds"].clear()
        refreshed = {row["backend"]: row for row in route_inventory()["backends"]}
        for name in ("macos", "android"):
            self.assertEqual(refreshed[name + "-arm64-scalar-xor-object-hosted-v2"]["kinds"], ["object"])


if __name__ == "__main__":
    unittest.main()
