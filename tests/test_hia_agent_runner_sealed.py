"""The compatibility runner executes its checked bytes across loader races."""
from __future__ import annotations

from hashlib import sha256
import errno
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_runner import _sealed_native_functions, run_native_batch, run_reference_batch
from hepta.hia_program import verify_program
from hepta.hia_program_native import build_program_machine
from hepta.native_mapping_identity import NativeMappingRejected


ROOT = Path(__file__).resolve().parents[1]
NATIVE = (sys.platform == "linux" and platform.machine().lower() in {"x86_64", "amd64"}
          and shutil.which("cc") is not None and hasattr(os, "memfd_create"))
SIGNATURES = {"answer": {"params": ["u64"], "returns": ["u64"]}}
SOURCE = '''hia-asm.v1 hepta.hia.program.v8 sealed_runner_fixture
fn answer(input:u64) -> (u64) effects() entry(entry)
block entry(input:u64)
  result:u64 = const() {"value":VALUE}
  ret(result)
end
'''


_OVERWRITE_DURING_LOAD = r'''
import ctypes, json, os, sys
from pathlib import Path
from unittest.mock import patch
from hepta import hia_agent_runner as runner

artifact, replacement = (Path(os.environ[name]) for name in ("HIA_TEST_ORIGINAL", "HIA_TEST_REPLACEMENT"))
original_stat = artifact.stat()
real_cdll = ctypes.CDLL
overwritten = False

def overwrite(path, *arguments, **keywords):
    global overwritten
    if isinstance(path, str) and path.startswith("/proc/self/fd/"):
        assert not overwritten
        artifact.chmod(0o600)
        with artifact.open("r+b") as stream:
            stream.write(replacement.read_bytes())
            stream.truncate()
        current = artifact.stat()
        assert (current.st_dev, current.st_ino) == (original_stat.st_dev, original_stat.st_ino)
        overwritten = True
    return real_cdll(path, *arguments, **keywords)

with patch.object(ctypes, "CDLL", side_effect=overwrite):
    status = runner.main()
assert overwritten
raise SystemExit(status)
'''


_CACHED_DESCRIPTOR = r'''
import _ctypes, ctypes, json, os, sys
from pathlib import Path
from unittest.mock import patch
from hepta import hia_program_selfhost as selfhost
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.native_mapping_identity import NativeMappingRejected

first, second = (Path(path).read_bytes() for path in sys.argv[1:])
signatures = {"answer": {"params": ["u64"], "returns": ["u64"]}}
old_fd, _ = selfhost._sealed_executable(first)
library = ctypes.CDLL("/proc/self/fd/" + str(old_fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
answer = library.answer
answer.argtypes, answer.restype = [ctypes.c_uint64], ctypes.c_uint64
assert answer(0) == 7
os.close(old_fd)  # Deliberately retain ld.so's old pathname cache entry.
real_seal, captured = selfhost._sealed_executable, []

def capture(data):
    binding = real_seal(data)
    captured.append(binding[0])
    assert binding[0] == old_fd, "isolated counterexample must reuse the fd number"
    return binding

try:
    with patch.object(selfhost, "_sealed_executable", side_effect=capture):
        try:
            with _sealed_native_functions(second, signatures):
                raise AssertionError("old retained library passed a new image's mapping check")
        except NativeMappingRejected:
            pass
    assert captured == [old_fd]
    try:
        os.fstat(old_fd)
    except OSError:
        pass
    else:
        raise AssertionError("rejected image leaked its descriptor")
    assert answer(0) == 7, "refusal released another owner's loader reference"
finally:
    _ctypes.dlclose(library._handle)

with _sealed_native_functions(second, signatures) as functions:
    assert functions["answer"](0) == 99
print(json.dumps({"stale_mapping_rejected": True, "new_image_returned": 99}))
'''


@unittest.skipUnless(NATIVE, "Linux x86-64, memfd and a shared linker are required")
class SealedRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-runner-sealed-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        cls.images = {}
        for value in (7, 99):
            path = cls.directory / (str(value) + ".so")
            build_program_machine(assemble_program(SOURCE.replace("VALUE", str(value))), path)
            cls.images[value] = path.read_bytes()

    def request(self, path, value=7):
        image = self.images[value]
        return {"artifact": str(path), "artifact_sha256": sha256(image).hexdigest(),
                "artifact_bytes": len(image), "signatures": SIGNATURES,
                "cases": [{"function": "answer", "arguments": [0]}],
                "warmup": 0, "repetitions": 1, "mode": "native", "snapshot_files": [[]]}

    def test_same_inode_overwrite_after_hash_cannot_change_executed_bytes(self):
        with tempfile.TemporaryDirectory(prefix="hia-runner-inode-") as directory:
            path = Path(directory) / "program.so"
            path.write_bytes(self.images[7])
            path.chmod(0o400)
            result = subprocess.run(
                [sys.executable, "-B", "-c", _OVERWRITE_DURING_LOAD,
                 str(os.getpid()), str(256 << 20), "5"],
                input=json.dumps(self.request(path)), text=True, capture_output=True,
                cwd=ROOT, timeout=10,
                env={**os.environ, "HIA_TEST_ORIGINAL": str(path),
                     "HIA_TEST_REPLACEMENT": str(self.directory / "99.so")})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["artifact_sha256"], sha256(self.images[7]).hexdigest())
            self.assertEqual(path.read_bytes(), self.images[99])
            self.assertEqual(report["observations"][0]["values"], [7], report)

    def test_repeated_loads_execute_new_bytes_without_fd_or_mapping_leaks(self):
        import fcntl
        from hepta.native_mapping_identity import verify_loaded_symbols

        before = set(os.listdir("/proc/self/fd"))
        mappings = []
        real_verify = verify_loaded_symbols

        def observe(fd, functions):
            mapping = real_verify(fd, functions)
            self.assertEqual(fcntl.fcntl(fd, getattr(fcntl, "F_GET_SEALS", 1034)) & 15, 15)
            self.assertEqual(os.pread(fd, mapping["file_bytes"] + 1, 0), self.images[value])
            for change in (lambda: os.pwrite(fd, b"changed", 0),
                           lambda: os.ftruncate(fd, 0),
                           lambda: os.ftruncate(fd, mapping["file_bytes"] + 1)):
                with self.assertRaises(OSError) as rejected:
                    change()
                self.assertEqual(rejected.exception.errno, errno.EPERM)
            mappings.append(mapping)
            return mapping

        for value in (7, 99, 7, 99):
            with patch("hepta.native_mapping_identity.verify_loaded_symbols", side_effect=observe):
                with _sealed_native_functions(self.images[value], SIGNATURES) as functions:
                    self.assertEqual(functions["answer"](0), value)
            self.assertEqual(functions, {})
            self.assertEqual(set(os.listdir("/proc/self/fd")), before)
            with open("/proc/self/maps", "rb") as stream:
                remaining = [int(line.split(None, 5)[4]) for line in stream]
            self.assertNotIn(mappings[-1]["inode"], remaining)
        self.assertEqual(len(mappings), 4)
        self.assertEqual(len({row["inode"] for row in mappings}), 4)

    def test_cached_same_export_library_is_rejected_before_invocation(self):
        result = subprocess.run([sys.executable, "-B", "-c", _CACHED_DESCRIPTOR,
                                 str(self.directory / "7.so"), str(self.directory / "99.so")],
                                cwd=ROOT, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)["stale_mapping_rejected"])

    def test_mapping_refusal_and_missing_symbol_release_both_owned_resources(self):
        import _ctypes
        from hepta import hia_program_selfhost as selfhost

        for failure in ("mapping", "symbol", "body"):
            with self.subTest(failure=failure):
                before = set(os.listdir("/proc/self/fd"))
                descriptors, libraries, events = [], [], []
                real_seal, real_close = selfhost._sealed_executable, os.close
                real_dlclose = _ctypes.dlclose

                def capture(data):
                    result = real_seal(data)
                    descriptors.append(result[0])
                    return result

                def close(fd):
                    if fd in descriptors:
                        events.append("fd")
                    return real_close(fd)

                def dlclose(handle):
                    events.append("library")
                    libraries.append(handle)
                    return real_dlclose(handle)

                signatures = {"missing": SIGNATURES["answer"]} if failure == "symbol" else SIGNATURES
                def mapping(_fd, _functions):
                    if failure == "mapping":
                        raise NativeMappingRejected("controlled mapping refusal")

                with (patch.object(selfhost, "_sealed_executable", side_effect=capture),
                      patch.object(os, "close", side_effect=close),
                      patch.object(_ctypes, "dlclose", side_effect=dlclose),
                      patch("hepta.native_mapping_identity.verify_loaded_symbols", side_effect=mapping)):
                    with self.assertRaises((NativeMappingRejected, AttributeError, RuntimeError)):
                        with _sealed_native_functions(self.images[7], signatures):
                            raise RuntimeError("controlled observation failure")
                self.assertEqual(len(descriptors), 1)
                self.assertEqual(len(libraries), 1)
                self.assertEqual(events, ["library", "fd"])
                self.assertEqual(set(os.listdir("/proc/self/fd")), before)

    def test_loader_error_closes_sealed_descriptor(self):
        before = set(os.listdir("/proc/self/fd"))
        with self.assertRaises(OSError):
            with _sealed_native_functions(b"not an ELF image", SIGNATURES):
                self.fail("invalid shared object was loaded")
        self.assertEqual(set(os.listdir("/proc/self/fd")), before)

    def test_public_native_fallback_and_reference_mode_keep_their_results(self):
        with patch("hepta.hia_native_helpers.pinned_direct_call_executable", return_value=None, create=True):
            native = run_native_batch(self.images[7], SIGNATURES,
                [{"function": "answer", "arguments": [0]}], timeout_ms=3000,
                memory_bytes=256 << 20, warmup=1, repetitions=2)
        self.assertEqual(native["status"], "returned", native)
        self.assertTrue(native["termination_confirmed"])
        self.assertEqual(native["report"]["observations"][0]["values"], [7])
        self.assertEqual(native["report"]["measured_calls"], 2)
        program = verify_program(assemble_program(SOURCE.replace("VALUE", "99")))
        with patch("hepta.hia_agent_runner._sealed_native_functions",
                   side_effect=AssertionError("reference mode loaded a native image")):
            reference = run_reference_batch(program, [{"function": "answer", "arguments": [0]}],
                timeout_ms=3000, memory_bytes=256 << 20)
        self.assertEqual(reference["status"], "returned", reference)
        self.assertEqual(reference["report"]["observations"][0]["values"], [99])
        self.assertFalse(reference["report"]["native_code_executed"])


if __name__ == "__main__":
    unittest.main()
