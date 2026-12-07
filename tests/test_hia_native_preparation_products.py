"""Real file/Git controls for diagnostic preparation-product preservation.

The small fixture uses the complete fixed path domain and synthetic bytes. It
does not run native authors or claim a successful cold qualification.
"""
from pathlib import Path
from hashlib import sha1, sha256
import json
import os
import shutil
import stat
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import capture_hia_native_preparation_products as observer

ROOT = Path(__file__).resolve().parents[1]
NATIVE = "examples/hia_bootstrap/cold_build_recipe.hiadat"


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def manifest(rows):
    return b"HIASXM01" + struct.pack("<3Q", len(rows), 1, 0) + b"".join(
        struct.pack("<2Q", len(row["path"].encode()), row["bytes"])
        + bytes.fromhex(row["sha256"]) + row["path"].encode() for row in rows)


class PreparationProductCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-preparation-product-fixture-")
        cls.base = Path(cls.temporary.name) / "source"
        cls.base.mkdir()
        authority = (ROOT / observer.AUTHORITY).read_bytes()
        cls.paths = json.loads(authority)["paths"]
        cls.rows = []
        for name in cls.paths:
            raw = authority if name == observer.AUTHORITY else b"original synthetic source\n"
            path = cls.base / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
            cls.rows.append({"path": name, "git_mode": "100644",
                             "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
                             **pin(raw)})
        alias = cls.base / observer.DEVELOPMENT_ALIAS
        alias.write_bytes((cls.base / observer.ALIAS_NATIVE_SOURCE).read_bytes())
        alias.chmod(0o644)
        (cls.base / "outside-author-output.txt").write_bytes(b"unreviewed tracked input\n")
        subprocess.run(["/usr/bin/git", "init", "-q", str(cls.base)], check=True)
        subprocess.run(["/usr/bin/git", "add", "--all"], cwd=cls.base, check=True)
        subprocess.run(["/usr/bin/git", "-c", "user.name=HIA fixture",
                        "-c", "user.email=hia-fixture@example.invalid",
                        "commit", "-q", "-m", "complete synthetic native domain"],
                       cwd=cls.base, check=True)
        cls.head = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"], cwd=cls.base).decode().strip()
        cls.tree = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD^{tree}"], cwd=cls.base).decode().strip()
        # This pre-existing development file is deliberately not in Git.
        extra = cls.base / observer.DEVELOPMENT[0]
        extra.parent.mkdir(parents=True, exist_ok=True)
        extra.write_bytes(b"unchanged untracked development metadata\n")
        cls.before = {row["path"]: {key: row[key] for key in ("bytes", "sha256")} for row in cls.rows}
        cls.before.update({observer.DEVELOPMENT[0]: pin(extra.read_bytes()), observer.DEVELOPMENT[1]: None})

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-preparation-product-control-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source"
        shutil.copytree(self.base, self.source)
        self.preparation = self.root / "preparation"
        self.preparation.mkdir()
        self.source_input = self.root / "source-input"
        self.source_input.mkdir()
        self.output = self.root / "products"
        self.before_pins = json.loads(json.dumps(self.before))
        self.input_report = {
            "schema": "hepta.hia.committed-native-input-manifest.v1",
            "source_before": {"head": self.head, "tree": self.tree, "tracked_status": ""},
            "source_after": {"head": self.head, "tree": self.tree, "tracked_status": ""},
            "authority": observer.AUTHORITY_PIN,
            "authority_profile": {"name": observer.PROFILE, "paths": 1910,
                                  "complete_authority": observer.AUTHORITY_PIN},
            "all_git_blob_and_descriptor_bytes_verified": True,
            "whole_cold_qualified": False, "production_authority_granted": False,
            "files": json.loads(json.dumps(self.rows)),
        }
        self.write_inputs()
        self.prep_report = {
            "schema": "hepta.hia.current-native-source-preparation.v1",
            "source": str(self.source), "base_commit": self.head,
            "frontend_vm_profile": "inline-read-guarded-word-c2-v1", "source_count": 1910,
            "passed": False, "whole_cold_qualified": False,
        }
        self.save_before()
        self.save_preparation()

    def write_inputs(self):
        raw = manifest(self.input_report["files"])
        self.input_report["manifest"] = pin(raw)
        (self.source_input / "source-manifest.hiasxm").write_bytes(raw)
        (self.source_input / "report.json").write_bytes(encoded(self.input_report))

    def save_before(self):
        (self.preparation / "before-source-pins.json").write_bytes(encoded(self.before_pins))

    def save_preparation(self):
        (self.preparation / "report.json").write_bytes(encoded(self.prep_report))

    def actual_pins(self):
        return {name: pin((self.source / name).read_bytes()) if (self.source / name).exists() else None
                for name in [*self.paths, *observer.DEVELOPMENT]}

    def ready(self, *, native_change=True):
        if native_change:
            (self.source / NATIVE).write_bytes(b"actual newly authored source\n")
            (self.source / NATIVE).chmod(0o755)
        extra = self.source / observer.DEVELOPMENT[1]
        extra.parent.mkdir(parents=True, exist_ok=True)
        extra.write_bytes(b"actual newly authored development output\n")
        self.save_after()

    def save_after(self):
        self.after = self.actual_pins()
        (self.preparation / "after-source-pins.json").write_bytes(encoded(self.after))
        self.prep_report.update(
            passed=True,
            changed_sources=[name for name in self.paths if self.before_pins[name] != self.after[name]],
            changed_development_artifacts=[name for name in observer.DEVELOPMENT
                                           if self.before_pins[name] != self.after[name]],
        )
        self.save_preparation()

    def capture(self):
        return observer.capture(self.source, self.preparation, self.source_input, self.head, self.output)

    def test_actual_products_replay_from_git_including_both_untracked_extras_and_modes(self):
        self.ready()
        result = self.capture()
        self.assertEqual(result["status"], "captured")
        self.assertTrue(result["complete_preparation_snapshot"])
        self.assertFalse(result["whole_cold_qualified"])
        self.assertFalse(result["whole_native_delivery_qualified"])
        self.assertFalse(result["production_authority_granted"])
        self.assertFalse(result["producer_rerun"])
        self.assertEqual(result["actual_changed_sources"], [NATIVE])
        self.assertEqual(result["actual_changed_development_artifacts"], [observer.DEVELOPMENT[1]])
        self.assertEqual({row["path"] for row in result["files"]},
                         {NATIVE, *observer.DEVELOPMENT, observer.DEVELOPMENT_ALIAS})
        self.assertTrue((self.preparation / "report.json").read_bytes() ==
                        (self.output / "preparation-report.json").read_bytes())
        # The original workflow's zero-difference admission still refuses.
        with self.assertRaises(AssertionError):
            assert self.prep_report["passed"] and not self.prep_report["changed_sources"]
        replay = self.root / "independent-replay"
        subprocess.run(["/usr/bin/git", "clone", "--no-hardlinks", "-q",
                        str(self.source), str(replay)], check=True)
        self.assertTrue(all(not (replay / name).exists() for name in observer.DEVELOPMENT))
        for row in result["files"]:
            raw = (self.output / row["member"]).read_bytes()
            self.assertEqual(pin(raw), {key: row[key] for key in ("bytes", "sha256")})
            path = replay / row["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(row["mode"])
        actual = {name: pin((replay / name).read_bytes()) for name in self.after}
        self.assertEqual(actual, self.after)
        self.assertEqual(stat.S_IMODE((replay / NATIVE).stat().st_mode), 0o755)
        self.assertEqual((replay / observer.DEVELOPMENT_ALIAS).read_bytes(),
                         (replay / observer.ALIAS_NATIVE_SOURCE).read_bytes())

    def test_actual_development_alias_replays_without_changing_original_pin_domains(self):
        self.ready()
        raw = b"actual paired native admission policy\n"
        (self.source / observer.ALIAS_NATIVE_SOURCE).write_bytes(raw)
        (self.source / observer.DEVELOPMENT_ALIAS).write_bytes(raw)
        self.save_after()
        result = self.capture()
        row = next(row for row in result["files"] if row["path"] == observer.DEVELOPMENT_ALIAS)
        self.assertEqual(row["kind"], "development_alias")
        self.assertTrue(row["matches_native_bytes"] and row["changed"])
        self.assertEqual(row["native_source"], observer.ALIAS_NATIVE_SOURCE)
        original = subprocess.check_output(["/usr/bin/git", "show", "HEAD:" + observer.DEVELOPMENT_ALIAS],
                                           cwd=self.source)
        self.assertEqual(row["git_before"], {
            "path": observer.DEVELOPMENT_ALIAS, "git_mode": "100644", **pin(original),
            "git_blob": sha1(b"blob " + str(len(original)).encode() + b"\0" + original).hexdigest(),
        })
        self.assertEqual(result["actual_changed_development_aliases"], [observer.DEVELOPMENT_ALIAS])
        self.assertIn(observer.DEVELOPMENT_ALIAS, result["tracked_changed_paths"])
        self.assertEqual(set(self.prep_report["changed_sources"]), {NATIVE, observer.ALIAS_NATIVE_SOURCE})
        self.assertEqual(result["actual_changed_development_artifacts"], [observer.DEVELOPMENT[1]])
        for filename in ("preparation-before-source-pins.json", "preparation-after-source-pins.json",
                         "observed-source-pins.json"):
            value = json.loads((self.output / filename).read_bytes())
            self.assertEqual(len(value), 1912)
            self.assertNotIn(observer.DEVELOPMENT_ALIAS, value)
        replay = self.root / "alias-replay"
        subprocess.run(["/usr/bin/git", "clone", "--no-hardlinks", "-q", str(self.source), str(replay)],
                       check=True)
        for item in result["files"]:
            target = replay / item["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((self.output / item["member"]).read_bytes())
            target.chmod(item["mode"])
        self.assertEqual({name: pin((replay / name).read_bytes()) for name in self.after}, self.after)
        self.assertEqual((replay / observer.DEVELOPMENT_ALIAS).read_bytes(), raw)
        self.assertEqual((replay / observer.ALIAS_NATIVE_SOURCE).read_bytes(), raw)

    def test_development_alias_mismatch_or_symlink_is_refused(self):
        self.ready()
        alias = self.source / observer.DEVELOPMENT_ALIAS
        alias.write_bytes(b"unmatched development policy\n")
        with self.assertRaisesRegex(ValueError, "alias differs from native"):
            self.capture()
        alias.unlink()
        alias.symlink_to(self.source / observer.ALIAS_NATIVE_SOURCE)
        with self.assertRaisesRegex(ValueError, "regular file"):
            self.capture()
        self.assertFalse(self.output.exists())

    def test_unreviewed_tracked_change_cannot_be_silently_omitted(self):
        self.ready()
        (self.source / "outside-author-output.txt").write_bytes(b"changed outside reviewed author outputs\n")
        self.assertEqual(self.actual_pins(), self.after)
        with self.assertRaisesRegex(ValueError, "unreviewed tracked source change"):
            self.capture()
        self.assertFalse(self.output.exists())

    def test_mode_only_native_change_is_preserved_separately_from_content_delta(self):
        self.ready(native_change=False)
        (self.source / NATIVE).chmod(0o755)
        result = self.capture()
        row = next(row for row in result["files"] if row["path"] == NATIVE)
        self.assertFalse(row["changed"])
        self.assertTrue(row["mode_changed"])
        self.assertEqual(row["git_mode"], "100755")
        self.assertEqual(result["actual_changed_sources"], [])
        self.assertEqual(result["mode_changed_sources"], [NATIVE])

    def test_missing_before_is_explicit_not_started_without_a_complete_snapshot(self):
        (self.preparation / "before-source-pins.json").unlink()
        result = self.capture()
        self.assertEqual(result["status"], "not_started")
        self.assertFalse(result["complete_preparation_snapshot"])
        self.assertEqual(result["files"], [])
        self.assertIsNone(result["receipts"]["before-source-pins.json"])

    def test_interrupted_preparation_retains_partial_real_bytes_without_complete_claim(self):
        (self.source / NATIVE).write_bytes(b"real partial authored source\n")
        result = self.capture()
        self.assertEqual(result["status"], "partial")
        self.assertFalse(result["complete_preparation_snapshot"])
        self.assertEqual(result["missing_paths"], [observer.DEVELOPMENT[1]])
        row = next(row for row in result["files"] if row["path"] == NATIVE)
        self.assertEqual((self.output / row["member"]).read_bytes(), b"real partial authored source\n")

    def test_receipt_cannot_expand_the_known_domain_or_supply_another_host_source(self):
        self.ready()
        for invalid in ("/etc/passwd", "../outside", "examples/unreviewed-product"):
            with self.subTest(path=invalid):
                bad = dict(self.before_pins)
                del bad[NATIVE]
                bad[invalid] = self.before_pins[NATIVE]
                (self.preparation / "before-source-pins.json").write_bytes(encoded(bad))
                with self.assertRaisesRegex(ValueError, "fixed author output domain"):
                    self.capture()
                self.assertFalse(self.output.exists())
        self.save_before()
        self.prep_report["source"] = "/etc"
        self.save_preparation()
        with self.assertRaisesRegex(ValueError, "different source"):
            self.capture()

    def test_actual_file_and_directory_symlinks_are_refused(self):
        self.ready()
        path = self.source / NATIVE
        raw = path.read_bytes()
        outside = self.root / "outside"
        outside.write_bytes(raw)
        path.unlink()
        path.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "regular file"):
            self.capture()
        path.unlink()
        path.write_bytes(raw)
        path.chmod(0o755)
        directory = self.source / "examples"
        moved = self.root / "moved-examples"
        directory.rename(moved)
        directory.symlink_to(moved, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "not a directory"):
            self.capture()
        self.assertFalse(self.output.exists())

    def test_file_replacement_after_first_read_is_refused(self):
        self.ready()
        original = observer.SourceTree.read
        changed = False
        def mutate_after_read(reader, name, maximum=observer.MAXIMUM_SOURCE_BYTES):
            nonlocal changed
            value = original(reader, name, maximum)
            if reader.source == self.source and name == NATIVE and not changed:
                changed = True
                (self.source / name).write_bytes(b"different after first descriptor capture\n")
            return value
        with patch.object(observer.SourceTree, "read", mutate_after_read):
            with self.assertRaisesRegex(ValueError, "changed during preparation-product capture"):
                self.capture()
        self.assertTrue(changed)
        self.assertFalse(self.output.exists())

    def test_receipt_replacement_during_product_read_is_refused(self):
        self.ready()
        original = observer.SourceTree.read
        changed = False
        def mutate_receipt(reader, name, maximum=observer.MAXIMUM_SOURCE_BYTES):
            nonlocal changed
            value = original(reader, name, maximum)
            if reader.source == self.source and name == NATIVE and not changed:
                changed = True
                receipt = self.preparation / "after-source-pins.json"
                receipt.write_bytes(receipt.read_bytes() + b" ")
            return value
        with patch.object(observer.SourceTree, "read", mutate_receipt):
            with self.assertRaisesRegex(ValueError, "input receipt changed"):
                self.capture()
        self.assertFalse(self.output.exists())

    def test_stale_after_pins_and_undeclared_delta_cannot_claim_complete_products(self):
        self.ready()
        (self.source / NATIVE).write_bytes(b"later bytes outside the preparation snapshot\n")
        with self.assertRaisesRegex(ValueError, "differ from after-source pins"):
            self.capture()
        (self.source / NATIVE).write_bytes(b"actual newly authored source\n")
        self.prep_report["changed_sources"] = []
        self.save_preparation()
        with self.assertRaisesRegex(ValueError, "declared changed paths differ"):
            self.capture()

    def test_synchronized_false_before_records_cannot_hide_actual_git_content_change(self):
        self.ready()
        self.before_pins[NATIVE] = self.after[NATIVE]
        self.save_before()
        row = next(row for row in self.input_report["files"] if row["path"] == NATIVE)
        original_blob = row["git_blob"]
        row.update(self.after[NATIVE])
        self.write_inputs()
        self.assertEqual(row["git_blob"], original_blob)
        self.prep_report["changed_sources"] = []
        self.save_preparation()
        with self.assertRaisesRegex(ValueError, "contradicts immutable Git content change"):
            self.capture()
        self.assertFalse(self.output.exists())

    def test_wrong_base_and_output_inside_source_are_refused(self):
        self.ready()
        with self.assertRaisesRegex(ValueError, "different Git head"):
            observer.capture(self.source, self.preparation, self.source_input, "0" * 40, self.output)
        with self.assertRaisesRegex(ValueError, "outside source"):
            observer.capture(self.source, self.preparation, self.source_input, self.head, self.source / "products")


class PreparationProductWorkflowTests(unittest.TestCase):
    def test_both_workflows_keep_the_gate_and_always_capture_before_successors(self):
        from tools import hia_c2_source_history as history
        for name, successor in (
                (history.NORMAL_WORKFLOW, "Preserve complete Page predecessor and current source controls"),
                (history.COLD_WORKFLOW, "Execute the original seven-stage construction and 180 plus 3 gate")):
            with self.subTest(workflow=name):
                raw = (ROOT / name).read_bytes()
                prior = history.workflow_predecessor(name, raw)
                names = lambda value: [line for line in value.splitlines()
                                       if line.startswith(b"      - name:")]
                original_names = names(prior)
                prepare_name = b"      - name: Prepare and read back the complete current source authority"
                self.assertEqual(original_names.count(prepare_name), 1)
                position = original_names.index(prepare_name) + 1
                capture_name = b"      - name: Preserve actual preparation products for independent freezing"
                self.assertNotIn(capture_name, original_names)
                comparison = (history.normal_dependencies_predecessor(raw)
                              if name == history.NORMAL_WORKFLOW else raw)
                self.assertEqual(names(comparison), original_names[:position] + [capture_name]
                                 + original_names[position:])
                text = raw.decode()
                start = text.index("      - name: Preserve actual preparation products for independent freezing")
                finish = text.index("      - name: " + successor, start)
                step = text[start:finish]
                self.assertEqual(text.count("        id: preparation_products\n"), 1)
                gate = text[text.index("      - name: Prepare and read back"):start]
                self.assertIn("not prep['changed_sources']", gate)
                self.assertIn("assert not prep['changed_development_artifacts']", gate)
                self.assertIn("assert not subprocess.check_output", gate)
                self.assertIn("if: always()", step)
                self.assertIn("tools/capture_hia_native_preparation_products.py", step)
                self.assertIn('--source "$GITHUB_WORKSPACE"', step)
                self.assertIn('--expected-head "$HIA_EXPECTED_HEAD"', step)
                self.assertIn('--output "$HIA_DERIVATION/preparation-products"', step)
                self.assertEqual(text.count("tests.test_hia_native_preparation_products"), 1)
        from tools.hia_selfhost_contract import SOURCE_FILES
        for name in ("tools/capture_hia_native_preparation_products.py", "tests/test_hia_native_preparation_products.py"):
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertIn(("      - '" + name + "'\n").encode(), (ROOT / history.NORMAL_WORKFLOW).read_bytes())


if __name__ == "__main__":
    unittest.main()

