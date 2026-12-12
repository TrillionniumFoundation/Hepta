"""Explicit current-v2 domain for the complete owned-memory descriptor control.

The original execution module retains its v1 layout and unchanged assertions.
This additive control builds with the selected real compiler, proves the current
artifact, and selects the current binder explicitly. It grants no matching-source
cold or whole-installation qualification to a development predecessor.
"""
from __future__ import annotations

from contextlib import ExitStack
import ctypes
from hashlib import sha256
import os
import unittest

from tests import test_hia_agent_selfhost_execution as original

DOMAIN = "EXPLICIT_CURRENT_V2_SELFHOST_OWNED_MEMORY_DESCRIPTOR"
ORIGINAL_METHOD = "test_owned_memory_descriptor_rejects_wrong_closed_writable_and_inheritable_handles"


class CurrentV2MemoryDescriptorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse the original complete compiler/owner fixture and setup without
        # inheriting, filtering or renaming any of its original test methods.
        class Fixture(original.SelfhostExecutionTests):
            pass
        cls.fixture_type = Fixture
        cls.addClassCleanup(Fixture.doClassCleanups)
        Fixture.setUpClass()

    def setUp(self):
        self.original_case = self.fixture_type(ORIGINAL_METHOD)
        self.addCleanup(self.original_case.doCleanups)
        self.original_case.setUp()

    def test_current_v2_owned_memory_descriptor_rejects_wrong_closed_writable_and_inheritable_handles(self):
        from hepta.hia_program_selfhost import _sealed_executable
        from hepta.hia_safe_core import validate_safe_core_artifact
        from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact, SafeCoreLoadedRejected
        from hepta.hia_safe_core_selfhost_elf import (
            SELFHOST_SCALAR_LAYOUT, SELFHOST_CURRENT_SCALAR_LAYOUT,
            bind_current_selfhost_scalar_artifact,
        )
        import _ctypes

        self.assertEqual(SELFHOST_SCALAR_LAYOUT, "hia.safe-core.pure-u8-selfhost-scalar.elf.x86_64.v1")
        self.assertEqual(SELFHOST_CURRENT_SCALAR_LAYOUT,
                         "hia.safe-core.pure-u8-selfhost-scalar.capability-guard.elf.x86_64.v2")
        self.assertNotEqual(SELFHOST_SCALAR_LAYOUT, SELFHOST_CURRENT_SCALAR_LAYOUT)
        case = self.original_case
        _baseline, candidate, _receipts = case.pair()
        data, _meta, program = case.service._native(candidate["native_artifact"], case.session.context)
        inputs = case.service._execution_inputs(candidate["native_artifact"], case.session.context)
        obj = bytes.fromhex(inputs["object_bytes_hex"])
        validation = validate_safe_core_artifact(program.as_dict(), obj, data,
            artifact_layout=SELFHOST_CURRENT_SCALAR_LAYOUT)
        self.assertTrue(validation["ok"])
        self.assertEqual(validation["status"], "smt_validated")
        current = bind_current_selfhost_scalar_artifact(obj, data, "transform")
        self.assertEqual(validation["image_binding"], current["binding"])
        with ExitStack() as custody:
            fd, _ = _sealed_executable(data)
            custody.callback(os.close, fd)
            library = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            custody.callback(_ctypes.dlclose, library._handle)
            entry = getattr(library, "transform")
            handles = {}
            for name, path, flags in (("read-only", "/proc/self/mem", os.O_RDONLY),
                    ("wrong-inode", "/dev/null", os.O_RDONLY),
                    ("writable-own-memory", "/proc/self/mem", os.O_RDWR),
                    ("inheritable", "/proc/self/mem", os.O_RDONLY)):
                handle = os.open(path, flags | os.O_CLOEXEC)
                custody.callback(os.close, handle)
                handles[name] = handle
            os.set_inheritable(handles["inheritable"], True)
            closed = os.dup(handles["read-only"]); os.close(closed)
            for name, handle in (("negative", -1), ("closed", closed), ("bool", True),
                    ("wrong-inode", handles["wrong-inode"]),
                    ("writable-own-memory", handles["writable-own-memory"]),
                    ("inheritable", handles["inheritable"])):
                with self.subTest(input_domain=DOMAIN, handle=name), self.assertRaises(SafeCoreLoadedRejected):
                    bind_loaded_safe_core_artifact(obj, data, "transform", fd, entry,
                        artifact_layout=SELFHOST_CURRENT_SCALAR_LAYOUT, memory_fd=handle)
            binding = bind_loaded_safe_core_artifact(obj, data, "transform", fd, entry,
                artifact_layout=SELFHOST_CURRENT_SCALAR_LAYOUT, memory_fd=handles["read-only"])
            self.assertTrue(binding["exact_live_executable_bytes_observed"])
            self.assertFalse(binding["native_function_invoked"])
            self.assertEqual(binding["image_binding"], current["binding"])
            self.current_v2_evidence = {
                "schema": "hia.agent.selfhost-current-v2-memory-descriptor-control.v1",
                "input_domain": DOMAIN,
                "artifact_layout": SELFHOST_CURRENT_SCALAR_LAYOUT,
                "legacy_v1_layout": SELFHOST_SCALAR_LAYOUT,
                "object_sha256": sha256(obj).hexdigest(),
                "final_image_sha256": sha256(data).hexdigest(),
                "core_sha256": program.sha256,
                "compiler_sha256": sha256(self.fixture_type.fixture.compiler.read_bytes()).hexdigest(),
                "matching_source_cold_selected": self.fixture_type.fixture.cold_report is not None,
                "validation_status": validation["status"],
                "validation_obligation_count": len(validation["obligations"]),
                "loaded_binding": binding,
                "original_v1_test_modified": False,
                "unchanged_original_v1_invocation_pass_claimed": False,
                "whole_native_delivery_qualified": False,
            }
            del entry
            delattr(library, "transform")


if __name__ == "__main__":
    unittest.main()
