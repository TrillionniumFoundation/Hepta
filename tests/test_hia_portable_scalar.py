"""One-source object-set checks. All source controls use the standard library."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_arm64_object_format import bind_arm64_scalar_object
from hepta.hia_native_helpers import native_helpers_scope
from tools import build_hia_portable_scalar as portable

SOURCE = Path(__file__).resolve().parents[1] / "examples/hia_program/portable_scalar.hepta"


class PortableScalarTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name).resolve() / "objects.zip"

    def test_one_parse_five_objects_and_exact_ios_device_command(self):
        with patch("subprocess.Popen", side_effect=AssertionError("external tool invoked")), \
                patch.object(portable, "assemble_program", wraps=assemble_program) as parse:
            report = portable.build(SOURCE, self.out)
        parse.assert_called_once_with(SOURCE.read_bytes())
        self.assertIsNone(report["emulation"])
        self.assertFalse(report["device_execution"] or report["application_delivery"]
                         or report["lan_transport"] or report["backend_refinement_proved"])
        self.assertEqual(report.pop("bundle")["sha256"], sha256(self.out.read_bytes()).hexdigest())
        self.assertEqual(set(report["objects"]), set(portable.BACKENDS) | {portable.IOS})
        self.assertFalse(report["objects"][portable.IOS]["registered_backend"])
        with zipfile.ZipFile(self.out) as bundle:
            self.assertEqual(len(bundle.namelist()), 8)
            self.assertEqual(json.loads(bundle.read("manifest.json")), report)
            self.assertEqual(bundle.read("source.hepta"), SOURCE.read_bytes())
            checked = assemble_program(SOURCE.read_bytes())
            self.assertEqual(bundle.read("program.core.hepta"), checked.canonical_bytes)
            self.assertEqual(checked.sha256, report["core_sha256"])
            for target, record in report["objects"].items():
                obj = bundle.read(target + ".o")
                self.assertEqual(len(obj), record["bytes"])
                self.assertEqual(sha256(obj).hexdigest(), record["sha256"])
            mac = bundle.read(portable.MAC + ".o")
            ios = bundle.read(portable.IOS + ".o")
            common = bind_arm64_scalar_object(mac, "affine", portable.MAC).text
            android = bundle.read(portable.ANDROID + ".o")
            self.assertEqual(common, bind_arm64_scalar_object(android, "affine", portable.ANDROID).text)
            self.assertEqual(common, ios[320:320 + len(common)])
            self.assertEqual(struct.unpack_from("<6I", ios, 184), (0x32, 24, 2, 16 << 16, 0, 0))
            self.assertEqual(mac[:184] + mac[208:], ios[:184] + ios[208:])
            with self.assertRaises(ValueError):
                bind_arm64_scalar_object(ios, "affine", portable.MAC)
        other = self.out.with_name("second.zip")
        portable.build(SOURCE, other)
        self.assertEqual(self.out.read_bytes(), other.read_bytes())

    def test_refuse_unsupported_core_before_any_partial_archive(self):
        source = self.out.with_suffix(".hepta")
        source.write_bytes(SOURCE.read_bytes().replace(b"program.v8", b"program.v9"))
        with self.assertRaisesRegex(ValueError, "primitive v8"):
            portable.build(source, self.out)
        self.assertEqual(list(self.out.parent.iterdir()), [source])

    def test_selected_owner_never_falls_back_to_a_hosted_build(self):
        with native_helpers_scope(), self.assertRaisesRegex(ValueError, "active native"):
            portable.build(SOURCE, self.out)
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "/unused"}), \
                self.assertRaisesRegex(ValueError, "native helper"):
            portable.build(SOURCE, self.out)
        self.assertFalse(self.out.exists())

    def test_inconsistent_receipt_or_source_snapshot_refuses(self):
        real = portable.build_core

        def wrong_core(*args, **kwargs):
            return {**real(*args, **kwargs), "core_sha256": "0" * 64}

        with patch.object(portable, "build_core", wrong_core), \
                self.assertRaisesRegex(ValueError, "inconsistent object receipt"):
            portable.build(SOURCE, self.out)
        with patch.object(portable, "_snapshot", side_effect=[{}, {"changed": True}]), \
                self.assertRaisesRegex(ValueError, "source changed"):
            portable.build(SOURCE, self.out)
        self.assertEqual(list(self.out.parent.iterdir()), [])

    def test_wrong_apple_platform_or_failed_emulation_cannot_publish(self):
        writer = portable.write_macho_object

        def wrong_platform(*args, **kwargs):
            return writer(*args, platform="macos")

        with patch.object(portable, "write_macho_object", wrong_platform), \
                self.assertRaisesRegex(ValueError, "exact platform command"):
            portable.build(SOURCE, self.out)
        with patch("tools.hia_portable_scalar_emulation.compare", side_effect=ValueError("failed")), \
                self.assertRaisesRegex(ValueError, "failed"):
            portable.build(SOURCE, self.out, emulate=True)
        self.assertEqual(list(self.out.parent.iterdir()), [])

    def test_existing_file_and_dangling_symlink_are_preserved(self):
        self.out.write_bytes(b"existing")
        with self.assertRaisesRegex(ValueError, "new output"):
            portable.build(SOURCE, self.out)
        self.assertEqual(self.out.read_bytes(), b"existing")
        self.out.unlink()
        self.out.symlink_to("missing")
        with self.assertRaisesRegex(ValueError, "new output"):
            portable.build(SOURCE, self.out)
        self.assertTrue(self.out.is_symlink())
        self.assertFalse((self.out.parent / "missing").exists())
