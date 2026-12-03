"""Fixture controls for the read-only parent observer.

No fixture qualifies an installation, native execution, model call or maintenance
cell. These controls exercise complete physical reads, source-before-execution,
the original tools/list wire binding and rejection of a serialized PASS without
its physical parent. The actual 7fb/b0 campaign remains an independent gate.
"""
from __future__ import annotations

import base64
from copy import deepcopy
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import py_compile
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "tools/hia_maintenance_parent.py"
SPEC = importlib.util.spec_from_file_location("_maintenance_parent_control_subject", SOURCE)
parent = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = parent
exec(compile(SOURCE.read_bytes(), str(SOURCE), "exec"), parent.__dict__)


def write(path, raw=b"immutable fixture\n", mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    path.chmod(mode)
    return path


def source_row(raw, mode=0o644):
    return {**parent.pin(raw), "mode": mode,
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


class PhysicalControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-parent-physical-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.path = write(self.root / "code/config.json")

    def capture(self):
        audit = parent.PhysicalInputs((self.root,))
        self.assertEqual(audit.read(self.path, mode=0o600), self.path.read_bytes())
        return audit

    def test_full_reads_are_repeated_and_measured(self):
        audit = self.capture()
        before = deepcopy(audit.binding())
        audit.terminal()
        self.assertEqual(audit.binding(), before)
        self.assertEqual(audit.reads, 2)
        self.assertEqual(audit.read_bytes, 2 * self.path.stat().st_size)

    def test_same_length_content_change_with_restored_mtime_refuses(self):
        audit = self.capture()
        before = self.path.stat()
        self.path.write_bytes(b"changed fixture!!\n")
        os.utime(self.path, ns=(before.st_atime_ns, before.st_mtime_ns))
        with self.assertRaisesRegex(ValueError, "changed"):
            audit.terminal()

    def test_mode_aba_refuses_even_when_original_bytes_and_mode_return(self):
        audit = self.capture()
        self.path.chmod(0o400)
        self.path.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "changed"):
            audit.terminal()

    def test_same_bytes_replacement_is_not_the_original_inode(self):
        audit = self.capture()
        replacement = write(self.path.parent / "replacement", self.path.read_bytes())
        replacement.replace(self.path)
        with self.assertRaisesRegex(ValueError, "changed"):
            audit.terminal()

    def test_fixed_directory_rename_aba_refuses(self):
        audit = self.capture()
        old = self.path.parent
        temporary = self.root / "moved-code"
        old.rename(temporary)
        temporary.rename(old)
        with self.assertRaisesRegex(ValueError, "directory ancestor changed"):
            audit.terminal()

    def test_full_directory_names_are_sealed_and_reopened(self):
        audit = self.capture()
        self.assertEqual(audit.names(self.path.parent), {self.path.name})
        write(self.path.parent / "unreviewed", b"extra")
        with self.assertRaisesRegex(ValueError, "changed"):
            audit.terminal()

    def test_symlink_leaf_parent_and_multiple_links_refuse(self):
        leaf = self.root / "leaf"
        leaf.symlink_to(self.path)
        alias = self.root / "aliased-directory"
        alias.symlink_to(self.path.parent, target_is_directory=True)
        for path in (leaf, alias / self.path.name):
            with self.subTest(path=path):
                with self.assertRaises((OSError, ValueError)):
                    parent.PhysicalInputs((self.root,)).read(path)
        hardlink = self.root / "hardlink"
        os.link(self.path, hardlink)
        with self.assertRaisesRegex(ValueError, "unsafe immutable input"):
            parent.PhysicalInputs((self.root,)).read(self.path)

    def test_unsafe_modes_and_incomplete_expected_bytes_refuse(self):
        self.path.chmod(0o622)
        with self.assertRaisesRegex(ValueError, "unsafe immutable"):
            parent.PhysicalInputs((self.root,)).read(self.path)
        self.path.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "differs"):
            parent.PhysicalInputs((self.root,)).expected(self.path, parent.pin(b"x" * self.path.stat().st_size))
        with self.assertRaisesRegex(ValueError, "complete physical content pin"):
            parent.content({"bytes": True, "sha256": "0" * 64})

    def test_additional_jobs_do_not_change_fixed_code_or_original_receipts(self):
        jobs = self.root / "mutable-owner/jobs"
        original = write(jobs / "original/exit.json", b"original terminal\n")
        audit = parent.PhysicalInputs((self.root,))
        audit.allow_new_jobs(jobs)
        audit.read(self.path)
        audit.read(original)
        before = audit.binding()
        write(jobs / "later/exit.json", b"later terminal\n")
        audit.terminal()
        self.assertEqual(audit.binding(), before)
        self.path.write_bytes(b"x" * self.path.stat().st_size)
        with self.assertRaisesRegex(ValueError, "changed"):
            audit.terminal()

    def test_mutable_exception_cannot_be_added_after_fixed_capture(self):
        audit = self.capture()
        for path in (self.root, self.root.parent, self.path.parent):
            with self.subTest(path=path):
                with self.assertRaisesRegex(ValueError, "declared before"):
                    audit.allow_new_jobs(path)

    def test_real_install_config_ancestry_does_not_capture_sibling_owner_jobs(self):
        private = self.root / "native/acceptance/private"
        config = write(private / "native-installation/runtime-config.json", b"configuration\n")
        controller = write(private / "native-installation/controller/frozen/hia-controller.json", b"manifest\n")
        original = write(private / "owner-state/jobs/original/exit.json", b"terminal\n")
        audit = parent.PhysicalInputs((self.root,))
        audit.read(config); audit.read(controller)
        jobs = private / "owner-state/jobs"
        self.assertNotIn(str(jobs), audit.parents)
        audit.allow_new_jobs(jobs)
        audit.read(original)
        before = audit.binding()
        write(jobs / "new-original/exit.json", b"later terminal\n")
        audit.terminal()
        self.assertEqual(audit.binding(), before)

    def test_mutation_between_descriptor_read_and_named_readback_refuses(self):
        real_read = os.read
        changed = False
        def changing(descriptor, count):
            nonlocal changed
            raw = real_read(descriptor, count)
            if raw and not changed:
                changed = True
                old = self.path.read_bytes()
                self.path.write_bytes(b"x" * len(old))
                self.path.write_bytes(old)
            return raw
        with patch.object(parent.os, "read", side_effect=changing):
            with self.assertRaisesRegex(ValueError, "changed during full read"):
                parent.PhysicalInputs((self.root,)).read(self.path)

    def test_rejected_reads_release_all_open_descriptors(self):
        descriptors = Path("/proc/self/fd")
        before = len(list(descriptors.iterdir()))
        for _ in range(20):
            with self.assertRaises(ValueError):
                parent.PhysicalInputs((self.root,)).read(self.path, maximum=1)
        self.assertEqual(len(list(descriptors.iterdir())), before)


class SourceExecutionControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-parent-source-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.raw = b"VALUE = 'good'\n"
        self.path = write(self.root / "reader.py", self.raw, 0o644)
        self.inventory = {"reader.py": source_row(self.raw)}

    def valid_foreign_cache(self, path):
        good = path.read_bytes()
        evil = good.replace(b"'good'", b"'evil'")
        self.assertEqual(len(evil), len(good))
        moment = 1670000000 * 10**9
        path.write_bytes(evil)
        os.utime(path, ns=(moment, moment))
        cache = Path(py_compile.compile(str(path), doraise=True))
        path.write_bytes(good)
        os.utime(path, ns=(moment, moment))
        raw = cache.read_bytes()
        self.assertEqual(int.from_bytes(raw[8:12], "little"), 1670000000)
        self.assertEqual(int.from_bytes(raw[12:16], "little"), len(good))
        return cache

    def test_complete_git_bytes_are_checked_before_reader_execution(self):
        module_name = "_parent_fixture_exact_reader"
        self.addCleanup(sys.modules.pop, module_name, None)
        module = parent.captured_module(self.root, "reader.py", self.inventory,
            parent.PhysicalInputs((self.root,)), module_name)
        self.assertEqual(module.VALUE, "good")
        self.path.write_bytes(b"VALUE = 'evil'\n")
        with self.assertRaisesRegex(ValueError, "differs"):
            parent.captured_module(self.root, "reader.py", self.inventory,
                parent.PhysicalInputs((self.root,)), "_parent_fixture_refused_reader")
        self.assertNotIn("_parent_fixture_refused_reader", sys.modules)

    def test_valid_timestamp_pyc_is_real_but_captured_reader_ignores_it(self):
        self.valid_foreign_cache(self.path)
        code = ("import importlib.util,sys; "
                "s=importlib.util.spec_from_file_location('probe',sys.argv[1]); "
                "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print(m.VALUE)")
        observed = subprocess.check_output([sys.executable, "-I", "-B", "-c", code, str(self.path)], timeout=10)
        self.assertEqual(observed, b"evil\n")
        name = "_parent_fixture_captured_pyc"
        self.addCleanup(sys.modules.pop, name, None)
        module = parent.captured_module(self.root, "reader.py", self.inventory,
            parent.PhysicalInputs((self.root,)), name)
        self.assertEqual(module.VALUE, "good")

    def test_foreign_loaded_module_is_not_reused(self):
        name = "_parent_fixture_preexisting"
        sys.modules[name] = object()
        self.addCleanup(sys.modules.pop, name, None)
        with self.assertRaisesRegex(ValueError, "foreign reader module"):
            parent.captured_module(self.root, "reader.py", self.inventory,
                parent.PhysicalInputs((self.root,)), name)

    def test_complete_import_admission_rejects_valid_cache_before_any_reader_exec(self):
        self.valid_foreign_cache(self.path)
        with self.assertRaisesRegex(ValueError, "cache or extension shadow before any reader execution"):
            parent.import_source_inventory(self.root, self.inventory, parent.PhysicalInputs((self.root,)))

    def test_fresh_nested_spec_and_direct_loader_compile_admitted_source(self):
        nested = write(self.root / "nested.py", self.raw, 0o644)
        self.valid_foreign_cache(nested)
        raw = b"""import importlib.util, importlib.machinery
from pathlib import Path
target = str(Path(__file__).with_name('nested.py'))
spec = importlib.util.spec_from_file_location('_nested_spec', target)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
first = module.VALUE
other = {}
exec(importlib.machinery.SourceFileLoader('_direct_loader', target).get_code('_direct_loader'), other)
VALUE = first + ':' + other['VALUE']
"""
        outer = write(self.root / "outer.py", raw, 0o644)
        inventory = {"nested.py": source_row(self.raw), "outer.py": source_row(raw)}
        program = """import importlib.util, json, pathlib, sys
s=importlib.util.spec_from_file_location('_nested_parent_fixture',sys.argv[1])
m=importlib.util.module_from_spec(s);sys.modules[s.name]=m
exec(compile(pathlib.Path(sys.argv[1]).read_bytes(),sys.argv[1],'exec'),m.__dict__)
root=pathlib.Path(sys.argv[2]); inventory=json.loads(sys.argv[3]); audit=m.PhysicalInputs((root,))
with m.CapturedSourceLoaders(((root,inventory),),audit):
    value=m.captured_module(root,'outer.py',inventory,audit,'_nested_fixture_reader')
    print(value.VALUE)
    audit.terminal()
"""
        observed = subprocess.check_output([sys.executable, "-I", "-B", "-c", program,
            str(SOURCE), str(self.root), json.dumps(inventory)], timeout=10)
        self.assertEqual(observed, b"good:good\n")

    def test_direct_sourceless_cache_is_refused_and_loader_methods_restored(self):
        cache = self.valid_foreign_cache(self.path)
        previous = importlib.machinery.SourceFileLoader.get_code
        with parent.CapturedSourceLoaders(((self.root, self.inventory),), parent.PhysicalInputs((self.root,))):
            with self.assertRaisesRegex(ValueError, "sourceless or extension"):
                importlib.machinery.SourcelessFileLoader("_unreviewed_cache", str(cache)).get_code("_unreviewed_cache")
        self.assertIs(importlib.machinery.SourceFileLoader.get_code, previous)

    def test_fresh_namespace_import_uses_full_source_despite_valid_pyc(self):
        path = write(self.root / "tools/sample.py", self.raw, 0o644)
        self.valid_foreign_cache(path)
        program = """import importlib.util, json, pathlib, sys
s = importlib.util.spec_from_file_location('_captured_parent_fixture', sys.argv[1])
m = importlib.util.module_from_spec(s); sys.modules[s.name] = m
exec(compile(pathlib.Path(sys.argv[1]).read_bytes(), sys.argv[1], 'exec'), m.__dict__)
root = pathlib.Path(sys.argv[2]); inventory = json.loads(sys.argv[3])
sys.meta_path.insert(0, m.CapturedImports(root, inventory, m.PhysicalInputs((root,))))
import tools.sample
print(tools.sample.VALUE)
"""
        result = subprocess.check_output([sys.executable, "-I", "-B", "-c", program,
            str(SOURCE), str(self.root), json.dumps({"tools/sample.py": source_row(self.raw)})], timeout=10)
        self.assertEqual(result, b"good\n")

    def test_untracked_import_and_wrong_blob_refuse_before_execution(self):
        finder = parent.CapturedImports(self.root, self.inventory, parent.PhysicalInputs((self.root,)))
        with self.assertRaisesRegex(ValueError, "untracked source import"):
            finder.find_spec("tools.untracked")
        inventory = deepcopy(self.inventory)
        inventory["reader.py"]["git_blob"] = "f" * 40
        with self.assertRaisesRegex(ValueError, "Git blob differs"):
            parent.captured_module(self.root, "reader.py", inventory,
                parent.PhysicalInputs((self.root,)), "_parent_fixture_wrong_blob")

    def test_complete_source_inventory_reads_bytes_independent_of_git_index_flags(self):
        expected = {"commit": "1" * 40, "tree": "2" * 40}
        tree = b"100644 blob " + self.inventory["reader.py"]["git_blob"].encode() + b"\treader.py\0"
        def git(_root, *arguments):
            if arguments == ("rev-parse", "HEAD"):
                return expected["commit"].encode() + b"\n"
            if arguments == ("rev-parse", "HEAD^{tree}"):
                return expected["tree"].encode() + b"\n"
            self.assertEqual(arguments, ("ls-tree", "-r", "-z", expected["commit"]))
            return tree
        with patch.object(parent, "git", side_effect=git):
            rows = parent.source_inventory(self.root, expected, parent.PhysicalInputs((self.root,)))
            self.assertEqual(rows["reader.py"]["git_blob"], self.inventory["reader.py"]["git_blob"])
            self.path.write_bytes(b"VALUE = 'evil'\n")
            with self.assertRaisesRegex(ValueError, "complete Git blob"):
                parent.source_inventory(self.root, expected, parent.PhysicalInputs((self.root,)))


class ToolWireControls(unittest.TestCase):
    def setUp(self):
        schema = {"type": "object", "properties": {}, "additionalProperties": False}
        self.business = [{"name": name, "inputSchema": deepcopy(schema), "outputSchema": deepcopy(schema)}
                         for name in sorted(parent.HIA_TOOLS)]
        self.auxiliary = [{"name": "process_status", "inputSchema": {"type": "object"},
                           "description": "complete auxiliary row including metadata"},
                          {"name": "process_read", "inputSchema": {"type": "object"}, "annotations": {"readOnlyHint": True}}]
        self.listing = self.business + self.auxiliary
        self.catalog = parent.encoded({"tools": self.business})

    def event(self, number, tools, params=None, cursor=None):
        result = {"tools": deepcopy(tools)}
        if cursor is not None:
            result["nextCursor"] = cursor
        return {"request": {"jsonrpc": "2.0", "id": number, "method": "tools/list", "params": params or {}},
                "response": {"jsonrpc": "2.0", "id": number, "result": result}}

    def report(self, events=None):
        return {"tools_list": deepcopy(self.listing), "transport_sessions": [
            {"returncode": 0, "protocol": events if events is not None else [self.event(2, self.listing)]}]}

    def test_complete_auxiliary_rows_are_frozen_from_actual_wire(self):
        result = parent.qualified_tools(self.report(), self.catalog)
        self.assertEqual(result, sorted(self.auxiliary, key=lambda row: row["name"]))
        self.assertIn("description", result[1])

    def test_complete_paginated_wire_is_accepted_without_dropping_auxiliaries(self):
        events = [self.event(2, self.listing[:5], cursor="p2"),
                  self.event(3, self.listing[5:10], {"cursor": "p2"}, "p3"),
                  self.event(4, self.listing[10:], {"cursor": "p3"})]
        self.assertEqual(parent.qualified_tools(self.report(events), self.catalog),
                         sorted(self.auxiliary, key=lambda row: row["name"]))

    def test_report_only_listing_and_missing_auxiliary_refuse(self):
        report = self.report([])
        with self.assertRaisesRegex(ValueError, "real wire"):
            parent.qualified_tools(report, self.catalog)
        report = self.report()
        report["tools_list"].pop()
        with self.assertRaisesRegex(ValueError, "real wire"):
            parent.qualified_tools(report, self.catalog)

    def test_wrong_typed_response_id_or_incomplete_cursor_refuses(self):
        event = self.event(2, self.listing)
        event["response"]["id"] = "2"
        with self.assertRaisesRegex(ValueError, "another identity"):
            parent.qualified_tools(self.report([event]), self.catalog)
        for events in ([self.event(2, self.listing, cursor="unfinished")],
                       [self.event(2, self.listing[:5], cursor="p2"), self.event(3, self.listing[5:], {"cursor": "wrong"})]):
            with self.subTest(events=len(events)):
                with self.assertRaisesRegex(ValueError, "pagination|cursor differs"):
                    parent.qualified_tools(self.report(events), self.catalog)

    def test_duplicate_tool_foreign_hia_name_and_changed_business_schema_refuse(self):
        reports = []
        duplicate = self.report(); duplicate["tools_list"].append(deepcopy(self.listing[0])); reports.append(duplicate)
        foreign = self.report(); foreign["tools_list"].append({"name": "hia_foreign"}); reports.append(foreign)
        schema = self.report(); schema["tools_list"][0]["inputSchema"] = {"type": "string"}; reports.append(schema)
        for report in reports:
            with self.subTest(size=len(report["tools_list"])):
                with self.assertRaises(ValueError):
                    parent.qualified_tools(report, self.catalog)


class AdmissionBoundaryControls(unittest.TestCase):
    @staticmethod
    def envelope_only():
        return {"schema": "hepta.runtime.current-rust-native-campaign.v1", "status": "PASS",
            "cleanup_errors": [], "sources": deepcopy(parent.SOURCES),
            "claims": {"same_source_installed_rust_native_mcp_recovery": True,
                "real_fresh_agent": False, "final_loaded_candidate_bytes_proved": False,
                "general_runtime_host_replacement": False, "NDU_advantage_qualified": False,
                "historical_F_D_qualified": False, "production_activated": False},
            "checks": {name: True for name in ("complete_same_source_private_rust_release_admitted",
                "native_complete_consumer_passed", "rust_complete_consumer_passed", "terminal_sources_parent_and_release_unchanged")},
            "private_rust_release": {"archive": deepcopy(parent.RELEASE_ARCHIVE),
                "manifest": deepcopy(parent.RELEASE_MANIFEST),
                "source_commit": parent.SOURCES["runtime"]["commit"], "source_tree": parent.SOURCES["runtime"]["tree"]}}

    def test_hold_wrong_pair_or_broader_claim_cannot_be_relabelled(self):
        for field in ("hold", "source", "claim", "budgetless-missing-check"):
            envelope = self.envelope_only()
            if field == "hold": envelope["status"] = "HOLD"
            elif field == "source": envelope["sources"]["hepta"]["commit"] = "f" * 40
            elif field == "claim": envelope["claims"]["real_fresh_agent"] = True
            else: envelope["checks"].pop("terminal_sources_parent_and_release_unchanged")
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, "has not passed"):
                    parent.validate_outer(envelope)

    def test_serialized_pass_cannot_replace_actual_git_and_installed_files(self):
        with tempfile.TemporaryDirectory(prefix="hia-parent-incomplete-") as temporary:
            root = Path(temporary)
            runtime, hepta, campaign = (root / name for name in ("runtime", "hepta", "campaign"))
            for directory in (runtime, hepta, campaign): directory.mkdir()
            raw = parent.encoded(self.envelope_only()) + b"\n"
            write(campaign / "report.json", raw)
            with self.assertRaisesRegex(ValueError, "physical parent reader refused"):
                parent.admit_parent(runtime_source=runtime, hepta_source=hepta, campaign=campaign,
                    outer_sha256=sha256(raw).hexdigest(), deadline_ns=time.monotonic_ns() + 15_000_000_000)

    def test_expired_original_deadline_does_not_start_reader(self):
        with patch.object(parent.subprocess, "Popen") as process:
            with self.assertRaisesRegex(ValueError, "deadline expired"):
                parent._observe({}, SOURCE.read_bytes(), time.monotonic_ns() - 1)
            process.assert_not_called()

    def test_changed_observer_bytes_refuse_before_child_execution(self):
        with patch.object(parent.subprocess, "Popen") as process:
            with self.assertRaisesRegex(ValueError, "reader changed before dispatch"):
                parent._observe({}, b"not this observer", None)
            process.assert_not_called()

    def test_callback_rereads_and_keeps_the_original_absolute_deadline(self):
        binding = {"schema": "fixture-only-not-a-qualified-parent", "auxiliary_inventory": [{"name": "x"}]}
        result = {"binding": binding, "command": ["/fixture/runtime", "mcp"], "cwd": "/fixture",
                  "environment": deepcopy(parent.ENVIRONMENT), "catalog_base64": base64.b64encode(b"fixture").decode(),
                  "measurements": {"full_revalidation": True}}
        admission = parent.ParentAdmission(deepcopy(binding), list(result["command"]), result["cwd"],
            deepcopy(result["environment"]), b"fixture", [], {"fixture": True}, b"source", parent.encoded(binding), 12345)
        with patch.object(parent, "_observe", return_value=deepcopy(result)) as observe:
            self.assertEqual(admission.check_parent(), binding)
            self.assertEqual(admission.check_parent(), binding)
            self.assertEqual(observe.call_count, 2)
            self.assertTrue(all(call.args[2] == 12345 for call in observe.call_args_list))
        changed = deepcopy(result); changed["binding"]["auxiliary_inventory"] = []
        with patch.object(parent, "_observe", return_value=changed):
            with self.assertRaisesRegex(ValueError, "changed since admission"):
                admission.check_parent()

    def test_duplicate_json_and_nonfinite_pins_refuse(self):
        for raw in (b'{"status":"PASS","status":"HOLD"}', b'{"measurement":NaN}'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError): parent.strict_json(raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
