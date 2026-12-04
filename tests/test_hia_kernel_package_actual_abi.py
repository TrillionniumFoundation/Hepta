"""Pure replay of the original failed native builder's bytes.

This only tests data projection. It neither runs a native image nor creates a
PackageReadback, OwnedCommand, process receipt, proof, or study qualification.
The original failed job and its zero attempted validation cases stay failed.
"""
import base64
from copy import deepcopy
from hashlib import sha256
import json
import io
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import benchmark_hia_kernel_package as adapter
import hia_kernel_package_profile as profile
import validate_hia_kernel_package as validation

EVIDENCE = ROOT / "docs/evidence/hia-kernel-original-package-abi-fix-20261204"


class ActualOriginalABI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (EVIDENCE / "ORIGINAL-SUM-REPLAY.json").read_bytes()
        if len(raw) != 63751 or sha256(raw).hexdigest() != "cfecd4938366758118010dee5376957567cff7de36432ef06dee9529e9944685":
            raise AssertionError("complete original sum replay corpus differs")
        cls.original = json.loads(raw)
        cls.stdout = cls.original["stdout"]["content"].encode()
        cls.image = base64.b64decode(cls.original["artifact"]["data_base64"], validate=True)
        cls.source = cls.original["source"]["content"].encode()
        for key, data in (("stdout", cls.stdout), ("artifact", cls.image), ("source", cls.source)):
            pin = cls.original[key]
            if sha256(data).hexdigest() != pin["sha256"]:
                raise AssertionError("original " + key + " hash differs")
        cls.packed = cls.original["packed_builder"]
        cls.case = next(c for c in profile.inventory()
                        if c["mode"] == "sum" and c["arm"] == "verified-sse2-64")
        archive_raw = (EVIDENCE / "ORIGINAL-TERMINAL-ARCHIVE.json").read_bytes()
        if len(archive_raw) != 2098699 or sha256(archive_raw).hexdigest() != "2856dd9e8def47b53d038675a58e6dd9ce28b685daa07724dc74fc36488e1827":
            raise AssertionError("complete original terminal archive differs")
        cls.archive = json.loads(archive_raw)
        compressed = base64.b64decode(cls.archive["archive"]["data_base64"], validate=True)
        if len(compressed) != cls.archive["archive"]["bytes"] or sha256(compressed).hexdigest() != cls.archive["archive"]["sha256"]:
            raise AssertionError("original archive byte hash differs")
        with zipfile.ZipFile(io.BytesIO(compressed)) as z:
            if len(z.namelist()) != len(set(z.namelist())) or set(z.namelist()) != set(cls.archive["files"]):
                raise AssertionError("original archive inventory differs")
            cls.files = {name: z.read(name) for name in z.namelist()}
        for name, data in cls.files.items():
            pin = cls.archive["files"][name]
            if len(data) != pin["bytes"] or sha256(data).hexdigest() != pin["sha256"]:
                raise AssertionError("original archive member differs: " + name)
        cls.first_result = json.loads(cls.files["RESULT.json"])

    def project(self, *, document=None, image=None, source=None, case=None):
        return adapter.inspect_native_report(
            self.stdout if document is None else adapter.canonical(document),
            self.case if case is None else case,
            self.image if image is None else image,
            self.source if source is None else source,
            self.packed)

    def test_actual_original_sum_report_projects_complete_original_bytes(self):
        result = self.project()
        self.assertIs(type(result), dict)
        self.assertEqual(result["exports"], ["calculate"])
        self.assertEqual(result["artifact_sha256"], sha256(self.image).hexdigest())
        self.assertEqual(result["source_identity"]["core_sha256"], sha256(self.source).hexdigest())
        self.assertIsNot(type(result), profile.PackageReadback)
        self.assertIsNot(type(result), adapter.OwnedCommand)

    def scalar_original(self, arm):
        build = self.first_result["builds"]["scalar:" + arm]
        image = self.files[Path(build["file"]).name]
        self.assertEqual(profile.pin(image), build["pin"])
        stdout = self.files["command-%05d/stdout" % build["command_index"]]
        source = (ROOT / "examples/hia_verified_kernels/multiply_add.hepta").read_bytes()
        case = next(c for c in profile.inventory() if c["mode"] == "scalar" and c["arm"] == arm)
        return adapter.inspect_native_report(stdout, case, image, source, self.packed)

    def test_actual_direct_scalar_still_uses_canonical_source_hash(self):
        report = self.scalar_original("scalar-direct")
        source = (ROOT / "examples/hia_verified_kernels/multiply_add.hepta").read_bytes()
        self.assertEqual(report["core_sha256"], sha256(adapter.canonical(json.loads(source))).hexdigest())
        self.assertNotEqual(report["core_sha256"], sha256(source).hexdigest())

    def test_actual_verified_scalar_keeps_five_original_roles_and_raw_binding(self):
        report = self.scalar_original("scalar-verified")
        self.assertEqual(len(report["validation"]["obligations"]), 5)
        self.assertEqual(report["validation"]["unproved_obligations"], [])
        self.assertFalse(report["claims"]["machine_checked_isa_refinement_proved"])
        self.assertFalse(report["claims"]["serialized_receipt_authorizes_execution"])

    def test_canonical_simd_digest_cannot_replace_the_original_raw_digest(self):
        report = json.loads(self.stdout)
        digest = sha256(adapter.canonical(json.loads(self.source))).hexdigest()
        self.assertNotEqual(digest, report["source_identity"]["core_sha256"])
        report["source_identity"]["core_sha256"] = digest
        with self.assertRaises(adapter.CampaignError):
            self.project(document=report)

    def test_same_json_with_changed_source_bytes_is_rejected(self):
        changed = self.source + b"\n"
        self.assertEqual(json.loads(changed), json.loads(self.source))
        report = json.loads(self.stdout)
        report["source_identity"]["core_sha256"] = sha256(changed).hexdigest()
        with self.assertRaises(adapter.CampaignError):
            self.project(document=report, source=changed)

    def test_another_frozen_span_fixture_cannot_replace_the_sum_source(self):
        for name in ("all_zero_u8", "copy_u8"):
            with self.subTest(name=name):
                other = (ROOT / "examples/hia_verified_kernels" / (name + ".hepta")).read_bytes()
                report = json.loads(self.stdout)
                report["source_identity"]["core_sha256"] = sha256(other).hexdigest()
                with self.assertRaises(adapter.CampaignError):
                    self.project(document=report, source=other)

    def test_source_filename_is_not_the_dynamic_export(self):
        report = json.loads(self.stdout)
        report["exports"] = ["sum_u8"]
        with self.assertRaises(adapter.CampaignError):
            self.project(document=report)

    def test_final_function_byte_change_is_not_hidden_by_a_new_image_hash(self):
        report = json.loads(self.stdout)
        image = bytearray(self.image)
        image[report["validation"]["image_binding"]["function_text_offset"]] ^= 1
        report["artifact_sha256"] = sha256(image).hexdigest()
        with self.assertRaises(adapter.CampaignError):
            self.project(document=report, image=bytes(image))

    def test_changed_dynamic_symbol_is_rejected(self):
        self.assertIn(b"calculate\0", self.image)
        image = self.image.replace(b"calculate\0", b"calculatf\0")
        report = json.loads(self.stdout)
        report["artifact_sha256"] = sha256(image).hexdigest()
        with self.assertRaises(adapter.CampaignError):
            self.project(document=report, image=image)

    def test_missing_terminal_validation_and_changed_isa_are_rejected(self):
        changes = [("complete", False), ("native_execution_observed", True), ("target_isa", "avx2")]
        for key, value in changes:
            with self.subTest(key=key):
                report = json.loads(self.stdout)
                report["validation"][key] = value
                with self.assertRaises(adapter.CampaignError):
                    self.project(document=report)

    def test_original_fixture_exports_match_all_four_native_entrypoints(self):
        expected = {"scalar": ("multiply_add", "multiply_add", "hepta.hia.program.v1"),
                    "sum": ("sum_u8", "calculate", "hepta.hia.program.v8"),
                    "zero": ("all_zero_u8", "calculate", "hepta.hia.program.v8"),
                    "copy": ("copy_u8", "calculate", "hepta.hia.program.v8")}
        for mode, (basename, symbol, schema) in expected.items():
            with self.subTest(mode=mode):
                raw = (ROOT / "examples/hia_verified_kernels" / (basename + ".hepta")).read_bytes()
                document = json.loads(raw)
                self.assertEqual(adapter.BUILD_SYMBOLS[mode], basename)
                self.assertEqual(adapter.NATIVE_SYMBOLS[mode], symbol)
                self.assertEqual(document["schema"], schema)
                self.assertEqual([f["name"] for f in document["functions"]], [symbol])

    def test_all_failed_unattempted_and_unsupported_rows_remain_original(self):
        self.assertFalse(self.first_result["validation_complete"])
        self.assertFalse(self.first_result["qualified"])
        self.assertIsNone(self.first_result["complete_economic_cost"])
        self.assertEqual(len(self.first_result["validation_cases"]), 77)
        self.assertTrue(all(row["status"] == "NOT_ATTEMPTED" for row in self.first_result["validation_cases"]))
        self.assertEqual(len(self.first_result["cases"]), 2489)
        self.assertEqual(len(profile.inventory()), 2489)
        self.assertEqual(len(validation.validation_inventory()), 77)
        self.assertEqual(sum(not c["route"]["available_in_source"] for c in self.first_result["cases"]), 1242)

    def test_archive_replays_every_original_receipt_and_exact_integer_tuple(self):
        self.assertEqual(len(self.first_result["commands"]), 23)
        count = 0
        for row in self.first_result["commands"]:
            self.assertTrue(row["owner_closed"])
            self.assertTrue(row["original_owner_terminal"]["cleanup"]["observed_echild"])
            for name, pin in row["archived_receipts"]["files"].items():
                archived = self.archive["files"][row["archived_receipts"]["name"] + "/" + name]
                self.assertEqual(archived["physical"], pin["physical"])
                self.assertEqual(archived["sha256"], pin["sha256"])
                count += 1
        self.assertEqual(count, 161)
        stamp = self.first_result["commands"][0]["archived_receipts"]["files"]["INTENT.json"]["physical"][7]
        self.assertEqual(stamp, 1796388199799690894)
        self.assertNotEqual(stamp, int(float(stamp)))

    def test_updated_validator_pins_the_actual_adapter(self):
        raw = (ROOT / "tools/benchmark_hia_kernel_package.py").read_bytes()
        self.assertEqual(profile.pin(raw), validation.ADAPTER_PIN)


if __name__ == "__main__":
    unittest.main()
