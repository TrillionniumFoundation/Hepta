# Copyright 2026 Muvon Un Limited
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Physical ZIP boundary controls; no original product gate is executed."""
from pathlib import Path
import gzip, hashlib, importlib.util, json, os, stat, sys, tempfile, unittest, warnings, zipfile
from unittest import mock
PATH = Path(__file__).resolve().parents[1] / "tools/read_d93_original_timeout_artifacts_v1.py"
spec = importlib.util.spec_from_file_location("fixed_timeout_reader", PATH)
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)

class CompleteOriginalArtifactControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.path = self.root / "original.zip"
        self.output = self.root / "readback"

    def tearDown(self):
        self.temporary.cleanup()

    def make(self, rows):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(self.path, "w", compression=zipfile.ZIP_STORED) as z:
                for name, raw, mode in rows:
                    info = zipfile.ZipInfo(name)
                    info.external_attr = mode << 16
                    z.writestr(info, raw)
        return m.pin(self.path.read_bytes())

    def scan(self, expected, **kwargs):
        return m.scan_zip(self.path, expected, self.output, m.Budget(10), **kwargs)

    def test_all_regular_bytes_modes_crc_and_roundtrip_are_complete(self):
        raw = b'{"seconds":3,"timed_out":true}\n'
        expected = self.make([("scope/", b"", stat.S_IFDIR | 0o700),
                              ("scope/report.json", raw, stat.S_IFREG | 0o600),
                              ("native.bin", bytes(range(256)) * 4, stat.S_IFREG | 0o500)])
        result = self.scan(expected)
        self.assertEqual(result["member_count"], 3)
        self.assertEqual(result["logical_bytes"], len(raw) + 1024)
        self.assertTrue(result["all_member_crc_sha256_readback"])
        self.assertTrue(result["same_fd_whole_zip_read_before_and_after"])
        self.assertEqual(gzip.decompress((self.output / result["selected_reports"][0]["encoded_path"]).read_bytes()), raw)
        self.assertEqual(result["inventory"][1]["mode"], stat.S_IFREG | 0o600)
        self.assertFalse((self.root / "scope").exists())

    def test_symlink_payload_is_hashed_but_never_followed_or_selected(self):
        outside = self.root / "outside.json"
        outside.write_bytes(b"private unchanged")
        expected = self.make([("report.json", str(outside).encode(), stat.S_IFLNK | 0o777)])
        result = self.scan(expected)
        self.assertEqual(result["inventory"][0]["kind"], "special-inert")
        self.assertEqual(result["selected_reports"], [])
        self.assertEqual(outside.read_bytes(), b"private unchanged")
        self.assertEqual(result["inventory"][0]["sha256"], hashlib.sha256(str(outside).encode()).hexdigest())

    def test_fifo_member_is_inert_and_has_no_filesystem_side_effect(self):
        expected = self.make([("owner.trace", b"original inert payload", stat.S_IFIFO | 0o600)])
        result = self.scan(expected)
        self.assertEqual(result["logical_bytes"], len(b"original inert payload"))
        self.assertEqual(result["selected_reports"], [])
        self.assertFalse((self.root / "owner.trace").exists())

    def test_wrong_complete_zip_sha_refuses_before_any_member_claim(self):
        expected = self.make([("report.json", b"{}", stat.S_IFREG | 0o600)])
        expected["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "same-FD ZIP identity"):
            self.scan(expected)
        self.assertFalse((self.output / "all-member-readback.json").exists())

    def test_wrong_complete_zip_size_refuses_before_member_claim(self):
        expected = self.make([("report.json", b"{}", stat.S_IFREG | 0o600)])
        expected["bytes"] += 1
        with self.assertRaisesRegex(ValueError, "same-FD ZIP identity"):
            self.scan(expected)

    def test_duplicate_original_names_are_refused(self):
        expected = self.make([("same.json", b"1", stat.S_IFREG | 0o600),
                              ("same.json", b"2", stat.S_IFREG | 0o600)])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.scan(expected)

    def test_traversal_member_is_refused_without_extraction(self):
        expected = self.make([("../outside.json", b"bad", stat.S_IFREG | 0o600)])
        with self.assertRaisesRegex(ValueError, "unsafe"):
            self.scan(expected)
        self.assertFalse((self.root.parent / "outside.json").exists())

    def test_original_crc_is_verified_even_when_outer_sha_matches(self):
        self.make([("report.json", b"CRC-SENTINEL", stat.S_IFREG | 0o600)])
        changed = self.path.read_bytes().replace(b"CRC-SENTINEL", b"XRC-SENTINEL")
        self.path.write_bytes(changed)
        with self.assertRaises(zipfile.BadZipFile):
            self.scan(m.pin(changed))
        self.assertFalse((self.output / "all-member-readback.json").exists())

    def test_named_zip_replacement_does_not_rebind_the_held_fd(self):
        expected = self.make([("report.json", b"{}", stat.S_IFREG | 0o600)])
        replacement = self.root / "replacement.zip"
        replacement.write_bytes(self.path.read_bytes())
        original = m.sha_stream
        calls = 0
        def swap(stream, budget):
            nonlocal calls
            result = original(stream, budget)
            calls += 1
            if calls == 1:
                os.replace(replacement, self.path)
            return result
        with mock.patch.object(m, "sha_stream", swap):
            with self.assertRaisesRegex(ValueError, "ZIP FD or named path"):
                self.scan(expected)
        self.assertEqual(calls, 2)

    def test_encoding_refusal_preserves_complete_member_readback(self):
        expected = self.make([("large.trace", os.urandom(4096), stat.S_IFREG | 0o600),
                              ("later.bin", b"must still be fully read", stat.S_IFREG | 0o500)])
        with self.assertRaisesRegex(ValueError, "encoding bound refused after complete"):
            self.scan(expected, member_max=32, total_max=32)
        result = json.loads((self.output / "all-member-readback.json").read_bytes())
        self.assertTrue(result["all_member_crc_sha256_readback"])
        self.assertEqual(result["member_count"], 2)
        self.assertFalse(result["complete_report_export"])
        self.assertEqual(result["inventory"][1]["sha256"], hashlib.sha256(b"must still be fully read").hexdigest())

    def test_expired_owner_deadline_never_creates_complete_readback(self):
        expected = self.make([("report.json", b"{}", stat.S_IFREG | 0o600)])
        with self.assertRaisesRegex(ValueError, "owner budget"):
            m.scan_zip(self.path, expected, self.output, m.Budget(-1))
        self.assertFalse((self.output / "all-member-readback.json").exists())

if __name__ == "__main__":
    unittest.main()
