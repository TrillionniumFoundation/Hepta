"""Cross-target object checks and standalone iOS scalar semantics. No device calls."""
from hashlib import sha256
from pathlib import Path
import os
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_ios_arm64_scalar as ios
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_arm64_object_format import (
    Arm64ObjectUnsupported, bind_arm64_scalar_object, bind_standalone_arm64_scalar_object,
)
from hepta.hia_arm64_object_validation import validate_arm64_scalar_object
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
from hepta.hia_core_api import BUILD_TARGETS
from hepta.hia_hosted_scalar_producer import PROFILES
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_program_native import emit_program_machine
from hepta.object_symbols import inspect_object_symbols
from tests.test_hia_arm64_scalar import scalar_document
from tools.check_hia_arm64_scalar_object import check
from tools.qualify_hia_macos_arm64_scalar import canonical, fixtures


class IOSArm64ScalarSourceTests(unittest.TestCase):
    def test_eleven_unchanged_core_programs_on_five_object_targets(self):
        routes = (
            (emit_program_machine, "x86_64-unknown-linux-gnu", "ELF64", 62),
            (emit_program_aarch64_direct, "aarch64-unknown-linux-gnu", "ELF64", 183),
            (emit_android_arm64_scalar_object, "aarch64-linux-android", "ELF64", 183),
            (emit_macos_arm64_scalar_object, "arm64-apple-macos13", "MACHO64", 0x0100000c),
            (ios.emit_ios_arm64_scalar_object, "arm64-apple-ios16.0", "MACHO64", 0x0100000c),
        )
        workload = fixtures()
        self.assertEqual(len(workload), 11)
        for row in workload:
            program = verify_program(canonical(row["document"]))
            images = []
            for emit, target, kind, machine in routes:
                with self.subTest(target=target, name=row["name"]), patch.object(
                        subprocess, "Popen", side_effect=AssertionError("unexpected external tool")):
                    image = emit(program, target=target)
                    self.assertEqual((image.core_sha256, image.target), (program.sha256, target))
                    symbols = inspect_object_symbols(image.object_bytes, kind, machine)
                    self.assertEqual(symbols["defined"], {row["name"]})
                    images.append(image)
            android, mac, phone = images[-3:]
            self.assertEqual(phone.text_bytes, android.text_bytes)
            self.assertEqual(phone.text_bytes, mac.text_bytes)
            self.assertEqual(phone.object_bytes, mac.object_bytes[:184] +
                             struct.pack("<6I", 0x32, 24, 2, 16 << 16, 0, 0) + mac.object_bytes[208:])
            self.assertIn(b"\0_" + row["name"].encode("ascii") + b"\0", phone.object_bytes)
            self.assertNotEqual(phone.object_bytes, mac.object_bytes)
            self.assertNotEqual(phone.object_bytes, android.object_bytes)

    def test_installed_agent_and_common_build_routes_do_not_expand(self):
        self.assertNotIn(ios.PROFILE, PROFILES)
        self.assertNotIn(ios.TARGET, BUILD_TARGETS)
        image = ios.emit_ios_arm64_scalar_object(verify_program(scalar_document()))
        with self.assertRaises(Arm64ObjectUnsupported):
            bind_arm64_scalar_object(image.object_bytes, image.exports[0], ios.TARGET)
        profile = ios.ios_arm64_scalar_object_profile()
        for field in ("mcp_producer_available", "native_execution_established", "app_delivery_qualified",
                      "backend_refinement_proved", "self_hosted", "simulator", "arm64e", "fallback_used"):
            self.assertIs(profile[field], False)

    def test_exact_device_target_limits_and_unselected_host(self):
        for target in (None, "arm64-apple-macos13", "arm64-apple-ios16.0-simulator",
                       "arm64e-apple-ios16.0", "aarch64-linux-android"):
            with self.subTest(target=target), self.assertRaises(ios.IOSArm64ScalarRejected):
                ios.build_ios_arm64_scalar_object(None, None, target=target)
        with patch.dict(os.environ, {"HEPTA_HIA_CLI_MANIFEST": "unselected.json"}), \
                self.assertRaisesRegex(ios.IOSArm64ScalarRejected, "native helper"):
            ios.build_ios_arm64_scalar_object(None, None)
        for document in (scalar_document(count=7), scalar_document(operations=65),
                         scalar_document(name="main"), dict(scalar_document(), schema="hepta.hia.program.v9")):
            with self.assertRaises(ios.IOSArm64ScalarRejected):
                ios.emit_ios_arm64_scalar_object(verify_program(document))
        checked = verify_program(scalar_document(count=6, operations=64))
        self.assertEqual(ios.emit_ios_arm64_scalar_object(checked).frame_bytes, 560)
        for options in ({"machine_plan": {}}, {"foreign_buffer_exports": ["sample"]}):
            with self.assertRaises(ios.IOSArm64ScalarRejected):
                ios.emit_ios_arm64_scalar_object(checked, **options)

    def test_exact_platform_minimum_version_export_and_section(self):
        program = verify_program(scalar_document())
        image = ios.emit_ios_arm64_scalar_object(program)
        mac = emit_macos_arm64_scalar_object(program)
        for offset, value in ((192, 1), (192, 7), (196, 15 << 16), (196, 17 << 16),
                              (200, 1), (204, 1), (164, 1)):
            data = bytearray(image.object_bytes)
            struct.pack_into("<I", data, offset, value)
            with self.subTest(offset=offset, value=value), self.assertRaises(Arm64ObjectUnsupported):
                bind_standalone_arm64_scalar_object(bytes(data), image.exports[0], ios.TARGET)
        for data, name, target in ((image.object_bytes, "other", ios.TARGET),
                                   (image.object_bytes, image.exports[0], mac.target),
                                   (mac.object_bytes, image.exports[0], ios.TARGET)):
            with self.assertRaises(Arm64ObjectUnsupported):
                bind_standalone_arm64_scalar_object(data, name, target)
        changed = bytearray(image.object_bytes)
        changed[320] ^= 1
        for obj in (mac.object_bytes, bytes(changed)):
            with patch.object(ios, "write_macho_object", return_value=obj), self.assertRaises(ValueError):
                ios.emit_ios_arm64_scalar_object(program)

    def test_build_new_path_only_and_withdraw_if_source_changes(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td).resolve() / "program.o"
            document = scalar_document()
            with patch("hepta.hia_arm64_scalar._source_snapshot", side_effect=["start", "after"]), \
                    patch.object(ios, "_source_snapshot", return_value="start"), \
                    self.assertRaisesRegex(ios.IOSArm64ScalarRejected, "during object publication"):
                ios.build_ios_arm64_scalar_object(document, path)
            self.assertFalse(path.exists())
            report = ios.build_ios_arm64_scalar_object(document, path)
            self.assertEqual(report["target"], ios.TARGET)
            self.assertEqual(report["artifact_sha256"], sha256(path.read_bytes()).hexdigest())
            with self.assertRaises(ios.IOSArm64ScalarRejected):
                ios.build_ios_arm64_scalar_object(scalar_document("u32"), path)
            self.assertEqual(report["artifact_sha256"], sha256(path.read_bytes()).hexdigest())
            invalid_path = path.with_name("invalid.o")
            document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 256
            with self.assertRaises(HIAProgramRejected):
                ios.build_ios_arm64_scalar_object(document, invalid_path)
            self.assertFalse(invalid_path.exists())


class IOSArm64ScalarProofTests(unittest.TestCase):
    def test_all_eleven_objects_are_checked_without_reemission(self):
        for row in fixtures():
            source = canonical(row["document"])
            image = ios.emit_ios_arm64_scalar_object(verify_program(source))
            with self.subTest(name=row["name"]), patch.object(
                    ios, "write_macho_object", side_effect=AssertionError("unexpected re-emission")):
                result = validate_arm64_scalar_object(source, image.object_bytes, target=ios.TARGET)
                self.assertTrue(result["ok"], result.get("error"))
                self.assertEqual(result["status"], "smt_validated_not_executed")
                self.assertEqual([o["result"] for o in result["obligations"]], ["sat"] + ["unsat"] * 4)
                self.assertEqual(result["object_binding"]["object_sha256"], image.sha256)
                self.assertEqual(result["object_binding"]["target"], ios.TARGET)
                self.assertFalse(result["scope"]["native_execution_observed"])

    def test_changed_core_result_is_refuted(self):
        document = fixtures()[-1]["document"]
        image = ios.emit_ios_arm64_scalar_object(verify_program(document))
        document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] ^= 1
        result = validate_arm64_scalar_object(canonical(document), image.object_bytes, target=ios.TARGET)
        self.assertEqual(result["status"], "refuted")
        self.assertEqual(result["error"]["message"], "full_x0_equals_zero_extended_core_result")

    def test_owned_checker_retains_exact_device_bytes_and_terminal_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            source = root / "program.core.hepta"
            source.write_bytes(canonical(scalar_document()))
            obj = root / "program.o"
            report = ios.build_ios_arm64_scalar_object(source.read_bytes(), obj)
            accepted = check(source, obj, root / "proof", target=ios.TARGET,
                             expected_sha256={"object": report["artifact_sha256"]})
            self.assertTrue(accepted["ok"], accepted.get("error"))
            self.assertEqual((root / "proof" / "candidate.o").read_bytes(), obj.read_bytes())
            self.assertEqual(accepted["published_receipt_sha256"],
                             sha256((root / "proof" / "attempt.json").read_bytes()).hexdigest())
            self.assertFalse(accepted["native_execution_observed"])
