"""Whole selfhost-build deadline controls, separate from compiler qualification.

The sealed process fixture copies one independently emitted ELF object. It tests
custody, budgets and publication only, and is never a selfhost compiler receipt.
No cold compiler image is fabricated or reused by these controls.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_program_selfhost as native
from hepta.hia_program import verify_program
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_machine_x64 import Code
from tests.test_hia_agent_entry import fixture
from tests.test_hia_program_selfhost import _test_executable


class SelfhostWholeDeadlineTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="hia-selfhost-deadline-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.program = fixture()
        code = Code()
        symbols = []
        for name in ("calculate", "caller"):
            start = len(code.data)
            code.mov_rr("rax", "rdi")
            code.alu_imm("add", "rax", 1)
            code.shift_imm("shl", "rax", 32)
            code.shift_imm("shr", "rax", 32)
            code.ret()
            symbols.append({"name": name, "offset": start,
                            "size": len(code.data) - start, "global": True})
        machine_bytes, relocations = code.finalize()
        self.object_bytes = write_elf_object(machine_bytes, symbols, relocations)
        # Read the bounded request first, write the known test object, then exit.
        # This is an explicit process-owner fixture, not HIA source compilation.
        code = bytearray.fromhex(
            "4881ec00400000"  # sub rsp, 16384
            "31c031ff4889e6ba002000000f05"  # read(0, rsp, 8192)
            "b801000000bf01000000488d3500000000"  # write(1, RIP+disp32, ...)
        )
        displacement = len(code) - 4
        code.extend(b"\xba" + struct.pack("<I", len(self.object_bytes)) + b"\x0f\x05")
        code.extend(bytes.fromhex("b83c00000031ff0f05"))
        struct.pack_into("<i", code, displacement, len(code) - (displacement + 4))
        code.extend(self.object_bytes)
        executable = self.root / "object-capture-fixture"
        executable.write_bytes(_test_executable(code))
        executable.chmod(0o500)
        value = native.manifest_value(executable,
            compiler_sha256="0" * 64, frontend_sha256="1" * 64, packer_sha256="2" * 64,
            source_sha256={name: sha256(native._source_resource_path(name).read_bytes()).hexdigest()
                           for name in native.SOURCE_FILES}, cold_report_sha256=None)
        self.manifest = self.root / "compiler-manifest.json"
        self.manifest.write_text(json.dumps(value, sort_keys=True))
        self.pin = sha256(self.manifest.read_bytes()).hexdigest()
        self.output = self.root / "result.o"
        self.clock = [1000.0]

    def build(self):
        return native.build_program_selfhost(self.program, self.output,
            manifest=self.manifest, manifest_sha256=self.pin, timeout_seconds=1)

    def expire_after(self, function):
        def delayed(*args, **kwargs):
            result = function(*args, **kwargs)
            self.clock[0] += 2
            return result
        return delayed

    def assert_deadline(self, operation):
        with self.assertRaises(native.SelfhostBuildRejected) as caught:
            operation()
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_TIMEOUT")
        self.assertFalse(self.output.exists())

    def test_core_verification_uses_original_deadline_before_any_launch(self):
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch("hepta.hia_program.verify_program", self.expire_after(verify_program)),
              patch.object(native, "_run", side_effect=AssertionError("late compiler launch"))):
            self.assert_deadline(self.build)

    def test_manifest_selection_uses_original_deadline_before_any_launch(self):
        selection = native._Selection
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(native, "_Selection", self.expire_after(selection)),
              patch.object(native, "_run", side_effect=AssertionError("late compiler launch"))):
            self.assert_deadline(self.build)

    def test_preparation_cost_is_deducted_from_actual_child_budget(self):
        selection, run = native._Selection, native._run
        budgets = []
        def selected(*args, **kwargs):
            result = selection(*args, **kwargs)
            self.clock[0] += 0.25
            return result
        def observed(fd, wire, seconds, cwd, **kwargs):
            budgets.append(seconds)
            return run(fd, wire, seconds, cwd, **kwargs)
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(native, "_Selection", selected),
              patch.object(native, "_run", observed)):
            result = self.build()
        self.assertTrue(result["ok"])
        self.assertEqual(budgets, [0.75])
        self.assertEqual(self.output.read_bytes(), self.object_bytes)
        self.assertTrue(result["capture"]["leader_reaped"])
        self.assertIsNone(result["compiler_cold_report_sha256"])

    def test_original_deadline_is_not_reset_at_child_launch(self):
        run = native._run
        def delayed(fd, wire, seconds, cwd, **kwargs):
            self.clock[0] += 2
            return run(fd, wire, seconds, cwd, **kwargs)
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(native, "_run", delayed),
              patch.object(native.subprocess, "Popen", side_effect=AssertionError("expired process launch"))):
            self.assert_deadline(self.build)

    def test_late_child_result_cannot_reach_object_inspection(self):
        run = native._run
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(native, "_run", self.expire_after(run)),
              patch.object(native, "inspect_object_symbols", side_effect=AssertionError("late object admission"))):
            self.assert_deadline(self.build)

    def test_object_inspection_expiry_prevents_publication(self):
        inspect = native.inspect_object_symbols
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(native, "inspect_object_symbols", self.expire_after(inspect)),
              patch.object(native, "publish_verified", side_effect=AssertionError("late publication"))):
            self.assert_deadline(self.build)

    def test_staging_fsync_expiry_prevents_publication(self):
        fsync = native.os.fsync
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(native.os, "fsync", self.expire_after(fsync)),
              patch.object(native, "publish_verified", side_effect=AssertionError("late publication"))):
            self.assert_deadline(self.build)

    def test_publication_expiry_withdraws_only_own_output(self):
        publish = native.publish_verified
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(native, "publish_verified", self.expire_after(publish))):
            self.assert_deadline(self.build)

    def test_in_budget_build_preserves_exact_object_and_reaps_process(self):
        result = self.build()
        self.assertTrue(result["ok"])
        self.assertEqual(self.output.read_bytes(), self.object_bytes)
        self.assertTrue(result["capture"]["leader_reaped"])
        self.assertEqual(result["capture"]["returncode"], 0)
        self.assertFalse(result["claims"]["whole_native_delivery_qualified"])

    def test_nominal_selection_cannot_restart_an_expired_parent_deadline(self):
        from hepta import hia_nominal_program_native as nominal
        selected = SimpleNamespace(executable=b"not reached")
        def select():
            self.clock[0] += 0.5
            return selected
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(nominal._Selection, "legacy", return_value=None),
              patch.object(nominal._Selection, "package", side_effect=select),
              patch.object(native, "_sealed_executable", side_effect=AssertionError("expired selection sealed")),
              patch.dict(nominal.os.environ, {nominal.SELECTOR: "", nominal.PIN_SELECTOR: ""})):
            self.assert_deadline(lambda: nominal.lower_nominal(b"{}", timeout_seconds=30, deadline=1000.25))

    def test_nominal_lowering_and_codegen_share_the_original_build_deadline(self):
        verify = native._verify_selfhost_input
        observed = []
        def lowering(document, **kwargs):
            observed.append((kwargs["timeout_seconds"], kwargs["deadline"]))
            result = verify(document, **kwargs)
            self.clock[0] += 2
            return result
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(native, "_verify_selfhost_input", side_effect=lowering),
              patch.object(native, "_Selection", side_effect=AssertionError("late codegen selection"))):
            self.assert_deadline(self.build)
        self.assertEqual(observed, [(1.0, 1001.0)])

    def test_nonfinite_absolute_deadline_refuses_before_native_selection(self):
        from hepta import hia_nominal_program_native as nominal
        for value in (True, "1001", float("nan"), float("inf")):
            with self.subTest(deadline=value), patch.object(nominal._Selection, "legacy",
                    side_effect=AssertionError("invalid deadline selected code")):
                with self.assertRaises(native.SelfhostBuildRejected) as caught:
                    nominal.lower_nominal(b"{}", deadline=value)
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_BUDGET")


if __name__ == "__main__":
    unittest.main()
