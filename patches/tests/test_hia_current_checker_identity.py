"""Physical source and RX controls for the current, finite checker domain.

The tiny return-zero image below exercises real mmap/mprotect/FFI identity.
It is not a compiled HIA semantic oracle. Package tests double only the package
metadata precondition; NativeHelpersBinding, manifests, source reads and actual
image construction/selection remain the production implementation.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import Context, copy_context
import ctypes
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_current_checker_identity as identity
from hepta import hia_current_checker_sources as sources
from hepta import hia_json_preflight_native as native
from hepta.hia_scalar_lowering_check import _CHECKER_INPUTS

ROOT = Path(__file__).resolve().parents[1]
RETURN_ZERO = bytes.fromhex("31c0c3")


@contextmanager
def changed_source(path, raw=None, mode=None):
    prior, prior_mode = path.read_bytes(), path.stat().st_mode & 511
    try:
        if raw is not None:
            path.write_bytes(raw)
        if mode is not None:
            path.chmod(mode)
        yield
    finally:
        path.write_bytes(prior)
        path.chmod(prior_mode)


class CurrentCheckerIdentityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="hia-current-checker-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def manifest(self, module=native, name="image"):
        folder = self.root / name
        folder.mkdir()
        (folder / "image.flat").write_bytes(RETURN_ZERO)
        record = {"schema": module.SCHEMA,
                  "source_sha256": sha256(module.SOURCE.read_bytes()).hexdigest(),
                  "image_path": "image.flat", "image_sha256": sha256(RETURN_ZERO).hexdigest(),
                  "compiler_sha256": "0" * 64}
        path = folder / "manifest.json"
        path.write_text(json.dumps(record))
        return path

    def package(self):
        from hepta import hia_default_native as default
        from hepta import hia_core_admission_native as admission
        manifest = self.manifest(admission, "admission")
        bundle = {"schema": "hepta.hia.native-helpers.v1", "target": "x86_64-linux-gnu",
                  "abi": "hepta.hia.foreign-buffer.v1", "helpers": [{
                      "selector": default.ADMISSION_OWNER[0],
                      "manifest_path": str(manifest),
                      "manifest_sha256": sha256(manifest.read_bytes()).hexdigest()}]}
        from hepta import hia_native_helpers as helpers
        bundle["schema"], bundle["target"], bundle["abi"] = helpers.SCHEMA, helpers.TARGET, helpers.ABI
        path = self.root / default.ADMISSION_BUNDLE_RESOURCE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(bundle))
        pins = ["0" * 64] * 15
        pins[14] = sha256(path.read_bytes()).hexdigest()
        return default, (self.root, pins, [])

    def test_current_inventory_keeps_original_inputs_and_all_ten_real_build_roles(self):
        with identity.checker_scope(_CHECKER_INPUTS) as scope:
            report = scope.finish()
            self.assertEqual(set(scope.sources.roles), set(sources.BUILD_ROLES))
            paths = {name for names in scope.sources.roles.values() for name in names}
            self.assertEqual(paths, set(sources.build_asset_paths()))
            self.assertTrue(paths <= set(scope.sources.raw))
            self.assertTrue({"hepta/" + name for name in _CHECKER_INPUTS} <= set(scope.sources.raw))
            self.assertTrue(any(name.endswith(".hiastd") for name in paths))
            self.assertTrue(any(name.endswith(".hiadat") for name in paths))
            self.assertTrue(any(name.endswith(".S") for name in paths))
            self.assertFalse(report["whole_native_stack_qualified"])
            self.assertFalse(report["native_semantic_refinement_proved"])
            report["sources"]["sources"].clear()
            self.assertTrue(scope.sources._identity["sources"])

    def test_physical_python_and_every_declared_native_source_kind_drift_are_refused(self):
        with identity.checker_scope(_CHECKER_INPUTS) as scope:
            paths = {name for values in scope.sources.roles.values() for name in values}
            representatives = {}
            for name in sorted(paths):
                representatives.setdefault(Path(name).suffix, ROOT / name)
            representatives["original-python"] = ROOT / "hepta/hia_initialization.py"
            for kind, path in representatives.items():
                with self.subTest(kind=kind), changed_source(path, path.read_bytes() + b"\n"), \
                     self.assertRaises(ValueError):
                    scope.finish()
            scope.finish()

    def test_mode_parent_alias_and_wrong_source_root_are_refused(self):
        with identity.checker_scope(_CHECKER_INPUTS) as scope:
            path = ROOT / sources.build_asset_paths()[0]
            with changed_source(path, mode=(path.stat().st_mode & 511) ^ 64), \
                 self.assertRaisesRegex(ValueError, "source changed"):
                scope.finish()
            source = native.SOURCE
            foreign = self.root / "same-source.hepta"
            foreign.write_bytes(source.read_bytes())
            with self.assertRaisesRegex(ValueError, "outside the captured"):
                scope.sources.source_identity(foreign)
            alias = self.root / "source-root"
            alias.symlink_to(ROOT, target_is_directory=True)
            with self.assertRaises((OSError, ValueError)):
                sources.read_source_record(alias / "hepta/hia_program.py")

    def test_role_authority_changes_even_without_a_changed_selected_image_are_refused(self):
        with identity.checker_scope(_CHECKER_INPUTS) as scope:
            path = ROOT / sources.CONTRACT
            with changed_source(path, path.read_bytes() + b"\n# late authority change\n"), \
                 self.assertRaisesRegex(ValueError, "source changed"):
                scope.finish()

    def test_capture_and_legal_first_verify_do_not_import_unselected_optional_owners(self):
        code = '''
import json,sys
from hepta.hia_current_checker_identity import checker_scope
from hepta.hia_scalar_lowering_check import _CHECKER_INPUTS,verify_scalar_lowering
from tests.test_hia_scalar_lowering_check import scalar_program
optional=('hepta.hia_machine_encoding_native','hepta.hia_core_emitter_native',
          'hepta.hia_core_lowering_native','hepta.hia_execution_observation_native')
absent={name for name in optional if name not in sys.modules}
assert absent
with checker_scope(_CHECKER_INPUTS) as scope:
 assert not (absent & set(sys.modules))
 scope.finish()
assert not (absent & set(sys.modules))
report=verify_scalar_lowering(scalar_program('int.add.wrap'))
assert report['status']=='verified'
assert not (absent & set(sys.modules))
print(json.dumps({'verified':True,'still_absent':sorted(absent)}))
'''
        run = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT,
                             capture_output=True, timeout=45)
        self.assertEqual(run.returncode, 0, run.stderr.decode())
        self.assertTrue(json.loads(run.stdout)["verified"])

    def test_real_installed_rx_and_exceptional_nested_tokens_keep_exact_prior_context(self):
        manifest = self.manifest()
        variables = (identity._SCOPES, native._CURRENT_CHECKER_IMAGE_OBSERVERS,
                     native._INPUT_IMAGE_SELECTIONS)
        def fresh_context():
            self.assertFalse(any(variable in copy_context() for variable in variables))
            with identity.checker_scope(_CHECKER_INPUTS) as outer:
                selected = native.installed_preflight(str(manifest))
                self.assertEqual(selected._entry(None, 0, None, 0, None, 0), 0)
                values = tuple(variable.get() for variable in variables)
                with self.assertRaisesRegex(RuntimeError, "control"):
                    with identity.checker_scope(_CHECKER_INPUTS):
                        self.assertIs(native.installed_preflight(str(manifest)), selected)
                        raise RuntimeError("control")
                self.assertEqual(tuple(variable.get() for variable in variables), values)
                report = outer.finish()
                self.assertEqual(len(report["observed_native_images"]), 1)
                self.assertTrue(report["observed_native_images"][0]["permissions"].startswith("r-x"))
            self.assertFalse(any(variable in copy_context() for variable in variables))
        Context().run(fresh_context)

    def test_absent_and_explicit_empty_selector_remain_distinct(self):
        name = "HEPTA_HIA_JSON_PREFLIGHT_MANIFEST"
        with patch.dict(os.environ):
            os.environ.pop(name, None)
            with identity.checker_scope(_CHECKER_INPUTS) as scope:
                os.environ[name] = ""
                with self.assertRaisesRegex(ValueError, "selection changed"):
                    scope.finish()
                del os.environ[name]
                scope.finish()

    def test_actual_rx_entry_mapping_size_digest_and_manifest_late_changes_are_refused(self):
        manifest = self.manifest()
        with identity.checker_scope(_CHECKER_INPUTS) as scope:
            selected = native.installed_preflight(str(manifest))
            other = native.NativeJsonPreflight(RETURN_ZERO, sha256(RETURN_ZERO).hexdigest())
            other._bind_manifest_source(selected.admitted_source_sha256)
            changes = {"_entry": other._entry, "_mapping": other._mapping,
                       "_image_size": selected._image_size + 1, "image_sha256": "f" * 64}
            for name, value in changes.items():
                prior = getattr(selected, name)
                try:
                    setattr(selected, name, value)
                    with self.subTest(field=name), self.assertRaises(ValueError):
                        scope.finish()
                finally:
                    setattr(selected, name, prior)
            with changed_source(manifest, manifest.read_bytes() + b"\n"), \
                 self.assertRaisesRegex(ValueError, "manifest changed"):
                scope.finish()
            scope.finish()

    def test_unknown_factory_and_same_bytes_from_another_source_root_are_refused(self):
        manifest = self.manifest()
        with identity.checker_scope(_CHECKER_INPUTS) as scope:
            selected = native.installed_preflight(str(manifest))
            foreign = self.root / "foreign.hepta"
            foreign.write_bytes(native.SOURCE.read_bytes())
            with self.assertRaisesRegex(ValueError, "outside the captured"):
                scope.observe(str(manifest), foreign, native.SCHEMA,
                              native.NativeJsonPreflight, selected, "installed")
            class Unreviewed(native.NativeHiaJsonImage):
                pass
            unknown = Unreviewed(RETURN_ZERO, sha256(RETURN_ZERO).hexdigest())
            unknown._bind_manifest_source(selected.admitted_source_sha256)
            with self.assertRaisesRegex(ValueError, "factory"):
                scope.observe(str(manifest), native.SOURCE, native.SCHEMA,
                              Unreviewed, unknown, "installed")

    def test_actual_cached_selection_cannot_switch_to_a_second_rx_owner(self):
        manifest = self.manifest()
        with identity.checker_scope(_CHECKER_INPUTS) as scope:
            original = native.installed_preflight(str(manifest))
            selected = native._INPUT_IMAGE_SELECTIONS.get()
            key, = selected
            replacement = native.NativeJsonPreflight(RETURN_ZERO, sha256(RETURN_ZERO).hexdigest())
            replacement._bind_manifest_source(original.admitted_source_sha256)
            try:
                selected[key] = replacement
                with self.assertRaisesRegex(ValueError, "owner was replaced"):
                    native.installed_preflight(str(manifest))
            finally:
                selected[key] = original
            scope.finish()

    def test_first_and_repeated_package_default_selections_keep_actual_distinct_owners(self):
        default, captured = self.package()
        with identity.checker_scope(_CHECKER_INPUTS) as scope, \
             patch.object(default, "_capture_package", return_value=captured):
            first, second = default.default_core_admission(), default.default_core_admission()
            self.assertIsNot(first, second)
            self.assertNotEqual(first._image_address, second._image_address)
            report = scope.finish()
            self.assertEqual(len(report["observed_native_images"]), 2)
            self.assertEqual({row["origin"] for row in report["observed_native_images"]}, {"package"})
            original = first._entry
            try:
                first._entry = second._entry
                with self.assertRaises(ValueError):
                    scope.finish()
            finally:
                first._entry = original

    def test_last_package_callback_cannot_hide_an_earlier_source_or_mapping_change(self):
        default, captured = self.package()
        with identity.checker_scope(_CHECKER_INPUTS) as scope, \
             patch.object(default, "_capture_package", return_value=captured):
            first, second = default.default_core_admission(), default.default_core_admission()
            binding = second._default_package_binding
            original_check = binding.check_files
            path = ROOT / "hepta/hia_initialization.py"
            raw = path.read_bytes()
            def late_source():
                original_check()
                path.write_bytes(raw + b"\n# late source callback\n")
            try:
                with patch.object(binding, "check_files", late_source), self.assertRaises(ValueError):
                    scope.finish()
            finally:
                path.write_bytes(raw)
            original_entry = first._entry
            def late_entry():
                original_check()
                first._entry = second._entry
            try:
                with patch.object(binding, "check_files", late_entry), self.assertRaises(ValueError):
                    scope.finish()
            finally:
                first._entry = original_entry
            scope.finish()

    def test_actual_pinned_bundle_index_replacement_is_refused_at_terminal(self):
        from hepta import hia_native_helpers as helpers
        manifest = self.manifest()
        value = {"schema": helpers.SCHEMA, "target": helpers.TARGET, "abi": helpers.ABI,
                 "helpers": [{"selector": "HEPTA_HIA_JSON_PREFLIGHT_MANIFEST",
                              "manifest_path": str(manifest),
                              "manifest_sha256": sha256(manifest.read_bytes()).hexdigest()}]}
        path = self.root / "bundle.json"
        path.write_text(json.dumps(value))
        with helpers.native_helpers_scope(str(path), sha256(path.read_bytes()).hexdigest()):
            with identity.checker_scope(_CHECKER_INPUTS) as scope:
                original = native.installed_preflight(str(manifest))
                key, = helpers._ACTIVE.images
                replacement = native.NativeJsonPreflight(RETURN_ZERO, sha256(RETURN_ZERO).hexdigest())
                replacement._bind_manifest_source(original.admitted_source_sha256)
                try:
                    helpers._ACTIVE.images[key] = replacement
                    with self.assertRaisesRegex(ValueError, "pinned image index"):
                        scope.finish()
                finally:
                    helpers._ACTIVE.images[key] = original


    @contextmanager
    def changed_entry_abi(self, entry, field, value):
        prior = getattr(entry, field)
        try:
            setattr(entry, field, value)
            yield
        finally:
            if field == "errcheck" and prior is None:
                del entry.errcheck
            else:
                setattr(entry, field, prior)

    @staticmethod
    def entry_abi_mutations():
        class ComparablePointer:
            def from_param(self, value):
                raise AssertionError("a changed ABI must never be invoked")
            def __eq__(self, other):
                return other is ctypes.c_void_p
        disguised = (ComparablePointer(), ctypes.c_uint64) * 3
        assert disguised == (ctypes.c_void_p, ctypes.c_uint64) * 3
        return (("restype", ctypes.c_uint32), ("argtypes", ()),
                ("argtypes", disguised),
                ("errcheck", lambda result, function, arguments: result))

    def test_in_place_callable_abi_changes_are_refused_before_first_observation(self):
        manifest = self.manifest()
        selected = native.NativeJsonPreflight(RETURN_ZERO, sha256(RETURN_ZERO).hexdigest())
        selected._bind_manifest_source(sha256(native.SOURCE.read_bytes()).hexdigest())
        for field, value in self.entry_abi_mutations():
            with self.subTest(field=field), self.changed_entry_abi(selected._entry, field, value):
                with identity.checker_scope(_CHECKER_INPUTS) as scope:
                    with self.assertRaisesRegex(identity.CurrentCheckerIdentityRejected, "callable ABI"):
                        scope.observe(str(manifest), native.SOURCE, native.SCHEMA,
                                      native.NativeJsonPreflight, selected, "installed")
            # A restored declaration remains legal; no changed-ABI call is executed.
            with identity.checker_scope(_CHECKER_INPUTS) as scope:
                scope.observe(str(manifest), native.SOURCE, native.SCHEMA,
                              native.NativeJsonPreflight, selected, "installed")
                self.assertEqual(selected._entry(None, 0, None, 0, None, 0), 0)
                self.assertEqual(len(scope.finish()["observed_native_images"]), 1)

    def test_in_place_callable_abi_changes_are_refused_at_terminal_with_same_rx_owner(self):
        manifest = self.manifest()
        with identity.checker_scope(_CHECKER_INPUTS) as scope:
            selected = native.installed_preflight(str(manifest))
            original_entry = selected._entry
            original_address = ctypes.cast(original_entry, ctypes.c_void_p).value
            original_image = selected._mapping[:]
            for field, value in self.entry_abi_mutations():
                with self.subTest(field=field), self.changed_entry_abi(original_entry, field, value):
                    self.assertIs(selected._entry, original_entry)
                    self.assertEqual(ctypes.cast(selected._entry, ctypes.c_void_p).value, original_address)
                    self.assertEqual(selected._mapping[:], original_image)
                    with self.assertRaisesRegex(identity.CurrentCheckerIdentityRejected, "callable ABI"):
                        scope.finish()
                self.assertEqual(len(scope.finish()["observed_native_images"]), 1)

    def test_late_package_callback_cannot_hide_an_in_place_callable_abi_change(self):
        default, captured = self.package()
        with identity.checker_scope(_CHECKER_INPUTS) as scope, \
             patch.object(default, "_capture_package", return_value=captured):
            first, second = default.default_core_admission(), default.default_core_admission()
            entry = first._entry
            binding = second._default_package_binding
            original_check, original_restype = binding.check_files, entry.restype

            def late_abi_change():
                original_check()
                entry.restype = ctypes.c_uint32

            try:
                with patch.object(binding, "check_files", late_abi_change):
                    with self.assertRaisesRegex(identity.CurrentCheckerIdentityRejected, "callable ABI"):
                        scope.finish()
                self.assertIs(first._entry, entry)
            finally:
                entry.restype = original_restype
            self.assertEqual(len(scope.finish()["observed_native_images"]), 2)



if __name__ == "__main__":
    unittest.main()
