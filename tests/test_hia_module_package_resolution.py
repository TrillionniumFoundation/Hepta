"""Hermetic package snapshots and their unchanged native graph boundary."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_module_interface import TARGET, ModuleInterfaceRejected, link_module_workspace
from hepta.hia_module_package_resolution import (
    PACKAGE_SCHEMA, LOCK_SCHEMA, MAX_BYTES, ModulePackageRejected,
    _FileReader, module_package_profile,
)
from hepta.hia_typed_workspace_agent import discovery_examples
from hepta.hia_core_api import link_module_package, resolve_module_package


def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def write(root, relative, value):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(value if type(value) is bytes else wire(value))
    return path


def fixture(root):
    example = discovery_examples()["module_workspace"]
    modules = deepcopy(example["modules"])
    by_name = {m["core"]["module"]: m for m in modules}
    entry = example["entry"]
    entry_module = by_name.pop(entry)
    library_name, library = next(iter(by_name.items()))
    for name, item in ((entry, entry_module), (library_name, library)):
        write(root, "src/" + name + ".core.json", item["core"])
        write(root, "src/" + name + ".interface.json", item["interface"])
    library_manifest = {"schema": PACKAGE_SCHEMA, "name": "library_pkg", "version": "1.2.3",
        "modules": [{"core": "src/" + library_name + ".core.json",
                     "interface": "src/" + library_name + ".interface.json"}], "dependencies": []}
    root_manifest = {"schema": PACKAGE_SCHEMA, "name": "application_pkg", "version": "2.0.0",
        "modules": [{"core": "src/" + entry + ".core.json",
                     "interface": "src/" + entry + ".interface.json"}],
        "dependencies": [{"name": "library_pkg", "version": "1.2.3", "manifest": "packages/library.json"}]}
    write(root, "package.json", root_manifest)
    write(root, "packages/library.json", library_manifest)
    return entry, root_manifest, library_manifest


class ModulePackageSourceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-package-source-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.entry, self.manifest, self.library = fixture(self.root)

    def resolve(self, **options):
        return resolve_module_package(self.root, "package.json", entry=self.entry, target=TARGET, **options)


    def test_native_package_tags_are_not_guessed_from_dependency_graph_fields(self):
        from hepta import hia_module_package as locked_package
        self.assertNotEqual(PACKAGE_SCHEMA, locked_package.PACKAGE_SCHEMA)
        self.assertNotEqual(LOCK_SCHEMA, locked_package.LOCK_SCHEMA)
        declared = deepcopy(self.manifest)
        declared["schema"] = locked_package.PACKAGE_SCHEMA
        write(self.root, "package.json", declared)
        with self.assertRaises(ModulePackageRejected):
            self.resolve()
        write(self.root, "package.json", self.manifest)
        resolved = self.resolve()
        foreign_lock = json.loads(resolved.lock_bytes)
        foreign_lock["schema"] = locked_package.LOCK_SCHEMA
        with patch("hepta.hia_module_package_resolution._open_root") as opened:
            with self.assertRaises(ModulePackageRejected):
                self.resolve(lockfile=wire(foreign_lock))
            opened.assert_not_called()
        with patch.object(locked_package, "link_module_workspace") as native:
            with self.assertRaises(locked_package.ModulePackageRejected):
                locked_package.create_module_package_lock(
                    self.root, "package.json", native=object(), target=TARGET)
            native.assert_not_called()

    def test_lock_is_deterministic_relocatable_and_retains_original_bytes(self):
        first = self.resolve()
        locked = self.resolve(lockfile=first.lock_bytes)
        self.assertEqual(first.workspace_bytes, locked.workspace_bytes)
        self.assertEqual(first.lock_bytes, locked.lock_bytes)
        lock = json.loads(first.lock_bytes)
        report = json.loads(locked.report_bytes)
        self.assertEqual(lock["schema"], LOCK_SCHEMA)
        self.assertEqual([p["name"] for p in lock["packages"]], ["library_pkg", "application_pkg"])
        self.assertTrue(report["locked"])
        self.assertEqual(report["native_graph_invocations"], 0)
        self.assertFalse(report["whole_core_admission_checked"])
        self.assertFalse(report["execution_authority_granted"])
        self.assertEqual(report["source_bytes"], sum(len(b) for _, b in first.inputs))
        with tempfile.TemporaryDirectory(prefix="hia-package-relocated-") as folder:
            other = Path(folder).resolve()
            for path, raw in first.inputs:
                write(other, path, raw)
            moved = resolve_module_package(other, "package.json", entry=self.entry,
                                            target=TARGET, lockfile=first.lock_bytes)
            self.assertEqual(moved.lock_bytes, first.lock_bytes)
            self.assertEqual(moved.workspace_bytes, first.workspace_bytes)

    def test_utf8_paths_crlf_and_noncanonical_lock_spelling_are_retained(self):
        old = self.root / self.manifest["modules"][0]["core"]
        new = "src/核心.core.json"
        raw = json.dumps(json.loads(old.read_bytes()), indent=2).replace("\n", "\r\n").encode() + b"\r\n"
        write(self.root, new, raw)
        self.manifest["modules"][0]["core"] = new
        write(self.root, "package.json", self.manifest)
        first = self.resolve()
        pretty = json.dumps(json.loads(first.lock_bytes), indent=2).replace("\n", "\r\n").encode()
        locked = self.resolve(lockfile=pretty)
        self.assertEqual(dict(locked.inputs)[new], raw)
        self.assertEqual(first.lock_bytes, locked.lock_bytes)
        self.assertEqual(json.loads(locked.report_bytes)["supplied_lock_sha256"], sha256(pretty).hexdigest())

    def test_stale_root_lock_is_refused_before_following_new_paths(self):
        locked = self.resolve().lock_bytes
        self.manifest["dependencies"][0]["manifest"] = "private/new.json"
        write(self.root, "package.json", self.manifest)
        observed = []
        original = _FileReader._read
        def spy(reader, path, maximum):
            observed.append(path)
            return original(reader, path, maximum)
        with patch.object(_FileReader, "_read", spy), self.assertRaises(ModulePackageRejected):
            self.resolve(lockfile=locked)
        self.assertEqual(observed, ["package.json"])

    def test_changed_source_or_interface_does_not_silently_refresh_lock(self):
        first = self.resolve()
        for path in (self.manifest["modules"][0]["core"], self.library["modules"][0]["interface"]):
            original = (self.root / path).read_bytes()
            write(self.root, path, original + b" ")
            with self.subTest(path=path), self.assertRaises(ModulePackageRejected):
                self.resolve(lockfile=first.lock_bytes)
            write(self.root, path, original)

    def test_rebound_file_digest_does_not_bypass_workspace_or_resolution_binding(self):
        original = self.resolve()
        lock = json.loads(original.lock_bytes)
        path = self.manifest["modules"][0]["core"]
        program = json.loads((self.root / path).read_bytes())
        program["functions"][0]["name"] = "changed_entry"
        raw = wire(program)
        write(self.root, path, raw)
        for row in lock["files"]:
            if row["path"] == path:
                row["bytes"], row["sha256"] = len(raw), sha256(raw).hexdigest()
        with self.assertRaises(ModulePackageRejected):
            self.resolve(lockfile=wire(lock))

    def test_missing_extra_reordered_and_boolean_size_lock_entries_are_rejected(self):
        original = json.loads(self.resolve().lock_bytes)
        altered = []
        value = deepcopy(original); value["files"].pop(); altered.append(value)
        value = deepcopy(original); value["files"].reverse(); altered.append(value)
        value = deepcopy(original); value["files"][0]["bytes"] = True; altered.append(value)
        value = deepcopy(original); value["files"].append({"path":"unused.json","bytes":1,"sha256":"0"*64})
        value["files"].sort(key=lambda row:row["path"]); altered.append(value)
        value = deepcopy(original); value["packages"].reverse(); altered.append(value)
        for value in altered:
            with self.subTest(lock=value), self.assertRaises(ModulePackageRejected):
                self.resolve(lockfile=wire(value))

    def test_wrong_target_entry_and_profile_fail_before_source_open(self):
        original = json.loads(self.resolve().lock_bytes)
        for key, value in (("entry", "other"), ("target", "aarch64-unknown-linux-gnu"),
                           ("interface_profile", "invented")):
            changed = deepcopy(original); changed[key] = value
            with self.subTest(key=key), patch("hepta.hia_module_package_resolution._open_root") as opened:
                with self.assertRaises(ModulePackageRejected):
                    self.resolve(lockfile=wire(changed))
                opened.assert_not_called()
        with patch("hepta.hia_module_package_resolution._open_root") as opened:
            with self.assertRaises(ModuleInterfaceRejected):
                resolve_module_package(self.root, "package.json", entry=self.entry,
                                       target="aarch64-unknown-linux-gnu")
            opened.assert_not_called()

    def test_dependency_versions_duplicates_and_cycles_are_rejected(self):
        original = deepcopy(self.manifest)
        cases = []
        changed = deepcopy(original); changed["dependencies"][0]["version"] = "1.2.4"; cases.append(changed)
        changed = deepcopy(original); changed["dependencies"].append(deepcopy(changed["dependencies"][0])); cases.append(changed)
        changed = deepcopy(original); changed["dependencies"][0] = {
            "name":"application_pkg","version":"2.0.0","manifest":"package.json"}; cases.append(changed)
        for changed in cases:
            write(self.root, "package.json", changed)
            with self.subTest(manifest=changed), self.assertRaises(ModulePackageRejected):
                self.resolve()
        write(self.root, "package.json", original)
        changed_library = deepcopy(self.library)
        changed_library["dependencies"] = [{"name":"application_pkg","version":"2.0.0","manifest":"package.json"}]
        write(self.root, "packages/library.json", changed_library)
        with self.assertRaisesRegex(ModulePackageRejected, "cycle"):
            self.resolve()

    def test_package_name_cannot_select_two_provider_paths(self):
        write(self.root, "packages/other.json", self.library)
        self.library["dependencies"] = [{"name":"library_pkg","version":"1.2.3","manifest":"packages/other.json"}]
        write(self.root, "packages/library.json", self.library)
        with self.assertRaisesRegex(ModulePackageRejected, "multiple providers"):
            self.resolve()

    def test_invalid_paths_versions_duplicate_namespaces_and_missing_entry(self):
        for value in ("../package.json", "/package.json", "a//b", "./package.json", "a\\b", "a/\x00b"):
            with self.subTest(path=value), self.assertRaises(ModulePackageRejected):
                resolve_module_package(self.root, value, entry=self.entry, target=TARGET)
        for version in ("latest", "^1.2.3", "01.2.3", "1.2", True):
            changed = deepcopy(self.manifest); changed["version"] = version
            write(self.root, "package.json", changed)
            with self.subTest(version=version), self.assertRaises(ModulePackageRejected):
                self.resolve()
        write(self.root, "package.json", self.manifest)
        with self.assertRaisesRegex(ModulePackageRejected, "entry module"):
            resolve_module_package(self.root, "package.json", entry="absent", target=TARGET)
        self.manifest["modules"] = deepcopy(self.library["modules"])
        write(self.root, "package.json", self.manifest)
        with self.assertRaisesRegex(ModulePackageRejected, "duplicate module namespace"):
            self.resolve()

    def test_duplicate_json_keys_and_unknown_fields_are_rejected(self):
        write(self.root, "package.json", b'{"schema":"x","schema":"y"}')
        with self.assertRaises(ModulePackageRejected):
            self.resolve()
        self.manifest["search_paths"] = ["unregistered"]
        write(self.root, "package.json", self.manifest)
        with self.assertRaises(ModulePackageRejected):
            self.resolve()

    def test_symlink_and_hardlink_files_are_refused(self):
        path = self.root / self.manifest["modules"][0]["core"]
        raw = path.read_bytes(); path.unlink()
        write(self.root, "saved.json", raw)
        path.symlink_to(self.root / "saved.json")
        with self.assertRaises(ModulePackageRejected):
            self.resolve()
        path.unlink()
        os.link(self.root / "saved.json", path)
        with self.assertRaisesRegex(ModulePackageRejected, "single-link"):
            self.resolve()

    def test_symlink_directories_and_symlink_root_are_refused(self):
        with tempfile.TemporaryDirectory(prefix="hia-package-link-") as outside:
            alias = Path(outside).resolve() / "alias"
            alias.symlink_to(self.root, target_is_directory=True)
            with self.assertRaises(ModulePackageRejected):
                resolve_module_package(alias, "package.json", entry=self.entry, target=TARGET)
        actual = self.root / "actual-packages"
        (self.root / "packages").rename(actual)
        (self.root / "packages").symlink_to(actual, target_is_directory=True)
        with self.assertRaises(ModulePackageRejected):
            self.resolve()

    def test_fifo_and_oversized_files_fail_without_streaming(self):
        path = self.root / self.manifest["modules"][0]["core"]
        path.unlink(); os.mkfifo(path)
        with self.assertRaisesRegex(ModulePackageRejected, "regular"):
            self.resolve()
        path.unlink()
        with path.open("wb") as stream:
            stream.truncate(MAX_BYTES + 1)
        with self.assertRaisesRegex(ModulePackageRejected, "bounded"):
            self.resolve()

    def test_file_replacement_after_capture_is_detected_even_for_equal_bytes(self):
        source_path = self.manifest["modules"][0]["core"]
        original = _FileReader.read
        replaced = []
        def swap(reader, path):
            raw = original(reader, path)
            if path == source_path and not replaced:
                temporary = self.root / "replacement.json"
                temporary.write_bytes(raw)
                os.replace(temporary, self.root / path)
                replaced.append(path)
            return raw
        with patch.object(_FileReader, "read", swap), self.assertRaisesRegex(ModulePackageRejected, "changed after capture"):
            self.resolve()

    def test_combined_module_cap_and_original_file_budget_remain_enforced(self):
        self.manifest["modules"] = self.manifest["modules"] * 65
        write(self.root, "package.json", self.manifest)
        with self.assertRaises(ModulePackageRejected):
            self.resolve()
        write(self.root, "package.json", {**self.manifest, "modules": self.manifest["modules"][:1]})
        with patch("hepta.hia_module_package_resolution.MAX_BYTES", 128), self.assertRaises(ModulePackageRejected):
            self.resolve()

    def test_package_metadata_does_not_admit_invalid_core_or_create_native_authority(self):
        path = self.manifest["modules"][0]["core"]
        core = json.loads((self.root / path).read_bytes())
        core["functions"][0]["blocks"][0]["term"] = {"op":"unknown_instruction"}
        write(self.root, path, core)
        resolution = self.resolve()
        self.assertEqual(json.loads(resolution.report_bytes)["status"], "RESOLVED_UNADMITTED")
        self.assertFalse(module_package_profile()["execution_authority_granted"])
        self.assertFalse(module_package_profile()["MCP_package_filesystem_access"])
        with patch("hepta.hia_module_package_resolution.link_module_workspace") as native:
            with self.assertRaises(ModulePackageRejected):
                link_module_package(self.root, "package.json", entry=self.entry, target=TARGET,
                                    lockfile=None, native=object())
            native.assert_not_called()

    def test_import_namespaces_require_own_or_direct_dependency_packages(self):
        original_library_module = self.library["modules"][0]
        aux_core = json.loads((self.root/original_library_module["core"]).read_bytes())
        aux_interface = json.loads((self.root/original_library_module["interface"]).read_bytes())
        aux_core["module"] = aux_interface["namespace"] = "auxiliary"
        write(self.root, "src/aux.core.json", aux_core)
        write(self.root, "src/aux.interface.json", aux_interface)
        aux_manifest = {"schema":PACKAGE_SCHEMA,"name":"auxiliary_pkg","version":"1.0.0",
                        "modules":[{"core":"src/aux.core.json","interface":"src/aux.interface.json"}],
                        "dependencies":[]}
        write(self.root, "packages/aux.json", aux_manifest)
        dependency = {"name":"auxiliary_pkg","version":"1.0.0","manifest":"packages/aux.json"}
        self.manifest["dependencies"].append(dependency)
        write(self.root, "package.json", self.manifest)
        library_interface = json.loads((self.root/original_library_module["interface"]).read_bytes())
        export = deepcopy(aux_interface["exports"][0])
        imported = {"alias":"unused_auxiliary","namespace":"auxiliary", **export}
        library_interface["imports"].append(imported)
        write(self.root, original_library_module["interface"], library_interface)
        with self.assertRaisesRegex(ModulePackageRejected, "direct dependencies"):
            self.resolve()
        self.library["dependencies"].append(dependency)
        write(self.root, "packages/library.json", self.library)
        self.resolve()
        self.manifest["dependencies"].remove(dependency)
        write(self.root, "package.json", self.manifest)
        root_interface_path = self.manifest["modules"][0]["interface"]
        root_interface = json.loads((self.root/root_interface_path).read_bytes())
        root_interface["imports"].append(imported)
        write(self.root, root_interface_path, root_interface)
        with self.assertRaisesRegex(ModulePackageRejected, "direct dependencies"):
            self.resolve()
        self.manifest["dependencies"].append(dependency)
        write(self.root, "package.json", self.manifest)
        self.resolve()

    def test_same_package_namespace_imports_preserve_existing_graph_scope(self):
        self.manifest["modules"].extend(self.library["modules"])
        self.manifest["dependencies"] = []
        write(self.root, "package.json", self.manifest)
        resolved = self.resolve()
        self.assertEqual(json.loads(resolved.report_bytes)["package_count"], 1)

    def test_publication_refuses_output_directory_rebinding(self):
        import stat
        from tools import hia_module_package as cli
        resolved, output = self.resolve(), self.root/"publish-output"
        displaced = self.root/"displaced-output"
        original, events = os.fsync, []
        def swap(descriptor):
            if not events and output.exists() and stat.S_ISREG(os.fstat(descriptor).st_mode):
                output.rename(displaced)
                output.mkdir()
                events.append("rebound")
            return original(descriptor)
        with patch.object(cli.os, "fsync", swap), self.assertRaises((OSError, ModulePackageRejected)):
            cli._publish(output, resolved, None)
        self.assertEqual(events, ["rebound"])
        self.assertFalse((output/"package-resolution.json").exists())
        self.assertFalse((displaced/"package-resolution.json").exists())

    def test_publication_stages_report_before_file_fsync_completion(self):
        import errno
        from tools import hia_module_package as cli
        resolved, output = self.resolve(), self.root/"publish-output"
        original, events = os.fsync, []
        def fail_record(descriptor):
            current = os.fstat(descriptor)
            for name in ("package-resolution.json", ".package-resolution.pending"):
                path = output/name
                if path.exists() and (path.stat().st_dev, path.stat().st_ino) == (current.st_dev,current.st_ino):
                    events.append("original record fsync failed")
                    raise OSError(errno.EIO, "injected resolution fsync failure")
            return original(descriptor)
        with patch.object(cli.os, "fsync", fail_record), self.assertRaises(OSError):
            cli._publish(output, resolved, None)
        self.assertEqual(events, ["original record fsync failed"])
        self.assertFalse((output/"package-resolution.json").exists())

    def test_publication_directory_durability_failure_cannot_leave_success_record(self):
        import errno
        import stat
        from tools import hia_module_package as cli
        resolved, output = self.resolve(), self.root/"publish-output"
        original, events = os.fsync, []
        def fail_after_install(descriptor):
            if (not events and stat.S_ISDIR(os.fstat(descriptor).st_mode)
                    and (output/"package-resolution.json").exists()):
                events.append("directory fsync failed")
                raise OSError(errno.EIO, "injected directory fsync failure")
            return original(descriptor)
        with patch.object(cli.os, "fsync", fail_after_install), self.assertRaises(OSError):
            cli._publish(output, resolved, None)
        self.assertEqual(events, ["directory fsync failed"])
        self.assertFalse((output/"package-resolution.json").exists())

    def test_publication_checks_requested_path_again_after_record_install(self):
        import stat
        from tools import hia_module_package as cli
        resolved, output = self.resolve(), self.root/"publish-output"
        displaced = self.root/"late-displaced"
        original, events = os.fsync, []
        def late_swap(descriptor):
            if (not events and stat.S_ISDIR(os.fstat(descriptor).st_mode)
                    and (output/"package-resolution.json").exists()):
                output.rename(displaced); output.mkdir(); events.append("late rebound")
            return original(descriptor)
        with patch.object(cli.os, "fsync", late_swap), self.assertRaises((OSError, ModulePackageRejected)):
            cli._publish(output, resolved, None)
        self.assertEqual(events, ["late rebound"])
        self.assertFalse((displaced/"package-resolution.json").exists())

    def test_publication_rereads_output_bytes_before_marking_completion(self):
        from tools import hia_module_package as cli
        resolved, output = self.resolve(), self.root/"publish-output"
        original, events = os.fsync, []
        def alter_workspace(descriptor):
            result = original(descriptor)
            path = output/"module-workspace.json"
            if not events and path.exists() and path.stat().st_ino == os.fstat(descriptor).st_ino:
                path.write_bytes(b" " * path.stat().st_size)
                events.append("same-sized bytes changed")
            return result
        with patch.object(cli.os, "fsync", alter_workspace), self.assertRaises(ModulePackageRejected):
            cli._publish(output, resolved, None)
        self.assertEqual(events, ["same-sized bytes changed"])
        self.assertFalse((output/"package-resolution.json").exists())

    def test_cli_exports_exact_workspace_originals_and_never_replaces_output(self):
        tool = Path(__file__).resolve().parents[1] / "tools/hia_module_package.py"
        output = self.root / "new-output"
        argv = [sys.executable, "-B", str(tool), "lock", "--root", str(self.root),
                "--manifest", "package.json", "--entry", self.entry, "--target", TARGET,
                "--output", str(output)]
        first = subprocess.run(argv, capture_output=True, text=True, timeout=20)
        self.assertEqual(first.returncode, 0, first.stderr)
        expected = self.resolve()
        self.assertEqual((output/"module-workspace.json").read_bytes(), expected.workspace_bytes)
        saved = json.loads((output/"package-inputs.json").read_bytes())
        self.assertEqual({r["path"]:bytes.fromhex(r["bytes_hex"]) for r in saved["files"]}, dict(expected.inputs))
        second = subprocess.run(argv, capture_output=True, text=True, timeout=20)
        self.assertEqual(second.returncode, 2)
        self.assertEqual((output/"module-workspace.json").read_bytes(), expected.workspace_bytes)
        resolved = self.root / "locked-output"
        argv[3] = "resolve"
        argv[-1] = str(resolved)
        argv.extend(["--lock", str(output/"package-lock.json")])
        final = subprocess.run(argv, capture_output=True, text=True, timeout=20)
        self.assertEqual(final.returncode, 0, final.stderr)
        self.assertEqual((resolved/"supplied-lock.json").read_bytes(), expected.lock_bytes)
        self.assertTrue(json.loads((resolved/"package-resolution.json").read_bytes())["locked"])


_NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")


@unittest.skipUnless(_NATIVE, "actual native module graph needs Linux x86-64 and ld")
class NativeModulePackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        from hepta.hia_core_module_graph_native import NativeCoreModuleGraph, SOURCE
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-package-native-")
        folder = Path(cls.temporary.name)
        seed, _ = build_seed(folder)
        image, cls.compiler_receipt = compile_stage(
            folder, "package-graph", seed, SOURCE.read_bytes(), image_format="seed-shared")
        raw = image.read_bytes()
        cls.native = NativeCoreModuleGraph(raw, sha256(raw).hexdigest())

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_real_native_graph_runs_once_for_locked_package_and_checks_real_core(self):
        with tempfile.TemporaryDirectory(prefix="hia-locked-package-native-") as folder:
            root = Path(folder).resolve()
            entry, manifest, _ = fixture(root)
            resolved = resolve_module_package(root, "package.json", entry=entry, target=TARGET)
            with patch.object(self.native, "_entry", wraps=self.native._entry) as invocation:
                checked, report = link_module_package(root, "package.json", entry=entry,
                    target=TARGET, lockfile=resolved.lock_bytes, native=self.native, include_provenance=True)
                self.assertEqual(invocation.call_count, 1)
            direct, _ = link_module_workspace(resolved.workspace_bytes, native=self.native, target=TARGET)
            self.assertEqual(checked.canonical_bytes, direct.canonical_bytes)
            self.assertTrue(report["package_resolution"]["locked"])
            self.assertEqual(report["package_lock_sha256"], sha256(resolved.lock_bytes).hexdigest())
            self.assertIn("structural_origin", report)
            self.assertFalse(report["claims"]["execution_authority_granted"])
            source = root / manifest["modules"][0]["core"]
            source.write_bytes(source.read_bytes() + b" ")
            with patch.object(self.native, "_entry", wraps=self.native._entry) as invocation:
                with self.assertRaises(ModulePackageRejected):
                    link_module_package(root, "package.json", entry=entry,
                        target=TARGET, lockfile=resolved.lock_bytes, native=self.native)
                self.assertEqual(invocation.call_count, 0)

    def test_matching_new_lock_does_not_bypass_whole_core_admission(self):
        from hepta.hia_program import HIAProgramRejected
        with tempfile.TemporaryDirectory(prefix="hia-locked-invalid-core-") as folder:
            root = Path(folder).resolve()
            entry, manifest, _ = fixture(root)
            source = root / manifest["modules"][0]["core"]
            core = json.loads(source.read_bytes())
            core["functions"][0]["blocks"][0]["term"] = {"op":"unknown_instruction"}
            source.write_bytes(wire(core))
            resolved = resolve_module_package(root, "package.json", entry=entry, target=TARGET)
            with self.assertRaises(HIAProgramRejected):
                link_module_package(root, "package.json", entry=entry, target=TARGET,
                    lockfile=resolved.lock_bytes, native=self.native)


    def test_actual_admitted_source_lock_and_unadmitted_graph_lock_do_not_cross_profiles(self):
        from hepta import hia_module_package as locked_package
        with tempfile.TemporaryDirectory(prefix="hia-distinct-package-profiles-") as folder:
            root = Path(folder).resolve()
            entry, _, _ = fixture(root)
            resolved = resolve_module_package(root, "package.json", entry=entry, target=TARGET)
            workspace = json.loads(resolved.workspace_bytes)
            rows = []
            for index, item in enumerate(workspace["modules"]):
                relative = "native/" + str(index) + ".core.json"
                write(root, relative, item["core"])
                rows.append({"path": relative, "format": "core-json",
                             "interface": deepcopy(item["interface"])})
            write(root, "native-package.json", {"schema": locked_package.PACKAGE_SCHEMA,
                  "target": TARGET, "entry": entry, "modules": rows})
            with patch.object(self.native, "_entry", wraps=self.native._entry) as invocation:
                admitted_lock, receipt = locked_package.create_module_package_lock(
                    root, "native-package.json", native=self.native, target=TARGET)
                self.assertEqual(invocation.call_count, 1)
                self.assertTrue(receipt["claims"]["whole_core_admission_checked"])
                with self.assertRaises(ModulePackageRejected):
                    resolve_module_package(root, "package.json", entry=entry, target=TARGET,
                                           lockfile=wire(admitted_lock))
                with self.assertRaises(locked_package.ModulePackageRejected):
                    locked_package.link_locked_module_package(
                        root, resolved.lock_bytes, native=self.native, target=TARGET)
                with self.assertRaises(ModulePackageRejected):
                    resolve_module_package(root, "native-package.json", entry=entry, target=TARGET)
                with self.assertRaises(locked_package.ModulePackageRejected):
                    locked_package.create_module_package_lock(
                        root, "package.json", native=self.native, target=TARGET)
                self.assertEqual(invocation.call_count, 1, "cross-profile refusals must not call the graph")



if __name__ == "__main__":
    unittest.main()
