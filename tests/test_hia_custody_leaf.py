"""Real file/source custody controls for the producer-free admission leaves.

No native image is executed here. The selection recheck fixtures exercise the
existing retained-snapshot methods; they do not qualify product constructors,
an installed Worker, a cold compiler, or any Agent domain operation.
"""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from hashlib import sha256
import importlib
import os
from pathlib import Path
import pickle
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import textwrap
import unittest

from hepta import hia_native_helpers as helpers
from hepta import hia_nominal_selection as nominal
from hepta import hia_release_image_custody as release
from hepta import hia_selected_input as selected
from hepta.hia_typed_native_product import NativeTypedCoordinatorProductSelection
from hepta.hia_typed_workspace_worker_bundle import _take


ROOT = Path(__file__).resolve().parents[1]
LEAVES = ("hia_selected_input.py", "hia_nominal_selection.py",
          "hia_release_image_custody.py")


class SelectedInputCustodyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-custody-leaf-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()

    def write(self, name, raw=b"retained input", mode=0o600):
        path = self.root / name
        path.write_bytes(raw)
        path.chmod(mode)
        return path

    def test_original_modules_reexport_the_same_public_objects(self):
        compiler = importlib.import_module("hepta.hia_program_selfhost")
        adapter = importlib.import_module("hepta.hia_nominal_program_native")
        store = importlib.import_module("hepta.hia_agent_store_native")
        for name in ("SelfhostBuildRejected", "_Snapshot", "_read", "_path",
                     "_identity", "_reject", "_digest", "_pairs", "_decode"):
            with self.subTest(name=name):
                value = getattr(selected, name)
                self.assertIs(getattr(compiler, name), value)
                self.assertEqual(value.__module__, compiler.__name__)
        self.assertEqual(selected.SelfhostBuildRejected.__init__.__module__, compiler.__name__)
        for name in ("_Selection", "_reject", "_inspect_executable",
                     "manifest_value", "_relative_member"):
            with self.subTest(name=name):
                value = getattr(nominal, name)
                self.assertIs(getattr(adapter, name), value)
                self.assertEqual(value.__module__, adapter.__name__)
        for name in ("SOURCE_FILES", "PACKAGE_RESOURCES", "SEMANTIC_SOURCES"):
            self.assertIs(getattr(adapter, name), getattr(nominal, name))
        self.assertIs(store.StoreProtocolError, release.StoreProtocolError)
        self.assertIs(store.capture_release_image, release.capture_release_image)
        self.assertEqual(release.StoreProtocolError.__module__, store.__name__)
        self.assertEqual(release.capture_release_image.__module__, store.__name__)

        error = selected.SelfhostBuildRejected("E_TEST", "retained message")
        self.assertEqual(error.code, "E_TEST")
        self.assertIsNone(error.capture)
        self.assertEqual(error.args, ("E_TEST: retained message",))
        self.assertEqual(str(error), "E_TEST: retained message")
        self.assertEqual(repr(error), "SelfhostBuildRejected('E_TEST: retained message')")
        snapshot = selected._read(self.write("snapshot"), 64)
        self.assertTrue(repr(snapshot).startswith("_Snapshot(path=PosixPath("))
        self.assertEqual(pickle.loads(pickle.dumps(snapshot)), snapshot)
        self.assertIs(pickle.loads(pickle.dumps(nominal._Selection)), nominal._Selection)
        with self.assertRaises(FrozenInstanceError):
            snapshot.raw = b"changed"

    def test_regular_file_and_bundle_snapshot_keep_exact_physical_identity(self):
        path = self.write("ordinary", b"same bytes")
        snapshot = selected._read(path, len(b"same bytes"))
        self.assertIs(type(snapshot), selected._Snapshot)
        self.assertEqual(snapshot.path, path)
        self.assertEqual(snapshot.raw, b"same bytes")
        self.assertEqual(snapshot.identity, selected._identity(path.stat()))
        self.assertEqual(selected._read(path, 128), snapshot)
        bundle = _take(path, 128)
        self.assertIs(type(bundle), helpers._Snapshot)
        self.assertEqual(bundle.raw, snapshot.raw)
        self.assertEqual(bundle.identity,
                         tuple(snapshot.identity[i] for i in (0, 1, 5, 6, 7, 2, 3, 4)))

    def test_unbounded_empty_writable_and_hardlinked_inputs_are_rejected(self):
        ordinary = self.write("ordinary", b"1234")
        empty = self.write("empty", b"")
        writable = self.write("writable", b"1234", mode=0o622)
        hard = self.write("hard", b"1234")
        os.link(hard, self.root / "hard-alias")
        for path, limit in ((ordinary, 3), (empty, 64), (writable, 64), (hard, 64)):
            with self.subTest(path=path.name, limit=limit):
                with self.assertRaises(selected.SelfhostBuildRejected) as caught:
                    selected._read(path, limit)
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_FILE")

    def test_leaf_and_parent_symlinks_and_nonregular_inputs_are_rejected(self):
        path = self.write("ordinary")
        alias = self.root / "leaf-alias"
        alias.symlink_to(path)
        parent = self.root / "parent-alias"
        parent.symlink_to(self.root, target_is_directory=True)
        for name in (alias, parent / path.name, self.root):
            with self.subTest(path=str(name)):
                with self.assertRaises(OSError):
                    selected._read(name, 64)
        fifo = self.root / "fifo"
        os.mkfifo(fifo, 0o600)
        with self.assertRaises(selected.SelfhostBuildRejected) as caught:
            selected._read(fifo, 64)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_FILE")
        for value in (self.root / ".." / "ordinary", str(path) + "\0suffix"):
            with self.subTest(value=str(value)):
                with self.assertRaises(selected.SelfhostBuildRejected) as caught:
                    selected._path(value)
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_PATH")

    def test_strict_metadata_and_digest_behavior_is_retained(self):
        self.assertEqual(selected._decode(b'{"a": [1, true, null]}'), {"a": [1, True, None]})
        for raw in (b'{"a":1,"a":2}', b'{"a":{"b":0,"b":1}}',
                    b'{"a":NaN}', b'{"a":Infinity}', b'{"a":-Infinity}'):
            with self.subTest(raw=raw):
                with self.assertRaises(selected.SelfhostBuildRejected) as caught:
                    selected._decode(raw)
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_MANIFEST")
        self.assertTrue(selected._digest("a" * 64))
        for value in ("A" * 64, "a" * 63, "a" * 65, b"a" * 64, True, None):
            self.assertFalse(selected._digest(value))

    def test_existing_selection_rechecks_reject_content_and_inode_replacement(self):
        for mutation in ("content", "inode", "mode"):
            with self.subTest(mutation=mutation):
                path = self.write(mutation, b"retained bytes")
                before = selected._read(path, 64)
                product = NativeTypedCoordinatorProductSelection.__new__(
                    NativeTypedCoordinatorProductSelection)
                product._snapshots = ((before, 64),)
                selection = nominal._Selection.__new__(nominal._Selection)
                selection.snapshots = [(before, 64, selected._read)]
                product.check()
                selection.check()
                if mutation == "content":
                    path.write_bytes(b"modified bytes")
                elif mutation == "inode":
                    replacement = self.write("replacement", before.raw)
                    replacement.replace(path)
                else:
                    path.chmod(0o622)
                with self.assertRaisesRegex(ValueError, "production coordinator selection changed"):
                    product.check()
                with self.assertRaises(selected.SelfhostBuildRejected) as caught:
                    selection.check()
                self.assertEqual(caught.exception.code,
                                 "E_HIA_SELFHOST_FILE" if mutation == "mode"
                                 else "E_HIA_SELFHOST_NOMINAL")

    def test_release_image_header_and_external_digest_keep_original_rejections(self):
        # A nonexecuted header fixture checks this custody function's existing
        # ELF/size/pin contract. It is not a machine-code validation fixture.
        raw = bytearray(176)
        raw[:7] = b"\x7fELF\x02\x01\x01"
        struct.pack_into("<2H", raw, 16, 2, 62)
        path = self.write("image", bytes(raw))
        captured = release.capture_release_image(self.root, path.name, 176, sha256(raw).hexdigest())
        self.assertIs(type(captured), helpers._Snapshot)
        self.assertEqual(captured.raw, raw)
        for image, digest in ((bytes(raw), "0" * 64),
                              (b"bad" + bytes(raw[3:]), None),
                              (bytes(raw[:175]), None)):
            with self.subTest(size=len(image), digest=digest):
                path.write_bytes(image)
                with self.assertRaisesRegex(release.StoreProtocolError,
                                            "native Store executable identity differs: image"):
                    release.capture_release_image(self.root, path.name, 176,
                                                  digest or sha256(image).hexdigest())


class CustodySourceContractTests(unittest.TestCase):
    def child(self, root, source):
        script = "import sys\nfrom pathlib import Path\nroot=Path(sys.argv[1])\nsys.path.insert(0,str(root))\n"
        completed = subprocess.run([sys.executable, "-I", "-B", "-c",
                                    script + textwrap.dedent(source), str(root)],
                                   capture_output=True, text=True, timeout=60)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_actual_admission_import_and_source_capture_need_no_producer(self):
        self.child(ROOT, r'''
            import importlib, importlib.abc
            from hashlib import sha256
            forbidden = {
                'hepta.hia_program_selfhost', 'hepta.hia_program_native',
                'hepta.hia_machine_x64', 'hepta.hia_machine_elf',
                'hepta.hia_native_byte_abi', 'hepta.artifact_publication',
                'hepta.hia_agent_store_native', 'hepta.hia_nominal_program_native',
                'hepta.hia_host_import',
            }
            class RefuseProducer(importlib.abc.MetaPathFinder):
                def find_spec(self, fullname, path=None, target=None):
                    if fullname in forbidden:
                        raise AssertionError('producer imported by custody: ' + fullname)
            sys.meta_path.insert(0, RefuseProducer())
            from hepta.hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
            from hepta.hia_loaded_source import loaded_source_identity
            identity = loaded_source_identity('hepta.hia_core_admission_sources',
                                              CORE_ADMISSION_SOURCE_FILES)
            assert len(identity) == 48 and set(identity) == set(CORE_ADMISSION_SOURCE_FILES)
            for name, digest in identity.items():
                assert digest == sha256((root / 'hepta' / name).read_bytes()).hexdigest()
            leaves = {'hia_selected_input.py', 'hia_nominal_selection.py',
                      'hia_release_image_custody.py'}
            for name in ('hia_typed_current_worker_bundle', 'hia_typed_program_worker_bundle'):
                module = importlib.import_module('hepta.' + name)
                captured = loaded_source_identity(module.__name__, module.HOST_SOURCES)
                assert leaves <= set(captured)
            from hepta.hia_typed_native_coordinator import SOURCE_FILES
            assert {'hepta/hia_selected_input.py', 'hepta/hia_nominal_selection.py'} <= set(SOURCE_FILES)
            assert not forbidden.intersection(sys.modules)
        ''')

    def test_host_source_contracts_reject_each_changed_leaf(self):
        with tempfile.TemporaryDirectory(prefix="hia-custody-source-") as temporary:
            root = Path(temporary).resolve()
            shutil.copytree(ROOT / "hepta", root / "hepta",
                            ignore=shutil.ignore_patterns("__pycache__"))
            self.child(root, r'''
                import importlib
                from hepta.hia_loaded_source import loaded_source_identity, VerifiedSourceRejected
                modules = [importlib.import_module('hepta.' + name) for name in (
                    'hia_typed_current_worker_bundle', 'hia_typed_program_worker_bundle')]
                before = [loaded_source_identity(module.__name__, module.HOST_SOURCES)
                          for module in modules]
                for name in ('hia_selected_input.py', 'hia_nominal_selection.py',
                             'hia_release_image_custody.py'):
                    path = root / 'hepta' / name
                    raw = path.read_bytes()
                    try:
                        path.write_bytes(raw + b'\n# changed custody source control\n')
                        for module in modules:
                            try:
                                loaded_source_identity(module.__name__, module.HOST_SOURCES)
                            except VerifiedSourceRejected:
                                pass
                            else:
                                raise AssertionError('host source drift accepted: ' + name)
                    finally:
                        path.write_bytes(raw)
                assert before == [loaded_source_identity(module.__name__, module.HOST_SOURCES)
                                  for module in modules]
            ''')


if __name__ == "__main__":
    unittest.main()
