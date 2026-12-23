"""Real ordinary ELF loading and complete before/after byte refusals.

Mutations affect only the test's owned private mapping and are restored before
dlclose. These tests do not establish Core refinement or hostile-host safety.
"""
from copy import deepcopy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_runner import _sealed_native_functions, run_native_batch
from hepta.hia_program_native import build_program_machine
from hepta.native_elf_loaded import (check_loaded_image_observations, image_layout,
                                      observe_loaded_image)
from hepta.native_mapping_identity import NativeMappingRejected
from tests.test_hia_agent_runner_sealed import NATIVE, ROOT, SIGNATURES, SOURCE


def _changing_observer(phase, kind):
    """Change real mapped padding/permissions exactly at the selected observation."""
    real = observe_loaded_image
    state = {"calls": 0, "changed": False}
    libc = ctypes.CDLL(None, use_errno=True)
    libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    libc.mprotect.restype = ctypes.c_int

    def protect(page, flags):
        if libc.mprotect(page, 4096, flags) != 0:
            raise OSError(ctypes.get_errno(), "owned fixture mprotect failed")

    def observe(data, fd, symbols, **kwargs):
        state["calls"] += 1
        if state["calls"] != phase:
            return real(data, fd, symbols, **kwargs)
        layout = image_layout(data, tuple(sorted(symbols)))
        name = next(iter(symbols))
        bias = ctypes.cast(symbols[name], ctypes.c_void_p).value - layout["exports"][name]["virtual_address"]
        segment = layout["segments"][0]
        page = bias + segment["mapped_virtual_address"] + segment["mapped_bytes"] - 4096
        address = page + 4095  # Includes the complete page, not merely an entry byte.
        original = ctypes.c_ubyte.from_address(address).value
        state["changed"] = True
        try:
            if kind == "bytes":
                protect(page, 3)
                ctypes.c_ubyte.from_address(address).value = original ^ 1
                protect(page, 5)
            else:
                protect(page, 1)
            return real(data, fd, symbols, **kwargs)
        finally:
            if kind == "bytes":
                protect(page, 3)
                ctypes.c_ubyte.from_address(address).value = original
            protect(page, 5)
    return observe, state


_AFTER_REFUSAL = r'''
import os
from unittest.mock import patch
from hepta import hia_agent_runner as runner
from tests.test_hia_native_elf_loaded import _changing_observer
observe, state = _changing_observer(2, "bytes")
with patch("hepta.native_elf_loaded.observe_loaded_image", side_effect=observe):
    runner.main()
raise AssertionError("changed after-observation published success")
'''


@unittest.skipUnless(NATIVE, "Linux x86-64, memfd and a shared linker are required")
class OrdinaryLoadedImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-ordinary-rx-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.image_path = Path(cls.temporary.name) / "image.so"
        build_program_machine(assemble_program(SOURCE.replace("VALUE", "7")), cls.image_path)
        cls.image = cls.image_path.read_bytes()

    def run_image(self):
        return run_native_batch(self.image, SIGNATURES,
            [{"function": "answer", "arguments": [0]}], timeout_ms=3000,
            memory_bytes=256 << 20, warmup=1, repetitions=2)

    def test_real_child_retains_complete_identical_page_observations(self):
        result = self.run_image()
        self.assertEqual(result["status"], "returned", result)
        report = result["report"]
        self.assertEqual(report["observations"][0]["values"], [7])
        self.assertEqual(report["measured_calls"], 2)
        before, after = report["loaded_before"], report["loaded_after"]
        self.assertEqual(before, after)
        self.assertNotEqual(before["worker_pid"], os.getpid())
        self.assertEqual(before["artifact_sha256"], sha256(self.image).hexdigest())
        self.assertEqual(before["layout"], image_layout(self.image, ("answer",)))
        self.assertTrue(before["exact_live_executable_pages_observed"])
        self.assertFalse(before["semantic_validation_performed"])
        self.assertFalse(before["serialized_evidence_is_authority"])
        self.assertTrue(any(row["mapped_bytes"] > row["file_bytes"] for row in before["layout"]["segments"]))
        check_loaded_image_observations(before, after, self.image, ("answer",), before["worker_pid"])

    def test_actual_changed_executable_padding_refuses_before_first_call(self):
        observer, state = _changing_observer(1, "bytes")
        entered = False
        with patch("hepta.native_elf_loaded.observe_loaded_image", side_effect=observer):
            with self.assertRaisesRegex(NativeMappingRejected, "complete executable page bytes"):
                with _sealed_native_functions(self.image, SIGNATURES):
                    entered = True
        self.assertFalse(entered)
        self.assertTrue(state["changed"])

    def test_actual_changed_executable_padding_refuses_after_call(self):
        observer, state = _changing_observer(2, "bytes")
        observed = {}
        with patch("hepta.native_elf_loaded.observe_loaded_image", side_effect=observer):
            with self.assertRaisesRegex(NativeMappingRejected, "complete executable page bytes"):
                with _sealed_native_functions(self.image, SIGNATURES, observations=observed) as functions:
                    self.assertEqual(functions["answer"](0), 7)
        self.assertTrue(state["changed"])
        self.assertIn("before", observed)
        self.assertNotIn("after", observed)
        self.assertEqual(functions, {})

    def test_actual_removed_execute_permission_refuses_after_call(self):
        observer, state = _changing_observer(2, "permissions")
        with patch("hepta.native_elf_loaded.observe_loaded_image", side_effect=observer):
            with self.assertRaises(NativeMappingRejected):
                with _sealed_native_functions(self.image, SIGNATURES) as functions:
                    self.assertEqual(functions["answer"](0), 7)
        self.assertTrue(state["changed"])
        self.assertEqual(functions, {})

    def test_after_refusal_precedes_any_successful_child_stdout(self):
        request = {"artifact": str(self.image_path), "artifact_sha256": sha256(self.image).hexdigest(),
                   "signatures": SIGNATURES, "cases": [{"function": "answer", "arguments": [0]}],
                   "warmup": 0, "repetitions": 1, "mode": "native", "snapshot_files": [[]]}
        result = subprocess.run([sys.executable, "-B", "-c", _AFTER_REFUSAL,
                                 str(os.getpid()), str(256 << 20), "5", "native"],
                                input=json.dumps(request).encode(), capture_output=True, cwd=ROOT, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"complete executable page bytes", result.stderr)

    def test_actual_child_missing_after_report_is_rejected_by_parent(self):
        real = subprocess.Popen

        def start(*args, **kwargs):
            child = real(*args, **kwargs)
            communicate = child.communicate

            def missing_after(*args, **kwargs):
                stdout, stderr = communicate(*args, **kwargs)
                if child.returncode == 0:
                    report = json.loads(stdout)
                    del report["loaded_after"]
                    stdout = (json.dumps(report) + "\n").encode()
                return stdout, stderr
            child.communicate = missing_after
            return child

        with patch("hepta.hia_agent_runner.subprocess.Popen", side_effect=start):
            result = self.run_image()
        self.assertEqual(result["status"], "invalid_report", result)
        self.assertIsNone(result["report"])
        self.assertTrue(result["termination_confirmed"])

    def test_original_report_cannot_change_owner_image_range_or_claim(self):
        normal = self.run_image()["report"]
        original = normal["loaded_before"]
        changes = (
            lambda x: x.__setitem__("worker_pid", x["worker_pid"] + 1),
            lambda x: x.__setitem__("artifact_sha256", "0" * 64),
            lambda x: x.__setitem__("exact_live_executable_pages_observed", False),
            lambda x: x.__setitem__("semantic_validation_performed", True),
            lambda x: x.__setitem__("serialized_evidence_is_authority", True),
            lambda x: x["ranges"][0].__setitem__("permissions", "rwxp"),
            lambda x: x["ranges"][0].__setitem__("file_offset", x["ranges"][0]["file_offset"] + 1),
            lambda x: x["ranges"][0].__setitem__("bytes", x["ranges"][0]["bytes"] - 1),
            lambda x: x["layout"]["exports"]["answer"].__setitem__("file_offset", 0),
        )
        for change in changes:
            changed = deepcopy(original)
            change(changed)
            with self.subTest(change=change), self.assertRaises(NativeMappingRejected):
                check_loaded_image_observations(changed, deepcopy(changed), self.image,
                                                ("answer",), original["worker_pid"])
        with self.assertRaises(NativeMappingRejected):
            check_loaded_image_observations(original, None, self.image, ("answer",), original["worker_pid"])

    def test_wrong_memory_descriptor_refuses_without_closing_caller_owner(self):
        from hepta import hia_program_selfhost as selfhost
        sealed = []
        real = selfhost._sealed_executable

        def capture(data):
            value = real(data)
            sealed.append(value[0])
            return value

        descriptor = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
        try:
            with patch.object(selfhost, "_sealed_executable", side_effect=capture):
                with self.assertRaises(NativeMappingRejected):
                    with _sealed_native_functions(self.image, SIGNATURES, memory_fd=descriptor):
                        self.fail("foreign memory descriptor admitted")
            os.fstat(descriptor)
            with self.assertRaises(OSError):
                os.fstat(sealed[0])
        finally:
            os.close(descriptor)

    def test_resolving_one_of_multiple_public_exports_keeps_original_call_surface(self):
        document = assemble_program(SOURCE.replace("VALUE", "7")).as_dict()
        other = deepcopy(document["functions"][0])
        other["name"] = "other"
        document["functions"].append(other)
        document["exports"] = ["answer", "other"]
        path = Path(self.temporary.name) / "two-exports.so"
        build_program_machine(document, path)
        image = path.read_bytes()
        with _sealed_native_functions(image, SIGNATURES) as functions:
            self.assertEqual(set(functions), {"answer"})
            self.assertEqual(functions["answer"](0), 7)
        from hepta import hia_program_selfhost as selfhost
        real, descriptors = selfhost._sealed_executable, []
        def capture(data):
            value = real(data)
            descriptors.append(value[0])
            return value
        both = {name: SIGNATURES["answer"] for name in ("answer", "other")}
        with patch.object(selfhost, "_sealed_executable", side_effect=capture):
            with _sealed_native_functions(image, both) as functions:
                with self.assertRaises(NativeMappingRejected):
                    observe_loaded_image(image, descriptors[0], {"answer": functions["other"]})


    def test_byte_invocation_requires_both_actual_complete_observations(self):
        from dataclasses import replace
        from hepta import clang_capture
        from hepta.hia_native_byte_runner import invoke_byte_program
        from tests.test_hia_native_byte_abi import byte_program
        normal = invoke_byte_program(byte_program(), "copy_bytes", [b"hello", bytearray(5)])
        self.assertEqual(normal["status"], "returned", normal)
        self.assertEqual(normal["arguments"], [b"hello", b"hello"])
        observed = normal["report"]
        self.assertEqual(observed["loaded_before"], observed["loaded_after"])
        self.assertEqual(observed["loaded_before"]["artifact_sha256"], normal["artifact_sha256"])
        real = clang_capture.run_bounded
        actual_children = []
        def missing_after(*args, **kwargs):
            captured = real(*args, **kwargs)
            if args[0][0] == sys.executable and "hepta.hia_native_byte_runner" in args[0]:
                self.assertEqual(captured.returncode, 0, captured.stderr)
                report = json.loads(captured.stdout)
                actual_children.append(report["worker_pid"])
                del report["loaded_after"]
                captured = replace(captured, stdout=json.dumps(report) + "\n")
            return captured
        with patch.object(clang_capture, "run_bounded", side_effect=missing_after):
            with self.assertRaises(NativeMappingRejected):
                invoke_byte_program(byte_program(), "copy_bytes", [b"hello", bytearray(5)])
        self.assertEqual(len(actual_children), 1)

    def test_parent_observation_recheck_consumes_the_original_wall_budget(self):
        import time
        from hepta.hia_native_byte_runner import invoke_byte_program
        from tests.test_hia_native_byte_abi import byte_program
        real = check_loaded_image_observations
        def delayed(*args, **kwargs):
            result = real(*args, **kwargs)
            time.sleep(1.05)
            return result
        for byte_call in (False, True):
            with self.subTest(byte_call=byte_call):
                with patch("hepta.native_elf_loaded.check_loaded_image_observations", side_effect=delayed):
                    if byte_call:
                        result = invoke_byte_program(byte_program(), "readonly", [b"", b""], timeout_ms=1000)
                    else:
                        result = run_native_batch(self.image, SIGNATURES,
                            [{"function": "answer", "arguments": [0]}], timeout_ms=1000,
                            memory_bytes=256 << 20, warmup=0, repetitions=1)
                self.assertEqual(result["status"], "budget_exceeded", result)
                self.assertEqual(result["returncode"], 0)
                self.assertTrue(result["termination_confirmed"])
                self.assertGreaterEqual(int(result["invocation_ns" if byte_call else "wall_ns"]), 1_000_000_000)

    def test_unsupported_elf_layouts_are_refused(self):
        import struct
        changed = bytearray(self.image)
        struct.pack_into("<H", changed, 18, 183)
        with self.assertRaises(NativeMappingRejected):
            image_layout(bytes(changed), ("answer",))
        changed = bytearray(self.image)
        phoff, count = struct.unpack_from("<Q", changed, 32)[0], struct.unpack_from("<H", changed, 56)[0]
        rx = next(phoff + 56 * i for i in range(count)
                  if struct.unpack_from("<II", changed, phoff + 56 * i) == (1, 5))
        memsz = struct.unpack_from("<Q", changed, rx + 40)[0]
        struct.pack_into("<Q", changed, rx + 40, memsz + 1)
        with self.assertRaisesRegex(NativeMappingRejected, "zero-fill"):
            image_layout(bytes(changed), ("answer",))


if __name__ == "__main__":
    unittest.main()
