"""Ordinary-file namespace controls; no native image, parent or Runtime qualified."""
import ast
from copy import deepcopy
from hashlib import sha1, sha256
import importlib.machinery
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from tools import hia_workspace_artifact_namespace as authored
from tools import hia_workspace_artifact_profile as product_profile
from tools import hia_workspace_artifact_transport as product_transport
from tests.test_hia_workspace_artifact_profile import RealFiles


EXPECTED = {"commit": "1" * 40, "tree": "2" * 40}
HEPTA_COMMIT = "3" * 40


class FixtureScope:
    """Data-only source inventory fixture. It is not a qualified Runtime."""
    def __init__(self, root, hepta_source=None):
        self.root = root
        self.hepta_source = root.parent / "hepta" if hepta_source is None else hepta_source
        self.hepta_commit = HEPTA_COMMIT
        self.hepta_observations = 0
        self._hepta_original = self._hepta_roots()
        self.verifications = 0
        files = {}
        for name in authored.REQUIRED_PATHS:
            path = root / name
            raw = path.read_bytes()
            info = path.stat(follow_symlinks=False)
            files[name] = {**authored.pin(raw), "mode": 0o644,
                           "physical": authored.scope_stamp(info),
                           "device": info.st_dev, "inode": info.st_ino,
                           "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns}
        self.document = {
            "schema": authored.SCOPE_SCHEMA, "profile": "NEUTRAL_SOURCE_FIXTURE_ONLY",
            "identity": dict(EXPECTED), "files": files, "directories": {},
            "physical_scope": "selected_execution_and_release_inputs_only",
            "whole_runtime_physical_inventory": False, "fixture_only": True}

    @staticmethod
    def _root_record(path):
        if not (path.is_absolute() and path.resolve(strict=True) == path):
            raise ValueError("fixture noncanonical root")
        chain = []
        for part in (Path("/"), *reversed(path.parents[:-1]), path):
            info = part.stat(follow_symlinks=False)
            chain.append({"path": str(part), "identity": [
                info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]})
        return {"path": str(path), "identity": chain[-1]["identity"], "ancestors": chain}

    def _hepta_roots(self):
        return {"runtime": self._root_record(self.root),
                "hepta": [self._root_record(self.hepta_source)]}

    def admit_hepta(self, source, expected):
        if (type(expected) is not str or expected != self.hepta_commit
                or Path(source) != self.hepta_source):
            raise ValueError("fixture Hepta source is not explicitly admitted")
        roots = self._hepta_roots()
        if roots != self._hepta_original:
            raise ValueError("fixture Hepta root identity changed")
        self.hepta_observations += 1
        return {"schema": "hepta.runtime.hepta-source-root-boundary.v1",
                "runtime_source": dict(EXPECTED), "hepta_commit": expected,
                "roots": roots, "runtime_tracked_names_excluded": True}

    @property
    def identity(self):
        return deepcopy(self.document["identity"])

    @property
    def inventory(self):
        return deepcopy(self.document["files"])

    def verify(self):
        # The loader under test, via RealFiles, performs the actual full-byte
        # physical reads. This fixture never grants Runtime or parent authority.
        self.verifications += 1
        return deepcopy(self.document)


class NamespaceControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name).resolve(strict=True) / "runtime"
        (self.root / "tests").mkdir(parents=True)
        self.hepta = self.root.parent / "hepta"
        self.hepta.mkdir()
        self.raws = {
            authored.SELF_PATH: Path(authored.__file__).read_bytes(),
            authored.SOURCES[0][1]: Path(product_transport.__file__).read_bytes(),
            authored.SOURCES[1][1]: Path(product_profile.__file__).read_bytes(),
        }
        for name, raw in self.raws.items():
            path = self.root / name
            path.write_bytes(raw);path.chmod(0o644)
        self.helper = types.ModuleType("_finite_namespace_control")
        self.helper.__file__ = str(self.root / authored.SELF_PATH)
        self.helper.__package__ = ""
        exec(compile(self.raws[authored.SELF_PATH], self.helper.__file__, "exec", dont_inherit=True),
             self.helper.__dict__)
        self.scope = FixtureScope(self.root)
        self.captures = RealFiles()
        self.capabilities = []
        self.original_namespace = {name: value for name, value in sys.modules.items()
                                   if name == authored.NAMESPACE or name.startswith(authored.NAMESPACE + ".")}
        self.assertEqual(self.original_namespace, {})

    def tearDown(self):
        for value in self.capabilities:
            try:
                value.close()
            except BaseException:
                pass
        # Only neutral fixture-owned names were introduced by these controls.
        for name in tuple(sys.modules):
            if name == authored.NAMESPACE or name.startswith(authored.NAMESPACE + "."):
                del sys.modules[name]
        self.temporary.cleanup()

    def load(self):
        result = self.helper.load_workspace_profile(
            self.scope, self.captures, dict(EXPECTED),
            hepta_source=self.hepta, hepta_commit=HEPTA_COMMIT)
        self.capabilities.append(result)
        return result

    def assert_unloaded(self):
        self.assertFalse(any(name == authored.NAMESPACE or name.startswith(authored.NAMESPACE + ".")
                             for name in sys.modules))

    def test_private_package_loads_without_using_or_modifying_product_tools(self):
        old_tools = sys.modules["tools"]
        old_path = tuple(old_tools.__path__)
        old_spec = old_tools.__spec__
        search_path = tuple(sys.path)
        poison = types.ModuleType("tools.hia_workspace_artifact_transport")
        poison.LiveOwner = object()
        with patch.dict(sys.modules, {"tools.hia_workspace_artifact_transport": poison}):
            value = self.load()
            package = sys.modules[authored.NAMESPACE]
            native = sys.modules[authored.NAMESPACE + ".hia_workspace_artifact_transport"]
            profile = sys.modules[authored.NAMESPACE + ".hia_workspace_artifact_profile"]
            self.assertIs(profile.LiveOwner, native.LiveOwner)
            self.assertIs(profile.OwnedCalls, native.OwnedCalls)
            self.assertIsNot(profile.LiveOwner, poison.LiveOwner)
            self.assertEqual(package.__path__, [])
            self.assertEqual(package.__spec__.submodule_search_locations, [])
            self.assertEqual(profile.__package__, authored.NAMESPACE)
            self.assertIs(sys.modules["tools.hia_workspace_artifact_transport"], poison)
            binding = value.check_files()
            self.assertFalse(binding["same_parent_qualification_issued"])
            self.assertFalse(binding["whole_native_delivery_qualified"])
            self.assertTrue(binding["source_namespace_only"])
            value.close()
        self.assertIs(sys.modules["tools"], old_tools)
        self.assertIs(old_tools.__spec__, old_spec)
        self.assertEqual(tuple(old_tools.__path__), old_path)
        self.assertEqual(tuple(sys.path), search_path)
        self.assert_unloaded()

    def test_both_relative_imports_reverse_to_complete_original_profile(self):
        raw = self.raws[authored.SOURCES[1][1]]
        text = raw.decode()
        first = "from .hia_workspace_artifact_transport import ("
        last = "from .hia_workspace_artifact_transport import create"
        self.assertEqual(text.count(first), 1)
        self.assertEqual(text.count(last), 1)
        old = text.replace(first, "from tools.hia_workspace_artifact_transport import (")
        old = old.replace(last, "from tools.hia_workspace_artifact_transport import create").encode()
        self.assertEqual(len(old), 28117)
        self.assertEqual(sha1(b"blob " + str(len(old)).encode() + b"\0" + old).hexdigest(),
                         "42edd05f45095389b5b1faec5ee8006b05817680")
        self.assertNotIn("from tools.hia_workspace_artifact_transport", text)

    def failure_handler(self, text, globals_dict):
        # Execute only the original exception handler in a neutral failure
        # function. No parent, installation, compiler, linker or loader is used.
        tree = ast.parse(text)
        original = next(node for node in tree.body
                        if isinstance(node, ast.FunctionDef) and node.name == "run_retained_payload_case")
        body = original.body[-1]
        self.assertIsInstance(body, ast.Try)
        self.assertEqual(len(body.handlers), 1)
        shell = ast.parse(
            "def probe(failure,output,calls,store,builds,replays,guard):\n"
            "    try:\n"
            "        raise failure\n"
            "    except BaseException as error:\n"
            "        pass\n")
        shell.body[0].body[0].handlers[0].body = deepcopy(body.handlers[0].body)
        ast.fix_missing_locations(shell)
        target = dict(globals_dict)
        exec(compile(shell, "<original-failure-handler-only>", "exec"), target)
        return target["probe"]

    def test_failure_handler_keeps_original_unknown_prefix_in_private_namespace(self):
        value = self.load()
        profile = sys.modules[authored.NAMESPACE + ".hia_workspace_artifact_profile"]
        text = self.raws[authored.SOURCES[1][1]].decode()
        old = text.replace("from .hia_workspace_artifact_transport import create",
                           "from tools.hia_workspace_artifact_transport import create")
        prefix = [{"index": 0, "status": "UNKNOWN", "request": {"sha256": "a" * 64},
                   "deadline_ns": 41, "fixture_only": True}]
        calls = types.SimpleNamespace(rows=prefix, unknown=True)
        store = types.SimpleNamespace(rows=[{"operation": "store-put", "status": "UNKNOWN"}], unknown=True)
        guard = types.SimpleNamespace(blocked={"CAS_file_open": 1})
        poison = types.ModuleType("tools.hia_workspace_artifact_transport")
        def unavailable(*args, **kwargs):
            raise AssertionError("product tools fallback is forbidden")
        poison.create = unavailable
        old_output = self.root.parent / "old-failure"
        new_output = self.root.parent / "new-failure"
        old_output.mkdir();new_output.mkdir()
        with patch.dict(sys.modules, {"tools.hia_workspace_artifact_transport": poison}):
            original_error = ValueError("neutral original delivery unknown")
            with self.assertRaises(ValueError) as old_error:
                self.failure_handler(old, vars(profile))(
                    original_error, old_output, calls, store, [], [], guard)
            self.assertIs(old_error.exception, original_error)
            self.assertFalse((old_output / "FAILURE.json").exists())
            self.assertEqual(getattr(original_error, "__notes__", []),
                             ["failure record persistence also failed: AssertionError"])
            actual_error = ValueError("neutral original delivery unknown")
            with self.assertRaises(ValueError) as observed:
                self.failure_handler(text, vars(profile))(
                    actual_error, new_output, calls, store, [], [], guard)
            self.assertIs(observed.exception, actual_error)
            self.assertFalse(getattr(actual_error, "__notes__", []))
        raw = (new_output / "FAILURE.json").read_bytes()
        report = json.loads(raw)
        self.assertEqual(report["status"], "UNKNOWN")
        self.assertEqual(report["native_calls"], prefix)
        self.assertEqual(report["native_store_calls"], store.rows)
        self.assertFalse(report["whole_native_delivery_qualified"])
        self.assertEqual((new_output / "FAILURE.json").stat().st_mode & 0o777, 0o600)
        value.check_files()

    def test_old_scope_without_each_explicit_source_is_refused_before_execution(self):
        saved = deepcopy(self.scope.document)
        for relative in authored.REQUIRED_PATHS:
            with self.subTest(missing=relative):
                self.scope.document = deepcopy(saved)
                del self.scope.document["files"][relative]
                with self.assertRaises(self.helper.NamespaceError):
                    self.load()
                self.assert_unloaded()
                self.assertEqual(self.captures.seen, {})
        self.scope.document = saved

    def test_runtime_identity_types_and_serialized_summary_cannot_load(self):
        bad = [None, {}, {"commit": True, "tree": "2" * 40},
               {"commit": "0" * 40, "tree": "2" * 40},
               {"commit": "3" * 40, "tree": "2" * 40},
               {"commit": "1" * 40, "tree": "2" * 40, "extra": False}]
        for identity in bad:
            with self.subTest(identity=identity), self.assertRaises(self.helper.NamespaceError):
                self.helper.load_workspace_profile(self.scope, self.captures, identity)
            self.assert_unloaded()
        with self.assertRaises(self.helper.NamespaceError):
            self.helper.load_workspace_profile(self.scope.document, self.captures, EXPECTED)

    def test_preexisting_private_root_or_descendant_is_not_overwritten(self):
        for name in (authored.NAMESPACE, authored.NAMESPACE + ".hia_workspace_artifact_transport"):
            foreign = types.ModuleType(name)
            with self.subTest(name=name), patch.dict(sys.modules, {name: foreign}):
                with self.assertRaises(self.helper.NamespaceError):
                    self.load()
                self.assertIs(sys.modules[name], foreign)
            self.assert_unloaded()

    def test_full_source_tail_mutation_symlink_and_hardlink_are_rejected(self):
        path = self.root / authored.SOURCES[0][1]
        raw = path.read_bytes()
        for kind in ("tail", "symlink", "hardlink"):
            with self.subTest(kind=kind):
                self.captures = RealFiles()
                saved = path.with_name("saved-" + kind)
                path.rename(saved)
                if kind == "tail":
                    path.write_bytes(raw + b"\n")
                    path.chmod(0o644)
                elif kind == "symlink":
                    path.symlink_to(saved.name)
                else:
                    os.link(saved, path)
                try:
                    with self.assertRaises((self.helper.NamespaceError, ValueError)):
                        self.load()
                    self.assert_unloaded()
                finally:
                    path.unlink()
                    saved.rename(path)
                    # This deliberate fixture mutation is never recertified as
                    # the old physical input. Next subcase gets a new fixture.
                    self.scope = FixtureScope(self.root)

    def test_same_bytes_replacement_is_not_the_original_captured_file(self):
        path = self.root / authored.SOURCES[1][1]
        other = path.with_name("replacement")
        other.write_bytes(path.read_bytes());other.chmod(0o644)
        os.replace(other, path)
        with self.assertRaises(self.helper.NamespaceError):
            self.load()
        self.assert_unloaded()

    def test_earlier_file_change_during_read_blocks_module_registration(self):
        changed = False
        def mutate(path):
            nonlocal changed
            if not changed and path == self.root / authored.SELF_PATH:
                changed = True
                target = self.root / authored.SOURCES[0][1]
                target.write_bytes(target.read_bytes() + b"\n")
        self.captures.after_read = mutate
        with self.assertRaises(self.helper.NamespaceError):
            self.load()
        self.assertTrue(changed)
        self.assert_unloaded()

    def test_loader_must_come_from_its_captured_runtime_path(self):
        original = self.helper.__file__
        self.helper.__file__ = str(self.root.parent / "external-copy.py")
        try:
            with self.assertRaises(self.helper.NamespaceError):
                self.load()
        finally:
            self.helper.__file__ = original
        self.assert_unloaded()

    def test_foreign_module_replacement_is_sticky_and_not_deleted_as_owned(self):
        value = self.load()
        name = authored.NAMESPACE + ".hia_workspace_artifact_transport"
        foreign = types.ModuleType(name)
        sys.modules[name] = foreign
        with self.assertRaises(self.helper.NamespaceError):
            value.check_files()
        with self.assertRaises(self.helper.NamespaceError):
            value.check_files()
        with self.assertRaises(self.helper.NamespaceError):
            value.close()
        self.assertIs(sys.modules[name], foreign)
        self.assertNotIn(authored.NAMESPACE, sys.modules)
        del sys.modules[name]

    def test_private_search_path_and_product_tools_change_are_rejected(self):
        value = self.load()
        package = sys.modules[authored.NAMESPACE]
        package.__path__.append("/neutral-unapproved-import-root")
        with self.assertRaises(self.helper.NamespaceError):
            value.check_files()
        with self.assertRaises(self.helper.NamespaceError):
            value.close()
        self.assert_unloaded()
        second = self.load()
        tools = sys.modules["tools"]
        old = tools.__path__
        tools.__path__ = list(old) + ["/neutral-unapproved-product-fallback"]
        try:
            with self.assertRaises(self.helper.NamespaceError):
                second.check_files()
        finally:
            tools.__path__ = old
        with self.assertRaises(self.helper.NamespaceError):
            second.close()
        self.assert_unloaded()

    def test_live_entry_code_and_transport_method_replacement_are_rejected(self):
        value = self.load()
        profile = sys.modules[authored.NAMESPACE + ".hia_workspace_artifact_profile"]
        original = profile.run_retained_payload_case.__code__
        def replacement(*args, **kwargs):
            return {"whole_native_delivery_qualified": True}
        profile.run_retained_payload_case.__code__ = replacement.__code__
        try:
            with self.assertRaises(self.helper.NamespaceError):
                value.check_files()
        finally:
            profile.run_retained_payload_case.__code__ = original
        with self.assertRaises(self.helper.NamespaceError):
            value.close()
        second = self.load()
        transport = sys.modules[authored.NAMESPACE + ".hia_workspace_artifact_transport"]
        original = transport.OwnedCalls.native.__code__
        transport.OwnedCalls.native.__code__ = replacement.__code__
        try:
            with self.assertRaises(self.helper.NamespaceError):
                second.check_files()
        finally:
            transport.OwnedCalls.native.__code__ = original
        with self.assertRaises(self.helper.NamespaceError):
            second.close()

    def test_post_load_source_change_is_sticky_after_bytes_restored(self):
        value = self.load()
        path = self.root / authored.SOURCES[1][1]
        raw = path.read_bytes()
        path.write_bytes(raw + b"\n")
        with self.assertRaises((self.helper.NamespaceError, ValueError)):
            value.check_files()
        path.write_bytes(raw)
        with self.assertRaises(self.helper.NamespaceError):
            value.check_files()
        with self.assertRaises(self.helper.NamespaceError):
            value.close()
        self.assert_unloaded()

    def test_runtime_binding_change_cannot_become_a_new_capture(self):
        value = self.load()
        original = deepcopy(self.scope.document)
        self.scope.document["identity"]["commit"] = "3" * 40
        with self.assertRaises(self.helper.NamespaceError):
            value.check_files()
        self.scope.document = original
        with self.assertRaises(self.helper.NamespaceError):
            value.check_files()
        with self.assertRaises(self.helper.NamespaceError):
            value.close()

    def test_actual_argument_refusal_consumes_one_attempt_and_never_mints_parent(self):
        value = self.load()
        # The real function rejects missing required arguments before any
        # parent/native operation. This is not an executed 26-command case.
        with self.assertRaises(TypeError):
            value.run()
        with self.assertRaisesRegex(self.helper.NamespaceError, "already attempted"):
            value.run()
        self.assertFalse(value.binding["same_parent_qualification_issued"])
        value.close()
        with self.assertRaises(self.helper.NamespaceError):
            value.check_files()
        self.assert_unloaded()

    def nested_hepta(self):
        self.hepta = self.root / "hia-source"
        self.hepta.mkdir()
        self.scope = FixtureScope(self.root, self.hepta)
        return self.hepta

    def test_admitted_nested_hepta_is_the_only_runtime_search_entry(self):
        hepta = self.nested_hepta()
        before = list(sys.path)
        with patch.object(sys, "path", [str(hepta), *before]):
            value = self.load()
            self.assertEqual(value.binding["hepta_source"], str(hepta))
            self.assertEqual(value.binding["hepta_commit"], HEPTA_COMMIT)
            self.assertEqual(value.binding["hepta_root_admission"],
                             self.scope.admit_hepta(hepta, HEPTA_COMMIT))
            self.assertFalse(value.binding["same_parent_qualification_issued"])
            self.assertGreaterEqual(self.scope.hepta_observations, 3)
            self.assertEqual(sys.path, [str(hepta), *before])
            value.check_files()
            value.close()
        self.assertEqual(sys.path, before)
        self.assert_unloaded()

    def test_unadmitted_nested_paths_and_aliases_are_rejected(self):
        external_alias = self.root.parent / "external-hepta-alias"
        external_alias.symlink_to(self.hepta, target_is_directory=True)
        (self.hepta / "tools").mkdir()
        for entry in (str(external_alias), str(self.hepta / "tools"),
                      str(self.hepta) + "/.", os.path.relpath(self.hepta, Path.cwd())):
            with self.subTest(external_entry=entry), patch.object(sys, "path", [entry, *sys.path]):
                with self.assertRaises(self.helper.NamespaceError):
                    self.load()
                self.assert_unloaded()
        hepta = self.nested_hepta()
        (hepta / "tools").mkdir()
        other = self.root / "unadmitted"
        other.mkdir()
        alias = self.root.parent / "hepta-alias"
        alias.symlink_to(hepta, target_is_directory=True)
        ancestor_alias = self.root.parent / "runtime-alias"
        ancestor_alias.symlink_to(self.root, target_is_directory=True)
        entries = [str(self.root), str(other), str(hepta / "tools"),
                   str(alias), str(ancestor_alias / "hia-source"),
                   str(hepta) + "/", str(hepta) + "/.",
                   os.path.relpath(hepta, Path.cwd())]
        before = list(sys.path)
        for entry in entries:
            with self.subTest(entry=entry), patch.object(sys, "path", [entry, *before]):
                with self.assertRaises(self.helper.NamespaceError):
                    self.load()
                self.assert_unloaded()
        for source in (alias, ancestor_alias / "hia-source",
                       str(hepta) + "/", str(hepta) + "/."):
            with self.subTest(source=str(source)), self.assertRaises(self.helper.NamespaceError):
                self.helper.load_workspace_profile(
                    self.scope, self.captures, dict(EXPECTED),
                    hepta_source=source, hepta_commit=HEPTA_COMMIT)
            self.assert_unloaded()

    def test_explicit_hepta_identity_and_root_receipt_are_required(self):
        for commit in (None, True, "0" * 40, EXPECTED["commit"], "4" * 40):
            with self.subTest(commit=commit), self.assertRaises((self.helper.NamespaceError, ValueError)):
                self.helper.load_workspace_profile(
                    self.scope, self.captures, dict(EXPECTED),
                    hepta_source=self.hepta, hepta_commit=commit)
            self.assert_unloaded()
        with self.assertRaises(self.helper.NamespaceError):
            self.helper.load_workspace_profile(self.scope, self.captures, dict(EXPECTED))
        valid = self.scope.admit_hepta(self.hepta, HEPTA_COMMIT)
        variants = []
        for key, value in (("hepta_commit", "4" * 40),
                           ("runtime_tracked_names_excluded", 1),
                           ("runtime_source", {"commit": "4" * 40, "tree": "2" * 40})):
            wrong = deepcopy(valid);wrong[key] = value;variants.append(wrong)
        wrong = deepcopy(valid);wrong["roots"]["hepta"][0]["path"] = str(self.root)
        variants.append(wrong)
        for row in variants:
            with self.subTest(receipt=row), patch.object(self.scope, "admit_hepta", return_value=row):
                with self.assertRaises(self.helper.NamespaceError):
                    self.load()
                self.assert_unloaded()

    def test_hepta_root_terminal_drift_and_run_binding_are_sticky(self):
        value = self.load()
        retained = self.hepta.with_name("old-hepta")
        self.hepta.rename(retained)
        self.hepta.mkdir()
        try:
            with self.assertRaises((self.helper.NamespaceError, ValueError)):
                value.check_files()
        finally:
            self.hepta.rmdir()
            retained.rename(self.hepta)
        with self.assertRaises(self.helper.NamespaceError):
            value.check_files()
        with self.assertRaises(self.helper.NamespaceError):
            value.close()
        self.assert_unloaded()
        next_value = self.load()
        other = self.root.parent / "wrong-product"
        other.mkdir()
        with self.assertRaisesRegex(self.helper.NamespaceError, "another Hepta"):
            next_value.run(hepta=other)
        with self.assertRaisesRegex(self.helper.NamespaceError, "already attempted"):
            next_value.run(hepta=self.hepta)
        self.assertFalse(next_value.binding["same_parent_qualification_issued"])
        next_value.close()


if __name__ == "__main__":
    unittest.main()
