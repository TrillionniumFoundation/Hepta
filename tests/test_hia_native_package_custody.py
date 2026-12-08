"""Real Git and physical-source controls; fixtures grant no cold qualification."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch

from tools import hia_native_package_custody as custody
from tools import build_hia_default_release as wheel


class NativePackageCustodyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-package-custody-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.git("init", "-q")
        self.git("config", "user.name", "Package custody controls")
        self.git("config", "user.email", "package-custody@example.invalid")
        self.captured = {
            "native/owner.hepta": b"fixture only; never executed\n",
            "hepta/owner.py": b"# import library fixture\n",
            "tools/author.py": b"# orchestration fixture\n",
            "hepta/native/carrier_image_dispatch.inc": b"/* mechanical source fixture */\n",
        }
        for name, raw in self.captured.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.commit()
        self.compiler = b"custody data only; not a qualified compiler"
        self.sources = {"native/owner.hepta": sha256(self.captured["native/owner.hepta"]).hexdigest()}
        self.cold_head = "a" * 40
        self.report = {
            "schema": "hepta.hia.selfhost-cold-replay.v2",
            "generation_sha256": [sha256(self.compiler).hexdigest()] * 3,
            "source_manifest": self.sources,
        }
        self.names = tuple(sorted(self.captured))

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, stderr=subprocess.PIPE)

    def commit(self):
        self.git("add", "--all")
        self.git("commit", "-qm", "fixture custody inputs")

    def capture(self, *, captured=None, names=None):
        return custody.capture_package_custody(
            self.compiler, json.dumps(self.report).encode(), self.sources,
            self.captured if captured is None else captured,
            self.names if names is None else names,
            root=self.root, cold_source_head=self.cold_head)

    def test_exact_native_map_and_separate_complete_host_git_domain(self):
        value = self.capture()
        self.assertEqual(value["native_inputs"].keys(), self.sources.keys())
        self.assertEqual(set(value["host_package_and_authoring_inputs"]),
                         set(self.captured) - set(self.sources))
        self.assertEqual(value["cold_source_head"], self.cold_head)
        self.assertEqual(value["host_source_head"], self.git("rev-parse", "HEAD").decode().strip())
        self.assertNotEqual(value["cold_source_head"], value["host_source_head"])
        self.assertIs(value["host_package_is_native_qualified"], False)
        self.assertIs(value["whole_native_delivery_qualified"], False)
        for name, row in (value["native_inputs"] | value["host_package_and_authoring_inputs"]).items():
            self.assertEqual(self.git("cat-file", "blob", row["git_blob"]), self.captured[name])

    def test_dirty_and_staged_host_files_cannot_borrow_native_scope(self):
        self.captured["tools/author.py"] += b"# changed\n"
        (self.root / "tools/author.py").write_bytes(self.captured["tools/author.py"])
        for staged in (False, True):
            if staged:
                self.git("add", "tools/author.py")
            with self.subTest(staged=staged), self.assertRaises(ValueError):
                self.capture()

    def test_assume_unchanged_does_not_hide_changed_source(self):
        self.git("update-index", "--assume-unchanged", "tools/author.py")
        self.captured["tools/author.py"] += b"# changed\n"
        (self.root / "tools/author.py").write_bytes(self.captured["tools/author.py"])
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=no"), b"")
        with self.assertRaises(ValueError):
            self.capture()

    def test_changed_native_input_cannot_use_a_clean_new_git_commit(self):
        self.captured["native/owner.hepta"] += b"# changed\n"
        (self.root / "native/owner.hepta").write_bytes(self.captured["native/owner.hepta"])
        self.commit()
        with self.assertRaisesRegex(ValueError, "original cold"):
            self.capture()

    def test_missing_native_input_cannot_be_relabelled_as_package_data(self):
        self.sources.clear()
        with self.assertRaisesRegex(ValueError, "absent from native authority"):
            self.capture()

    def test_unknown_native_include_is_not_a_mechanical_transport_exception(self):
        name = "hepta/native/arbitrary.inc"
        raw = b"unqualified native input\n"
        (self.root / name).write_bytes(raw)
        self.commit()
        with self.assertRaisesRegex(ValueError, "absent from native authority"):
            self.capture(captured={**self.captured, name: raw}, names=tuple(sorted((*self.names, name))))

    def test_compiler_and_entire_native_report_map_are_exact(self):
        self.report["generation_sha256"][1] = "0" * 64
        with self.assertRaises(ValueError):
            self.capture()
        self.report["generation_sha256"][1] = sha256(self.compiler).hexdigest()
        self.report["source_manifest"] = {}
        with self.assertRaises(ValueError):
            self.capture()

    def test_modes_and_symlinks_are_bound_to_actual_git_objects(self):
        path = self.root / "tools/author.py"
        self.git("config", "core.filemode", "false")
        path.chmod(0o755)
        with self.assertRaises(ValueError):
            self.capture()
        path.chmod(0o644)
        raw = path.read_bytes()
        path.rename(path.with_suffix(".original"))
        path.symlink_to("author.original")
        self.commit()
        self.assertEqual(path.read_bytes(), raw)
        with self.assertRaises(ValueError):
            self.capture()

    def test_late_bytes_or_commit_change_changes_the_complete_receipt(self):
        original = self.capture()
        (self.root / "unrelated.txt").write_bytes(b"new tree\n")
        self.commit()
        self.assertNotEqual(self.capture(), original)
        (self.root / "tools/author.py").write_bytes(b"late physical bytes\n")
        with self.assertRaises(ValueError):
            self.capture()

    def test_inventory_uses_all_tracked_python_and_explicit_manifest(self):
        for name, raw in {
            "setup.py": b"# setup fixture\n",
            "pyproject.toml": b"# backend fixture\n",
            "MANIFEST.in": b"include native/owner.hepta\n",
            "tools/late_import.py": b"# included despite not currently imported\n",
            "hepta/empty.py": b"",
        }.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.commit()
        names, captured = custody._inventory(self.root)
        self.assertIn("hepta/empty.py", names)
        self.assertIn("native/owner.hepta", names)
        self.assertNotIn("tools/late_import.py", names)
        self.assertIn("tools/late_import.py", captured)
        (self.root / "MANIFEST.in").write_text("recursive-include hepta *\n")
        with self.assertRaises(ValueError):
            custody._inventory(self.root)

    def test_inventory_rejects_missing_unsafe_and_mutable_inputs(self):
        for names in ((), tuple(reversed(self.names)), (*self.names, self.names[0]),
                      (*self.names, "absent")):
            with self.subTest(names=names), self.assertRaises(ValueError):
                self.capture(names=names)
        for name in ("../outside.py", "/absolute", "tools//author.py"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.capture(captured={name: b"bad"}, names=(name,))
        with self.assertRaises(ValueError):
            self.capture(captured={**self.captured, "tools/author.py": bytearray(b"mutable")})

    def test_foreign_loaded_namespace_and_module_are_rejected(self):
        namespace = types.ModuleType("tools")
        namespace.__path__ = [str(self.root / "tools")]
        local = types.ModuleType("tools.author")
        local.__file__ = str(self.root / "tools/author.py")
        with patch.object(custody.sys, "modules", {"tools": namespace, "tools.author": local}):
            custody._loaded_sources(self.root, self.captured)
            local.__file__ = str(self.root.parent / "foreign.py")
            with self.assertRaises(ValueError):
                custody._loaded_sources(self.root, self.captured)
            local.__file__ = str(self.root / "tools/author.py")
            namespace.__path__.append(str(self.root.parent))
            with self.assertRaises(ValueError):
                custody._loaded_sources(self.root, self.captured)

    def test_new_host_sources_are_explicitly_registered(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        lines = (wheel.ROOT / "MANIFEST.in").read_text().splitlines()
        for name in ("tools/hia_native_package_custody.py", "tests/test_hia_native_package_custody.py"):
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertEqual(lines.count("include " + name), 1)

    def test_backend_selects_the_declared_domain_and_actual_generation_reader(self):
        # Execute the exact selector body with controlled entry completions.
        # No fixture or mock report is treated as a native qualification.
        from tools import hia_release_contract, hia_cold_compiler, replay_hia_native_cold
        source = (wheel.ROOT / "tools/hia_wheel_backend.py").read_bytes()
        tree = ast.parse(source)
        selected = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                        and node.name == "_select_cold_inputs")
        namespace = {"Path": Path, "__file__": str(wheel.ROOT / "tools/hia_wheel_backend.py")}
        from unittest.mock import Mock
        namespace["_cold_inputs"] = Mock(return_value=("host-compiler", "host-report"))
        exec(compile(ast.Module(body=[selected], type_ignores=[]), str(wheel.ROOT / "tools/hia_wheel_backend.py"), "exec"), namespace)
        with (patch.object(hia_release_contract, "validate_release_contract", return_value={"controlled": True}),
              patch.object(hia_release_contract, "source_domain", return_value="native"),
              patch.object(replay_hia_native_cold, "replay") as replay,
              patch.object(hia_cold_compiler, "compiler_from_cold_report", return_value="actual-B3-location") as read):
            self.assertEqual(namespace["_select_cold_inputs"](self.root),
                             ("actual-B3-location", self.root / "cold.json"))
            replay.assert_called_once_with(self.root / "cold.json")
            read.assert_called_once_with(self.root / "cold.json")
            namespace["_cold_inputs"].assert_not_called()
        with (patch.object(hia_release_contract, "validate_release_contract", return_value={"controlled": True}),
              patch.object(hia_release_contract, "source_domain", return_value="hosted")):
            self.assertEqual(namespace["_select_cold_inputs"](self.root),
                             ("host-compiler", "host-report"))
            namespace["_cold_inputs"].assert_called_once_with(self.root)

    def test_original_hosted_inputs_and_wheel_member_checks_remain_exact(self):
        original = subprocess.check_output(
            ["git", "show", "036a05d9ac86884b0a2402999b27e927998ac8c7:tools/build_hia_default_release.py"],
            cwd=wheel.ROOT)
        before = ast.parse(original)
        current = ast.parse((wheel.ROOT / "tools/build_hia_default_release.py").read_bytes())
        for name in ("_inputs", "_wheel_contents"):
            select = lambda tree: next(node for node in tree.body
                                      if isinstance(node, ast.FunctionDef) and node.name == name)
            self.assertEqual(ast.dump(select(before), include_attributes=False),
                             ast.dump(select(current), include_attributes=False))

    def _builder_fixture(self):
        # Only the existing data-only Git fixture is used here.  A constructed
        # test object grants no native qualification or execution evidence.
        value = object.__new__(custody.NativePackageSourceCustody)
        value.root = self.root
        value._compiler_bytes = self.compiler
        value._cold = types.SimpleNamespace(
            report_bytes=json.dumps(self.report).encode(), sources=self.sources)
        value._captured = dict(self.captured)
        value._receipt_bytes = custody._canonical(self.capture())
        return value

    def _verify_builder_fixture(self, value, **changes):
        request = {"root": self.root, "compiler_bytes": self.compiler,
                   "cold_bytes": json.dumps(self.report).encode(),
                   "sources": self.sources, "captured": dict(self.captured)}
        request.update(changes)
        def actual_git_readback():
            if custody._canonical(self.capture()) != value._receipt_bytes:
                raise ValueError("fixture actual Git custody changed")
        with patch.object(value, "verify_unchanged", side_effect=actual_git_readback):
            return custody.verify_package_build_inputs(value, **request)

    def test_builder_custody_keeps_native_and_actual_host_git_inputs_distinct(self):
        value = self._builder_fixture()
        result = self._verify_builder_fixture(value)
        self.assertEqual(set(result["native_inputs"]), set(self.sources))
        self.assertEqual(set(result["host_package_and_authoring_inputs"]),
                         set(self.captured) - set(self.sources))
        self.assertEqual(result["package_input_custody_sha256"],
                         sha256(value._receipt_bytes).hexdigest())
        self.assertFalse(result["host_package_is_native_qualified"])
        self.assertFalse(result["whole_native_delivery_qualified"])

    def test_builder_custody_refuses_imitation_and_subclass_before_callbacks(self):
        class Imitation:
            def verify_context(self, *arguments):
                self.fail("imitation callback entered")
        class Derived(custody.NativePackageSourceCustody):
            pass
        for value in (None, {}, Imitation(), object.__new__(Derived)):
            with self.subTest(value=type(value)), self.assertRaisesRegex(
                    ValueError, "exact native package source custody"):
                custody.verify_package_build_inputs(value, root=self.root,
                    compiler_bytes=self.compiler, cold_bytes=b"fixture",
                    sources=self.sources, captured=self.captured)

    def test_builder_custody_binds_root_compiler_report_and_complete_native_map(self):
        value = self._builder_fixture()
        variants = ({"root": self.root.parent}, {"compiler_bytes": self.compiler + b"x"},
                    {"cold_bytes": b"changed"}, {"sources": {}})
        for change in variants:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self._verify_builder_fixture(value, **change)

    def test_builder_custody_refuses_missing_changed_and_mutable_inputs(self):
        value = self._builder_fixture()
        for captured in ({}, {"tools/absent.py": b"absent"},
                         {"tools/author.py": self.captured["tools/author.py"] + b"x"},
                         {"native/owner.hepta": self.captured["native/owner.hepta"] + b"x"},
                         {"tools/author.py": bytearray(self.captured["tools/author.py"])},
                         {"../tools/author.py": b"bad"}):
            with self.subTest(captured=list(captured)), self.assertRaises(ValueError):
                self._verify_builder_fixture(value, captured=captured)

    def test_builder_custody_rechecks_real_late_host_bytes_and_git_head(self):
        value = self._builder_fixture()
        self._verify_builder_fixture(value)
        (self.root / "tools/author.py").write_bytes(b"late bytes\n")
        with self.assertRaises(ValueError):
            self._verify_builder_fixture(value)
        (self.root / "tools/author.py").write_bytes(self.captured["tools/author.py"])
        self.git("commit", "--allow-empty", "-qm", "new exact commit")
        with self.assertRaises(ValueError):
            self._verify_builder_fixture(value)

    def test_source_cli_and_binder_refuse_fake_package_custody_before_output(self):
        from tools import build_hia_source_build as seed
        from tools import build_hia_cli_native as cli
        from tools import build_hia_safe_core_binder as binder
        from tools import build_hia_json_preflight as preflight
        compiler, cold = self.root / "compiler", self.root / "cold"
        compiler.write_bytes(b"data-only compiler")
        cold.write_bytes(b"data-only cold")
        calls = (
            (seed, lambda out: seed._build_captured(
                out, compiler, cold, package_custody=object())),
            (cli, lambda out: cli.build(out, compiler, cold, package_custody=object())),
            (binder, lambda out: binder.build(
                out, compiler, cold, package_custody=object())),
            (preflight, lambda out: preflight.build_batch(
                out, compiler, cold, candidates=["preflight"], package_custody=object())),
        )
        source = preflight.ROOT / "examples/hia_bootstrap/json_preflight.hepta"
        admitted = {source.relative_to(preflight.ROOT).as_posix():
                    sha256(source.read_bytes()).hexdigest()}
        for number, (module, call) in enumerate(calls):
            output = self.root / ("refused-output-" + str(number))
            with (self.subTest(module=module.__name__),
                  patch.object(module, "admit_cold_build", return_value=admitted),
                  self.assertRaisesRegex(ValueError, "exact native package source custody")):
                call(output)
            self.assertFalse(output.exists())

    def test_original_source_cli_and_binder_source_map_guards_still_reject(self):
        from tools import build_hia_source_build as seed
        from tools import build_hia_cli_native as cli
        from tools import build_hia_safe_core_binder as binder
        compiler, cold = self.root / "compiler", self.root / "cold"
        compiler.write_bytes(b"data-only compiler")
        cold.write_bytes(b"data-only cold")
        calls = (
            (seed, lambda out: seed._build_captured(out, compiler, cold),
             "source builder source missing from matching cold contract"),
            (cli, lambda out: cli.build(out, compiler, cold),
             "CLI bundle inputs are outside the matching current cold closure"),
            (binder, lambda out: binder.build(out, compiler, cold),
             "Safe Core binder input differs from admitted cold source"),
        )
        for number, (module, call, message) in enumerate(calls):
            output = self.root / ("legacy-refused-output-" + str(number))
            with (self.subTest(module=module.__name__),
                  patch.object(module, "admit_cold_build", return_value={}),
                  self.assertRaisesRegex(ValueError, message)):
                call(output)
            self.assertFalse(output.exists())

    def test_builder_inventory_captures_all_native_inputs_and_explicit_host_data(self):
        native = "native/private_transport.S"
        host = "tools/fixed_table.json"
        added = {
            native: b"mechanical input fixture; never executed\n",
            host: b'{"fixture":true}\n',
            "setup.py": b"# setup fixture\n",
            "pyproject.toml": b"# backend fixture\n",
            "MANIFEST.in": b"include native/owner.hepta\n",
        }
        for name, raw in added.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.commit()
        native_sources = {**self.sources, native: sha256(added[native]).hexdigest()}
        with patch.object(custody, "HOST_BUILD_INPUTS", (host,)):
            names, captured = custody._inventory(self.root, native_sources=native_sources)
            self.assertNotIn(native, names)
            self.assertNotIn(host, names)
            self.assertEqual(captured[native], added[native])
            self.assertEqual(captured[host], added[host])
            (self.root / host).unlink()
            with self.assertRaises(ValueError):
                custody._inventory(self.root, native_sources=native_sources)


class OptionalTargetPackageCustodyTests(unittest.TestCase):
    """Actual Git package custody never lends Linux authority to another target."""

    setUp = NativePackageCustodyTests.setUp
    git = NativePackageCustodyTests.git
    commit = NativePackageCustodyTests.commit
    capture = NativePackageCustodyTests.capture
    _builder_fixture = NativePackageCustodyTests._builder_fixture
    _verify_builder_fixture = NativePackageCustodyTests._verify_builder_fixture

    def add_targets(self, names=None, *, declared=True):
        names = sorted(custody.OPTIONAL_TARGET_SOURCES if names is None else names)
        for name in names:
            self.captured[name] = b"package-only target fixture; never executed\n"
        self.captured["MANIFEST.in"] = "".join(
            "include " + name + "\n" for name in names if declared).encode()
        for name, raw in self.captured.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.names = tuple(sorted(self.captured))
        self.commit()
        return names

    def test_declared_target_sources_have_separate_exact_git_custody(self):
        names = self.add_targets()
        original_report = deepcopy(self.report)
        value = self.capture()
        self.assertEqual(self.report, original_report)
        self.assertEqual(set(value["native_inputs"]), set(self.sources))
        self.assertEqual(set(value["optional_target_package_inputs"]), set(names))
        self.assertFalse(value["optional_target_package_is_native_qualified"])
        self.assertFalse(value["host_package_is_native_qualified"])
        self.assertFalse(value["whole_native_delivery_qualified"])
        domains = ("native_inputs", "optional_target_package_inputs",
                   "host_package_and_authoring_inputs")
        self.assertEqual(sum(len(value[key]) for key in domains), len(self.captured))
        for name, row in value["optional_target_package_inputs"].items():
            self.assertNotIn(name, value["native_inputs"])
            self.assertNotIn(name, value["host_package_and_authoring_inputs"])
            self.assertEqual(self.git("cat-file", "blob", row["git_blob"]),
                             self.captured[name])
            self.assertEqual(row["git_mode"], "100644")

    def test_known_target_name_requires_its_exact_manifest_declaration(self):
        name = "examples/hia_bootstrap/selfhost_aarch64.hepta"
        self.add_targets([name], declared=False)
        with self.assertRaisesRegex(ValueError, "exact declared package member"):
            self.capture()
        raw = ("include " + name + "\n") * 2
        self.captured["MANIFEST.in"] = raw.encode()
        (self.root / "MANIFEST.in").write_bytes(raw.encode())
        self.commit()
        with self.assertRaisesRegex(ValueError, "exact declared package member"):
            self.capture()

    def test_optional_source_must_be_in_the_captured_package_member_set(self):
        name = self.add_targets(["tests/hia_aarch64_codegen_abi_caller.S"])[0]
        with self.assertRaisesRegex(ValueError, "exact declared package member"):
            self.capture(names=tuple(n for n in self.names if n != name))
        without_manifest = {n: raw for n, raw in self.captured.items()
                            if n != "MANIFEST.in"}
        with self.assertRaisesRegex(ValueError, "captured package manifest"):
            self.capture(captured=without_manifest, names=tuple(sorted(without_manifest)))

    def test_manifest_cannot_add_an_unknown_native_target_or_hia_author(self):
        names = (
            "examples/hia_bootstrap/selfhost_aarch64_unknown.hepta",
            "authoring/aarch64_darwin_leaf_owner/unknown.hia",
            "authoring/aarch64_darwin_abi/unknown.S",
            "hepta/native/unknown_target.inc",
        )
        for name in names:
            with self.subTest(name=name):
                self.add_targets([name])
                with self.assertRaisesRegex(ValueError, "absent from native authority"):
                    self.capture()

    def test_optional_source_cannot_use_nonexplicit_manifest_directives(self):
        self.add_targets(["examples/hia_bootstrap/selfhost_aarch64.hepta"])
        self.captured["MANIFEST.in"] += b"recursive-include examples *.hepta\n"
        (self.root / "MANIFEST.in").write_bytes(self.captured["MANIFEST.in"])
        self.commit()
        with self.assertRaisesRegex(ValueError, "explicit source manifest"):
            self.capture()

    def test_optional_source_physical_mode_and_hidden_dirty_bytes_are_bound(self):
        name = self.add_targets(["examples/hia_bootstrap/selfhost_aarch64.hepta"])[0]
        path = self.root / name
        self.git("config", "core.filemode", "false")
        path.chmod(0o755)
        with self.assertRaises(ValueError):
            self.capture()
        path.chmod(0o644)
        self.git("update-index", "--assume-unchanged", name)
        path.write_bytes(self.captured[name] + b"changed")
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=no"), b"")
        with self.assertRaises(ValueError):
            self.capture()

    def test_optional_package_sources_cannot_enter_native_builder_inputs(self):
        name = self.add_targets(["examples/hia_bootstrap/selfhost_aarch64.hepta"])[0]
        value = self._builder_fixture()
        native_and_host = {n: raw for n, raw in self.captured.items() if n != name}
        result = self._verify_builder_fixture(value, captured=native_and_host)
        self.assertEqual(set(result["native_inputs"]), set(self.sources))
        with self.assertRaisesRegex(ValueError, "outside this native builder authority"):
            self._verify_builder_fixture(value, captured={name: self.captured[name]})



def load_tests(loader, tests, pattern):
    # Preserve the complete original class and its original guard input domain.
    from tools.hia_native_package_source_history import retain_original_guard_suite
    return retain_original_guard_suite(tests, Path(__file__).resolve().parents[1])


if __name__ == "__main__":
    unittest.main()
