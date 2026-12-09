"""Verify retained hardware inputs through exact current source predecessors.

These checks read actual retained Darwin results; they do not claim to run
Darwin hardware on the machine executing this test suite.
"""
from pathlib import Path
import collections
import hashlib
import json
import struct
import tarfile
import unittest

from authoring.aarch64_darwin_cold_admission.cases import cases
from tools.hia_native_package_source_history import pin as source_pin, rewrite

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/evidence/hia-native-closure-20261208/aarch64-darwin-cold-admission-403"
SUFFIX_PROFILE = "tests/fixtures/hia_authoring_source_suffix_v1.json"
SUFFIX_PROFILE_PIN = {
    "bytes": 12579,
    "sha256": "72f00ce47ae97b4ffd50b26e7d27f7174f2e7b9a689f1472c260e89e4944aa27",
}

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

class DarwinColdAdmissionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = json.loads((EVIDENCE / "QUALIFICATION.json").read_bytes())
        archive = EVIDENCE / "complete-evidence.tar.gz"
        assert pin(archive.read_bytes()) == cls.proof["complete_evidence"]
        cls.archive = tarfile.open(archive, "r:gz")
        cls.addClassCleanup(cls.archive.close)
        cls.report_raw = cls.archive.extractfile("OBSERVATION.json").read()
        assert pin(cls.report_raw) == cls.proof["observation"]
        cls.report = json.loads(cls.report_raw)

    @classmethod
    def read(cls, name):
        return cls.archive.extractfile(name).read()

    def test_current_sources_equal_the_hardware_inputs(self):
        # Capture the physical current file, then recover the explicitly named
        # complete old comparison. The retained hardware archive is immutable.
        suffix_raw = (ROOT / SUFFIX_PROFILE).read_bytes()
        self.assertEqual(pin(suffix_raw), SUFFIX_PROFILE_PIN)
        suffix = json.loads(suffix_raw)
        renames = {row["old_path"]: row for row in suffix["renames"]}
        manifest_raw = self.read("inputs/MANIFEST.json")
        self.assertEqual(pin(manifest_raw), self.report["source_manifest"])
        manifest = json.loads(manifest_raw)
        self.assertEqual(manifest["head"], self.proof["source_head"])
        self.assertEqual(manifest["tree"], self.proof["source_tree"])
        self.assertTrue(manifest["all_source_git_blobs_equal"])
        self.assertEqual(manifest["source_status_before"], "")
        self.assertEqual(manifest["source_status_after"], "")
        for name, wanted in manifest["files"].items():
            raw = self.read("inputs/" + name)
            self.assertEqual(pin(raw), wanted, name)
            original_path = manifest["repository_paths"][name]
            rename = renames.get(original_path)
            current_path = rename["new_path"] if rename else original_path
            physical = (ROOT / current_path).read_bytes()
            comparison = physical
            if rename is not None:
                self.assertEqual(source_pin(physical), rename["unchanged_source"], name)
            relation = suffix["source_relations"].get(original_path)
            if relation is not None:
                comparison = rewrite(physical, relation, inverse=True)
                self.assertEqual(rewrite(comparison, relation), physical, name)
            self.assertEqual(comparison, raw, name)
        self.assertEqual(pin(self.read("admission.flat")), self.report["native_flat"])
        self.assertEqual(pin(self.read("admission.exe")), self.report["native_executable"])

    def test_all_complete_borrowed_buffer_observations(self):
        rows = cases()
        self.assertEqual(len(rows), 6198)
        self.assertEqual(len(self.report["cases"]), len(rows))
        actual_categories = collections.Counter()
        accepted = 0
        for batch, begin in enumerate(range(0, len(rows), 256)):
            selected = rows[begin:begin+256]
            label = "buffer-batch-%03d" % batch
            packet = b"HIDCAT01" + struct.pack("<Q", len(selected))
            for row in selected:
                packet += struct.pack("<3Q", len(row["input"]), row["capacity"], row["workspace"]) + row["input"]
            self.assertEqual(self.read("processes/" + label + "/stdin"), packet)
            output = self.read("processes/" + label + "/stdout")
            process = json.loads(self.read("processes/" + label + "/RESULT.json"))
            self.assertEqual(process["returncode"], 0)
            self.assertFalse(process["timed_out"])
            self.assertTrue(process["leader_reaped"] and process["owned_group_absent"])
            self.assertEqual(process["timeout_seconds"], 20)
            self.assertEqual(process["cleanup_seconds"], 3)
            self.assertEqual(pin(output), process["stdout"])
            self.assertEqual(output[:8], b"HIDCAO01")
            self.assertEqual(struct.unpack_from("<Q", output, 8)[0], len(selected))
            at = 16
            for index, row in enumerate(selected):
                result, same_source, guards, same_work, capacity, workspace = struct.unpack_from("<6Q", output, at)
                at += 48
                self.assertEqual((capacity, workspace), (row["capacity"], row["workspace"]))
                complete = output[at:at+capacity]
                scratch = output[at+capacity:at+capacity+workspace]
                at += capacity + workspace
                expected = row["expected"] + b"\xa5" * (capacity - len(row["expected"]))
                self.assertEqual(result, row["result"], row["label"])
                self.assertEqual(complete, expected, row["label"])
                self.assertEqual((same_source, guards), (1, 1), row["label"])
                self.assertEqual(bool(same_work), scratch == bytes(workspace))
                recorded = self.report["cases"][begin+index]
                self.assertEqual(recorded["label"], row["label"])
                self.assertEqual(recorded["input"], pin(row["input"]))
                self.assertEqual(recorded["output"], pin(complete))
                self.assertEqual(recorded["workspace"], pin(scratch))
                self.assertEqual(recorded["result"], result)
                if row["category"] in ("extent", "capacity") and result != 128:
                    self.assertEqual(scratch, bytes(workspace))
                actual_categories[row["category"]] += 1
                accepted += result == 128
            self.assertEqual(at, len(output))
        self.assertEqual(dict(actual_categories), self.report["categories"])
        self.assertEqual(accepted, 10)
        self.assertEqual(actual_categories["prior-byte-binding"], 4224)
        self.assertEqual(actual_categories["semantic"], 1937)

    def test_native_cli_results_and_qualification_scope(self):
        selected = [r for r in self.report["processes"] if r["label"].startswith("standalone-")]
        self.assertEqual(len(selected), 7)
        self.assertEqual([r["returncode"] for r in selected], [0] + [2]*6)
        self.assertTrue(all(r["leader_reaped"] and r["owned_group_absent"] and not r["timed_out"] for r in selected))
        self.assertEqual(self.report["status"], "PASS")
        self.assertTrue(self.report["native_admission_qualified"])
        self.assertTrue(self.report["caller_must_supply_trusted_prior_trace_digest"])
        self.assertFalse(self.report["receipt_data_proves_os_execution"])
        for name in ("full_darwin_cold_qualified", "installation_qualified",
                     "target_independent_preseed_claimed", "arbitrary_descendant_adoption_claimed",
                     "whole_native_delivery_qualified"):
            self.assertFalse(self.report[name], name)
        self.assertLess(self.report["elapsed_seconds"], self.report["whole_work_seconds"])
        self.assertEqual(self.report["whole_work_seconds"], 600)
        self.assertEqual((self.report["cpu_seconds"], self.report["file_bytes"],
                          self.report["descriptors"], self.report["core_bytes"]),
                         (10, 16 << 20, 32, 0))

    def test_first_sdk_failure_is_retained_with_identical_hia_images(self):
        path = EVIDENCE / "first-sdk-failure.tar.gz"
        self.assertEqual(pin(path.read_bytes()), self.proof["first_sdk_failure"])
        with tarfile.open(path, "r:gz") as old:
            report = json.loads(old.extractfile("OBSERVATION.json").read())
            self.assertEqual(report["status"], "FAIL")
            self.assertEqual(report["processes"][-1]["label"], "independent-observer-link")
            self.assertEqual(report["processes"][-1]["returncode"], 1)
            self.assertIn(b"'errno.h' file not found", old.extractfile("processes/independent-observer-link/stderr").read())
            self.assertEqual(old.extractfile("admission.flat").read(), self.read("admission.flat"))
            self.assertEqual(old.extractfile("admission.exe").read(), self.read("admission.exe"))

if __name__ == "__main__":
    unittest.main(verbosity=2)
