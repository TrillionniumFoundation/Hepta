"""Neutral fixed-file controls, without actual Runtime or parent qualification."""
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import time
import unittest
from unittest.mock import patch

from tools import hia_maintenance_current_sources as source
from tools import hia_maintenance_current_parent as parent


def interval():
    start = time.monotonic_ns() - 1_000_000
    return {"origin_ns": start, "deadline_ns": start + 180_000_000_000,
            "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip()}


class LifecycleSourceControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-lifecycle-fixed-source-control-")
        self.root = Path(self.temporary.name)
        self.runtime = self.root / "runtime"
        self.path = self.runtime / source.LIFECYCLE_SOURCE_PATH
        self.path.parent.mkdir(parents=True)
        self.raw = b"// neutral source bytes, never compiled or executed\n"
        self.path.write_bytes(self.raw)
        self.path.chmod(0o644)
        self.leaf = {"kind": "blob", "mode": "100644", "blob": source.pin(self.raw)["git_blob"]}
        self.interval = interval()

    def tearDown(self):
        self.temporary.cleanup()

    def read(self):
        return source._lifecycle_source_bytes(self.runtime, self.leaf, self.interval)

    def test_complete_fixed_file_has_full_git_bytes_and_physical_identity(self):
        with patch("builtins.compile", side_effect=AssertionError("no source execution")):
            raw, record = self.read()
        self.assertEqual(raw, self.raw)
        self.assertEqual(record["relative_path"], source.LIFECYCLE_SOURCE_PATH)
        self.assertEqual(record["git_blob"], self.leaf["blob"])
        self.assertEqual(record["physical"][6], len(self.raw))
        self.assertEqual(record["mode"], 0o644)

    def test_nonordinary_or_incomplete_git_leaf_refused_before_open(self):
        for key, value in (("kind", "commit"), ("mode", "100755"), ("blob", "0" * 40),
                           ("blob", True), ("unexpected", "value")):
            leaf = {**self.leaf, key: value}
            with self.subTest(key=key, value=value), patch.object(source, "_parent") as opened:
                with self.assertRaises(ValueError):
                    source._lifecycle_source_bytes(self.runtime, leaf, self.interval)
                opened.assert_not_called()

    def test_same_extent_changed_byte_fails_complete_git_blob(self):
        self.path.write_bytes(self.raw[:-1] + b"!")
        with self.assertRaisesRegex(ValueError, "Git bytes"):
            self.read()

    def test_symlink_file_and_parent_are_not_followed(self):
        original = self.root / "original"
        self.path.rename(original)
        self.path.symlink_to(original)
        with self.assertRaises(OSError):
            self.read()
        self.path.unlink()
        original.rename(self.path)
        previous = self.root / "previous-directory"
        self.path.parent.rename(previous)
        self.path.parent.symlink_to(previous, target_is_directory=True)
        with self.assertRaises(OSError):
            self.read()

    def test_link_mode_empty_and_original_four_mib_bound(self):
        os.link(self.path, self.root / "same-inode")
        with self.assertRaises(ValueError): self.read()
        (self.root / "same-inode").unlink()
        self.path.chmod(0o600)
        with self.assertRaises(ValueError): self.read()
        self.path.chmod(0o644)
        for size in (0, source.LIFECYCLE_SOURCE_LIMIT + 1):
            with self.subTest(size=size):
                with self.path.open("wb") as stream:
                    stream.truncate(size)
                with self.assertRaises(ValueError): self.read()

    def test_same_bytes_file_replacement_during_read_is_refused(self):
        original = source.os.read
        fired = False
        def read(descriptor, count):
            nonlocal fired
            raw = original(descriptor, count)
            if not fired:
                fired = True
                replacement = self.root / "replacement"
                replacement.write_bytes(self.raw)
                replacement.chmod(0o644)
                os.replace(replacement, self.path)
            return raw
        with patch.object(source.os, "read", read), self.assertRaises(ValueError):
            self.read()
        self.assertTrue(fired)

    def test_same_bytes_parent_replacement_during_read_is_refused(self):
        original = source.os.read
        fired = False
        def read(descriptor, count):
            nonlocal fired
            raw = original(descriptor, count)
            if not fired:
                fired = True
                self.path.parent.rename(self.root / "old-directory")
                self.path.parent.mkdir()
                self.path.write_bytes(self.raw)
                self.path.chmod(0o644)
            return raw
        with patch.object(source.os, "read", read), self.assertRaises(ValueError):
            self.read()

    def test_expired_original_clock_refuses_before_any_file_open(self):
        self.interval["origin_ns"] -= 181_000_000_000
        self.interval["deadline_ns"] -= 181_000_000_000
        with patch.object(source, "_parent") as opened, self.assertRaises(ValueError):
            self.read()
        opened.assert_not_called()

    def setup_capture(self):
        registered = {"runtime": {"commit": "1" * 40, "tree": "2" * 40},
                      "frontend": {"commit": "3" * 40, "tree": "4" * 40},
                      "distribution": {"commit": "5" * 40, "tree": "6" * 40}}
        selected_name = "tests/neutral.py"
        selected_path = self.runtime / selected_name
        selected_path.parent.mkdir(exist_ok=True)
        selected_raw = b"# neutral selected source; not executed\n"
        selected_path.write_bytes(selected_raw)
        selected_path.chmod(0o644)
        selected = {selected_name: source.pin(selected_raw)}
        directories = {".": source.stamp(self.runtime.stat())[:5],
                       "tests": source.stamp(selected_path.parent.stat())[:5]}
        scope_binding = {"schema": source.SCOPE_SCHEMA, "profile": source.SCOPE_PROFILE,
                         "physical_scope": "selected_execution_and_release_inputs_only",
                         "whole_runtime_physical_inventory": False,
                         "files": {selected_name: {**source.pin(selected_raw),
                                                  "physical": source.stamp(selected_path.lstat())}},
                         "directories": deepcopy(directories)}
        scope = SimpleNamespace(identity=registered["runtime"], inventory=selected,
            verify=lambda: deepcopy(scope_binding), admit_hepta=lambda root, commit: {"commit": commit})
        metadata = (deepcopy(registered["runtime"]), {source.LIFECYCLE_SOURCE_PATH: deepcopy(self.leaf)},
                    {"bytes": 1, "sha256": "9" * 64})
        def selected_parent(root, name, expected_directories):
            self.assertEqual(root, self.runtime)
            self.assertEqual(name, selected_name)
            self.assertEqual(expected_directories, directories)
            self.assertEqual(source.stamp(root.stat())[:5], directories["."])
            self.assertEqual(source.stamp(selected_path.parent.stat())[:5], directories["tests"])
            return [os.open(selected_path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)]
        module = SimpleNamespace(metadata=lambda *_: deepcopy(metadata),
                                 source_root_boundary=lambda *_: {"scope": "neutral-control"},
                                 SELECTED_PATHS=(selected_name,), _parent=selected_parent)
        roots = {"runtime": self.runtime, "frontend": self.root / "F", "distribution": self.root / "D"}
        bootstrap = {"scope": "neutral-control"}
        return registered, scope_binding, selected, scope, metadata, module, roots, bootstrap

    def capture(self, fields):
        registered, _, _, scope, _, module, roots, bootstrap = fields
        with patch.object(source, "_bootstrap_bytes", return_value=(b"neutral", bootstrap)), \
                patch.object(source, "_source_identity", side_effect=lambda root, expected, limit: expected):
            return source._capture_binding(module, scope, roots, registered, bootstrap, self.interval)

    def test_supplement_is_separate_and_selected_scope_is_unchanged(self):
        fields = self.setup_capture()
        captured = self.capture(fields)
        self.assertEqual(captured["runtime_scope"], fields[1])
        self.assertEqual(fields[3].inventory, fields[2])
        supplement = captured["lifecycle_source"]
        self.assertEqual(supplement["runtime"], fields[0]["runtime"])
        self.assertEqual(supplement["git_leaf"], self.leaf)
        self.assertIs(supplement["covered_by_selected_runtime_scope"], False)
        self.assertIs(supplement["source_executed_by_this_reader"], False)
        self.assertIs(captured["parent_qualified"], False)

    def test_git_head_tree_or_leaf_change_at_terminal_is_refused(self):
        for part in ("head", "tree", "leaf"):
            with self.subTest(part=part):
                fields = self.setup_capture()
                before = deepcopy(fields[4]); after = deepcopy(before)
                if part == "head": after[0]["commit"] = "a" * 40
                if part == "tree": after[0]["tree"] = "b" * 40
                if part == "leaf": after[1][source.LIFECYCLE_SOURCE_PATH]["blob"] = "c" * 40
                with patch.object(fields[5], "metadata", side_effect=(before, after)):
                    with self.assertRaisesRegex(ValueError, "HEAD/tree"):
                        self.capture(fields)

    def test_early_source_change_is_caught_by_final_full_read(self):
        fields = self.setup_capture()
        calls = 0
        def metadata(*_):
            nonlocal calls
            calls += 1
            if calls == 2:
                self.path.write_bytes(self.raw[:-1] + b"!")
            return deepcopy(fields[4])
        with patch.object(fields[5], "metadata", metadata), self.assertRaises(ValueError):
            self.capture(fields)

    def test_selected_scope_cannot_silently_absorb_supplement(self):
        fields = self.setup_capture()
        fields[3].inventory[source.LIFECYCLE_SOURCE_PATH] = {"bytes": len(self.raw)}
        with self.assertRaisesRegex(ValueError, "outside the selected"):
            self.capture(fields)

    def test_source_capability_failure_is_sticky_and_inventory_is_a_copy(self):
        fields = self.setup_capture()
        binding = self.capture(fields)
        captured = source.CurrentParentSources(source._SEAL, fields[5], fields[3], fields[6],
            fields[0], fields[7], self.interval, binding)
        external = captured.runtime_inventory
        external["tests/neutral.py"]["bytes"] = 999
        self.assertEqual(captured.runtime_inventory, fields[2])
        self.path.write_bytes(self.raw[:-1] + b"!")
        with patch.object(captured, "check_files", return_value=binding) as checked:
            with self.assertRaises(ValueError): captured.lifecycle_source_bytes()
        self.assertEqual(checked.call_count, 1)
        with self.assertRaises(ValueError): _ = captured.runtime_inventory
        with self.assertRaises(ValueError): _ = captured.binding

    def test_general_runtime_read_still_rejects_the_supplement(self):
        audit = parent.ScopedPhysical(self.runtime, (self.root / "F", self.root / "D"),
            self.root / "campaign", {"tests/neutral.py": {"bytes": 1, "sha256": "8" * 64}}, self.interval)
        with patch.object(parent.primitives.PhysicalInputs, "read", side_effect=AssertionError("opened")):
            with self.assertRaisesRegex(ValueError, "outside the captured"):
                audit.read(self.path)

    def test_actual_lifecycle_function_uses_only_the_fixed_read_for_jobs(self):
        identities = {"runtime": {"commit": "1" * 40, "tree": "2" * 40}}
        scope = {"physical_scope": "neutral-control"}
        installed = {"roles": {"neutral": {"sha256": "3" * 64}}}
        parent_pin = {"bytes": 8, "sha256": "4" * 64}
        checks = {key: True for key in (
            "same_source_parent_package_compiler_cold_and_installation_read_back",
            "original_full_launch_producer_with_installed_images",
            "original_full_cancel_producer_with_installed_images",
            "rpc_cancellation_preserves_published_job_then_exact_artifact_completion",
            "installed_native_cancel_requires_original_terminal_and_witness",
            "crash_restart_reuses_original_live_job_and_completed_response",
            "final_original_jobs_sources_and_installed_bytes_read_back")}
        value = {"schema": "hepta.runtime.current-native-published-job-lifecycle.v1", "status": "PASS",
            "runtime_source_scope": scope, "cleanup_errors": [], "sources": identities,
            "parent": parent_pin, "installed_binding": installed, "checks": checks,
            "claims": {key: True for key in ("actual_public_rpc_cancellation_after_publication",
                "actual_installed_native_durable_cancellation", "actual_public_same_key_crash_recovery")},
            "watched_complete_inputs": {str(self.path): {"pin": parent.pin(self.raw), "mode": 0o644}}}
        observed = []
        def read(path, *_):
            self.assertNotEqual(Path(path), self.path)
            return parent.encoded({"rows": [{"name": "neutral"}]}) if Path(path).name == "corpus.json" else b"{}"
        def qualifier(*args):
            self.assertEqual(args[-1], sha256(self.raw).hexdigest())
            observed.append(args[-1])
            return True
        lifecycle = SimpleNamespace(LAUNCH_CORPUS="corpus.json", validate_launch_report=qualifier,
                                     validate_cancel_report=qualifier)
        audit = SimpleNamespace(read=read, expected=lambda *_args, **_kwargs: self.fail("unexpected general read"))
        prelude = SimpleNamespace(lifecycle_source_bytes=lambda: self.read()[0])
        parent.lifecycle_images(self.root / "campaign", self.root / "D", self.runtime, value,
            parent_pin, installed, lifecycle, audit, identities, scope, prelude)
        self.assertEqual(len(observed), 2)
        for variation in ("missing", "changed", "numeric-mode"):
            changed = deepcopy(value)
            if variation == "missing": changed["watched_complete_inputs"] = {"unrelated": {}}
            if variation == "changed": changed["watched_complete_inputs"][str(self.path)]["pin"]["sha256"] = "a" * 64
            if variation == "numeric-mode": changed["watched_complete_inputs"][str(self.path)]["mode"] = float(0o644)
            with self.subTest(variation=variation), self.assertRaises(ValueError):
                parent.lifecycle_images(self.root / "campaign", self.root / "D", self.runtime, changed,
                    parent_pin, installed, lifecycle, audit, identities, scope, prelude)

    def test_last_metadata_equal_byte_replacement_cannot_return_old_selected_scope(self):
        fields = self.setup_capture()
        calls = 0
        selected = self.runtime / "tests/neutral.py"
        original_raw = selected.read_bytes()
        original_physical = source.stamp(selected.lstat())
        def metadata(*_):
            nonlocal calls
            calls += 1
            if calls == 2:
                selected.rename(self.root / "earlier-selected-inode")
                selected.write_bytes(original_raw)
                selected.chmod(0o644)
                self.assertNotEqual(source.stamp(selected.lstat()), original_physical)
            return deepcopy(fields[4])
        with patch.object(fields[5], "metadata", metadata), self.assertRaisesRegex(ValueError, "selected Runtime"):
            self.capture(fields)
        self.assertEqual(calls, 2)
        self.assertEqual(selected.read_bytes(), original_raw)

    def test_final_selected_and_supplemental_domains_seal_without_parent_grant(self):
        fields = self.setup_capture()
        result = self.capture(fields)
        self.assertEqual(result["runtime_scope"], fields[1])
        self.assertTrue(result["both_declared_domains_physically_sealed_after_last_metadata"])
        self.assertFalse(result["parent_qualified"])
        self.assertFalse(result["whole_runtime_physical_inventory"])
        self.assertFalse(result["lifecycle_source"]["covered_by_selected_runtime_scope"])



if __name__ == "__main__":
    unittest.main()
