"""Actual fresh emitter and current Android isolation/refusal controls."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools import hia_android_aarch64_current as current
from tools import hia_android_aarch64_bridge as bridge
from tools import hia_android_aarch64_sources as recipes
from tools import hia_android_visible_session as visibility

ROOT = Path(__file__).resolve().parents[1]


class CurrentAndroidTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected, _ = bridge.original_inputs(
            (ROOT / "tests/fixtures/hia_android_aarch64/original-linux-7c8.zip").read_bytes())

    def run_emitter(self, mutate=None, bad_core=False):
        temporary = tempfile.TemporaryDirectory(prefix="hia-current-android-control-")
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name); root = folder / "source"; root.mkdir()
        for name in current.SOURCE_PATHS:
            target = root / name; target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target); target.chmod((ROOT / name).stat().st_mode & 0o777)
        if mutate is not None:
            mutate(root)
        # Zero object IDs explicitly denote a source-only unit-test capsule.
        manifest = {"schema": current.PROFILE + ".source", "source_commit": "0" * 40,
                    "source_tree": "0" * 40, "direct_backend_reference": current.BACKEND_REFERENCE, "files": {}}
        for name in current.SOURCE_PATHS:
            _, row = current.read_file(root / name, 2 << 20)
            manifest["files"][name] = {key: row[key] for key in ("bytes", "sha256", "git_blob", "mode")}
        raw = current.canonical(manifest); source = folder / "SOURCE.json"; source.write_bytes(raw)
        core = folder / "core.json"; core.write_bytes(self.selected["core.json"] + (b" " if bad_core else b""))
        output = folder / "emitted"
        result = subprocess.run([sys.executable, "-I", "-B", str(root / "tools/emit_hia_android_aarch64_current.py"),
            "--source-manifest", str(source), "--source-manifest-sha256", sha256(raw).hexdigest(),
            "--core", str(core), "--output", str(output)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=30)
        return result, output

    def test_current_object_is_actually_emitted_with_complete_loaded_source_binding(self):
        result, output = self.run_emitter()
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual((output / "business.o").read_bytes(), self.selected["core.o"])
        row = json.loads((output / "EMISSION.json").read_bytes())
        self.assertTrue(row["fresh_emission"])
        self.assertFalse(row["llvm_imported"])
        self.assertFalse(row["external_object_compiler_or_assembler"])
        self.assertIn("hepta/hia_machine_aarch64_direct.py", row["loaded_source_paths"])
        self.assertEqual(set(row["loaded_sources"]), set(row["loaded_source_paths"]))
        self.assertEqual(row["core"]["sha256"], bridge.CORE_SHA256)

    def test_external_business_compiler_cannot_replace_current_emission(self):
        def mutate(root):
            path = root / "hepta/hia_machine_aarch64_direct.py"
            path.write_bytes(path.read_bytes() + b"\nimport subprocess\nsubprocess.run(['/bin/true'],check=True)\n")
        result, output = self.run_emitter(mutate)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"external process", result.stderr)
        self.assertFalse((output / "business.o").exists())

    def test_llvm_import_is_refused_before_emission(self):
        def mutate(root):
            path = root / "hepta/hia_machine_aarch64_direct.py"
            path.write_bytes(path.read_bytes() + b"\nimport llvmlite\n")
        result, output = self.run_emitter(mutate)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"forbidden business backend", result.stderr)
        self.assertFalse((output / "business.o").exists())

    def test_changed_business_core_cannot_enter_the_frozen_finite_bridge(self):
        result, output = self.run_emitter(bad_core=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"same exact business Core", result.stderr)
        self.assertFalse(output.exists())

    def test_activity_adaptation_has_a_whole_inverse_and_keeps_every_native_guard(self):
        retained = {name: (ROOT / "examples/hia_android_aarch64/retained" / name).read_bytes()
                    for name in ("caller.c", "MainActivity.java", "AndroidManifest.xml")}
        original = recipes.generate(self.selected, retained)
        lease = (ROOT / "examples/hia_android_aarch64/current/HiaVisibleSession.java").read_bytes()
        for package in (current.PACKAGE, current.WORKSPACE_PACKAGE,
                current.selected_package(native_workspace=False, suffix='public1'),
                current.selected_package(native_workspace=True, suffix='public1')):
            generated = current.current_sources(original, visibility=visibility, lease_java=lease, package=package)
            for name, raw in original.items():
                if name == "MainActivity.java":
                    self.assertEqual(visibility.inverse(generated[name]).replace(package.encode(), bridge.PACKAGE.encode()), raw)
                elif name == "AndroidManifest.xml":
                    self.assertEqual(generated[name].replace(package.encode(), bridge.PACKAGE.encode()), raw)
                else:
                    self.assertEqual(generated[name], raw)
            self.assertEqual(generated['HiaVisibleSession.java'].replace(package.encode(), current.PACKAGE.encode()), lease)

    def test_current_package_path_cannot_admit_the_prior_app(self):
        path = b"package:/data/app/~~abc=/org.hepta.directarm64.currentvisible-def=/base.apk\n"
        self.assertTrue(current.installed_package_paths(path)[0].endswith("/base.apk"))
        with self.assertRaisesRegex(ValueError, "exact current package"):
            current.installed_package_paths(path.replace(current.PACKAGE.encode(), bridge.PACKAGE.encode()))

    def test_new_observation_package_suffix_is_finite_canonical_and_exact(self):
        for native, base in ((False, current.PACKAGE), (True, current.WORKSPACE_PACKAGE)):
            for empty in (None, ''):
                self.assertEqual(current.selected_package(native_workspace=native, suffix=empty), base)
            for suffix in ('a', 'public20261206a', 'z' * 32):
                package = current.selected_package(native_workspace=native, suffix=suffix)
                self.assertEqual(package, base + '.' + suffix)
                self.assertEqual(current.package_scope(package), 'workspace' if native else 'current')
                raw = ('package:/data/app/~~abc=/' + package + '-def=/base.apk\n').encode()
                self.assertTrue(current.installed_package_paths(raw, package=package)[0].endswith('/base.apk'))
                with self.assertRaisesRegex(ValueError, 'exact current package'):
                    current.installed_package_paths(raw, package=base)
            for bad in ('.', '..', 'a.b', 'a/b', 'a-b', 'a_b', '1a', 'A', 'aB', 'ä', 'a\u200b', 'a\n', 'a' * 33):
                with self.subTest(native=native, suffix=bad):
                    with self.assertRaisesRegex(ValueError, 'package suffix'):
                        current.selected_package(native_workspace=native, suffix=bad)
                    with self.assertRaisesRegex(ValueError, 'package suffix'):
                        current.package_scope(base + '.' + bad)
        for forbidden in ('org.hepta.directarm64.v9', 'org.hepta.directarm64.current', 'com.example.other'):
            with self.assertRaisesRegex(ValueError, 'package prefix'):
                current.package_scope(forbidden)


if __name__ == "__main__":
    unittest.main()
