"""Pure target/manifest controls; no compiler, ELF producer or image is executed.

The payloads below are ASCII placeholders. Public input verification and ELF
inspection are explicit mocks. Every execution/publication entry is forbidden.
Passing these controls qualifies contract routing only, never AArch64 execution.
"""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_program_selfhost as native


class _BeforeExecutableSeal(Exception):
    pass


class _PrimitiveDocument:
    scalar_entrypoints = frozenset({"identity"})

    def as_dict(self):
        return {"schema": "hepta.hia.program.v8", "functions": [
            {"name": "identity", "params": [{"name": "value", "type": "u64"}],
             "returns": ["u64"]}]}


class SelfhostTargetContractTests(unittest.TestCase):
    """Exercise real selection and file capture with all native effects fenced."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(
            prefix="hia-selfhost-target-contract-pure-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.output_parent = self.root / "existing-output"
        self.output_parent.mkdir(mode=0o700)
        self.assertTrue(self.output_parent.is_dir())
        self.assertEqual(self.output_parent.resolve(), self.output_parent)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.forbidden = []
        for owner, name in (
            (native.subprocess, "Popen"),
            (native.ctypes, "CDLL"),
            (native, "_run"),
            (native, "inspect_object_symbols"),
            (native, "publish_verified"),
            (native, "verify_published"),
            (native, "withdraw_own_link"),
        ):
            mocked = self.stack.enter_context(patch.object(
                owner, name, side_effect=AssertionError("forbidden effect: " + name)))
            self.forbidden.append(mocked)
        if hasattr(native.os, "memfd_create"):
            self.forbidden.append(self.stack.enter_context(patch.object(
                native.os, "memfd_create",
                side_effect=AssertionError("no executable memfd is allowed"))))
        self.seal = self.stack.enter_context(patch.object(
            native, "_sealed_executable",
            side_effect=AssertionError("executable sealing is forbidden")))
        self.forbidden.append(self.seal)
        self.verify = self.stack.enter_context(patch.object(
            native, "_verify_selfhost_input",
            return_value=(_PrimitiveDocument(), None)))
        self.counter = 0

    def tearDown(self):
        for mocked in self.forbidden:
            mocked.assert_not_called()
        self.assertEqual(list(self.output_parent.iterdir()), [])

    def _output(self):
        self.counter += 1
        output = self.output_parent / ("output-%d.o" % self.counter)
        self.assertFalse(output.exists())
        self.assertTrue(output.parent.is_dir())
        return output

    def _file(self, path, raw):
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod(0o600)
        return path

    def _record(self, target, *, changes=None):
        self.counter += 1
        folder = self.root / ("selection-%d" % self.counter)
        folder.mkdir(mode=0o700)
        names = (native.AARCH64_SOURCE_FILES if target == native.AARCH64_TARGET
                 else native.SOURCE_FILES)
        paths = {}
        for name in names:
            raw = ("ASCII CONTRACT INPUT ONLY: " + name + "\n").encode("ascii")
            paths[name] = self._file(folder / "sources" / name, raw)
        executable = self._file(
            folder / "ascii-placeholder",
            b"ASCII CONTRACT PLACEHOLDER. NEVER A MACHINE IMAGE OR EXECUTABLE.\n" * 4)
        raw = executable.read_bytes()
        self.assertGreater(len(raw), 176)
        self.assertFalse(raw.startswith(b"\x7fELF"))
        value = {
            "schema": native.SCHEMA, "profile": native.PROFILE, "target": target,
            "output_profile": "elf", "executable_path": executable.name,
            "executable_sha256": sha256(raw).hexdigest(),
            "executable_bytes": len(raw),
            "compiler_sha256": "1" * 64, "frontend_sha256": "2" * 64,
            "packer_sha256": "3" * 64,
            "source_sha256": {name: sha256(path.read_bytes()).hexdigest()
                              for name, path in paths.items()},
            "cold_report_sha256": None,
        }
        if target == native.AARCH64_TARGET:
            value.update({
                "schema": native.AARCH64_SCHEMA, "profile": native.AARCH64_PROFILE,
                "compiler_host_target": native.TARGET,
                "bootstrap_compiler_sha256": "4" * 64,
                "bootstrap_cold_report_sha256": None,
            })
        if changes:
            value.update(changes)
        manifest = folder / "selection.json"
        data = (json.dumps(value, sort_keys=True, separators=(",", ":"),
                           allow_nan=False) + "\n").encode("ascii")
        self._file(manifest, data)
        return {"value": value, "manifest": manifest, "pin": sha256(data).hexdigest(),
                "paths": paths, "executable": executable, "raw": raw}

    def _selection(self, record, target):
        with patch.object(native, "_source_resource_path",
                          side_effect=record["paths"].__getitem__), \
                patch.object(native, "_inspect_executable") as inspection:
            selection = native._Selection(
                record["manifest"], record["pin"], target=target)
            inspection.assert_called_once_with(record["raw"])
        self.assertEqual(selection.executable, record["raw"])
        self.assertEqual(selection.value, record["value"])
        return selection

    def _build(self, target, *, manifest, pin, **kwargs):
        return native.build_program_selfhost(
            object(), self._output(), manifest=manifest,
            manifest_sha256=pin, target=target, **kwargs)

    def _rejected(self, code, operation):
        with self.assertRaises(native.SelfhostBuildRejected) as caught:
            operation()
        self.assertEqual(caught.exception.code, code)

    def test_unknown_output_targets_are_rejected_before_input_read(self):
        unknown = ("aarch64-apple-darwin", "aarch64-apple-ios",
                   "x86_64-pc-windows-msvc", "armv7-unknown-linux-gnueabihf",
                   "aarch64-linux-android", "", "aarch64", None)
        for target in unknown:
            with self.subTest(target=target), \
                    patch.object(native, "_read",
                                 side_effect=AssertionError("unknown target read")):
                self._rejected("E_HIA_SELFHOST_TARGET", lambda: native._Selection(
                    self.root / "missing.json", "0" * 64, target=target))
                self._rejected("E_HIA_SELFHOST_PROFILE", lambda: self._build(
                    target, manifest=self.root / "missing.json", pin="0" * 64))
        self.verify.assert_not_called()

    def test_valid_targets_with_missing_manifest_reach_real_file_capture(self):
        for target in (native.TARGET, native.AARCH64_TARGET):
            with self.subTest(target=target):
                missing = self.root / ("missing-" + target + ".json")
                with self.assertRaises(FileNotFoundError) as caught:
                    self._build(target, manifest=missing, pin="0" * 64)
                self.assertEqual(caught.exception.filename, missing.name)
        self.assertEqual(self.verify.call_count, 2)

    def test_unsupported_compiler_hosts_reject_before_manifest_capture(self):
        variants = (
            {"platform": "darwin", "machine": "x86_64", "byteorder": "little", "size": 8},
            {"platform": "win32", "machine": "AMD64", "byteorder": "little", "size": 8},
            {"platform": "linux", "machine": "aarch64", "byteorder": "little", "size": 8},
            {"platform": "linux", "machine": "x86_64", "byteorder": "big", "size": 8},
            {"platform": "linux", "machine": "x86_64", "byteorder": "little", "size": 4},
        )
        for target in (native.TARGET, native.AARCH64_TARGET):
            for row in variants:
                with self.subTest(target=target, host=row), \
                        patch.object(native.sys, "platform", row["platform"]), \
                        patch.object(native.platform, "machine", return_value=row["machine"]), \
                        patch.object(native.sys, "byteorder", row["byteorder"]), \
                        patch.object(native.ctypes, "sizeof", return_value=row["size"]), \
                        patch.object(native, "_read",
                                     side_effect=AssertionError("unsupported host read")):
                    self._rejected("E_HIA_SELFHOST_TARGET", lambda: native._Selection(
                        self.root / "missing.json", "0" * 64, target=target))
        self.verify.assert_not_called()

    def test_real_manifest_with_incompatible_profile_is_rejected(self):
        for target in (native.TARGET, native.AARCH64_TARGET):
            variants = ({"profile": "unknown-profile"}, {"schema": "unknown-schema"},
                        {"target": (native.TARGET if target == native.AARCH64_TARGET
                                    else native.AARCH64_TARGET)},
                        {"output_profile": "macho"}, {"undeclared": True})
            if target == native.AARCH64_TARGET:
                variants += ({"compiler_host_target": native.AARCH64_TARGET},
                             {"cold_report_sha256": "5" * 64},
                             {"bootstrap_compiler_sha256": None},
                             {"bootstrap_cold_report_sha256": "not-a-digest"})
            for change in variants:
                record = self._record(target, changes=change)
                with self.subTest(target=target, change=change), \
                        patch.object(native, "_source_resource_path",
                                     side_effect=AssertionError("invalid manifest reached sources")), \
                        patch.object(native, "_inspect_executable",
                                     side_effect=AssertionError("invalid manifest reached inspection")):
                    self._rejected("E_HIA_SELFHOST_MANIFEST", lambda: self._build(
                        target, manifest=record["manifest"], pin=record["pin"]))

    def test_manifest_digest_and_exact_selected_bytes_are_required(self):
        for target in (native.TARGET, native.AARCH64_TARGET):
            record = self._record(target)
            for digest in (None, "", "A" * 64, "0" * 63, "0" * 65, "0" * 64):
                with self.subTest(target=target, digest=digest), \
                        patch.object(native, "_source_resource_path",
                                     side_effect=AssertionError("bad pin reached source capture")):
                    self._rejected("E_HIA_SELFHOST_PIN", lambda: self._build(
                        target, manifest=record["manifest"], pin=digest))

    def test_valid_x64_and_a64_records_capture_the_exact_separate_source_domains(self):
        for target in (native.TARGET, native.AARCH64_TARGET):
            record = self._record(target)
            with self.subTest(target=target):
                selection = self._selection(record, target)
                expected = {record["manifest"], record["executable"],
                            *record["paths"].values()}
                self.assertEqual({row.path for row, _limit in selection.snapshots}, expected)
                self.assertEqual(len(selection.snapshots), 6)
                selection.check()
                self.assertIsNone(selection.value["cold_report_sha256"])
                if target == native.AARCH64_TARGET:
                    self.assertEqual(selection.value["compiler_host_target"], native.TARGET)
                    self.assertIsNone(selection.value["bootstrap_cold_report_sha256"])
                    self.assertIn("examples/hia_bootstrap/selfhost_aarch64.hepta",
                                  selection.value["source_sha256"])
                    self.assertNotIn("examples/hia_bootstrap/selfhost.hepta",
                                     selection.value["source_sha256"])
                else:
                    self.assertNotIn("compiler_host_target", selection.value)
                    self.assertIn("examples/hia_bootstrap/selfhost.hepta",
                                  selection.value["source_sha256"])
        self.verify.assert_not_called()

    def test_real_source_and_placeholder_identity_mismatches_are_rejected(self):
        for target in (native.TARGET, native.AARCH64_TARGET):
            for kind, code in (("source", "E_HIA_SELFHOST_SOURCE"),
                               ("placeholder", "E_HIA_SELFHOST_EXECUTABLE")):
                record = self._record(target)
                path = (next(iter(record["paths"].values())) if kind == "source"
                        else record["executable"])
                self._file(path, path.read_bytes() + b"changed")
                with self.subTest(target=target, kind=kind), \
                        patch.object(native, "_source_resource_path",
                                     side_effect=record["paths"].__getitem__), \
                        patch.object(native, "_inspect_executable",
                                     side_effect=AssertionError("mismatch reached inspection")):
                    self._rejected(code, lambda: self._build(
                        target, manifest=record["manifest"], pin=record["pin"]))

    def test_valid_build_routing_stops_before_executable_sealing(self):
        for target in (native.TARGET, native.AARCH64_TARGET):
            record = self._record(target)
            with self.subTest(target=target), \
                    patch.object(native, "_source_resource_path",
                                 side_effect=record["paths"].__getitem__), \
                    patch.object(native, "_inspect_executable") as inspection, \
                    patch.object(native, "_sealed_executable",
                                 side_effect=_BeforeExecutableSeal) as boundary:
                with self.assertRaises(_BeforeExecutableSeal):
                    self._build(target, manifest=record["manifest"], pin=record["pin"])
                boundary.assert_called_once_with(record["raw"])
                inspection.assert_called_once_with(record["raw"])
        self.assertEqual(self.verify.call_count, 2)

    def test_every_selected_snapshot_is_rechecked_before_any_execution(self):
        for target in (native.TARGET, native.AARCH64_TARGET):
            for kind in ("manifest", "source", "placeholder"):
                record = self._record(target)
                selection = self._selection(record, target)
                path = (record["manifest"] if kind == "manifest" else
                        next(iter(record["paths"].values())) if kind == "source" else
                        record["executable"])
                self._file(path, path.read_bytes() + b"late change")
                with self.subTest(target=target, kind=kind):
                    self._rejected("E_HIA_SELFHOST_STALE", selection.check)
        self.verify.assert_not_called()
