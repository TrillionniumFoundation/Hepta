"""Independent Core VM, real AArch64 ABI, ELF loading and refusal controls."""
from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import ctypes
import json
import mmap
import os
from pathlib import Path
import platform
import resource
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from hepta.hia_aarch64_elf import inspect_direct_aarch64_elf, HIAProgramELFRejected
from hepta.hia_program import execute_program, verify_program
from hepta.hia_program_runtime import HIAProgramTrap
from hepta.hia_program_aarch64_native import (
    DirectAArch64Rejected, OPCODES, SCALARS, WIDTHS, emit_aarch64_executable,
)
from tests.test_hia_program import b, c, f, i, m, ret, jump, branch

ROOT = Path(__file__).resolve().parents[1]
NATIVE_LINUX = platform.system() == "Linux" and platform.machine().lower() in {"aarch64", "arm64"}
MASK = (1 << 64) - 1
RECORDS = []


def simple():
    return m(f("answer", [("x", "u64")], ["u64"], [], [
        b("entry", [("x", "u64")], [
            c("seven", "u64", 7), i("int.add.wrap", ["x", "seven"], [("y", "u64")])
        ], ret("y"))
    ]))


def scalar_program(op, typ, *, destination=None):
    params = [("a", typ)]
    if op not in {"int.neg.checked", "bit.not", "int.cast", "bool.not"}:
        params.append(("z", typ))
    output = destination or ("bool" if op.startswith("compare.") else typ)
    attrs = {"mode": "checked"} if op == "int.cast" else {}
    effects = ["trap"] if op.endswith(".checked") or op == "int.cast" else []
    return m(f("calculate", params, [output], effects, [
        b("entry", params, [i(op, [n for n, _ in params], [("r", output)], **attrs)], ret("r"))
    ]))


def samples(typ):
    bits = WIDTHS[typ]
    if typ.startswith("i"):
        return [-(1 << (bits - 1)), -2, -1, 0, 1, 2, (1 << (bits - 1)) - 1]
    return [0, 1, 2, (1 << (bits - 1)), (1 << bits) - 2, (1 << bits) - 1]


def _limits():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))


class DirectAArch64SourceTests(unittest.TestCase):
    def test_deterministic_core_bound_elf_and_closed_target(self):
        core = verify_program(simple())
        one = emit_aarch64_executable(core, entrypoint="answer", arguments=(35,))
        two = emit_aarch64_executable(verify_program(core.canonical_bytes), entrypoint="answer", arguments=(35,))
        self.assertEqual(one, two)
        self.assertEqual(one.sha256, sha256(one.elf_bytes).hexdigest())
        self.assertEqual(one.core_sha256, core.sha256)
        self.assertEqual(one.elf_bytes[one.text_offset:one.text_offset + len(one.text_bytes)], one.text_bytes)
        self.assertEqual(inspect_direct_aarch64_elf(one.elf_bytes, one.exports)["machine"], 183)
        with self.assertRaises(DirectAArch64Rejected):
            emit_aarch64_executable(core, entrypoint="answer", arguments=(35,), target="aarch64-apple-darwin")
        with self.assertRaises(ValueError):
            emit_aarch64_executable(replace(core, canonical_bytes=b"{}"), entrypoint="answer", arguments=(35,))
        for args in ((True,), (-1,), (1 << 64,), [35], ()):
            with self.subTest(arguments=args), self.assertRaises(DirectAArch64Rejected):
                emit_aarch64_executable(core, entrypoint="answer", arguments=args)

    def test_generation_has_no_llvm_assembler_linker_or_evaluator_fallback(self):
        script = r'''
import builtins, json, subprocess, sys
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if "llvm" in name.lower():
        raise AssertionError("LLVM import: " + name)
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
def forbidden(*args, **kwargs):
    raise AssertionError("external compilation/evaluation is forbidden")
subprocess.Popen = forbidden
from hepta.hia_program import verify_program
import hepta.hia_program_runtime as vm
vm.execute_program = forbidden
from hepta.hia_program_aarch64_native import emit_aarch64_executable
image = emit_aarch64_executable(verify_program(json.loads(sys.argv[1])),
                                entrypoint="answer", arguments=(35,))
assert image.elf_bytes[:4] == b"\x7fELF"
assert not any("llvm" in key.lower() for key in sys.modules)
print(image.sha256)
'''
        result = subprocess.run([sys.executable, "-B", "-c", script, json.dumps(simple())],
                                cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_whole_program_unsupported_resource_and_signature_refusal(self):
        from tests.test_hia_program import resource_program
        with self.assertRaisesRegex(DirectAArch64Rejected, "unreviewed opcode"):
            emit_aarch64_executable(verify_program(resource_program()), entrypoint="owned", arguments=(8, 1))
        doc = simple()
        doc["functions"].append(f("private_owner", [("owned", "buffer")], [], ["alloc"], [
            b("entry", [("owned", "buffer")], [i("owner.drop", ["owned"])], ret())]))
        doc["exports"] = ["answer"]
        with self.assertRaises(DirectAArch64Rejected):
            emit_aarch64_executable(verify_program(doc), entrypoint="answer", arguments=(35,))
        params = [("a" + str(n), "u64") for n in range(17)]
        doc = m(f("wide", params, ["u64"], [], [b("entry", params, [], ret("a0"))]))
        with self.assertRaisesRegex(DirectAArch64Rejected, "signature"):
            emit_aarch64_executable(verify_program(doc), entrypoint="wide", arguments=tuple(range(17)))

    def test_elf_boundary_rejects_wrong_isa_wx_entry_and_exports(self):
        image = emit_aarch64_executable(verify_program(simple()), entrypoint="answer", arguments=(35,))
        changed = bytearray(image.elf_bytes); struct.pack_into("<H", changed, 18, 62)
        with self.assertRaises(HIAProgramELFRejected):
            inspect_direct_aarch64_elf(bytes(changed), image.exports)
        changed = bytearray(image.elf_bytes); struct.pack_into("<I", changed, 124, 7)
        with self.assertRaises(HIAProgramELFRejected):
            inspect_direct_aarch64_elf(bytes(changed), image.exports)
        changed = bytearray(image.elf_bytes); struct.pack_into("<Q", changed, 24, 0)
        with self.assertRaises(HIAProgramELFRejected):
            inspect_direct_aarch64_elf(bytes(changed), image.exports)
        with self.assertRaises(HIAProgramELFRejected):
            inspect_direct_aarch64_elf(image.elf_bytes, ("missing",))

    def test_encoder_words_match_independent_aarch64_assembler(self):
        from hepta.hia_machine_aarch64 import Code, CONDITIONS
        clang = shutil.which("clang")
        if clang is None:
            self.skipTest("independent assembler control requires clang")
        code, assembly = Code(), []
        def put(text, method, *args, **kwargs):
            assembly.append(text); getattr(code, method)(*args, **kwargs)
        code.mov_imm(9, 0x123400000000abcd)
        assembly += ["movz x9, #0xabcd", "movk x9, #0x1234, lsl #48"]
        put("mov x10, x9", "mov", 10, 9)
        put("add sp, sp, #4096", "immediate", "add", 31, 31, 4096)
        put("sub x11, sp, #4095", "immediate", "sub", 11, 31, 4095)
        for op in ("add", "sub"):
            for flags in (False, True):
                put(op + ("s" if flags else "") + " x9, x10, x11",
                    "arithmetic", op, 9, 10, 11, flags=flags)
        for op, asm in (("and", "and"), ("or", "orr"), ("xor", "eor"), ("orn", "orn")):
            put(asm + " x9, x10, x11", "logical", op, 9, 10, 11)
        for op in ("mul", "smulh", "umulh"):
            put(op + " x9, x10, x11", "multiply", op, 9, 10, 11)
        put("sdiv x9, x10, x11", "divide", True, 9, 10, 11)
        put("udiv x9, x10, x11", "divide", False, 9, 10, 11)
        put("msub x9, x10, x11, x12", "msub", 9, 10, 11, 12)
        for op in ("lsl", "lsr", "asr"):
            put(op + " x9, x10, x11", "shift", op, 9, 10, 11)
        put("ubfm x9, x10, #0, #7", "bitfield", False, 9, 10, 0, 7)
        put("sbfm x9, x10, #63, #63", "bitfield", True, 9, 10, 63, 63)
        for condition in CONDITIONS:
            put("cset x9, " + condition, "cset", 9, condition)
            put("csel x9, x10, x11, " + condition, "csel", 9, 10, 11, condition)
        put("ldr x9, [sp, #32760]", "memory", True, 9, 31, 32760)
        put("str x10, [x29, #16]", "memory", False, 10, 29, 16)
        code.label(".Lback"); assembly += [".Lback:"]
        code.conditional("eq", ".Ldone"); assembly += ["b.ne .Lskip", "b .Ldone", ".Lskip:"]
        code.branch(".Lback", link=True); assembly += ["bl .Lback"]
        code.label(".Ldone"); assembly += [".Ldone:"]
        put("svc #0", "svc"); put("brk #0", "brk"); put("ret", "ret")
        with tempfile.TemporaryDirectory(prefix="hia-aarch64-oracle-") as folder:
            source, obj = Path(folder) / "control.S", Path(folder) / "control.o"
            source.write_text(".text\n" + "\n".join(assembly) + "\n")
            result = subprocess.run([clang, "-target", "aarch64-unknown-linux-gnu",
                                     "-x", "assembler", "-c", str(source), "-o", str(obj)],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = obj.read_bytes()
            shoff = struct.unpack_from("<Q", data, 40)[0]
            count, index = struct.unpack_from("<HH", data, 60)
            start, size = struct.unpack_from("<QQ", data, shoff + 64 * index + 24)
            names = data[start:start + size]
            observed = None
            for index in range(count):
                header = shoff + 64 * index
                name = struct.unpack_from("<I", data, header)[0]
                if names[name:].split(b"\0", 1)[0] == b".text":
                    start, size = struct.unpack_from("<QQ", data, header + 24)
                    observed = data[start:start + size]
            self.assertEqual(code.finalize(), observed)


class _LoadedText:
    def __init__(self, image):
        raw = image.elf_bytes[image.text_offset:image.text_offset + len(image.text_bytes)]
        assert raw == image.text_bytes
        self.length = (len(raw) + mmap.PAGESIZE - 1) // mmap.PAGESIZE * mmap.PAGESIZE
        self.mapping = mmap.mmap(-1, self.length, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS,
                                 prot=mmap.PROT_READ | mmap.PROT_WRITE)
        self.mapping[:len(raw)] = raw
        self.address = ctypes.addressof(ctypes.c_char.from_buffer(self.mapping))
        libc = ctypes.CDLL(None, use_errno=True)
        libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
        libc.mprotect.restype = ctypes.c_int
        assert libc.mprotect(self.address, self.length, 5) == 0, ctypes.get_errno()
        clear = getattr(ctypes.CDLL("libgcc_s.so.1"), "__clear_cache")
        clear.argtypes = [ctypes.c_void_p, ctypes.c_void_p]; clear.restype = None
        clear(self.address, self.address + len(raw))
        assert ctypes.string_at(self.address, len(raw)) == raw
        rows = Path("/proc/self/maps").read_text().splitlines()
        row = next(x for x in rows if int(x.split("-")[0], 16) <= self.address <
                   int(x.split()[0].split("-")[1], 16))
        assert row.split()[1][:3] == "r-x", row
        self.image = image
        self.loaded_sha256 = sha256(ctypes.string_at(self.address, len(raw))).hexdigest()

    def call(self, name, arguments):
        offset = next(r[1] for r in self.image.symbols if r[0] == name and r[3])
        fn = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_uint64] * len(arguments)))(self.address + offset)
        return fn(*[(int(v) & MASK) for v in arguments])

    def close(self):
        self.mapping.close()


@unittest.skipUnless(NATIVE_LINUX, "native AArch64 Linux is required; no emulator fallback")
class DirectAArch64LinuxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Path("/proc/self/exe").open("rb") as stream:
            binary = stream.read(64)
        assert binary[:4] == b"\x7fELF" and struct.unpack_from("<H", binary, 18)[0] == 183
        root = os.environ.get("HEPTA_HIA_DIRECT_AARCH64_EVIDENCE")
        cls.temporary = None
        if root:
            cls.root = Path(root)
            cls.root.mkdir(parents=True, exist_ok=True)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-aarch64-native-")
            cls.root = Path(cls.temporary.name)
        (cls.root / "images").mkdir()
        (cls.root / "core").mkdir()

    @classmethod
    def tearDownClass(cls):
        (cls.root / "cases.json").write_text(json.dumps(RECORDS, sort_keys=True, indent=2) + "\n")
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def retain(self, core, image):
        path = self.root / "images" / (image.sha256 + ".elf")
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(image.elf_bytes)
            path.chmod(0o500)
        self.assertEqual(path.read_bytes(), image.elf_bytes)
        source = self.root / "core" / (core.sha256 + ".json")
        if not source.exists():
            source.write_bytes(core.canonical_bytes)
        self.assertEqual(source.read_bytes(), core.canonical_bytes)
        return path

    def run_elf(self, core, name, arguments, expected=None, trapped=False):
        image = emit_aarch64_executable(core, entrypoint=name, arguments=tuple(arguments))
        path = self.retain(core, image)
        result = subprocess.run([str(path)], capture_output=True, env={"PATH": ""},
                                timeout=3, preexec_fn=_limits)
        if trapped:
            self.assertEqual(result.returncode, -signal.SIGABRT, (name, arguments, result.stderr))
            self.assertEqual(result.stdout, b"")
        else:
            self.assertEqual(result.returncode, 0, (name, arguments, result.stderr))
            self.assertEqual(result.stdout, struct.pack("<Q", int(expected or 0) & MASK))
        self.assertEqual(result.stderr, b"")
        RECORDS.append({"kind": "kernel-elf", "core_sha256": core.sha256,
                        "elf_sha256": image.sha256, "entrypoint": name,
                        "arguments": list(arguments), "expected": expected,
                        "trapped": trapped, "returncode": result.returncode,
                        "stdout_hex": result.stdout.hex()})
        return image

    def compare_cases(self, document, cases, name="calculate"):
        core = verify_program(document)
        image = emit_aarch64_executable(core, entrypoint=name, arguments=tuple(cases[0]))
        self.retain(core, image)
        loaded = _LoadedText(image)
        successful = []
        try:
            for args in cases:
                try:
                    expected_values = execute_program(core, name, args)["values"]
                except HIAProgramTrap:
                    self.run_elf(core, name, args, trapped=True)
                    continue
                expected = expected_values[0] if expected_values else 0
                observed = loaded.call(name, args)
                self.assertEqual(observed, int(expected or 0) & MASK, (name, args))
                successful.append((args, expected))
                RECORDS.append({"kind": "native-abi", "core_sha256": core.sha256,
                                "elf_sha256": image.sha256, "entrypoint": name,
                                "arguments": list(args), "expected": expected,
                                "observed_word": observed, "loaded_text_sha256": loaded.loaded_sha256})
        finally:
            loaded.close()
        # Every distinct operation/signature also runs through the real kernel
        # ELF loader, with its full 64-bit output rather than an 8-bit exit code.
        for args, expected in successful[:1] + successful[-1:]:
            self.run_elf(core, name, args, expected)

    def test_integer_operations_every_width_against_independent_vm(self):
        binary = ("int.add.checked", "int.sub.checked", "int.mul.checked",
                  "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
                  "int.div.checked", "int.rem.checked", "bit.and", "bit.or", "bit.xor",
                  "compare.eq", "compare.ne", "compare.lt", "compare.le", "compare.gt", "compare.ge")
        for typ in WIDTHS:
            values = samples(typ)
            for op in binary:
                with self.subTest(type=typ, op=op):
                    self.compare_cases(scalar_program(op, typ), [(a, z) for a in values for z in values])
            for op in ("int.neg.checked", "bit.not"):
                with self.subTest(type=typ, op=op):
                    self.compare_cases(scalar_program(op, typ), [(a,) for a in values])
            for op in ("int.shl.checked", "int.shr.checked"):
                with self.subTest(type=typ, op=op):
                    counts = [0, 1, WIDTHS[typ] - 1, WIDTHS[typ], 64, max(values)]
                    if typ.startswith("i"):
                        counts += [-1, min(values)]
                    self.compare_cases(scalar_program(op, typ),
                                       [(a, z) for a in values for z in counts])
            for destination in ("i8", "u8", "i64", "u64"):
                with self.subTest(type=typ, cast=destination):
                    self.compare_cases(scalar_program("int.cast", typ, destination=destination),
                                       [(a,) for a in values])

    def test_boolean_select_tuples_calls_and_parallel_backedges(self):
        from tests.test_hia_program_native import scalar_document
        document = scalar_document()
        by_name = {fn["name"]: fn for fn in document["functions"]}
        cases = {"sum_to": [(0,), (1,), (16,), (128,)],
                 "invoke_sum": [(0,), (2,), (32,)],
                 "scalar_mix": [(12, 3, True), (-8, 7, False), (0, -1, True)],
                 "tuple_call": [(8, 23), (0, MASK), (MASK, 0)],
                 "bool_gate": [(a, z) for a in (False, True) for z in (False, True)],
                 "edge_swap": [(1, 2, n) for n in range(12)]}
        for name, arguments in cases.items():
            needed, pending = {name}, [name]
            while pending:
                current = pending.pop()
                for block in by_name[current]["blocks"]:
                    for op in block["ops"]:
                        if op["op"] == "call" and op["attrs"]["function"] not in needed:
                            needed.add(op["attrs"]["function"]); pending.append(op["attrs"]["function"])
            doc = {"schema": "hepta.hia.program.v9", "module": "direct_arm_scalar",
                   "functions": [by_name[n] for n in sorted(needed)], "exports": [name]}
            with self.subTest(function=name):
                self.compare_cases(doc, arguments, name)

    def test_linux_aapcs64_sixteen_arguments_and_dirty_incoming_bits(self):
        types = ["i8", "u8", "i16", "u16", "i32", "u32", "i64", "u64"] * 2
        params = [("a" + str(n), typ) for n, typ in enumerate(types)]
        ops = [c("total0", "u64", 0)]
        for n, (name, typ) in enumerate(params):
            ops += [i("int.cast", [name], [("w" + str(n), "u64")], mode="wrap"),
                    i("int.add.wrap", ["total" + str(n), "w" + str(n)], [("total" + str(n + 1), "u64")])]
        doc = m(f("wide", params, ["u64"], [], [b("entry", params, ops, ret("total16"))]))
        cases = [tuple(1 for _ in types), tuple(-1 if t.startswith("i") else 255 for t in types)]
        self.compare_cases(doc, cases, "wide")
        core = verify_program(doc)
        image = emit_aarch64_executable(core, entrypoint="wide", arguments=cases[0])
        loaded = _LoadedText(image)
        try:
            raw = tuple(((1 << 64) - 256 + 1) if WIDTHS[t] == 8 else 1 for t in types)
            self.assertEqual(loaded.call("wide", raw), 16)
        finally:
            loaded.close()

    def test_same_hia_assembly_and_bounded_recursive_calls(self):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        legacy_core = verify_program(simple())
        self.run_elf(legacy_core, "answer", (35,), 42)
        self.run_elf(legacy_core, "answer", (MASK,), 6)
        for version in (6, 7, 8, 9):
            doc = simple(); doc["schema"] = "hepta.hia.program.v" + str(version)
            source = render_assembly(doc)
            core = assemble_program(source)
            self.assertEqual(core.canonical_bytes, verify_program(doc).canonical_bytes)
            self.run_elf(core, "answer", (35,), 42)
            self.run_elf(core, "answer", (MASK,), 6)
        fn = f("factorial", [("n", "u64")], ["u64"], [], [
            b("entry", [("n", "u64")], [c("zero", "u64", 0), c("one", "u64", 1),
              i("compare.eq", ["n", "zero"], [("done", "bool")])],
              branch("done", ("exit", "one"), ("body", "n"))),
            b("exit", [("result", "u64")], [], ret("result")),
            b("body", [("value", "u64")], [c("delta", "u64", 1),
              i("int.sub.wrap", ["value", "delta"], [("previous", "u64")]),
              i("call", ["previous"], [("nested", "u64")], function="factorial"),
              i("int.mul.wrap", ["value", "nested"], [("result2", "u64")])], ret("result2")),
        ])
        self.compare_cases(m(fn), [(n,) for n in range(15)], "factorial")
        trap = m(f("explicit", [], [], ["trap"], [b("entry", [], [], {"op":"trap", "code":"user"})]))
        core = verify_program(trap)
        with self.assertRaises(HIAProgramTrap):
            execute_program(core, "explicit", [])
        self.run_elf(core, "explicit", (), trapped=True)
        empty = m(f("no_value", [], ["unit"], [], [b("entry", [], [c("u", "unit", None)], ret("u"))]))
        self.compare_cases(empty, [()], "no_value")

    def test_actual_kernel_loaded_segments_read_back_before_entry(self):
        core = verify_program(simple())
        image = emit_aarch64_executable(core, entrypoint="answer", arguments=(35,))
        path = self.retain(core, image)
        libc = ctypes.CDLL(None, use_errno=True)
        libc.ptrace.argtypes = [ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p]
        libc.ptrace.restype = ctypes.c_long
        def traced_child():
            _limits()
            if libc.ptrace(0, 0, None, None) != 0:  # PTRACE_TRACEME before exec
                os._exit(125)
        process = subprocess.Popen([str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   env={"PATH": ""}, preexec_fn=traced_child)
        segments = []
        try:
            deadline = time.monotonic() + 3
            status = None
            while time.monotonic() < deadline:
                pid, observed = os.waitpid(process.pid, os.WUNTRACED | os.WNOHANG)
                if pid:
                    status = observed; break
                time.sleep(0.005)
            self.assertIsNotNone(status, "kernel exec stop did not arrive")
            self.assertTrue(os.WIFSTOPPED(status), status)
            self.assertEqual(os.WSTOPSIG(status), signal.SIGTRAP)
            maps = Path("/proc/" + str(process.pid) + "/maps").read_text()
            descriptor = os.open("/proc/" + str(process.pid) + "/mem", os.O_RDONLY)
            try:
                for index in range(3):
                    kind, flags, offset, address, _, filebytes, _, _ = struct.unpack_from(
                        "<IIQQQQQQ", image.elf_bytes, 64 + 56 * index)
                    if kind != 1:
                        continue
                    observed = os.pread(descriptor, filebytes, address)
                    expected = image.elf_bytes[offset:offset + filebytes]
                    self.assertEqual(observed, expected)
                    row = next(r for r in maps.splitlines() if int(r.split("-")[0],16) <= address <
                               int(r.split()[0].split("-")[1],16))
                    self.assertEqual(row.split()[1][:3], "r-x" if flags & 1 else "r--")
                    self.assertEqual(int(row.split()[4]), path.stat().st_ino)
                    segments.append({"address": address, "bytes": filebytes, "flags": flags,
                                     "sha256": sha256(observed).hexdigest()})
            finally:
                os.close(descriptor)
            self.assertEqual(libc.ptrace(7, process.pid, None, None), 0)  # PTRACE_CONT
            stdout, stderr = process.communicate(timeout=3)
            self.assertEqual((process.returncode, stdout, stderr), (0, struct.pack("<Q", 42), b""))
        finally:
            if process.poll() is None:
                process.kill(); process.communicate(timeout=3)
        RECORDS.append({"kind": "kernel-loaded-segments", "elf_sha256": image.sha256,
                        "core_sha256": core.sha256, "segments": segments,
                        "readback_before_entry": True, "entry_result": 42})


if __name__ == "__main__":
    unittest.main()
