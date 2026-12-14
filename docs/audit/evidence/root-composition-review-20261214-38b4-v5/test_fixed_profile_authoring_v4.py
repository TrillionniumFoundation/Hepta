"""Source-custody controls for the external v4 author driver; no HIA author is run."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest

DRIVER = Path("/workspace/scratch/38b49c2e4241/root-integration-38b4-v4/fixed_profile_authoring.py")
INPUTS = Path("/dev/shm/hia-driver-v4-review-38b4/inputs")
EXPECTED_DRIVER = "52f163ad02a6ed54a44166020333364357b9956d1b8da6d20a20ccf6d787f29c"
PINS = {
    "tools/hia_selfhost_contract.py": "da44f6c7aa71c04dded842113940608bef1f28b4ef25dd9819bb0364db13c2c2",
    "docs/HIA_NATIVE_SOURCE_AUTHORITY.json": "0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924",
    "MANIFEST.in": "eadf67b46cf721a4eaf70a63ec1aeed60ee62a77015f4873a08fb170d4d1d407",
}
if hashlib.sha256(DRIVER.read_bytes()).hexdigest() != EXPECTED_DRIVER:
    raise AssertionError("exact v4 driver bytes differ")
for path, expected in PINS.items():
    if hashlib.sha256((INPUTS / path).read_bytes()).hexdigest() != expected:
        raise AssertionError("actual bc19 declaration bytes differ: " + path)
API = runpy.run_path(str(DRIVER), run_name="__source_custody_review__")
NAMES = API["DECLARED_NEW_OUTPUTS"]
UNTRACKED = b"".join(name.encode() + b"\0" for name in NAMES)
ADMIT = API["admit_new_outputs"]
CAPTURE = API["capture_new_outputs"]

class GeneratedCustodyControls(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp(prefix="case-", dir=INPUTS.parent))
        self.source = self.directory / "source"
        self.source.mkdir()
        for path in PINS:
            dest = self.source / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((INPUTS / path).read_bytes())
        (self.source / "examples/hia_bootstrap").mkdir(parents=True)
        self.output = self.directory / "evidence"

    def tearDown(self):
        shutil.rmtree(self.directory)

    def synthesize_custody_fixtures(self):
        # Opaque custody test bytes, explicitly not actual HIA generated programs.
        for n, name in enumerate(NAMES):
            (self.source / name).write_bytes(("synthetic-custody-fixture-" + str(n) + "\n").encode())

    def test_actual_bc19_declarations_admit_only_absent_three(self):
        result = ADMIT(self.source, [])
        self.assertEqual(result["paths"], list(NAMES))
        self.assertEqual(result["native_authority_paths"], 1913)
        self.assertTrue(result["all_outputs_initially_absent"])
        self.assertFalse(result["outputs_preseeded"])

    def test_initial_tracked_regular_or_dangling_output_is_rejected(self):
        with self.assertRaises(ValueError):
            ADMIT(self.source, [{"path": NAMES[0]}])
        first = self.source / NAMES[0]
        first.write_bytes(b"preseed")
        with self.assertRaises(ValueError):
            ADMIT(self.source, [])
        first.unlink()
        first.symlink_to("missing-target")
        with self.assertRaises(ValueError):
            ADMIT(self.source, [])

    def test_each_declaration_is_required(self):
        for relative in PINS:
            with self.subTest(registration=relative):
                path = self.source / relative
                raw = path.read_bytes()
                changed = raw.replace(NAMES[0].encode(), b"missing-declaration-path")
                self.assertNotEqual(changed, raw)
                path.write_bytes(changed)
                with self.assertRaises(ValueError):
                    ADMIT(self.source, [])
                path.write_bytes(raw)

    def test_untracked_missing_extra_or_duplicate_is_rejected(self):
        admission = ADMIT(self.source, [])
        self.synthesize_custody_fixtures()
        values = [b"", UNTRACKED.rsplit(NAMES[-1].encode(), 1)[0],
                  UNTRACKED + b"undeclared.py\0", UNTRACKED + NAMES[0].encode() + b"\0"]
        for value in values:
            with self.subTest(untracked=value):
                with self.assertRaises(ValueError):
                    CAPTURE(self.source, value, admission, self.output)

    def test_complete_bytes_and_metadata_captured_without_source_change(self):
        admission = ADMIT(self.source, [])
        self.synthesize_custody_fixtures()
        original = {name: (self.source / name).read_bytes() for name in NAMES}
        first = CAPTURE(self.source, UNTRACKED, admission, self.output / "author-049")
        final = CAPTURE(self.source, UNTRACKED, admission, self.output / "final")
        self.assertEqual(first, final)
        self.assertEqual(len(first), 3)
        for row in first:
            raw = original[row["path"]]
            self.assertEqual((self.source / row["path"]).read_bytes(), raw)
            self.assertEqual((self.output / "author-049" / row["preserved_original"]).read_bytes(), raw)
            self.assertEqual(row["bytes"], len(raw))
            self.assertEqual(row["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(row["actual_git_blob"], API["git_blob"](raw))
            self.assertEqual(row["mode"], "100644")
            self.assertEqual(row["physical_links"], 1)
            self.assertIsNone(row["head_git_blob"])

    def test_linked_executable_and_oversized_outputs_are_rejected(self):
        admission = ADMIT(self.source, [])
        self.synthesize_custody_fixtures()
        path = self.source / NAMES[0]
        raw = path.read_bytes()
        outside = self.directory / "outside"
        outside.write_bytes(raw)
        path.unlink()
        path.symlink_to(outside)
        with self.assertRaises(OSError):
            CAPTURE(self.source, UNTRACKED, admission, self.output)
        path.unlink()
        os.link(outside, path)
        with self.assertRaises(ValueError):
            CAPTURE(self.source, UNTRACKED, admission, self.output)
        path.unlink()
        path.write_bytes(raw)
        path.chmod(0o755)
        with self.assertRaises(ValueError):
            CAPTURE(self.source, UNTRACKED, admission, self.output)
        path.chmod(0o644)
        with path.open("wb") as stream:
            stream.truncate((1 << 20) + 1)
        with self.assertRaises(ValueError):
            CAPTURE(self.source, UNTRACKED, admission, self.output)

    def test_parent_symlink_is_rejected(self):
        parent = self.source / "examples/hia_bootstrap"
        parent.rmdir()
        outside = self.directory / "outside"
        outside.mkdir()
        parent.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            ADMIT(self.source, [])

    def test_registration_mutation_after_initial_admission_is_rejected(self):
        admission = ADMIT(self.source, [])
        self.synthesize_custody_fixtures()
        path = self.source / "MANIFEST.in"
        path.write_bytes(path.read_bytes() + b"# source identity changed\n")
        with self.assertRaises(ValueError):
            CAPTURE(self.source, UNTRACKED, admission, self.output)

if __name__ == "__main__":
    unittest.main(verbosity=2)
