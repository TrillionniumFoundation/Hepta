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
from hepta.artifact_publication import PublicationRejected
from hepta.hia_program import verify_program
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_machine_x64 import Code
from tests.test_hia_agent_entry import fixture
from tests.test_hia_program_selfhost import _test_executable


def _module_finalization_fixture(manifest, pin, identity):
    """Control module metadata while retaining the real selected build path.

    This is a publication-transaction fixture, not admission or qualification
    of a module compiler installation. The ordinary compiler pin stays real.
    """
    from hepta.hia_compiler_producer import SelfhostProducer
    from hepta.hia_module_compiler_producer import ModuleProducer
    producer = object.__new__(ModuleProducer)
    SelfhostProducer.__init__(producer, manifest, pin)
    producer.module_selection = SimpleNamespace(check=lambda: None, identity=identity)
    return producer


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

    def test_module_original_selection_precedes_core_and_numeric_budget_refusals(self):
        for budget in (1, 0, -1, float("nan"), float("inf"), False, 3601):
            with self.subTest(budget=budget):
                producer = _module_finalization_fixture(self.manifest, self.pin,
                    lambda: {"fixture": "module-completion-identity"})
                calls = []
                def module_check():
                    calls.append("module")
                    raise native.SelfhostBuildRejected("E_HIA_MODULE_INSTALLATION", "stale module")
                def core_check(_program):
                    calls.append("core")
                    raise native.SelfhostBuildRejected("E_HIA_SELFHOST_PROFILE", "invalid Core")
                producer.module_selection.check = module_check
                with patch.object(producer, "require_core", side_effect=core_check):
                    with self.assertRaises(native.SelfhostBuildRejected) as caught:
                        producer.build(self.program, self.output, kind="object", machine_plan=None,
                                       timeout_seconds=budget)
                self.assertEqual(caught.exception.code, "E_HIA_MODULE_INSTALLATION")
                self.assertEqual(calls, ["module"])
                self.assertFalse(self.output.exists())

    def test_ordinary_original_core_precedes_selection_and_numeric_budget_refusals(self):
        from hepta.hia_compiler_producer import SelfhostProducer
        for budget in (1, 0, -1, float("nan"), float("inf"), False, 3601):
            with self.subTest(budget=budget):
                producer = SelfhostProducer(self.manifest, self.pin)
                calls = []
                def core_check(_program):
                    calls.append("core")
                    raise native.SelfhostBuildRejected("E_HIA_SELFHOST_PROFILE", "invalid Core")
                def selection_check():
                    calls.append("selection")
                    raise native.SelfhostBuildRejected("E_HIA_SELFHOST_STALE", "stale compiler")
                with (patch.object(producer, "require_core", side_effect=core_check),
                      patch.object(producer.selection, "check", side_effect=selection_check)):
                    with self.assertRaises(native.SelfhostBuildRejected) as caught:
                        producer.build(self.program, self.output, kind="object", machine_plan=None,
                                       timeout_seconds=budget)
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_PROFILE")
                self.assertEqual(calls, ["core"])
                self.assertFalse(self.output.exists())

    def test_ordinary_original_selection_precedes_later_profile_and_budget_refusals(self):
        from hepta.hia_compiler_producer import SelfhostProducer
        producer = SelfhostProducer(self.manifest, self.pin)
        with patch.object(producer.selection, "check", side_effect=native.SelfhostBuildRejected(
                "E_HIA_SELFHOST_STALE", "stale compiler")) as selected:
            with self.assertRaises(native.SelfhostBuildRejected) as caught:
                producer.build(self.program, self.output, kind="not-object", machine_plan=None,
                               timeout_seconds=0)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_STALE")
        selected.assert_called_once_with()
        self.assertFalse(self.output.exists())

    def test_original_profile_refusal_precedes_invalid_numeric_budget(self):
        from hepta.hia_compiler_producer import SelfhostProducer
        producer = SelfhostProducer(self.manifest, self.pin)
        with self.assertRaises(native.SelfhostBuildRejected) as caught:
            producer.build(self.program, self.output, kind="not-object", machine_plan=None,
                           timeout_seconds=0)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_PROFILE")
        self.assertFalse(self.output.exists())

    def test_module_precheck_cost_stays_in_the_original_absolute_deadline(self):
        producer = _module_finalization_fixture(self.manifest, self.pin,
            lambda: {"fixture": "module-completion-identity"})
        calls = []
        def delayed_module_check():
            calls.append("module")
            self.clock[0] += 0.6
        selected = producer.selection.check
        def delayed_selection_check():
            calls.append("selection")
            selected()
            self.clock[0] += 0.6
        producer.module_selection.check = delayed_module_check
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(producer.selection, "check", side_effect=delayed_selection_check),
              patch.object(native, "_run", side_effect=AssertionError("late compiler launch"))):
            self.assert_deadline(lambda: self.producer_build(producer))
        self.assertEqual(calls, ["module", "selection"])

    def test_successful_preparation_preserves_exact_guard_trace_without_duplicate_module_check(self):
        from hepta.hia_compiler_producer import SelfhostProducer
        for module in (False, True):
            with self.subTest(module=module):
                producer = (_module_finalization_fixture(self.manifest, self.pin,
                    lambda: {"fixture": "module-completion-identity"}) if module
                    else SelfhostProducer(self.manifest, self.pin))
                calls = []
                if module:
                    producer.module_selection.check = lambda: calls.append("module")
                original_core, original_selection = producer.require_core, producer.selection.check
                def core(program):
                    calls.append("core")
                    return original_core(program)
                def selected():
                    calls.append("selection")
                    original_selection()
                marker = object()
                def continuation(*args, **kwargs):
                    # This control stops exactly at the compilation boundary.
                    # It is not a native compiler or publication qualification.
                    calls.append("compiler boundary")
                    self.assertEqual(kwargs["deadline"], 1001.0)
                    return marker
                with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
                      patch.object(producer, "require_core", side_effect=core),
                      patch.object(producer.selection, "check", side_effect=selected),
                      patch("hepta.hia_compiler_producer._build_program_selfhost_until", side_effect=continuation)):
                    self.assertIs(self.producer_build(producer), marker)
                self.assertEqual(calls, (["module"] if module else []) + ["core", "selection", "compiler boundary"])
                self.assertFalse(self.output.exists())

    def test_non_numeric_timeout_retains_original_arithmetic_failure_precedence(self):
        from hepta.hia_compiler_producer import SelfhostProducer
        for budget in (None, "not-a-number"):
            with self.subTest(budget=budget):
                producer = SelfhostProducer(self.manifest, self.pin)
                with patch.object(producer, "require_core", side_effect=AssertionError("late Core check")):
                    with self.assertRaises(TypeError):
                        producer.build(self.program, self.output, kind="object", machine_plan=None,
                                       timeout_seconds=budget)
                self.assertFalse(self.output.exists())

    def producer_build(self, producer):
        return producer.build(self.program, self.output, kind="object",
            machine_plan=None, timeout_seconds=1)

    def test_producer_final_selection_failure_withdraws_published_object(self):
        from hepta.hia_compiler_producer import SelfhostProducer
        producer = SelfhostProducer(self.manifest, self.pin)
        check = producer.selection.check
        def selected():
            check()
            if self.output.exists():
                raise native.SelfhostBuildRejected("E_HIA_SELFHOST_STALE",
                    "controlled producer completion refusal")
        with patch.object(producer.selection, "check", selected):
            with self.assertRaises(native.SelfhostBuildRejected) as caught:
                self.producer_build(producer)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_STALE")
        self.assertFalse(self.output.exists())

    def test_module_final_identity_failure_withdraws_published_object(self):
        def identity():
            self.assertEqual(self.output.read_bytes(), self.object_bytes)
            raise native.SelfhostBuildRejected("E_HIA_MODULE_INSTALLATION",
                "controlled module completion refusal")
        producer = _module_finalization_fixture(self.manifest, self.pin, identity)
        with self.assertRaises(native.SelfhostBuildRejected) as caught:
            self.producer_build(producer)
        self.assertEqual(caught.exception.code, "E_HIA_MODULE_INSTALLATION")
        self.assertFalse(self.output.exists())

    def test_module_final_identity_cost_uses_original_deadline_and_rolls_back(self):
        def identity():
            self.assertEqual(self.output.read_bytes(), self.object_bytes)
            self.clock[0] += 2
            return {"fixture": "module-completion-identity"}
        producer = _module_finalization_fixture(self.manifest, self.pin, identity)
        with patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]):
            self.assert_deadline(lambda: self.producer_build(producer))

    def test_module_preparation_cannot_launch_after_original_deadline(self):
        producer = _module_finalization_fixture(self.manifest, self.pin,
            lambda: {"fixture": "module-completion-identity"})
        def delayed_check():
            self.clock[0] += 2
        producer.module_selection.check = delayed_check
        with (patch.object(native.time, "monotonic", side_effect=lambda: self.clock[0]),
              patch.object(native, "_run", side_effect=AssertionError("late compiler launch"))):
            self.assert_deadline(lambda: self.producer_build(producer))

    def test_module_final_identity_is_retained_before_success(self):
        identity = {"fixture": "module-completion-identity"}
        calls = []
        def observed():
            self.assertEqual(self.output.read_bytes(), self.object_bytes)
            calls.append("identity")
            return dict(identity)
        producer = _module_finalization_fixture(self.manifest, self.pin, observed)
        result = self.producer_build(producer)
        self.assertEqual(result["module_installation"], identity)
        self.assertEqual(calls, ["identity"])
        self.assertEqual(self.output.read_bytes(), self.object_bytes)
        self.assertTrue(result["capture"]["leader_reaped"])
        self.assertFalse(result["claims"]["whole_native_delivery_qualified"])

    def test_failed_module_completion_preserves_a_replaced_output(self):
        replacement = b"independent output after original link was removed"
        def identity():
            self.output.unlink()
            self.output.write_bytes(replacement)
            raise native.SelfhostBuildRejected("E_HIA_MODULE_INSTALLATION",
                "controlled completion refusal with a separate output inode")
        producer = _module_finalization_fixture(self.manifest, self.pin, identity)
        with self.assertRaises(native.SelfhostBuildRejected):
            self.producer_build(producer)
        self.assertEqual(self.output.read_bytes(), replacement)


    def test_successful_module_completion_rechecks_replacement_and_preserves_it(self):
        replacement = b"independent output installed during module completion"
        def identity():
            self.output.unlink()
            self.output.write_bytes(replacement)
            return {"fixture": "module-completion-identity"}
        producer = _module_finalization_fixture(self.manifest, self.pin, identity)
        with self.assertRaises(PublicationRejected):
            self.producer_build(producer)
        self.assertEqual(self.output.read_bytes(), replacement)

    def test_successful_module_completion_rechecks_bytes_and_withdraws_own_link(self):
        def identity():
            self.output.write_bytes(b"changed payload on the owned inode")
            return {"fixture": "module-completion-identity"}
        producer = _module_finalization_fixture(self.manifest, self.pin, identity)
        with self.assertRaises(PublicationRejected):
            self.producer_build(producer)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
