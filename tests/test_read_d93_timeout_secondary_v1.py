# Copyright 2026 Muvon Un Limited
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Physical secondary transport controls; original gates are never launched."""
from pathlib import Path
import gzip, hashlib, importlib.util, json, os, stat, sys, tempfile, unittest, zipfile
from unittest import mock
PATH = Path(__file__).resolve().parents[1] / "tools/read_d93_timeout_secondary_v1.py"
spec = importlib.util.spec_from_file_location("d93_secondary_controls", PATH)
s = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = s
spec.loader.exec_module(s)
m = s.m

class SecondaryReadbackControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.inputs = self.root / "inputs"
        self.inputs.mkdir()
        self.bundle = self.root / "secondary.zip"
        self.output = self.root / "readback"
        self.originals = {}
        cases = (
            ("slot", [("complete/derived7574-vm/observation/progress.jsonl",
                       b'{"index":0,"phase":"start"}\n{"index":1,"phase":"finish","seconds":2.0}\n'),
                      ("complete/derived7574-vm/result.json", b'{"timed_out":true,"exit_code":-15}\n')]),
            ("bootstrap", [("build/huge.trace", bytes(range(256)) * 64),
                           ("build/result.json", b'{"phase":"before-timeout","timed_out":true}\n')]))
        for label, files in cases:
            path = self.root / (label + ".zip")
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as z:
                for name, raw in files:
                    info = zipfile.ZipInfo(name)
                    info.external_attr = (stat.S_IFREG | 0o600) << 16
                    z.writestr(info, raw)
            self.originals[label] = m.pin(path.read_bytes())
            try:
                m.scan_zip(path, self.originals[label], self.inputs / label, m.Budget(10),
                           member_max=128 if label == "bootstrap" else m.ENCODED_MEMBER_MAX)
            except ValueError as error:
                self.assertEqual(label, "bootstrap")
                self.assertIn("after complete member readback", str(error))
        slot_raw = (self.inputs / "slot/all-member-readback.json").read_bytes()
        slot = json.loads(slot_raw)
        bootstrap = json.loads((self.inputs / "bootstrap/all-member-readback.json").read_bytes())
        self.assertEqual(len(bootstrap["report_export_refusals"]), 1)
        self.assertEqual(len(bootstrap["selected_reports"]), 1)
        self.prior = {"status": "HOLD", "run_id": m.RUN, "head": m.HEAD,
            "original_gates_rerun": False, "original_failures_reclassified": False,
            "error": {"type": "ValueError", "message":
                "original report encoding bound refused after complete member readback"},
            "artifacts": [{"label": "slot", "inventory_pin": m.pin(slot_raw),
                          "selected_reports": slot["selected_reports"]}]}
        self.prior_raw = m.encoded(self.prior)
        (self.inputs / "report.json").write_bytes(self.prior_raw)

    def tearDown(self):
        self.temp.cleanup()

    def make(self, extra=None, modes=None):
        self.bundle.unlink(missing_ok=True)
        with zipfile.ZipFile(self.bundle, "w", compression=zipfile.ZIP_STORED) as z:
            for path in sorted(self.inputs.rglob("*")):
                if path.is_file():
                    name = path.relative_to(self.inputs).as_posix()
                    info = zipfile.ZipInfo(name)
                    info.external_attr = ((modes or {}).get(name, stat.S_IFREG | 0o600)) << 16
                    z.writestr(info, path.read_bytes())
            for name, raw, mode in extra or []:
                info = zipfile.ZipInfo(name)
                info.external_attr = mode << 16
                z.writestr(info, raw)
        return m.pin(self.bundle.read_bytes())

    def scan(self, expected=None, **kwargs):
        return s.scan_secondary(self.bundle, expected or self.make(), self.output, m.Budget(10),
            expected_prior=m.pin(self.prior_raw), originals=self.originals, **kwargs)

    def receipt(self, label):
        path = self.inputs / label / "all-member-readback.json"
        return path, json.loads(path.read_bytes())

    def test_whole_outer_and_all_accepted_raw_reports_are_read_without_promoting_refusal(self):
        result = self.scan()
        self.assertTrue(result["all_outer_member_crc_sha256_readback"])
        self.assertTrue(result["all_accepted_gzip_reports_independently_decoded"])
        self.assertEqual(result["accepted_gzip_report_count"], 3)
        self.assertTrue(result["refused_report_prefixes_not_decoded"])
        self.assertFalse(result["complete_bootstrap_report_export"])
        self.assertFalse(result["original_artifacts"]["bootstrap"]["original_complete_report_export"])
        self.assertEqual(len(result["original_artifacts"]["bootstrap"]["original_report_export_refusals"]), 1)
        self.assertFalse(result["original_artifacts"]["slot"]["original_zip_independently_redownloaded_in_this_observer"])
        progress = next(x for x in result["focus"] if x["path"].endswith("progress.jsonl"))
        self.assertEqual(progress["progress"]["records"], 2)
        self.assertEqual(progress["progress"]["numeric_min_max"]["index"], [0, 1])
        self.assertEqual(progress["progress"]["keys"]["phase"], 2)
        self.assertEqual(m.pin((self.output / progress["exported_raw"]).read_bytes())["sha256"], progress["sha256"])

    def test_wrong_whole_secondary_pin_refuses(self):
        expected = self.make()
        expected["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "whole ZIP pin"):
            self.scan(expected)

    def test_wrong_prior_hold_pin_refuses(self):
        (self.inputs / "report.json").write_bytes(self.prior_raw + b" ")
        with self.assertRaisesRegex(ValueError, "V1 HOLD report full pin"):
            self.scan()

    def test_missing_accepted_gzip_is_refused(self):
        _, receipt = self.receipt("bootstrap")
        (self.inputs / "bootstrap" / receipt["selected_reports"][0]["encoded_path"]).unlink()
        with self.assertRaisesRegex(ValueError, "accepted encoded report is missing"):
            self.scan()

    def test_changed_complete_encoded_bytes_are_refused(self):
        _, receipt = self.receipt("bootstrap")
        path = self.inputs / "bootstrap" / receipt["selected_reports"][0]["encoded_path"]
        path.write_bytes(path.read_bytes() + b"changed")
        with self.assertRaisesRegex(ValueError, "full outer pin"):
            self.scan()

    def test_raw_pin_mismatch_refuses_even_when_encoded_pin_matches(self):
        path, receipt = self.receipt("bootstrap")
        selected = receipt["selected_reports"][0]
        selected["sha256"] = "0" * 64
        next(row for row in receipt["inventory"] if row["path"] == selected["path"])["sha256"] = "0" * 64
        path.write_bytes(m.encoded(receipt))
        with self.assertRaisesRegex(ValueError, "raw pin"):
            self.scan()

    def test_omitted_report_cannot_hide_in_original_inventory(self):
        path, receipt = self.receipt("bootstrap")
        receipt["selected_reports"] = []
        receipt["retained_encoded_bytes"] = 0
        path.write_bytes(m.encoded(receipt))
        with self.assertRaisesRegex(ValueError, "selected report was omitted"):
            self.scan()

    def test_bootstrap_refusal_cannot_be_reclassified_complete(self):
        path, receipt = self.receipt("bootstrap")
        receipt["complete_report_export"] = True
        path.write_bytes(m.encoded(receipt))
        with self.assertRaisesRegex(ValueError, "export conclusion"):
            self.scan()

    def test_duplicate_json_key_is_refused(self):
        path, receipt = self.receipt("bootstrap")
        raw = m.encoded(receipt)
        path.write_bytes(b'{"member_count":2,' + raw[1:])
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            self.scan()

    def test_unknown_regular_member_is_refused_without_extraction(self):
        expected = self.make(extra=[("unexpected.txt", b"do not run", stat.S_IFREG | 0o700)])
        with self.assertRaisesRegex(ValueError, "exact set"):
            self.scan(expected)
        self.assertFalse((self.root / "unexpected.txt").exists())

    def test_special_member_is_never_followed_and_is_refused(self):
        outside = self.root / "outside"
        outside.write_bytes(b"unchanged")
        expected = self.make(extra=[("outside-link", str(outside).encode(), stat.S_IFLNK | 0o777)])
        with self.assertRaisesRegex(ValueError, "special member"):
            self.scan(expected)
        self.assertEqual(outside.read_bytes(), b"unchanged")

    def test_accepted_gzip_changed_to_symlink_is_refused(self):
        _, receipt = self.receipt("bootstrap")
        name = "bootstrap/" + receipt["selected_reports"][0]["encoded_path"]
        expected = self.make(modes={name: stat.S_IFLNK | 0o777})
        with self.assertRaisesRegex(ValueError, "full outer pin"):
            self.scan(expected)

    def test_traversal_is_refused(self):
        expected = self.make(extra=[("../outside", b"never extract", stat.S_IFREG | 0o600)])
        with self.assertRaisesRegex(ValueError, "namespace"):
            self.scan(expected)

    def test_refused_prefix_is_inert_and_need_not_be_a_complete_gzip(self):
        _, receipt = self.receipt("bootstrap")
        refused = receipt["report_export_refusals"][0]["path"]
        name = hashlib.sha256(refused.encode()).hexdigest() + ".gz"
        (self.inputs / "bootstrap" / name).write_bytes(b"partial original encoding remains inert")
        result = self.scan()
        self.assertEqual(result["accepted_gzip_report_count"], 3)
        self.assertFalse(result["complete_bootstrap_report_export"])

    def test_outer_crc_is_verified_even_if_complete_zip_sha_is_updated(self):
        self.make()
        raw = self.bundle.read_bytes()
        sentinel = b'"original_gates_rerun": false'
        self.assertIn(sentinel, raw)
        self.bundle.write_bytes(raw.replace(sentinel, b'"original_gates_rerun": False', 1))
        with self.assertRaises(zipfile.BadZipFile):
            self.scan(m.pin(self.bundle.read_bytes()))

    def test_named_replacement_does_not_rebind_the_held_zip(self):
        expected = self.make()
        other = self.root / "replacement.zip"
        other.write_bytes(self.bundle.read_bytes())
        original = m.sha_stream
        calls = 0
        def swapped(stream, budget):
            nonlocal calls
            result = original(stream, budget)
            calls += 1
            if calls == 1:
                os.replace(other, self.bundle)
            return result
        with mock.patch.object(m, "sha_stream", swapped):
            with self.assertRaisesRegex(ValueError, "FD or named identity"):
                self.scan(expected)
        self.assertEqual(calls, 2)

    def test_expired_deadline_never_claims_complete(self):
        expected = self.make()
        with self.assertRaisesRegex(ValueError, "owner budget"):
            s.scan_secondary(self.bundle, expected, self.output, m.Budget(-1),
                expected_prior=m.pin(self.prior_raw), originals=self.originals)

    def test_complete_progress_requires_every_strict_record(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            s.progress_summary(b'{"index":1}\n{"index":2,"index":3}\n')

    def test_streamed_large_progress_covers_every_split_record_and_last_open_case(self):
        reader = s.ProgressScanner()
        raw = b'{"event":"start","id":"a","ordinal":0}\n{"event":"stop","id":"a","ordinal":0}\n{"event":"start","id":"b","ordinal":1}\n'
        for index in range(0, len(raw), 7):
            reader.feed(raw[index:index + 7])
        value = reader.finish()
        self.assertEqual(value["records"], 3)
        self.assertEqual(value["completed_stop_records"], 1)
        self.assertEqual(value["last_started_without_stop"], "b")
        self.assertEqual(value["ordinal_max"], 1)
        self.assertEqual(value["sequence_errors"], [])

    def test_streamed_progress_late_duplicate_is_refused(self):
        reader = s.ProgressScanner()
        reader.feed(b'{"event":"start","id":"a"}\n')
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            reader.feed(b'{"event":"stop","id":"a","id":"b"}\n')

    def test_small_bootstrap_actual_result_suffix_is_preserved(self):
        self.assertTrue(s.focus_report("bootstrap", {"path": "scope/candidate.result.json", "bytes": 1214}))
        self.assertFalse(s.focus_report("bootstrap", {"path": "scope/source-before.json", "bytes": 76704}))

if __name__ == "__main__":
    unittest.main()
