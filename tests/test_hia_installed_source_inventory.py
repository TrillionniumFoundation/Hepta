"""Finite tests of the actual installation_manifest source-inventory function.

Only that captured function and the candidate enumerator are compiled. Backend
selection imports are inert, explicit stubs; no Core verifier, native image,
worker, package build or installation is executed.
"""
import argparse
import ast
import builtins
from contextlib import contextmanager
import errno
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import sys
import types
import unittest
from unittest.mock import patch

RESOURCE_GROUPS = (
    "NATIVE_SOURCE_FILES", "SOURCE_BUILD_FILES", "COMPILER_BUILD_FILES",
    "SCALAR_LEAF_BUILD_FILES", "PUBLICATION_BUILD_FILES", "BACKEND_BUILD_FILES",
    "EMITTER_BUILD_FILES", "BYTE_WRAPPER_BUILD_FILES", "MACHINE_OBJECT_BUILD_FILES",
    "EXECUTION_OBSERVATION_BUILD_FILES", "CONTINUATION_BUILD_FILES",
    "OBJECT_VALIDATION_FILES",
)
CATALOG = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
SOURCE = (Path(__file__).resolve().parents[1] / 'hepta' / 'hia_agent_contract.py').read_bytes()
FIXTURE_ROOT = None

def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")

def load_inventory(raw):
    tree = ast.parse(raw)
    wanted = {"installation_manifest", "_installed_python_sources", "_catalog_filename"}
    nodes = [node for node in tree.body
             if isinstance(node, ast.FunctionDef) and node.name in wanted]
    if sum(node.name == "installation_manifest" for node in nodes) != 1:
        raise ValueError("one actual installation_manifest required")
    if len({node.name for node in nodes}) != len(nodes):
        raise ValueError("duplicate inventory function")
    imported = []
    modules = {
        "hia_program_native": types.SimpleNamespace(_implementation_hash=lambda: "1" * 64),
        "hia_native_helpers": types.SimpleNamespace(native_helpers_identity=lambda: {}),
        "hia_macos_scalar_scope": types.SimpleNamespace(selected_macos_scalar_execution=lambda: None),
        "hia_macos_scalar_profile": types.SimpleNamespace(MODE="macos-arm64-scalar-executable"),
        "hia_linux_owned_scope": types.SimpleNamespace(selected_linux_owned_execution=lambda: None),
        "hia_linux_owned_profile": types.SimpleNamespace(MODE="linux-owned-native-v1"),
        "hia_compiler_producer": types.SimpleNamespace(selected_compiler_producer=lambda: None),
        "hia_hosted_scalar_producer": types.SimpleNamespace(selected_hosted_scalar_producer=lambda: None),
        "hia_module_selfhost_producer": types.SimpleNamespace(selected_module_selfhost_producer=lambda: None),
        "hia_typed_workspace_producer": types.SimpleNamespace(selected_typed_workspace_producer=lambda: None),
        "hia_complete_pipeline_producer": types.SimpleNamespace(selected_complete_pipeline_producer=lambda: None),
        "hia_scalar_call_execution_scope": types.SimpleNamespace(
            selected_scalar_call_execution=lambda: None,
            backend_identity=lambda *_: (_ for _ in ()).throw(AssertionError("unused backend"))),
    }
    def import_stub(name, globals=None, locals=None, fromlist=(), level=0):
        if level != 1 or name not in modules or any(not hasattr(modules[name], n) for n in fromlist):
            raise AssertionError("unexpected inventory dependency: " + name)
        imported.append((name, tuple(fromlist), level))
        return modules[name]
    namespace = {
        "__name__": "_actual_installation_inventory_component",
        "__package__": "hepta",
        "__builtins__": dict(vars(builtins), __import__=import_stub),
        "Path": Path, "os": os, "sha256": sha256, "wire": wire,
        "DISCOVERY_FILES": ("HIA_AGENT_NATIVE_TOOL_CATALOG.json",),
        "ORDINARY_CATALOG_FILE": "HIA_AGENT_MACOS_ARM64_SCALAR_TOOL_CATALOG.json",
    }
    namespace.update({name: () for name in RESOURCE_GROUPS})
    exec(compile(ast.Module(body=nodes, type_ignores=[]),
                 "<captured-installation-inventory>", "exec"), namespace)
    return namespace, imported

@contextmanager
def fixture():
    with tempfile.TemporaryDirectory(prefix="inventory-", dir=FIXTURE_ROOT) as temporary:
        root = Path(temporary)
        package = root / "hepta"
        package.mkdir()
        assets = root / "resources"
        (assets / "docs").mkdir(parents=True)
        (assets / CATALOG).write_bytes(b'{"fixture":"inventory-only"}\n')
        namespace, imported = load_inventory(SOURCE)
        namespace["ROOT"] = root
        namespace["_agent_resource_path"] = lambda name: assets / name
        yield root, package, assets, namespace, imported

def put(path, raw=b"# inert source bytes\n"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)

def expected_identity(package, assets, names):
    entries = {"hepta/" + name: sha256((package / name).read_bytes()).hexdigest()
               for name in names}
    entries[CATALOG] = sha256((assets / CATALOG).read_bytes()).hexdigest()
    return {"worker_sha256": sha256(wire(entries)).hexdigest(),
            "backend_sha256": "1" * 64, "catalog_sha256": entries[CATALOG]}

class InstalledInventoryControls(unittest.TestCase):
    def test_complete_nested_hidden_inventory_and_exact_original_hash(self):
        with fixture() as (_, package, assets, namespace, imported):
            names = ("__init__.py", "unit.py", "nested/entry.py",
                     "nested/_data/helper.py", ".hidden/location.py")
            for index, name in enumerate(names):
                put(package / name, ("# inert " + str(index) + "\n").encode())
            put(package / "_data" / "excluded.py")
            put(package / "plain.txt")
            self.assertEqual(namespace["installation_manifest"](),
                             expected_identity(package, assets, names))
            self.assertEqual(len(imported), 12)
            self.assertTrue(all(level == 1 for _, _, level in imported))

    def test_real_unreadable_python_subtree_refuses_identity(self):
        self.assertNotEqual(os.geteuid(), 0, "real EACCES control requires the ordinary host uid")
        with fixture() as (_, package, _, namespace, _):
            put(package / "visible.py")
            hidden = package / "unreadable"
            put(hidden / "extra.py")
            hidden.chmod(0)
            try:
                with self.assertRaises(PermissionError) as caught:
                    namespace["installation_manifest"]()
                self.assertEqual(caught.exception.errno, errno.EACCES)
            finally:
                hidden.chmod(0o700)

    def test_nested_scandir_eio_is_not_silently_omitted(self):
        with fixture() as (_, package, _, namespace, _):
            put(package / "visible.py")
            broken = package / "io_error"
            put(broken / "extra.py")
            original = os.scandir
            failure = OSError(errno.EIO, "inert controlled directory I/O error", str(broken))
            def scandir(path):
                if not isinstance(path, int) and Path(path) == broken:
                    raise failure
                return original(path)
            with patch.object(os, "scandir", side_effect=scandir):
                with self.assertRaises(OSError) as caught:
                    namespace["installation_manifest"]()
            self.assertIs(caught.exception, failure)

    def test_missing_python_root_refuses_identity(self):
        with fixture() as (_, package, _, namespace, _):
            package.rmdir()
            with self.assertRaises(FileNotFoundError):
                namespace["installation_manifest"]()

    def test_matching_directory_name_retains_original_read_refusal(self):
        with fixture() as (_, package, _, namespace, _):
            (package / "not_a_file.py").mkdir()
            with self.assertRaises(IsADirectoryError):
                namespace["installation_manifest"]()

    def test_original_leaf_symlink_and_unfollowed_directory_scope(self):
        with fixture() as (root, package, assets, namespace, _):
            outside = root / "external"
            put(outside / "bytes.py", b"# source identity bytes, not executed\n")
            put(package / "normal.py")
            (package / "directory_alias").symlink_to(outside, target_is_directory=True)
            (package / "leaf.py").symlink_to(outside / "bytes.py")
            self.assertEqual(namespace["installation_manifest"](),
                             expected_identity(package, assets, ("normal.py", "leaf.py")))

    def test_explicit_root_data_domain_is_not_python_inventory(self):
        self.assertNotEqual(os.geteuid(), 0, "ordinary uid required")
        with fixture() as (_, package, assets, namespace, _):
            put(package / "normal.py")
            put(package / "nested" / "_data" / "kept.py")
            excluded = package / "_data"
            put(excluded / "ignored.py")
            excluded.chmod(0)
            try:
                self.assertEqual(namespace["installation_manifest"](),
                    expected_identity(package, assets, ("normal.py", "nested/_data/kept.py")))
            finally:
                excluded.chmod(0o700)

    def test_root_scandir_error_preserves_original_failure(self):
        with fixture() as (_, package, _, namespace, _):
            put(package / "visible.py")
            original = os.scandir
            failure = OSError(errno.EIO, "inert controlled root I/O error", str(package))
            def scandir(path):
                if not isinstance(path, int) and Path(path) == package:
                    raise failure
                return original(path)
            with patch.object(os, "scandir", side_effect=scandir):
                with self.assertRaises(OSError) as caught:
                    namespace["installation_manifest"]()
            self.assertIs(caught.exception, failure)

    def test_entry_classification_eio_is_not_silently_omitted(self):
        with fixture() as (_, package, _, namespace, _):
            put(package / "visible.py")
            broken = package / "classification_error"
            put(broken / "extra.py")
            original = os.scandir
            failure = OSError(errno.EIO, "inert controlled DirEntry classification error", str(broken))
            calls = []
            class Entry:
                def __init__(self, entry):
                    self.entry = entry
                def __getattr__(self, name):
                    return getattr(self.entry, name)
                def is_dir(self, *args, **kwargs):
                    calls.append((args, kwargs))
                    raise failure
            class Scan:
                def __init__(self, scan):
                    self.scan = scan
                def __enter__(self):
                    self.scan.__enter__()
                    return self
                def __exit__(self, *args):
                    return self.scan.__exit__(*args)
                def __iter__(self):
                    return self
                def __next__(self):
                    entry = next(self.scan)
                    return Entry(entry) if entry.name == broken.name else entry
                def close(self):
                    self.scan.close()
            def scandir(path):
                scan = original(path)
                return Scan(scan) if not isinstance(path, int) and Path(path) == package else scan
            with patch.object(os, "scandir", side_effect=scandir):
                with self.assertRaises(OSError) as caught:
                    namespace["installation_manifest"]()
            self.assertIs(caught.exception, failure)
            self.assertEqual(calls, [((), {"follow_symlinks": False})])

def main():
    global SOURCE, FIXTURE_ROOT
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--source")
    parser.add_argument("--fixture-root")
    parser.add_argument("--case", choices=("test_entry_classification_eio_is_not_silently_omitted",))
    args, unittest_args = parser.parse_known_args()
    if args.source is not None:
        SOURCE = Path(args.source).read_bytes()
    if args.fixture_root is not None:
        FIXTURE_ROOT = Path(args.fixture_root)
        if not FIXTURE_ROOT.is_absolute() or not FIXTURE_ROOT.is_dir():
            raise ValueError("explicit private fixture root required")
    selected = "InstalledInventoryControls." + args.case if args.case else None
    result = unittest.main(argv=[sys.argv[0], *unittest_args],
                           defaultTest=selected, verbosity=2, exit=False)
    raise SystemExit(0 if result.result.wasSuccessful() else 1)

if __name__ == "__main__":
    main()
