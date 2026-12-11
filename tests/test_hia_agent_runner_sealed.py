"""The compatibility runner executes its checked bytes across loader races."""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
import ctypes
from hashlib import sha256
import errno
import io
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


@unittest.skipUnless(NATIVE, "Linux x86-64, memfd and a C shared linker are required")
class SymbolOffsetBindingTests(unittest.TestCase):
    """Internal entry binding; this foreign fixture grants no HIA proof scope."""

    @classmethod
    def setUpClass(cls):
        import struct

        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-runner-entry-offset-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        source = cls.directory / "entries.c"
        source.write_text("""
unsigned long entries_seen = 0;
unsigned long answer(unsigned long value) { ++entries_seen; return value + 7; }
unsigned long other(unsigned long value) { ++entries_seen; return value + 99; }
unsigned long mark(unsigned char *output, unsigned long size) {
    ++entries_seen;
    if (size) output[0] = 73;
    return 0;
}
""")
        cls.image_path = cls.directory / "entries.so"
        built = subprocess.run([shutil.which("cc"), "-shared", "-fPIC", "-O0",
                                "-Wl,--build-id=none", str(source), "-o", str(cls.image_path)],
                               text=True, capture_output=True, timeout=30)
        if built.returncode:
            raise RuntimeError(built.stdout + built.stderr)
        cls.image = cls.image_path.read_bytes()
        # Derive expected positions from the retained ELF, independently of the
        # live-address/mapping routine being tested. A normal C fixture may have
        # NOBITS/CRT sections outside the deliberately narrower SafeCore parser;
        # this fixture-only ELF64 table read does not grant a HIA proof receipt.
        header = struct.unpack_from("<16sHHIQQQIHHHHHH", cls.image)
        assert header[0][:6] == b"\x7fELF\x02\x01" and header[1:4] == (3, 62, 1)
        section_offset, section_bytes, section_count = header[6], header[11], header[12]
        assert section_bytes == 64 and 0 < section_count <= 4096
        assert 0 <= section_offset <= len(cls.image) - section_count * section_bytes
        sections = [struct.unpack_from("<IIQQQQIIQQ", cls.image, section_offset + i * 64)
                    for i in range(section_count)]
        tables = [section for section in sections if section[1] == 11]
        assert len(tables) == 1
        symbols = tables[0]
        assert symbols[9] == 24 and symbols[5] % 24 == 0
        assert 0 <= symbols[4] <= len(cls.image) - symbols[5]
        assert 0 <= symbols[6] < len(sections)
        strings = sections[symbols[6]]
        assert strings[1] == 3 and 0 <= strings[4] <= len(cls.image) - strings[5]
        names = cls.image[strings[4]:strings[4] + strings[5]]
        cls.offsets = {}
        for position in range(symbols[4], symbols[4] + symbols[5], 24):
            name_offset, info, _, index, value, size = struct.unpack_from("<IBBHQQ", cls.image, position)
            assert 0 <= name_offset < len(names)
            end = names.find(b"\0", name_offset)
            assert end >= 0
            name = names[name_offset:end].decode("ascii")
            if name in {"answer", "other", "mark"}:
                assert name not in cls.offsets and info == 0x12 and 0 < index < len(sections)
                section = sections[index]
                assert section[1] == 1 and section[2] & 6 == 6 and size > 0
                assert section[3] <= value <= section[3] + section[5] - size
                assert 0 <= section[4] <= len(cls.image) - section[5]
                cls.offsets[name] = section[4] + value - section[3]
        if set(cls.offsets) != {"answer", "other", "mark"} or len(set(cls.offsets.values())) != 3:
            raise AssertionError("fixture does not have three distinct retained entries")
        cls.signatures = {name: {"params": ["u64"], "returns": ["u64"]}
                          for name in ("answer", "other")}

    def expected(self):
        return {name: self.offsets[name] for name in self.signatures}

    @contextmanager
    def loaded(self):
        import _ctypes
        from hepta.hia_program_selfhost import _sealed_executable

        with ExitStack() as owner:
            descriptor, _ = _sealed_executable(self.image)
            owner.callback(os.close, descriptor)
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            owner.callback(_ctypes.dlclose, library._handle)
            functions = {}
            try:
                for name in self.signatures:
                    function = getattr(library, name)
                    function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
                    functions[name] = function
                yield descriptor, library, functions
            finally:
                functions.clear()
                for name in self.signatures:
                    if isinstance(vars(library).get(name), ctypes._CFuncPtr):
                        delattr(library, name)

    def child_request(self, *, mode="native", expected=None):
        path, data = self.image_path, self.image
        if mode == "reference":
            program = verify_program(assemble_program(SOURCE.replace("VALUE", "7")))
            data = program.canonical_bytes
            path = self.directory / "reference.json"
            path.write_bytes(data)
        request = {"artifact": str(path), "artifact_sha256": sha256(data).hexdigest(),
                   "signatures": self.signatures if mode == "native" else {},
                   "cases": [{"function": "answer", "arguments": [0]}],
                   "warmup": 0, "repetitions": 1, "mode": mode,
                   "snapshot_files": [[]], "foreign_buffer_exports": [],
                   "expected_symbol_file_offsets": expected}
        return subprocess.run([sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_runner",
                               str(os.getpid()), str(256 << 20), "5"],
                              input=json.dumps(request), text=True, capture_output=True,
                              cwd=ROOT, timeout=10)

    def test_exact_offsets_bind_every_symbol_without_changing_legacy_observation(self):
        from hepta.native_mapping_identity import verify_loaded_symbols

        with self.loaded() as (descriptor, library, functions):
            before = ctypes.c_ulong.in_dll(library, "entries_seen")
            self.assertEqual(before.value, 0)
            legacy = verify_loaded_symbols(descriptor, functions)
            bound = verify_loaded_symbols(descriptor, functions, expected_symbol_file_offsets=self.expected())
            self.assertEqual(bound, legacy)
            self.assertEqual({name: row["file_offset"] for name, row in bound["symbols"].items()},
                             self.expected())
            self.assertEqual(before.value, 0)
            self.assertEqual(functions["answer"](5), 12)
            self.assertEqual(functions["other"](5), 104)
            self.assertEqual(before.value, 2)

    def test_expected_offsets_reject_exact_name_type_and_file_bounds(self):
        from hepta.native_mapping_identity import verify_loaded_symbols

        class Dictionary(dict):
            pass

        class Integer(int):
            pass

        values = [{}, {"answer": self.offsets["answer"]},
                  {**self.expected(), "extra": 0},
                  {b"answer": self.offsets["answer"], "other": self.offsets["other"]},
                  Dictionary(self.expected()), list(self.expected().items())]
        values.extend({**self.expected(), "answer": invalid} for invalid in
                      (True, False, 0.0, "0", -1, len(self.image), len(self.image) + 1, 1 << 64,
                       Integer(self.offsets["answer"])))
        with self.loaded() as (descriptor, library, functions):
            for expected in values:
                with self.subTest(expected=expected), self.assertRaisesRegex(NativeMappingRejected, "expected symbol"):
                    verify_loaded_symbols(descriptor, functions, expected_symbol_file_offsets=expected)
            self.assertEqual(ctypes.c_ulong.in_dll(library, "entries_seen").value, 0)

    def test_same_image_wrong_offset_refuses_before_any_target_call(self):
        from hepta.native_mapping_identity import verify_loaded_symbols

        wrong = {**self.expected(), "answer": self.offsets["other"]}
        with self.loaded() as (descriptor, library, functions):
            with self.assertRaisesRegex(NativeMappingRejected, "actual native entry differs"):
                verify_loaded_symbols(descriptor, functions, expected_symbol_file_offsets=wrong)
            self.assertEqual(ctypes.c_ulong.in_dll(library, "entries_seen").value, 0)
        before = set(os.listdir("/proc/self/fd"))
        with self.assertRaisesRegex(NativeMappingRejected, "actual native entry differs"):
            with _sealed_native_functions(self.image, self.signatures,
                                          expected_symbol_file_offsets=wrong):
                self.fail("mismatched actual entry was yielded to a caller")
        self.assertEqual(set(os.listdir("/proc/self/fd")), before)

    def test_mapping_snapshot_survives_caller_changes_during_observation(self):
        from hepta.native_mapping_identity import verify_loaded_symbols

        expected, seen, real_open = self.expected(), [], open
        def changed(path, *args, **kwargs):
            if path == "/proc/self/maps":
                expected.clear()
                seen.append(True)
            return real_open(path, *args, **kwargs)

        with self.loaded() as (descriptor, _library, functions):
            with patch("builtins.open", side_effect=changed):
                result = verify_loaded_symbols(descriptor, functions, expected_symbol_file_offsets=expected)
        self.assertEqual(seen, [True])
        self.assertEqual(expected, {})
        self.assertEqual({name: row["file_offset"] for name, row in result["symbols"].items()}, self.expected())

    def test_expected_offsets_preserve_seal_inode_device_permission_and_uniqueness_gates(self):
        from hepta.hia_program_selfhost import _sealed_executable
        from hepta.native_mapping_identity import verify_loaded_symbols

        with self.loaded() as (descriptor, _library, functions):
            other, _ = _sealed_executable(self.image)
            try:
                with self.assertRaisesRegex(NativeMappingRejected, "different file object"):
                    verify_loaded_symbols(other, functions, expected_symbol_file_offsets=self.expected())
            finally:
                os.close(other)
            unsealed = os.memfd_create("hia-unsealed-offset-control", getattr(os, "MFD_ALLOW_SEALING", 2))
            try:
                os.write(unsealed, self.image)
                with self.assertRaisesRegex(NativeMappingRejected, "fully sealed"):
                    verify_loaded_symbols(unsealed, functions, expected_symbol_file_offsets=self.expected())
            finally:
                os.close(unsealed)
            contents = Path("/proc/self/maps").read_bytes()
            address = ctypes.cast(functions["answer"], ctypes.c_void_p).value
            lines = contents.splitlines()
            index = next(i for i, line in enumerate(lines)
                         if int(line.split(b"-", 1)[0], 16) <= address <
                         int(line.split(None, 1)[0].split(b"-")[1], 16))
            original = lines[index].split(None, 5)
            wrong_device = (b"1:1" if tuple(int(value, 16) for value in original[3].split(b":")) == (0, 0)
                            else b"0:0")
            for field, replacement, reason in ((1, b"rwxp", "nonwritable executable"),
                                                (3, wrong_device, "different file object"),
                                                (4, b"0", "different file object")):
                revised = list(original)
                revised[field] = replacement
                altered = list(lines)
                altered[index] = b" ".join(revised)
                with self.subTest(field=field), patch("builtins.open", return_value=io.BytesIO(b"\n".join(altered))):
                    with self.assertRaisesRegex(NativeMappingRejected, reason):
                        verify_loaded_symbols(descriptor, functions, expected_symbol_file_offsets=self.expected())
            with patch("builtins.open", return_value=io.BytesIO(contents.rstrip(b"\n") + b"\n" + lines[index] + b"\n")):
                with self.assertRaisesRegex(NativeMappingRejected, "unique identity"):
                    verify_loaded_symbols(descriptor, functions, expected_symbol_file_offsets=self.expected())

    def test_sealed_owner_freezes_offsets_before_loader_callbacks(self):
        expected, calls, real_load = self.expected(), [], ctypes.CDLL
        def mutate(path, *args, **kwargs):
            expected["answer"] = self.offsets["other"]
            calls.append(path)
            return real_load(path, *args, **kwargs)

        with patch.object(ctypes, "CDLL", side_effect=mutate):
            with _sealed_native_functions(self.image, self.signatures,
                                          expected_symbol_file_offsets=expected) as functions:
                self.assertEqual(functions["answer"](5), 12)
        self.assertEqual(len(calls), 1)
        self.assertEqual(expected["answer"], self.offsets["other"])

    def test_parent_freezes_offsets_and_real_child_checks_every_symbol(self):
        from hepta import hia_agent_runner as runner

        expected, seen, original_wire = self.expected(), [], runner.wire
        def serialize(request):
            self.assertIsNot(request["expected_symbol_file_offsets"], expected)
            expected.clear()
            seen.append(dict(request["expected_symbol_file_offsets"]))
            return original_wire(request)

        with patch.object(runner, "wire", side_effect=serialize):
            result = run_native_batch(self.image, self.signatures,
                [{"function": name, "arguments": [5]} for name in self.signatures],
                timeout_ms=3000, warmup=1, repetitions=2, expected_symbol_file_offsets=expected)
        self.assertEqual(seen, [self.expected()])
        self.assertEqual(result["status"], "returned", result)
        self.assertEqual([row["values"] for row in result["report"]["observations"]], [[12], [104]])
        self.assertEqual(result["report"]["measured_calls"], 4)

    def test_none_omits_private_child_field_and_reference_cannot_take_offsets(self):
        from hepta import hia_agent_runner as runner

        seen, original_wire = [], runner.wire
        def serialize(request):
            self.assertNotIn("expected_symbol_file_offsets", request)
            seen.append(request["mode"])
            return original_wire(request)

        with patch.object(runner, "wire", side_effect=serialize):
            result = run_native_batch(self.image, self.signatures,
                [{"function": "answer", "arguments": [0]}], timeout_ms=3000,
                expected_symbol_file_offsets=None)
        self.assertEqual(seen, ["native"])
        self.assertEqual(result["status"], "returned", result)
        self.assertEqual(result["report"]["observations"][0]["values"], [7])
        with patch.object(runner.subprocess, "Popen", side_effect=AssertionError("reference binding started a child")):
            with self.assertRaisesRegex(ValueError, "cannot accompany reference"):
                run_native_batch(b"{}", {}, [], _mode="reference", expected_symbol_file_offsets={"answer": 0})

    def test_private_child_rejects_present_null_bad_names_and_reference_field(self):
        for expected in (None, {}, {**self.expected(), "answer": True},
                         {**self.expected(), "other": len(self.image)}):
            with self.subTest(expected=expected):
                result = self.child_request(expected=expected)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertEqual(result.stdout, "")
                self.assertIn("E_NATIVE_MAPPING", result.stderr)
        for expected in (None, {}):
            with self.subTest(reference=expected):
                result = self.child_request(mode="reference", expected=expected)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertEqual(result.stdout, "")

    def test_wrong_entry_in_real_child_cannot_write_the_owned_buffer(self):
        from hepta.hia_agent_buffers import PROFILE, buffer_observation

        signatures = {"mark": {"params": ["mutbuf"], "returns": ["u32"],
                               "abi": PROFILE, "max_buffer_bytes": 1}}
        cases = [{"function": "mark", "arguments": [{"bytes_hex": "00"}]}]
        positive = run_native_batch(self.image, signatures, cases, timeout_ms=3000,
            capture_buffers=True, expected_symbol_file_offsets={"mark": self.offsets["mark"]})
        self.assertEqual(positive["status"], "returned", positive)
        self.assertEqual(positive["captured_buffers"][0]["data"], b"I")
        rejected = run_native_batch(self.image, signatures, cases, timeout_ms=3000,
            capture_buffers=True, expected_symbol_file_offsets={"mark": self.offsets["answer"]})
        self.assertEqual(rejected["status"], "faulted", rejected)
        self.assertTrue(rejected["termination_confirmed"])
        self.assertIsNone(rejected["report"])
        self.assertEqual(rejected["captured_buffers"][0]["data"], b"\0")
        self.assertEqual(rejected["buffer_snapshots"][0]["buffers"],
                         [buffer_observation(0, "mutbuf", b"\0")])

    def test_parent_rejects_malformed_offsets_before_starting_a_child(self):
        from hepta import hia_agent_runner as runner

        with patch.object(runner.subprocess, "Popen", side_effect=AssertionError("invalid offset started a child")):
            for expected in ({}, {**self.expected(), "answer": 1.0},
                             {**self.expected(), "answer": False}, {**self.expected(), "extra": 0}):
                with self.subTest(expected=expected), self.assertRaises(NativeMappingRejected):
                    run_native_batch(self.image, self.signatures,
                        [{"function": "answer", "arguments": [0]}], expected_symbol_file_offsets=expected)


if __name__ == "__main__":
    unittest.main()
