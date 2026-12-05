"""Neutral current-parent boundaries; no real parent or Runtime is executed."""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
import io
import os
from pathlib import Path
import tarfile
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_maintenance_current_parent as module


def interval():
    start = time.monotonic_ns()
    return {"origin_ns": start, "deadline_ns": start + 180_000_000_000,
            "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip()}


def write(path, raw, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    path.chmod(mode)
    return path


class NeutralParentBoundaries(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="hia-current-parent-neutral-")
        self.root = Path(self.directory.name)
        self.runtime = self.root / "runtime"
        self.frontend = self.root / "frontend"
        self.hepta = self.runtime / "actual-admitted-hepta"
        self.campaign = self.root / "campaign"
        for folder in (self.runtime, self.frontend, self.hepta, self.campaign):
            folder.mkdir(parents=True, exist_ok=True)
        self.raw = b"selected neutral bytes\n"
        self.selected = write(self.runtime / "tests/selected.py", self.raw, 0o644)
        self.inventory = {"tests/selected.py": module.pin(self.raw)}
        self.audit = module.ScopedPhysical(self.runtime, (self.frontend, self.hepta),
                                          self.campaign, self.inventory, interval())

    def tearDown(self):
        self.directory.cleanup()

    def test_selected_file_is_read_whole_and_terminal_mutation_is_rejected(self):
        self.assertEqual(self.audit.read(self.selected), self.raw)
        write(self.selected, b"different neutral bytes\n", 0o644)
        with self.assertRaises(ValueError):
            self.audit.terminal()

    def test_unselected_runtime_file_is_rejected_before_any_open(self):
        path = write(self.runtime / "tests/unselected.py", b"must not read\n", 0o644)
        with patch.object(module.primitives.PhysicalInputs, "read", side_effect=AssertionError("opened")):
            with self.assertRaisesRegex(ValueError, "outside the captured"):
                self.audit.read(path)

    def test_runtime_directory_traversal_is_rejected_before_listdir(self):
        with patch.object(module.primitives.PhysicalInputs, "names", side_effect=AssertionError("listed")):
            with self.assertRaisesRegex(ValueError, "directory traversal"):
                self.audit.names(self.runtime)

    def test_exact_nested_admitted_hepta_domain_remains_readable(self):
        path = write(self.hepta / "tools/neutral.py", b"hepta bytes\n", 0o644)
        self.assertEqual(self.audit.read(path), b"hepta bytes\n")
        self.assertEqual(self.audit.names(self.hepta / "tools"), {"neutral.py"})

    def test_unadmitted_runtime_sibling_is_not_hepta(self):
        path = write(self.runtime / "another-hepta/tools/neutral.py", b"no exception\n", 0o644)
        with self.assertRaisesRegex(ValueError, "outside the captured"):
            self.audit.read(path)

    def test_selected_symlink_is_refused_without_following_target(self):
        self.selected.unlink()
        target = write(self.root / "outside", self.raw, 0o644)
        self.selected.symlink_to(target)
        with self.assertRaises(OSError):
            self.audit.read(self.selected)

    def test_original_deadline_cannot_be_renewed_for_readback(self):
        self.audit.interval["origin_ns"] -= 181_000_000_000
        self.audit.interval["deadline_ns"] -= 181_000_000_000
        with patch.object(module.primitives.PhysicalInputs, "read", side_effect=AssertionError("opened")):
            with self.assertRaisesRegex(ValueError, "expired"):
                self.audit.read(self.selected)

    def outer(self):
        identities = {"runtime": {"commit": "a" * 40, "tree": "b" * 40},
                      "hepta": {"commit": "c" * 40, "tree": "d" * 40}}
        scope = {"schema": "scope-neutral", "whole_runtime_physical_inventory": False}
        value = {"schema": "hepta.runtime.current-rust-native-campaign.v1", "status": "PASS",
            "cleanup_errors": [], "sources": deepcopy(identities), "runtime_source_scope": deepcopy(scope),
            "checks": {name: True for name in (
                "complete_same_source_private_rust_release_admitted", "native_complete_consumer_passed",
                "rust_complete_consumer_passed", "terminal_declared_source_scopes_parent_and_release_unchanged")},
            "claims": {"same_source_installed_rust_native_mcp_recovery": True,
                "real_fresh_agent": False, "final_loaded_candidate_bytes_proved": False,
                "general_runtime_host_replacement": False, "NDU_advantage_qualified": False,
                "historical_F_D_qualified": False, "production_activated": False},
            "private_rust_release": {"source_commit": "a" * 40, "source_tree": "b" * 40,
                "archive": {"bytes": 12, "sha256": "e" * 64},
                "manifest": {"bytes": 6, "sha256": "f" * 64}}}
        return value, identities, scope

    def test_outer_shape_acceptance_does_not_construct_parent_capability(self):
        value, identities, scope = self.outer()
        self.assertEqual(module.validate_outer(value, identities, scope),
            ({"bytes": 12, "sha256": "e" * 64}, {"bytes": 6, "sha256": "f" * 64}))
        self.assertNotIsInstance(value, module.CurrentParentAdmission)
        with self.assertRaisesRegex(ValueError, "complete original current parent"):
            module.CurrentParentAdmission(None, {}, [], {})

    def test_outer_unknown_failed_missing_checks_and_numeric_true_refused(self):
        for variation in ("UNKNOWN", "FAILED", "missing", "numeric"):
            with self.subTest(variation=variation):
                value, identities, scope = self.outer()
                if variation == "missing":
                    value["checks"].pop("native_complete_consumer_passed")
                elif variation == "numeric":
                    value["checks"]["native_complete_consumer_passed"] = 1
                else:
                    value["status"] = variation
                with self.assertRaises(ValueError):
                    module.validate_outer(value, identities, scope)

    def test_outer_scope_and_false_claim_numeric_substitution_refused(self):
        for variation in ("scope", "claim", "source", "release"):
            with self.subTest(variation=variation):
                value, identities, scope = self.outer()
                if variation == "scope": value["runtime_source_scope"]["whole_runtime_physical_inventory"] = 0
                if variation == "claim": value["claims"]["real_fresh_agent"] = 0
                if variation == "source": value["sources"]["runtime"]["tree"] = "0" * 40
                if variation == "release": value["private_rust_release"]["archive"]["bytes"] = True
                with self.assertRaises(ValueError):
                    module.validate_outer(value, identities, scope)

    def test_declared_source_scope_requires_actual_complete_original_bytes(self):
        scope = {"scope": "selected", "whole_runtime_physical_inventory": False}
        inventory = {"tools/neutral.py": {"bytes": 4, "sha256": "a" * 64}}
        raw = module.encoded({"runtime_selected_scope": scope, "hepta_complete_inventory": inventory}) + b"\n"
        path = write(self.campaign / "declared-source-scopes.json", raw)
        report = {"declared_source_scopes": module.pin(raw)}
        self.assertEqual(module.declared_sources(self.campaign, report, scope, inventory, self.audit), module.pin(raw))
        write(path, raw.replace(b'"bytes":4', b'"bytes":5'))
        with self.assertRaises(ValueError):
            module.declared_sources(self.campaign, report, scope, inventory, self.audit)

    @staticmethod
    def archive(files, manifest, variant=None):
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode="w:gz") as archive:
            for name in ("hepta-runtime", "hepta-runtime/bin"):
                row = tarfile.TarInfo(name); row.type = tarfile.DIRTYPE; row.mode = 0o755
                archive.addfile(row)
            rows = [("hepta-runtime/manifest.json", manifest, 0o644)]
            rows += [("hepta-runtime/" + name, raw, 0o755) for name, raw in files.items()]
            if variant == "missing": rows.pop()
            if variant == "extra": rows.append(("hepta-runtime/extra", b"extra", 0o644))
            if variant == "duplicate": rows.append(rows[-1])
            for name, raw, mode in rows:
                row = tarfile.TarInfo(name); row.mode = mode; row.size = len(raw)
                if variant == "mode" and name.endswith("neutral"): row.mode = 0o644
                if variant == "bytes" and name.endswith("neutral"): raw = b"bad data"
                if variant == "symlink" and name.endswith("neutral"):
                    row.type = tarfile.SYMTYPE; row.linkname = "/tmp/forbidden"; row.size = 0
                    archive.addfile(row)
                else:
                    archive.addfile(row, io.BytesIO(raw))
        return output.getvalue()

    def test_complete_release_archive_read_has_no_extraction(self):
        payload = {"bin/neutral": b"old data"}; manifest = b"neutral manifest\n"
        files = {name: {**module.pin(raw), "mode": "0755"} for name, raw in payload.items()}
        reader = SimpleNamespace(archive_name=lambda name: name)
        raw = self.archive(payload, manifest)
        actual = module.release_archive(raw, manifest, files, reader)
        self.assertEqual(actual["complete_regular_members"], 2)
        self.assertIs(actual["extracted_by_reader"], False)

    def test_release_missing_extra_duplicate_mode_link_and_changed_bytes_refused(self):
        payload = {"bin/neutral": b"old data"}; manifest = b"neutral manifest\n"
        files = {name: {**module.pin(raw), "mode": "0755"} for name, raw in payload.items()}
        for variation in ("missing", "extra", "duplicate", "mode", "symlink", "bytes"):
            with self.subTest(variation=variation):
                with self.assertRaises(ValueError):
                    module.release_archive(self.archive(payload, manifest, variation), manifest, files,
                                           SimpleNamespace(archive_name=lambda name: name))

    def test_original_command_full_source_arguments_and_streams(self):
        expected_tail = [self.runtime / "tests/selected.py", "--output", self.campaign / "child"]
        row = {"argv": ["/usr/bin/python3", "-I", "-B", *map(str, expected_tail)],
               "timeout_seconds": 60, "automatic_retry": False, "timed_out": False,
               "pid": 1234, "exit_code": 0, "elapsed_ns": 250000,
               "stdout": module.pin(b"closed\n"), "stderr": module.pin(b"")}
        write(self.campaign / "child.command.json", module.encoded(row))
        write(self.campaign / "child.stdout", b"closed\n")
        write(self.campaign / "child.stderr", b"")
        result = module.command_receipts(self.campaign, [row], [("child", expected_tail, 60)], self.audit)
        self.assertEqual(result[0]["exit_code"], 0)
        changed = deepcopy(row); changed["argv"][3] = "/different/tests/selected.py"
        with self.assertRaisesRegex(ValueError, "source-bound child"):
            module.command_receipts(self.campaign, [changed], [("child", expected_tail, 60)], self.audit)

    def test_cleanup_consumes_one_absolute_end(self):
        with patch.object(module.time, "monotonic_ns", side_effect=(101, 102, 104)):
            self.assertEqual(module.cleanup_remaining(103), 2e-9)
            self.assertEqual(module.cleanup_remaining(103), 1e-9)
            with self.assertRaises(TimeoutError):
                module.cleanup_remaining(103)

    def test_no_legacy_parent_dispatch_or_runtime_source_inventory_call_exists(self):
        raw = Path(module.__file__).read_bytes()
        tree = ast.parse(raw)
        forbidden = {"admit_parent", "_lifecycle_images", "_observe"}
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute): continue
            if isinstance(node.func.value, ast.Name) and node.func.value.id == "primitives":
                self.assertNotIn(node.func.attr, forbidden)
                self.assertNotEqual(node.func.attr, "_read_parent")
            if node.func.attr in ("source_inventory", "source_import_inventory", "import_source_inventory", "source_identity"):
                self.assertFalse(node.args and isinstance(node.args[0], ast.Name) and node.args[0].id == "runtime")

    def test_fixed_reader_bootstrap_does_not_run_legacy_entry(self):
        tree = ast.parse(module.BOOTSTRAP)
        invoked = [node.func.attr for node in ast.walk(tree)
                   if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
        self.assertEqual(invoked.count("_read_parent"), 1)
        self.assertNotIn("admit_parent", invoked)
        self.assertIn("sys.modules[names[-1]]._read_parent", module.BOOTSTRAP)
        self.assertEqual(module.BOOTSTRAP_SOURCES[-1], module.SELF)

    def test_unregistered_source_or_original_clock_rejected_before_process(self):
        with patch.object(module.subprocess, "Popen", side_effect=AssertionError("new process")):
            with self.assertRaises(ValueError):
                module.admit_current_parent(runtime_source=self.runtime, frontend_source=self.frontend,
                    hepta_source=self.hepta, campaign=self.campaign, source_selection_raw=b"{}",
                    source_selection_sha256=sha256(b"{}").hexdigest(), outer_sha256="a"*64,
                    release_archive_reference={}, owner_interval=interval())


if __name__ == "__main__":
    unittest.main()
