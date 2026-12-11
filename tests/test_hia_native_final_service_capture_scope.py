"""Positive source-only checks; no retained test method or child process runs."""
import ast
from collections import Counter
from contextlib import ExitStack, redirect_stdout
from hashlib import sha1, sha256
import importlib
import io
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import tempfile
from types import FunctionType, SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


class NativeFinalServiceCaptureScopeTests(unittest.TestCase):
    def setUp(self):
        guard = ExitStack()
        self.addCleanup(guard.close)
        blocked = AssertionError("source-only capture must not launch a process or use the network")
        for owner, names in (
            (subprocess, ("Popen", "run", "call", "check_call", "check_output")),
            (os, ("fork", "forkpty", "posix_spawn", "posix_spawnp", "system")),
            (socket, ("create_connection",)),
            (socket.socket, ("connect", "connect_ex")),
        ):
            for name in names:
                if hasattr(owner, name):
                    guard.enter_context(mock.patch.object(owner, name, side_effect=blocked))
        self.scope = importlib.import_module("tests.hia_native_final_service_capture_scope")

    def test_complete_authority_chain_reaches_exact_service_bytes(self):
        selected = self.scope
        readers = (selected.final, selected.retirement, selected.public, selected.typed,
                   selected.current, selected.service)
        before = [dict(vars(reader)) for reader in readers]
        physical = (ROOT / selected.final.AUTHORITY).read_bytes()
        versions = selected.authority_versions(physical)
        self.assertEqual([len(json.loads(raw)["paths"]) for _, raw in versions],
                         [1878, 1876, 1934, 1924, 1912, 1911])
        self.assertEqual(selected.service.pin(versions[-1][1]), selected.service.AUTHORITY_PIN)
        self.assertEqual(selected.service_authority(), versions[-1][1])
        self.assertEqual([dict(vars(reader)) for reader in readers], before)
        self.assertEqual((ROOT / selected.final.AUTHORITY).read_bytes(), physical)

    def test_discovery_preserves_all_eighteen_original_methods_and_counts(self):
        selected = self.scope
        physical = (ROOT / selected.final.AUTHORITY).read_bytes()
        original_scope = dict(vars(selected.retained))
        module = importlib.import_module("tests.test_hia_native_final_service_source_capture")
        pairs = (
            ("RetainedCommonManifestTests", "tests/test_hia_native_source_manifest_scope.py", "NativeSourceManifestScopeTests"),
            ("RetainedFrontendSourceCaptureTests", "tests/test_hia_front_inline_c2_source_capture.py", "CurrentFrontendC2SourceCaptureTests"),
            ("CombinedFrontendWordC2SourceCaptureTests", "tests/test_hia_front_word_c2_source_capture.py", "CombinedFrontendWordC2SourceCaptureTests"),
            ("ServiceSourceCaptureTests", selected.MODULE, "ServiceSourceCaptureTests"),
        )
        loader = unittest.TestLoader()
        for exported, name, class_name in pairs:
            tree = ast.parse((ROOT / name).read_bytes())
            cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name)
            expected = sorted(node.name for node in cls.body if isinstance(node, ast.FunctionDef)
                              and node.name.startswith("test_"))
            actual = getattr(module, exported)
            self.assertEqual(loader.getTestCaseNames(actual), expected)
        self.assertEqual(loader.loadTestsFromModule(module).countTestCases(), 18)
        instance = module.ServiceSourceCaptureTests("test_actual_cli_captures_all_1911_git_blobs_and_exact_authority")
        instance.setUp()
        self.assertEqual(selected.service.pin(instance.raw), selected.service.AUTHORITY_PIN)
        self.assertEqual(len(json.loads(module.CombinedFrontendWordC2SourceCaptureTests.setUp.__globals__["CURRENT_RAW"])["paths"]), 1910)
        self.assertEqual(len(json.loads(module.RetainedFrontendSourceCaptureTests.setUp.__globals__["CURRENT_RAW"])["paths"]), 1907)
        self.assertEqual(len(json.loads(module.RetainedCommonManifestTests.fixture.__defaults__[0])["paths"]), 1898)
        self.assertEqual(dict(vars(selected.retained)), original_scope)
        self.assertEqual((ROOT / selected.final.AUTHORITY).read_bytes(), physical)

    def test_actual_final_selector_keeps_complete_current_domain(self):
        capture = importlib.import_module("tools.hia_native_final_source_derivation")
        final = self.scope.final
        raw = (ROOT / final.AUTHORITY).read_bytes()
        paths = capture.selected_authority_paths(raw, final.PROFILE)
        self.assertEqual(paths, json.loads(raw)["paths"])
        self.assertEqual(len(paths), 1878)
        self.assertFalse(set(final.RETIRED).intersection(paths))
        self.assertTrue(set(final.ADDITIONS) <= set(paths))
        self.assertTrue(all(value is False for value in final.QUALIFICATION.values()))

    def test_full_positive_capture_with_private_git_fixture_oracle(self):
        """Exercise real descriptor/readback code; Git identities are synthetic data."""
        capture = importlib.import_module("tools.hia_native_final_source_derivation")
        original = importlib.import_module("tools.capture_hia_native_source_manifest")
        final = self.scope.final
        authority = (ROOT / final.AUTHORITY).read_bytes()
        paths = json.loads(authority)["paths"]
        head, tree = "1" * 40, "2" * 40
        original_globals = dict(vars(original))
        function = capture.capture_function()
        function_globals = dict(function.__globals__)
        with tempfile.TemporaryDirectory(prefix="hia-final-source-only-") as temporary:
            base = Path(temporary).resolve()
            source = base / "source"
            source.mkdir(mode=0o700)
            contents = {}
            records = []
            for name in paths:
                raw = authority if name == final.AUTHORITY else ("ordinary source fixture: " + name + "\n").encode()
                target = source / name
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                target.write_bytes(raw)
                target.chmod(0o600)
                contents[name] = raw
                blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                records.append(("100644 blob " + blob + "\t" + name).encode() + b"\0")
            replies = {
                ("rev-parse", "HEAD"): (head + "\n").encode(),
                ("rev-parse", "HEAD^{tree}"): (tree + "\n").encode(),
                ("status", "--porcelain=v1", "--untracked-files=no"): b"",
                ("ls-tree", "-r", "-z", head): b"".join(records),
                ("show", head + ":" + final.AUTHORITY): authority,
            }
            observed = Counter()

            def git_oracle(command, *, cwd, timeout):
                self.assertEqual(command[:2], ["/usr/bin/git", "--no-replace-objects"])
                self.assertEqual((cwd, timeout), (source, 30))
                key = tuple(command[2:])
                self.assertIn(key, replies)
                observed[key] += 1
                return replies[key]

            namespace = dict(function_globals, subprocess=SimpleNamespace(check_output=git_oracle))
            selected = FunctionType(function.__code__, namespace, function.__name__, function.__defaults__)
            selected.__kwdefaults__ = function.__kwdefaults__
            output = base / "captured"
            with redirect_stdout(io.StringIO()):
                report = selected(source, head, tree, output, authority_profile=final.PROFILE)
            self.assertIs(selected.__code__, function.__code__)
            self.assertEqual({name for name in function_globals if namespace[name] is not function_globals[name]}, {"subprocess"})
            self.assertEqual(observed, Counter({key: 3 if key[0] in ("rev-parse", "status") else 1 for key in replies}))
            self.assertEqual(report, json.loads((output / "report.json").read_bytes()))
            self.assertEqual(report["authority_profile"], {"name": final.PROFILE, "paths": 1878,
                             "complete_authority": original.pin(authority)})
            self.assertEqual(report["source_before"], report["source_after"])
            self.assertTrue(report["all_git_blob_and_descriptor_bytes_verified"])
            self.assertIs(report["whole_cold_qualified"], False)
            self.assertIs(report["production_authority_granted"], False)
            frames = [b"HIASXM01", struct.pack("<3Q", 1878, 1, 0)]
            self.assertEqual([row["path"] for row in report["files"]], paths)
            for row in report["files"]:
                name, raw = row["path"], contents[row["path"]]
                self.assertEqual({key: row[key] for key in ("bytes", "sha256")}, original.pin(raw))
                self.assertEqual(row["git_blob"], sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())
                encoded = name.encode("ascii")
                frames.append(struct.pack("<2Q", len(encoded), len(raw)) + sha256(raw).digest() + encoded)
            self.assertEqual((output / "source-manifest.hiasxm").read_bytes(), b"".join(frames))
            self.assertEqual(report["manifest"], original.pin(b"".join(frames)))
        self.assertEqual(function.__globals__, function_globals)
        self.assertEqual(dict(vars(original)), original_globals)


if __name__ == "__main__":
    unittest.main()
