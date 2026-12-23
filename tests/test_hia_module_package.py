"""Real local source closure, exact lock custody and direct machine delivery."""
from copy import deepcopy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_core_module_graph_native import CoreModuleRejected, NativeCoreModuleGraph, SCHEMA, SOURCE
from hepta.hia_module_interface import ModuleInterfaceRejected, TARGET, adapt_workspace_interfaces
from hepta.hia_module_package import (
    LOCK_SCHEMA, MAX_BYTES, PACKAGE_SCHEMA, ModulePackageRejected, build_locked_module_package,
    create_module_package_lock, link_locked_module_package, module_package_profile,
)
from hepta.hia_program import HIAProgramRejected, verify_program
from tests.test_hia_core_module_graph_native import project

ROOT = Path(__file__).resolve().parents[1]
APP_SOURCE = b"""hia-asm.v2 hepta.hia.program.v8 app
# The unresolved use() import is checked only after native graph resolution.
fn work(a:u32) -> (u32) effects() entry(entry)
block entry(*)
  result:u32 = call use(a)
  ret(result)
end
"""
_NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")


class ModulePackageDeclarationTests(unittest.TestCase):
    def test_profile_is_local_explicit_and_does_not_select_an_image(self):
        with patch("os.open", side_effect=AssertionError("discovery read a file")), \
                patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            profile = module_package_profile()
        self.assertEqual(profile["package_schema"], PACKAGE_SCHEMA)
        self.assertEqual(profile["lock_schema"], LOCK_SCHEMA)
        self.assertEqual(profile["max_modules"], 64)
        for field in ("network_resolution", "automatic_dependency_selection", "package_selects_native_image",
                      "symlinks_allowed", "hardlinks_allowed", "backend_refinement_proved"):
            self.assertFalse(profile[field], field)
        self.assertIsNone(profile["MCP_import_format"])
        profile["source_formats"].clear()
        self.assertEqual(len(module_package_profile()["source_formats"]), 3)


@unittest.skipUnless(_NATIVE, "real native package tests require Linux x86-64 and ld")
class NativeModulePackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-module-package-graph-")
        folder = Path(cls.temporary.name)
        seed, _ = build_seed(folder)
        image, _ = compile_stage(folder, "package-graph", seed, SOURCE.read_bytes(), image_format="seed-shared")
        image_bytes = image.read_bytes()
        cls.native = NativeCoreModuleGraph(image_bytes, sha256(image_bytes).hexdigest())
        cls.typed, _ = adapt_workspace_interfaces(project(), native=cls.native, target=TARGET)
        cls.manifest = folder / "manifest.json"
        cls.manifest.write_text(json.dumps({"schema": SCHEMA, "source_sha256": sha256(SOURCE.read_bytes()).hexdigest(),
            "image_path": image.name, "image_sha256": cls.native.image_sha256,
            "compiler_sha256": sha256(seed.read_bytes()).hexdigest()}))
        cls.manifest_sha256 = sha256(cls.manifest.read_bytes()).hexdigest()

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def package(self, directory):
        root = Path(directory)
        (root / "src").mkdir()
        (root / "src/app.hepta").write_bytes(APP_SOURCE)
        (root / "src/lib.json").write_text(json.dumps(self.typed["modules"][1]["core"], indent=2) + "\n")
        package = {"schema": PACKAGE_SCHEMA, "target": TARGET, "entry": "app", "modules": [
            {"path": "src/app.hepta", "format": "hia-asm.v2", "interface": deepcopy(self.typed["modules"][0]["interface"])},
            {"path": "src/lib.json", "format": "core-json", "interface": deepcopy(self.typed["modules"][1]["interface"])},
        ]}
        self.write_package(root, package)
        return package

    def write_package(self, directory, package):
        (Path(directory) / "hia.package.json").write_text(json.dumps(package, indent=2) + "\n")

    def create(self, directory):
        return create_module_package_lock(directory, "hia.package.json", native=self.native, target=TARGET)

    def link(self, directory, lock, **options):
        return link_locked_module_package(directory, lock, native=self.native, target=TARGET, **options)

    def test_mixed_source_lock_builds_actual_object_and_callable_machine_code_once(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.package(root)
            with patch.object(self.native, "run", wraps=self.native.run) as graph:
                lock, created = self.create(root)
                self.assertEqual(graph.call_count, 1)
            self.assertEqual(created["status"], "VERIFIED_PACKAGE_LOCK_CREATED")
            checked, linked = self.link(root, lock, include_provenance=True)
            self.assertEqual(checked.sha256, lock["linked_core_sha256"])
            self.assertEqual(linked["interfaces"]["graph"]["module_order"], [1, 0])
            self.assertIn("structural_origin", linked["interfaces"])
            for kind, suffix in (("object", "o"), ("shared", "so")):
                output = root / ("actual." + suffix)
                with patch.object(self.native, "run", wraps=self.native.run) as graph:
                    receipt = build_locked_module_package(root, lock, output, native=self.native,
                                                          target=TARGET, kind=kind)
                    self.assertEqual(graph.call_count, 1, "building may not resolve imports a second time")
                self.assertEqual(receipt["binding"]["linked_core_sha256"], lock["linked_core_sha256"])
                self.assertEqual(receipt["binding"]["artifact_sha256"], sha256(output.read_bytes()).hexdigest())
                self.assertTrue(receipt["claims"]["direct_machine_code"])
                self.assertFalse(receipt["claims"]["llvm_codegen_used"])
                self.assertFalse(receipt["claims"]["generated_program_executed"])
                if kind == "shared":
                    function = ctypes.CDLL(str(output)).work
                    function.argtypes, function.restype = [ctypes.c_uint32], ctypes.c_uint32
                    for value in (0, 1, 41, 0xFFFFFFFE, 0xFFFFFFFF):
                        self.assertEqual(function(value), (value + 1) & 0xFFFFFFFF)

    def test_lock_is_reproducible_after_relocation_and_all_explicit_source_formats_work(self):
        from hepta.hia_agent_assembly import render_assembly
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            one, two = Path(first), Path(second)
            package = self.package(one)
            shutil.copytree(one, two, dirs_exist_ok=True)
            first_lock, first_receipt = self.create(one)
            second_lock, second_receipt = self.create(two)
            self.assertEqual(first_lock, second_lock)
            self.assertEqual(first_receipt["lock_sha256"], second_receipt["lock_sha256"])
            self.assertEqual(self.link(two, first_lock)[0].sha256, first_lock["linked_core_sha256"])
            package["modules"][1].update(path="src/lib.hepta", format="hia-asm.v1")
            (two / "src/lib.hepta").write_text(render_assembly(self.typed["modules"][1]["core"]))
            self.write_package(two, package)
            changed_lock, _ = self.create(two)
            self.assertNotEqual(changed_lock["workspace_sha256"], "0" * 64)
            self.assertEqual(changed_lock["linked_core_sha256"], first_lock["linked_core_sha256"])
            self.assertNotEqual(changed_lock["sources"], first_lock["sources"])

    def test_documented_two_text_modules_admit_the_same_linked_core(self):
        reference = (ROOT / "docs/HIA_MODULE_PACKAGES.md").read_text()
        sources = re.findall(r"```text\n(.*?)```", reference, re.DOTALL)
        package = json.loads(re.findall(r"```json\n(.*?)```", reference, re.DOTALL)[0])
        self.assertEqual(len(sources), 2)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "src").mkdir()
            for row, source in zip(package["modules"], sources, strict=True):
                (root / row["path"]).write_text(source)
            self.write_package(root, package)
            lock, _ = self.create(root)
            checked, _ = self.link(root, lock)
            ordinary, _ = adapt_workspace_interfaces(project(), native=self.native, target=TARGET)
            from hepta.hia_module_interface import link_module_workspace
            self.assertEqual(checked.sha256, link_module_workspace(ordinary, native=self.native, target=TARGET)[0].sha256)

    def test_actual_module_boundary_and_aggregate_byte_limit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = self.package(root)
            app, provider = package["modules"]
            app["interface"]["imports"][0]["namespace"] = "provider_0"
            package["modules"] = [app]
            for index in range(63):
                row = deepcopy(provider)
                row["path"] = f"src/provider_{index}.json"
                row["interface"]["namespace"] = f"provider_{index}"
                core = deepcopy(self.typed["modules"][1]["core"])
                core["module"] = row["interface"]["namespace"]
                (root / row["path"]).write_text(json.dumps(core))
                package["modules"].append(row)
            self.write_package(root, package)
            lock, _ = self.create(root)
            self.assertEqual(len(lock["sources"]), 64)
            package["modules"].append(deepcopy(provider))
            self.write_package(root, package)
            with patch.object(self.native, "run", side_effect=AssertionError("oversized inventory reached graph")), \
                    self.assertRaisesRegex(ModulePackageRejected, "E_HIA_MODULE_PACKAGE_LIMIT"):
                self.create(root)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.package(root)
            source = root / "src/lib.json"
            raw = source.read_bytes()
            source.write_bytes(raw + b" " * (MAX_BYTES - len(raw)))
            with patch.object(self.native, "run", side_effect=AssertionError("oversized source reached graph")), \
                    self.assertRaisesRegex(ModulePackageRejected, "total package input exceeds"):
                self.create(root)

    def test_invalid_build_options_refuse_before_graph_and_outputs_do_not_replace_sources(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.package(root)
            lock, _ = self.create(root)
            for timeout in (0, -1, True, float("nan"), float("inf"), 301):
                with self.subTest(timeout=timeout), \
                        patch.object(self.native, "run", side_effect=AssertionError("invalid timeout reached graph")), \
                        self.assertRaises(ModuleInterfaceRejected):
                    build_locked_module_package(root, lock, root / "invalid.o", native=self.native,
                                                target=TARGET, timeout_seconds=timeout)
            source = root / "src/lib.json"
            before = source.read_bytes()
            with self.assertRaises(ValueError):
                build_locked_module_package(root, lock, source, native=self.native, target=TARGET)
            self.assertEqual(source.read_bytes(), before)

    def test_source_and_manifest_byte_drift_refuse_before_graph_or_publication(self):
        for path in ("src/app.hepta", "src/lib.json", "hia.package.json"):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.package(root)
                lock, _ = self.create(root)
                changed = root / path
                changed.write_bytes(changed.read_bytes() + b"\n")
                output = root / "must-not-exist.o"
                with patch.object(self.native, "run", side_effect=AssertionError("changed input reached graph")), \
                        patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("changed input emitted")), \
                        self.assertRaisesRegex(ModulePackageRejected, "E_HIA_MODULE_PACKAGE_LOCK"):
                    build_locked_module_package(root, lock, output, native=self.native, target=TARGET)
                self.assertFalse(output.exists())

    def test_forged_inventory_and_workspace_lock_refuse_before_native_graph(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.package(root)
            lock, _ = self.create(root)
            variants = []
            changed = deepcopy(lock); changed["sources"].reverse(); variants.append(changed)
            changed = deepcopy(lock); changed["sources"][0]["sha256"] = "0" * 64; variants.append(changed)
            changed = deepcopy(lock); changed["sources"][0]["bytes"] = True; variants.append(changed)
            changed = deepcopy(lock); changed["sources"][0]["namespace"] = "lib"; variants.append(changed)
            changed = deepcopy(lock); changed["sources"][0]["format"] = "core-json"; variants.append(changed)
            changed = deepcopy(lock); changed["workspace_sha256"] = "0" * 64; variants.append(changed)
            changed = deepcopy(lock); changed["unknown"] = True; variants.append(changed)
            changed = deepcopy(lock); changed["target"] = "aarch64-linux-android"; variants.append(changed)
            with patch.object(self.native, "run", side_effect=AssertionError("forged lock reached graph")):
                for index, changed in enumerate(variants):
                    with self.subTest(index=index), self.assertRaises(ModulePackageRejected):
                        self.link(root, changed)

    def test_changed_linked_core_pin_refuses_before_direct_emission(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.package(root)
            lock, _ = self.create(root)
            lock["linked_core_sha256"] = "0" * 64
            with patch.object(self.native, "run", wraps=self.native.run) as graph, \
                    patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("wrong Core emitted")), \
                    self.assertRaisesRegex(ModulePackageRejected, "locked Core"):
                build_locked_module_package(root, lock, root / "wrong.o", native=self.native, target=TARGET)
            self.assertEqual(graph.call_count, 1)
            self.assertFalse((root / "wrong.o").exists())

    def test_ambiguous_paths_names_formats_and_duplicate_json_fields_refuse_before_graph(self):
        for path in ("/etc/passwd", "../outside.hepta", "src/../app.hepta", "./src/app.hepta",
                     "src//app.hepta", "src\\app.hepta", "C:/app.hepta", "src/", "src/./app.hepta"):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                package = self.package(root)
                package["modules"][0]["path"] = path
                self.write_package(root, package)
                with patch.object(self.native, "run", side_effect=AssertionError("bad path reached graph")), \
                        self.assertRaisesRegex(ModulePackageRejected, "E_HIA_MODULE_PACKAGE_PATH"):
                    self.create(root)
        for case in ("duplicate-path", "manifest-path", "duplicate-namespace", "unknown-format", "wrong-header", "wrong-target"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                package = self.package(root)
                if case == "duplicate-path": package["modules"][1]["path"] = package["modules"][0]["path"]
                if case == "manifest-path": package["modules"][0]["path"] = "hia.package.json"
                if case == "duplicate-namespace": package["modules"][1]["interface"]["namespace"] = "app"
                if case == "unknown-format": package["modules"][0]["format"] = "infer-from-extension"
                if case == "wrong-header": package["modules"][0]["format"] = "hia-asm.v1"
                if case == "wrong-target": package["target"] = "aarch64-linux-android"
                self.write_package(root, package)
                with patch.object(self.native, "run", side_effect=AssertionError("ambiguous framing reached graph")), \
                        self.assertRaises(ModulePackageRejected):
                    self.create(root)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.package(root)
            path = root / "hia.package.json"
            path.write_bytes(path.read_bytes().replace(b'"entry": "app"', b'"entry": "app", "entry": "app"'))
            with patch.object(self.native, "run", side_effect=AssertionError("duplicate JSON reached graph")), \
                    self.assertRaisesRegex(ValueError, "duplicate"):
                self.create(root)

    def test_symlinks_hardlinks_nonregular_files_and_directory_symlinks_are_refused(self):
        for case in ("file-symlink", "directory-symlink", "hardlink", "fifo"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.package(root)
                source = root / "src/app.hepta"
                if case == "directory-symlink":
                    (root / "src").rename(root / "other")
                    (root / "src").symlink_to("other", target_is_directory=True)
                elif case == "hardlink":
                    os.link(source, root / "alias.hepta")
                else:
                    source.rename(root / "other.hepta")
                    if case == "file-symlink": source.symlink_to(root / "other.hepta")
                    else: os.mkfifo(source)
                with patch.object(self.native, "run", side_effect=AssertionError("unsafe file reached graph")), \
                        self.assertRaisesRegex(ModulePackageRejected, "E_HIA_MODULE_PACKAGE_PATH"):
                    self.create(root)

    def test_actual_dependencies_visibility_cycles_and_declared_contracts_remain_checked(self):
        cases = (("missing", CoreModuleRejected), ("private", CoreModuleRejected),
                 ("cycle", CoreModuleRejected), ("effect", ModuleInterfaceRejected))
        for case, error in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                package = self.package(root)
                app, lib = [item["interface"] for item in package["modules"]]
                if case == "missing": app["imports"][0]["namespace"] = "missing"
                if case == "private": lib["exports"] = []
                if case == "cycle":
                    backward = deepcopy(app["imports"][0])
                    backward.update(alias="back", namespace="app")
                    lib["imports"].append(backward)
                if case == "effect": lib["exports"][0]["effects"] = ["read"]
                self.write_package(root, package)
                with self.assertRaises(error):
                    self.create(root)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.package(root)
            source = deepcopy(self.typed["modules"][1]["core"])
            source["functions"][0]["blocks"][0]["ops"][1]["out"][0]["type"] = "u64"
            (root / "src/lib.json").write_text(json.dumps(source))
            with self.assertRaises(HIAProgramRejected):
                self.create(root)

    def test_source_mutation_during_actual_graph_refuses_before_publication(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.package(root)
            lock, _ = self.create(root)
            original = self.native.run
            def changed(packet):
                source = root / "src/app.hepta"
                source.write_bytes(source.read_bytes() + b"\n")
                return original(packet)
            with patch.object(self.native, "run", side_effect=changed), \
                    patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("raced source emitted")), \
                    self.assertRaisesRegex(ModulePackageRejected, "E_HIA_MODULE_PACKAGE_CHANGED"):
                build_locked_module_package(root, lock, root / "raced.o", native=self.native, target=TARGET)
            self.assertFalse((root / "raced.o").exists())

    def test_real_cli_lock_check_core_build_and_graph_identity_refusal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.package(root)
            common = [sys.executable, "-B", "-m", "hepta.hia_module_package",
                      "--directory", str(root), "--graph-manifest", str(self.manifest),
                      "--graph-manifest-sha256", self.manifest_sha256]
            def command(action, *extra):
                return subprocess.run([*common, action, *extra], cwd=ROOT, capture_output=True, timeout=30)
            created = command("lock")
            self.assertEqual(created.returncode, 0, created.stderr.decode())
            lock = json.loads(created.stdout)
            (root / "hia.lock.json").write_bytes(created.stdout)
            checked = command("check")
            self.assertEqual(checked.returncode, 0, checked.stderr.decode())
            self.assertEqual(json.loads(checked.stdout)["linked_core_sha256"], lock["linked_core_sha256"])
            core = command("core")
            self.assertEqual(core.returncode, 0, core.stderr.decode())
            self.assertEqual(verify_program(json.loads(core.stdout)).sha256, lock["linked_core_sha256"])
            output = root / "cli.o"
            built = command("build", "--output", str(output))
            self.assertEqual(built.returncode, 0, built.stderr.decode())
            self.assertEqual(json.loads(built.stdout)["binding"]["artifact_sha256"], sha256(output.read_bytes()).hexdigest())
            common[-1] = "0" * 64
            rejected = command("check")
            self.assertEqual(rejected.returncode, 2)
            self.assertEqual(json.loads(rejected.stderr)["code"], "E_HIA_MODULE_PACKAGE_GRAPH")
            self.assertEqual(rejected.stdout, b"")


if __name__ == "__main__":
    unittest.main()
