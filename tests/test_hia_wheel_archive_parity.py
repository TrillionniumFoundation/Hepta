"""Offline packaging-only fixture tests. No wheel is extracted or imported."""
import base64
from contextlib import redirect_stdout
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile

from tools import check_hia_wheel_archive_parity as parity

DIST = "hia_core-0.3.0.dist-info"
RECORD = DIST + "/RECORD"
MODULE = "hepta/__init__.py"
DATA = "hepta/_data/sample.hepta"
FILES = {MODULE: b'raise AssertionError("wheel code must not run")\n',
         DATA: b"sample\n", DIST + "/WHEEL": b"Wheel-Version: 1.0\n",
         DIST + "/METADATA": b"Name: hia-core\nVersion: 0.3.0\n"}


def rows_for(files):
    return [[name, "sha256=" + base64.urlsafe_b64encode(sha256(raw).digest()).rstrip(b"=").decode(),
             str(len(raw))] for name, raw in files.items()] + [[RECORD, "", ""]]


def row_bytes(rows):
    output = io.StringIO(newline="")
    csv.writer(output, lineterminator="\r\n").writerows(rows)
    return output.getvalue().encode("utf-8")


class WheelArchiveParityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.direct = Path(self.tmp.name) / "direct.whl"
        self.derived = Path(self.tmp.name) / "derived.whl"

    def build(self, path=None, files=None, rows=None, *, extra=(), record=True,
              compression=zipfile.ZIP_STORED, time=(2025, 1, 1, 0, 0, 0)):
        path = self.direct if path is None else path
        files = dict(FILES if files is None else files)
        rows = rows_for(files) if rows is None else rows
        with zipfile.ZipFile(path, "w") as z:
            for name, raw in files.items():
                entry = zipfile.ZipInfo(name, time)
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                entry.compress_type = compression
                z.writestr(entry, raw)
            if record:
                z.writestr(RECORD, row_bytes(rows) if not isinstance(rows, bytes) else rows)
            for name, raw in extra:
                z.writestr(name, raw)

    def invalid(self, text):
        with self.assertRaisesRegex(ValueError, text):
            parity.inspect_wheel(self.direct)

    def compare(self):
        return parity.verify_wheel_parity(self.direct, self.derived)

    def test_exact_member_payload_differs_from_archive_encoding(self):
        self.build()
        self.build(self.derived, compression=zipfile.ZIP_DEFLATED, time=(2026, 2, 2, 0, 0, 0))
        result = self.compare()
        self.assertTrue(result["ok"])
        self.assertFalse(result["whole_archive_bytes_equal"])
        self.assertEqual(result["exact_file_count"], 5)
        self.assertEqual(result["direct"]["record_rows"], 5)
        self.assertEqual(result["direct"]["record_hashed_rows"], 4)
        self.assertEqual(result["direct"]["payload_identity_sha256"], result["from_sdist"]["payload_identity_sha256"])
        self.assertFalse(result["wheel_execution_qualified"])
        self.assertFalse(result["install_qualified"])

    def test_exact_archive_identical(self):
        self.build()
        self.derived.write_bytes(self.direct.read_bytes())
        self.assertTrue(self.compare()["whole_archive_bytes_equal"])

    def test_changed_payload_with_valid_record_is_not_parity(self):
        self.build()
        self.build(self.derived, {**FILES, DATA: b"other\n"})
        r = self.compare()
        self.assertFalse(r["ok"])
        self.assertEqual(r["different_file_bytes"], sorted([DATA, RECORD]))
        self.assertTrue(r["direct"]["record_verified"] and r["from_sdist"]["record_verified"])

    def test_added_and_removed_payload_with_valid_record(self):
        self.build()
        files = dict(FILES)
        del files[DATA]
        files["hepta/new.hepta"] = b"new"
        self.build(self.derived, files)
        r = self.compare()
        self.assertFalse(r["ok"])
        self.assertEqual(r["only_direct_files"], [DATA])
        self.assertEqual(r["only_sdist_files"], ["hepta/new.hepta"])

    def test_raw_record_reordered_not_identical(self):
        self.build()
        self.build(self.derived, rows=list(reversed(rows_for(FILES))))
        r = self.compare()
        self.assertFalse(r["ok"])
        self.assertEqual(r["different_file_bytes"], [RECORD])

    def test_directory_roster(self):
        self.build()
        self.build(self.derived, extra=[("hepta/", b"")])
        r = self.compare()
        self.assertFalse(r["ok"])
        self.assertEqual(r["only_sdist_directories"], ["hepta"])

    def test_missing_record_member(self):
        self.build(rows=rows_for(FILES)[1:])
        self.invalid("RECORD missing members")

    def test_missing_record_self(self):
        self.build(rows=rows_for(FILES)[:-1])
        self.invalid("RECORD missing members")

    def test_record_extra_member(self):
        self.build(rows=rows_for(FILES) + [["ghost", "", ""]])
        self.invalid("RECORD names absent member")

    def test_duplicate_record_row(self):
        rows = rows_for(FILES)
        self.build(rows=rows+[rows[0]])
        self.invalid("duplicate RECORD row")

    def test_hash_mismatch(self):
        rows = rows_for(FILES)
        rows[0][1] = "sha256=" + "A"*43
        self.build(rows=rows)
        self.invalid("RECORD hash mismatch")

    def test_unsupported_record_hash_profile(self):
        rows = rows_for(FILES)
        rows[0][1] = "sha512=" + rows[0][1].split("=")[1]
        self.build(rows=rows)
        self.invalid("RECORD hash mismatch")

    def test_size_mismatch(self):
        rows = rows_for(FILES)
        rows[0][2] = "1"
        self.build(rows=rows)
        self.invalid("RECORD size mismatch")

    def test_size_noncanonical(self):
        rows = rows_for(FILES)
        rows[0][2] = "0" + rows[0][2]
        self.build(rows=rows)
        self.invalid("RECORD size mismatch")

    def test_hashed_record_self(self):
        rows = rows_for(FILES)
        rows[-1][2] = "0"
        self.build(rows=rows)
        self.invalid("RECORD self row")

    def test_invalid_record_row_shape(self):
        rows = rows_for(FILES)
        rows[0].append("extra")
        self.build(rows=rows)
        self.invalid("malformed RECORD row")

    def test_noncanonical_zip_paths(self):
        for name in ("../outside", "/absolute", "hepta/../x", "hepta\\x", "hepta//x", "C:/x"):
            with self.subTest(name=name):
                self.build(extra=[(name, b"x")])
                self.invalid("noncanonical")

    def test_record_path_traversal(self):
        self.build(rows=rows_for(FILES) + [["../bad", "", ""]])
        self.invalid("noncanonical")

    def test_duplicate_zip_path(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            self.build(extra=[(MODULE, b"duplicate")])
        self.invalid("duplicate member")

    def test_file_ancestor_conflict(self):
        self.build(files={**FILES, MODULE + "/x": b"x"})
        self.invalid("file also used as directory")

    def test_symlink_entry_outside_profile(self):
        self.build()
        entry = zipfile.ZipInfo("hepta/link")
        entry.create_system = 3
        entry.external_attr = (stat.S_IFLNK | 0o777) << 16
        with zipfile.ZipFile(self.direct, "a") as z:
            z.writestr(entry, "__init__.py")
        self.invalid("nonregular member")

    def test_missing_record_file(self):
        self.build(record=False)
        self.invalid("RECORD/METADATA/WHEEL required")

    def test_multiple_dist_info(self):
        self.build(files={**FILES, "extra-1.dist-info/METADATA": b"extra"})
        self.invalid("one ordinary dist-info")

    def test_signed_wheel_outside_profile(self):
        self.build(extra=[(DIST + "/RECORD.jws", b"sig")])
        self.invalid("signed RECORD outside")

    def test_record_bound(self):
        self.build()
        with patch.object(parity, "MAX_RECORD", 16):
            self.invalid("bounded RECORD extent")

    def test_member_count_bound(self):
        self.build()
        with patch.object(parity, "MAX_MEMBERS", 4):
            self.invalid("bounded member count")

    def test_cli_invalid_and_different_exit(self):
        self.build()
        self.derived.write_bytes(b"not a zip")
        for expected in ("invalid", "different"):
            if expected == "different":
                self.build(self.derived, {**FILES, DATA: b"other"})
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(parity.main([str(self.direct), str(self.derived)]), 1)
            self.assertEqual(json.loads(out.getvalue())["status"], expected)


if __name__ == "__main__":
    unittest.main()
