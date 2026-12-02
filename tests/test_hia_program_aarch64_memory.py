"""Direct owned-memory AArch64 controls using the shipping three-module SHA.

Emission checks run on any host. The native class requires actual AArch64 Linux
and never falls back to QEMU, LLVM code generation, an assembler or a linker.
Every target child retains the scalar lane's 2 s CPU, 256 MiB and 3 s wall bound.
"""
from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import ctypes
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time
import unittest

from hepta.hia_program import execute_program, verify_program
from hepta.hia_program_runtime import HIAProgramTrap
from hepta.hia_program_aarch64_native import DirectAArch64Rejected, emit_aarch64_executable
from hepta.hia_program_aarch64_memory import PROFILE, emit_aarch64_memory_executable
from hepta.hia_aarch64_elf import inspect_direct_aarch64_elf
from tests.test_hia_program import b, c, f, i, m, ret, jump, branch
from tests.test_hia_program_aarch64_native import _limits, simple
from tests.test_hia_core_workspace_pipeline import sha256_project
from tools.hia_word_memory_cases import owned_program, expected as expected_word

ROOT = Path(__file__).resolve().parents[1]
NATIVE_LINUX = platform.system() == "Linux" and platform.machine().lower() in {"aarch64", "arm64"}
MASK = (1 << 64) - 1
RECORDS = []
SHA_REQUESTS = tuple({"id": "sha-" + str(n), "byte": (19 * n + 97) & 255, "size": n}
                     for n in (0, 3, 55, 56, 64, 119, 120, 127, 128, 129, 1024))
BULK_NAMES = ("fill", "fill_range", "copy", "copy_range", "move_within", "swap", "store")


def bulk_program():
    """Initialize with byte stores; check each operation against bytearray."""
    functions = []
    arguments = [(n, "usize") for n in ("n", "dst", "src", "count", "probe")] + [("value", "u8")]
    fields = [("owner", "buffer"), ("view", "mutbuf"),
              ("other", "buffer"), ("second", "mutbuf")] + arguments + [("index", "usize")]
    def named(prefix):
        return [(prefix + name, typ) for name, typ in fields]
    for name in BULK_NAMES:
        entry = b("entry", arguments, [
            i("buffer.new", ["n"], [("owner", "buffer")]),
            i("borrow.mut", ["owner"], [("view", "mutbuf")]),
            i("buffer.new", ["n"], [("other", "buffer")]),
            i("borrow.mut", ["other"], [("second", "mutbuf")]),
            c("zero", "usize", 0),
        ], jump("check", "owner", "view", "other", "second",
                *[n for n, _ in arguments], "zero"))
        check = b("check", named("c"), [
            i("compare.lt", ["cindex", "cn"], [("more", "bool")]),
        ], branch("more", ("fill", *[n for n, _ in named("c")]),
                            ("operate", *[n for n, _ in named("c")])))
        fill = b("fill", named("f"), [
            i("int.cast", ["findex"], [("index_byte", "u8")], mode="wrap"),
            i("int.add.wrap", ["index_byte", "fvalue"], [("initial", "u8")]),
            c("other_base", "u8", 67),
            i("int.add.wrap", ["index_byte", "other_base"], [("other_initial", "u8")]),
            i("buffer.store", ["fview", "findex", "initial"]),
            i("buffer.store", ["fsecond", "findex", "other_initial"]),
            c("one", "usize", 1),
            i("int.add.wrap", ["findex", "one"], [("next", "usize")]),
        ], jump("check", *[n for n, _ in named("f")[:-1]], "next"))
        args = {
            "fill": ["oview", "ovalue"],
            "fill_range": ["oview", "odst", "ocount", "ovalue"],
            "copy": ["oview", "other_read", "ocount"],
            "copy_range": ["oview", "other_read", "odst", "osrc", "ocount"],
            "move_within": ["oview", "odst", "osrc", "ocount"],
            "swap": ["oview", "odst", "osrc"],
            "store": ["oview", "odst", "ovalue"],
        }[name]
        operate = b("operate", named("o"), [
            i("loan.end", ["osecond"]),
            i("borrow.read", ["oother"], [("other_read", "readbuf")]),
            i("buffer." + name, args),
            i("loan.end", ["other_read"]), i("owner.drop", ["oother"]),
            c("empty_size", "usize", 0),
            i("compare.eq", ["on", "empty_size"], [("empty", "bool")]),
        ], branch("empty", ("empty", "oowner", "oview"),
                            ("probe", "oowner", "oview", "oprobe")))
        empty = b("empty", [("eo", "buffer"), ("ev", "mutbuf")], [
            i("loan.end", ["ev"]), i("owner.drop", ["eo"]), c("empty_result", "u64", 0),
        ], ret("empty_result"))
        probe = b("probe", [("po", "buffer"), ("pv", "mutbuf"), ("at", "usize")], [
            i("buffer.load", ["pv", "at"], [("byte", "u8")]),
            i("int.cast", ["byte"], [("result", "u64")], mode="wrap"),
            i("loan.end", ["pv"]), i("owner.drop", ["po"]),
        ], ret("result"))
        functions.append(f(name, arguments, ["u64"], ["alloc", "read", "write", "trap"],
                           [entry, check, fill, operate, empty, probe]))
    doc = m(*functions); doc["schema"] = "hepta.hia.program.v9"
    return doc


def bulk_expected(name, args):
    n, dst, src, count, probe, value = args
    data = bytearray((j + value) & 255 for j in range(n))
    other = bytes((j + 67) & 255 for j in range(n))
    def span(offset, size):
        return offset <= n and size <= n - offset
    if name == "fill":
        data[:] = bytes([value]) * n
    elif name == "fill_range":
        if not span(dst, count): return None
        data[dst:dst + count] = bytes([value]) * count
    elif name == "copy":
        if count > n: return None
        data[:count] = other[:count]
    elif name == "copy_range":
        if not span(dst, count) or not span(src, count): return None
        data[dst:dst + count] = other[src:src + count]
    elif name == "move_within":
        if not span(dst, count) or not span(src, count): return None
        data[dst:dst + count] = data[src:src + count]
    elif name == "swap":
        if dst >= n or src >= n: return None
        data[dst], data[src] = data[src], data[dst]
    elif name == "store":
        if dst >= n: return None
        data[dst] = value
    else:
        raise AssertionError(name)
    if not n: return 0
    return data[probe] if probe < n else None


BULK_CASES = (
    (0, 0, 0, 0, 0, 19), (1, 0, 0, 1, 0, 255),
    (17, 0, 0, 17, 0, 251), (17, 1, 0, 16, 1, 19),
    (17, 0, 1, 16, 0, 19), (17, 9, 1, 8, 16, 19),
    (17, 1, 9, 8, 8, 19), (17, 17, 17, 0, 16, 19),
    (17, 18, 17, 0, 0, 19), (17, MASK, 0, 1, 0, 19),
    (17, 0, MASK, 1, 0, 19), (17, 0, 0, MASK, 0, 19),
    (17, 0, 0, 1, 17, 19),
)


def allocation_program():
    params = [("n", "usize")]
    functions = []
    for name, optional in (("new", False), ("try_new", True)):
        ops = [i("buffer.try_new" if optional else "buffer.new", ["n"],
                 [("owner", "buffer"), ("ok", "bool")] if optional else [("owner", "buffer")]),
               i("borrow.read", ["owner"], [("view", "readbuf")]),
               i("buffer.len", ["view"], [("length", "usize")]),
               i("int.cast", ["length"], [("wide", "u64")], mode="wrap"),
               i("loan.end", ["view"]), i("owner.drop", ["owner"])]
        if optional:
            ops += [c("zero", "u64", 0), c("one", "u64", 1),
                    i("select", ["ok", "one", "zero"], [("flag", "u64")]),
                    i("int.add.wrap", ["wide", "flag"], [("answer", "u64")])]
        functions.append(f(name, params, ["u64"], ["alloc", "read", "trap"],
                           [b("entry", params, ops, ret("answer" if optional else "wide"))]))
    doc = m(*functions); doc["schema"] = "hepta.hia.program.v9"
    return doc


def owner_call_program():
    make = f("make", [("size", "usize"), ("byte", "u8")], ["buffer", "usize"],
             ["alloc", "write", "trap"], [
        b("entry", [("size", "usize"), ("byte", "u8")], [
            i("buffer.new", ["size"], [("owner", "buffer")]),
            i("borrow.mut", ["owner"], [("view", "mutbuf")]),
            i("buffer.fill", ["view", "byte"]), i("loan.end", ["view"]),
            i("owner.move", ["owner"], [("moved", "buffer")]),
        ], ret("moved", "size"))])
    fields = [("left", "buffer"), ("right", "buffer"), ("remaining", "usize")]
    cycle = f("cycle", fields, ["buffer", "buffer"], [], [
        b("entry", fields, [], jump("check", "left", "right", "remaining")),
        b("check", [("a", "buffer"), ("z", "buffer"), ("n", "usize")], [
            c("zero", "usize", 0), i("compare.eq", ["n", "zero"], [("done", "bool")]),
        ], branch("done", ("exit", "a", "z"), ("body", "a", "z", "n"))),
        b("body", [("ba", "buffer"), ("bz", "buffer"), ("bn", "usize")], [
            c("one", "usize", 1), i("int.sub.wrap", ["bn", "one"], [("previous", "usize")]),
        ], jump("check", "bz", "ba", "previous")),
        b("exit", [("ra", "buffer"), ("rz", "buffer")], [], ret("ra", "rz")),
    ])
    main = f("owners", [("times", "usize")], ["u64"], ["alloc", "read", "write", "trap"], [
        b("entry", [("times", "usize")], [
            c("three", "usize", 3), c("nine", "usize", 9), c("a", "u8", 17), c("z", "u8", 67),
            i("call", ["three", "a"], [("first", "buffer"), ("first_size", "usize")], function="make"),
            i("call", ["nine", "z"], [("second", "buffer"), ("second_size", "usize")], function="make"),
            i("call", ["first", "second", "times"], [("left", "buffer"), ("right", "buffer")], function="cycle"),
            i("borrow.read", ["left"], [("view", "readbuf")]),
            i("buffer.len", ["view"], [("length", "usize")]),
            c("zero", "usize", 0), i("buffer.load", ["view", "zero"], [("byte", "u8")]),
            i("int.cast", ["length"], [("wide_size", "u64")], mode="wrap"),
            i("int.cast", ["byte"], [("wide_byte", "u64")], mode="wrap"),
            c("shift", "u64", 8), i("int.shl.checked", ["wide_size", "shift"], [("high", "u64")]),
            i("bit.or", ["high", "wide_byte"], [("answer", "u64")]),
            i("loan.end", ["view"]), i("owner.drop", ["left"]), i("owner.drop", ["right"]),
        ], ret("answer"))])
    doc = m(main, make, cycle); doc.update(schema="hepta.hia.program.v9", exports=["owners"])
    return doc


def sha_owned_mapping_trace(text):
    """Read successful SHA allocation custody, including strace column padding."""
    allocations = re.findall(r"^mmap\(NULL, (\d+), PROT_READ\|PROT_WRITE, MAP_PRIVATE\|MAP_ANONYMOUS, -1, 0\)[ \t]+= (0x[0-9a-f]+)$", text, re.M)
    frees = re.findall(r"^munmap\((0x[0-9a-f]+), (\d+)\)[ \t]+= 0$", text, re.M)
    # Every observed mapping operation must have the reviewed successful form.
    # An unparsed failure/extra mapping must not disappear from the receipt.
    if (len(allocations) != len(re.findall(r"^mmap\(", text, re.M))
            or len(frees) != len(re.findall(r"^munmap\(", text, re.M))):
        raise ValueError("unrecognized or unsuccessful owned mapping operation")
    allocated = sorted((address, int(size)) for size, address in allocations)
    released = sorted((address, int(size)) for address, size in frees)
    if allocated != released:
        raise ValueError("actual owned mappings and releases differ")
    if sorted(size for _, size in allocated) != [3, 32, 1088] or len({address for address, _ in allocated}) != 3:
        raise ValueError("shipping SHA mapping inventory differs")
    return allocated, released


def assert_resources(test, result):
    for name in ("live_owners", "live_bytes", "live_local_loans"):
        test.assertEqual(result["resources"][name], 0, (name, result))


class DirectAArch64MemorySourceTests(unittest.TestCase):
    def test_same_three_module_sha_core_and_deterministic_direct_elf(self):
        for word in (False, True):
            workspace, core = sha256_project(word_memory=word)
            self.assertEqual([len(row["core"]["functions"]) for row in workspace["modules"]], [1, 1, 4])
            args = (97, 3, 0)
            result = execute_program(core, "digest", args, max_steps=3_000_000)
            self.assertEqual(result["result"], int.from_bytes(sha256(b"aaa").digest()[:8], "little"))
            assert_resources(self, result)
            one = emit_aarch64_memory_executable(core, entrypoint="digest", arguments=args)
            two = emit_aarch64_memory_executable(verify_program(core.canonical_bytes),
                                                 entrypoint="digest", arguments=args)
            self.assertEqual(one, two)
            self.assertEqual(one.profile, PROFILE)
            self.assertEqual(one.core_sha256, core.sha256)
            self.assertEqual(inspect_direct_aarch64_elf(one.elf_bytes, one.exports)["machine"], 183)
            self.assertEqual(one.elf_bytes[one.text_offset:one.text_offset + len(one.text_bytes)], one.text_bytes)
            self.assertLessEqual(max(size for _, size in one.function_frames), 32752)
            with self.assertRaises(DirectAArch64Rejected):
                emit_aarch64_executable(core, entrypoint="digest", arguments=args)

    def test_byte_encodings_match_independent_assembler_and_invalid_fields_refuse(self):
        from hepta.hia_machine_aarch64 import AArch64EncodingError
        from hepta.hia_machine_aarch64_memory import Code
        clang = shutil.which("clang")
        self.assertIsNotNone(clang, "the independent AArch64 assembler control is required")
        code, assembly = Code(), [".text"]
        for load in (False, True):
            for rt in (0, 9, 12, 14, 30, 31):
                for rn in (0, 9, 10, 29, 31):
                    for offset in (0, 7, 4095):
                        code.byte(load, rt, rn, offset)
                        assembly.append(("ldrb" if load else "strb") + " " +
                            ("wzr" if rt == 31 else "w" + str(rt)) + ", [" +
                            ("sp" if rn == 31 else "x" + str(rn)) + ", #" + str(offset) + "]")
        with tempfile.TemporaryDirectory(prefix="hia-arm-owned-encoder-") as folder:
            source, obj = Path(folder) / "control.S", Path(folder) / "control.o"
            source.write_text("\n".join(assembly) + "\n")
            result = subprocess.run([clang, "-target", "aarch64-unknown-linux-gnu",
                                     "-x", "assembler", "-c", str(source), "-o", str(obj)],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = obj.read_bytes()
            shoff = struct.unpack_from("<Q", data, 40)[0]
            count, index = struct.unpack_from("<HH", data, 60)
            start, size = struct.unpack_from("<QQ", data, shoff + 64 * index + 24)
            names, observed = data[start:start + size], None
            for index in range(count):
                header = shoff + 64 * index
                name = struct.unpack_from("<I", data, header)[0]
                if names[name:].split(b"\0", 1)[0] == b".text":
                    start, size = struct.unpack_from("<QQ", data, header + 24)
                    observed = data[start:start + size]
            self.assertEqual(code.finalize(), observed)
        for args in ((1, 0, 0, 0), (True, True, 0, 0), (False, 0, 32, 0),
                     (False, -1, 0, 0), (True, 0, 0, True), (True, 0, 0, -1), (False, 0, 0, 4096)):
            with self.subTest(args=args), self.assertRaises(AArch64EncodingError):
                Code().byte(*args)

    def test_whole_core_target_identity_resource_and_public_boundary_refusals(self):
        core = verify_program(simple())
        for target in ("aarch64-apple-darwin", "aarch64-linux-android", "x86_64-unknown-linux-gnu"):
            with self.assertRaises(DirectAArch64Rejected):
                emit_aarch64_memory_executable(core, entrypoint="answer", arguments=(1,), target=target)
        with self.assertRaises(ValueError):
            emit_aarch64_memory_executable(replace(core, canonical_bytes=b"{}"),
                                            entrypoint="answer", arguments=(1,))
        for args in ((True,), (-1,), (1 << 64,), [1], ()):
            with self.assertRaises(DirectAArch64Rejected):
                emit_aarch64_memory_executable(core, entrypoint="answer", arguments=args)
        private = simple(); private["schema"] = "hepta.hia.program.v9"; private["exports"] = ["answer"]
        private["functions"].append(f("unsupported_chain", [], ["chain"], [], [
            b("entry", [], [i("chain.empty", [], [("chain", "chain")])], ret("chain"))]))
        with self.assertRaisesRegex(DirectAArch64Rejected, "type|opcode"):
            emit_aarch64_memory_executable(verify_program(private), entrypoint="answer", arguments=(1,))
        foreign = simple(); foreign["schema"] = "hepta.hia.program.v9"; foreign["exports"] = ["answer", "foreign"]
        foreign["functions"].append(f("foreign", [("view", "readbuf")], [], [],
                                     [b("entry", [("view", "readbuf")], [], ret())]))
        with self.assertRaisesRegex(ValueError, "public exports cannot carry resource descriptors"):
            emit_aarch64_memory_executable(verify_program(foreign), entrypoint="answer", arguments=(1,))

    def test_same_shipping_sha_generation_disables_host_codegen_and_evaluation(self):
        child = r'''
import builtins,json,subprocess,sys
old = builtins.__import__
def guarded(name,*args,**kwargs):
    if "llvm" in name.lower(): raise AssertionError("LLVM import")
    return old(name,*args,**kwargs)
builtins.__import__ = guarded
def forbidden(*args,**kwargs): raise AssertionError("external compilation or VM used for target emission")
subprocess.Popen = forbidden
from hepta.hia_program import verify_program
import hepta.hia_program_runtime as vm
vm.execute_program = forbidden
from hepta.hia_program_aarch64_memory import emit_aarch64_memory_executable
core = verify_program(sys.stdin.buffer.read())
image = emit_aarch64_memory_executable(core,entrypoint="digest",arguments=(97,3,0))
assert image.elf_bytes[:4] == b"\x7fELF"
assert not any("llvm" in name.lower() for name in sys.modules)
print(image.sha256)
'''
        for word in (False, True):
            _, core = sha256_project(word_memory=word)
            result = subprocess.run([sys.executable, "-B", "-c", child], input=core.canonical_bytes,
                                    cwd=ROOT, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_independent_resource_fixtures_before_native_execution(self):
        core = verify_program(bulk_program())
        for name in BULK_NAMES:
            for args in BULK_CASES:
                expected = bulk_expected(name, args)
                with self.subTest(function=name, args=args):
                    if expected is None:
                        with self.assertRaises(HIAProgramTrap):
                            execute_program(core, name, args)
                    else:
                        observed = execute_program(core, name, args)
                        self.assertEqual(observed["result"], expected)
                        assert_resources(self, observed)
        core = verify_program(owner_call_program())
        for times in (0, 1, 2, 7, 32):
            result = execute_program(core, "owners", [times])
            self.assertEqual(result["result"], (9 << 8 | 67) if times % 2 else (3 << 8 | 17))
            assert_resources(self, result)
        core = verify_program(allocation_program())
        for n in (0, 1, 4097):
            for name in ("new", "try_new"):
                result = execute_program(core, name, [n])
                self.assertEqual(result["result"], n + (name == "try_new"))
                assert_resources(self, result)
        result = execute_program(core, "try_new", [512 << 20],
                                 max_heap_bytes=1 << 30, allocation_fail_at=1)
        self.assertEqual(result["result"], 0)
        assert_resources(self, result)
        # Actual run 46930564867, artifact 15634002288, sha-v8.strace.
        # The original failure was formatting: strace aligns short munmap calls.
        trace = (
            "mmap(NULL, 3, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0) = 0xffd966dd6000\n"
            "mmap(NULL, 32, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0) = 0xffd966dd5000\n"
            "mmap(NULL, 1088, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0) = 0xffd966dd4000\n"
            "munmap(0xffd966dd6000, 3)               = 0\n"
            "munmap(0xffd966dd5000, 32)              = 0\n"
            "munmap(0xffd966dd4000, 1088)            = 0\n"
        )
        allocated, released = sha_owned_mapping_trace(trace)
        self.assertEqual(allocated, released)
        self.assertEqual(sorted(size for _, size in allocated), [3, 32, 1088])
        for broken in (
            trace.replace("munmap(0xffd966dd6000, 3)               = 0\n", ""),
            trace.replace("munmap(0xffd966dd6000,", "munmap(0xffd966dd7000,"),
            trace.replace("MAP_PRIVATE", "MAP_SHARED", 1),
            trace.replace("munmap(0xffd966dd6000, 3)               = 0",
                          "munmap(0xffd966dd6000, 3)               = -1 EINVAL (Invalid argument)"),
            trace + "munmap(0xffd966dd6000, 3) = 0\n",
            trace + "mmap(NULL, 1, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0) = -1 ENOMEM (Cannot allocate memory)\n",
        ):
            with self.subTest(trace=broken), self.assertRaises(ValueError):
                sha_owned_mapping_trace(broken)


# This installed replay process uses only the stdlib and the platform's cache
# maintenance helper. It never imports checkout code, a Core evaluator or a
# compiler. Every loaded text byte is checked after RW -> RX, before calling it.
ABI_CHILD = r'''
import ctypes,hashlib,json,mmap,pathlib,sys
def check(ok,why):
    if not ok: raise ValueError(why)
root=pathlib.Path(sys.argv[1]);selection=json.loads((root/"active.json").read_bytes())
meta_raw=(root/selection["metadata"]).read_bytes()
check(hashlib.sha256(meta_raw).hexdigest()==selection["metadata_sha256"],"metadata identity differs")
meta=json.loads(meta_raw);raw=(root/meta["image"]).read_bytes()
check(hashlib.sha256(raw).hexdigest()==meta["image_sha256"],"installed image identity differs")
check(raw[:4]==b"\x7fELF" and int.from_bytes(raw[18:20],"little")==183,"wrong ISA")
text=raw[meta["text_offset"]:meta["text_offset"]+meta["text_bytes"]]
check(len(text)==meta["text_bytes"] and hashlib.sha256(text).hexdigest()==meta["text_sha256"],"text binding")
check(type(meta["digest_offset"]) is int and 0<=meta["digest_offset"]<len(text) and meta["digest_offset"]%4==0,"entry range")
size=(len(text)+mmap.PAGESIZE-1)//mmap.PAGESIZE*mmap.PAGESIZE
mapped=mmap.mmap(-1,size,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,prot=mmap.PROT_READ|mmap.PROT_WRITE)
mapped[:len(text)]=text
address=ctypes.addressof(ctypes.c_char.from_buffer(mapped))
libc=ctypes.CDLL(None,use_errno=True);libc.mprotect.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];libc.mprotect.restype=ctypes.c_int
check(libc.mprotect(address,size,5)==0,"RX protection")
clear=getattr(ctypes.CDLL("libgcc_s.so.1"),"__clear_cache");clear.argtypes=[ctypes.c_void_p,ctypes.c_void_p];clear.restype=None
clear(address,address+len(text))
check(ctypes.string_at(address,len(text))==text,"actual loaded text differs")
row=next(x for x in pathlib.Path("/proc/self/maps").read_text().splitlines() if int(x.split("-")[0],16)<=address<int(x.split()[0].split("-")[1],16))
check(row.split()[1][:3]=="r-x","loaded text is not RX")
entry=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64)(address+meta["digest_offset"])
results=[]
for request in json.loads((root/"requests.json").read_bytes()):
    digest=b"".join(entry(request["byte"],request["size"],n).to_bytes(8,"little") for n in range(4))
    results.append({"id":request["id"],"sha256":digest.hex()})
print(json.dumps({"version":meta["version"],"elf_sha256":meta["image_sha256"],"loaded_text_sha256":hashlib.sha256(ctypes.string_at(address,len(text))).hexdigest(),"loaded_permissions":row.split()[1],"results":results},sort_keys=True))
mapped.close()
'''


@unittest.skipUnless(NATIVE_LINUX, "native AArch64 Linux required; no emulator fallback")
class DirectAArch64MemoryLinuxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Path("/proc/self/exe").open("rb") as stream:
            executable = stream.read(64)
        assert executable[:4] == b"\x7fELF" and struct.unpack_from("<H", executable, 18)[0] == 183
        where = os.environ.get("HEPTA_HIA_DIRECT_AARCH64_MEMORY_EVIDENCE")
        cls.temporary = None
        if where:
            cls.root = Path(where); cls.root.mkdir(parents=True, exist_ok=True)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-arm-owned-native-")
            cls.root = Path(cls.temporary.name)
        (cls.root / "images").mkdir(); (cls.root / "core").mkdir()
        cls.sha = {v: sha256_project(word_memory=(v == 9)) for v in (8, 9)}
        for version, (workspace, core) in cls.sha.items():
            (cls.root / ("sha-workspace-v" + str(version) + ".json")).write_text(
                json.dumps(workspace, sort_keys=True, separators=(",", ":")) + "\n")

    @classmethod
    def tearDownClass(cls):
        (cls.root / "cases.json").write_text(json.dumps(RECORDS, sort_keys=True, indent=2) + "\n")
        if cls.temporary is not None: cls.temporary.cleanup()

    def retain(self, core, image):
        path = self.root / "images" / (image.sha256 + ".elf")
        if not path.exists(): path.write_bytes(image.elf_bytes); path.chmod(0o500)
        self.assertEqual(path.read_bytes(), image.elf_bytes)
        source = self.root / "core" / (core.sha256 + ".json")
        if not source.exists(): source.write_bytes(core.canonical_bytes)
        self.assertEqual(source.read_bytes(), core.canonical_bytes)
        return path

    def run_elf(self, core, name, arguments, expected=None, trapped=False, **context):
        image = emit_aarch64_memory_executable(core, entrypoint=name, arguments=tuple(arguments))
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
                        "stdout_hex": result.stdout.hex(), **context})
        return image, result.stdout

    def test_complete_shipping_SHA_kernel_outputs_v8_and_v9(self):
        for version, (workspace, core) in self.sha.items():
            for request in SHA_REQUESTS:
                expected = sha256(bytes([request["byte"]]) * request["size"]).digest()
                observed = b""
                for word in range(4):
                    _, part = self.run_elf(core, "digest", (request["byte"], request["size"], word),
                        int.from_bytes(expected[8 * word:8 * word + 8], "little"),
                        business="shipping-SHA256", version=version, request_id=request["id"])
                    observed += part
                self.assertEqual(observed, expected)
                RECORDS.append({"kind": "complete-sha256", "version": version, **request,
                                "core_sha256": core.sha256, "digest": observed.hex()})

    def test_word_memory_endian_unaligned_boundaries_and_traps(self):
        core = verify_program(owned_program())
        for mode in ("load", "store"):
            for order in ("le", "be"):
                name = mode + "_" + order
                for n, offset in ((17, 0), (17, 1), (17, 9), (17, 10), (17, 17), (17, MASK),
                                  (0, 0), (1, 0), (7, 0), (8, 0)):
                    probes = (0,) if mode == "load" else tuple(sorted({0, max(0, n - 1), min(1, max(0, n - 1))}))
                    for probe in probes:
                        args = (n, offset, 0xFEDCBA9876543210, probe)
                        expected = expected_word(mode, order, *args)
                        if expected is None:
                            with self.assertRaises(HIAProgramTrap): execute_program(core, name, args)
                            self.run_elf(core, name, args, trapped=True, domain="word-memory")
                        else:
                            result = execute_program(core, name, args)
                            self.assertEqual(result["result"], expected); assert_resources(self, result)
                            self.run_elf(core, name, args, expected, domain="word-memory")

    def test_bulk_bytes_overlap_zero_span_and_wraparound_bounds(self):
        core = verify_program(bulk_program())
        for name in BULK_NAMES:
            for args in BULK_CASES:
                expected = bulk_expected(name, args)
                self.run_elf(core, name, args, expected, trapped=(expected is None), domain="bulk-memory")

    def test_real_mmap_failure_empty_allocation_and_internal_owner_returns(self):
        core = verify_program(allocation_program())
        for n in (0, 1, 4097):
            for name in ("new", "try_new"):
                self.run_elf(core, name, (n,), n + (name == "try_new"), domain="allocation")
        # Under the retained 256 MiB RLIMIT_AS, a 512 MiB anonymous mapping
        # must fail in the real kernel. This is not a simulated allocator result.
        for n in (512 << 20, 1 << 63, MASK):
            self.run_elf(core, "try_new", (n,), 0, domain="allocation-failure")
            self.run_elf(core, "new", (n,), trapped=True, domain="allocation-failure")
        core = verify_program(owner_call_program())
        for times in (0, 1, 2, 7, 32):
            expected = (9 << 8 | 67) if times % 2 else (3 << 8 | 17)
            self.run_elf(core, "owners", (times,), expected, domain="multiword-owner-call")
        from tests.test_hia_program import joined_loan_program
        core = verify_program(joined_loan_program())
        for condition in (False, True):
            self.run_elf(core, "join", (condition,), 0, domain="joined-loan-zero-memory")

    def test_installed_fresh_process_replay_restart_v9_and_rollback(self):
        folder = self.root / "installed"; folder.mkdir()
        (folder / "requests.json").write_text(json.dumps(SHA_REQUESTS, sort_keys=True))
        selections = {}
        for version, (_, core) in self.sha.items():
            image = emit_aarch64_memory_executable(core, entrypoint="digest", arguments=(97, 3, 0))
            self.retain(core, image)
            filename = "sha-v" + str(version) + ".elf"
            (folder / filename).write_bytes(image.elf_bytes); (folder / filename).chmod(0o400)
            meta = {"image": filename, "image_sha256": image.sha256, "version": version,
                    "core_sha256": core.sha256, "text_offset": image.text_offset,
                    "text_bytes": len(image.text_bytes), "text_sha256": sha256(image.text_bytes).hexdigest(),
                    "digest_offset": next(row[1] for row in image.symbols if row[0] == "digest" and row[3])}
            raw = json.dumps(meta, sort_keys=True).encode()
            metadata = "sha-v" + str(version) + ".json"; (folder / metadata).write_bytes(raw)
            selections[version] = {"metadata": metadata, "metadata_sha256": sha256(raw).hexdigest()}
        expected = [{"id": r["id"], "sha256": sha256(bytes([r["byte"]]) * r["size"]).hexdigest()}
                    for r in SHA_REQUESTS]
        for ordinal, version in enumerate((8, 8, 9, 9, 8)):
            (folder / "active.json").write_text(json.dumps(selections[version], sort_keys=True))
            result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", ABI_CHILD, str(folder)],
                                    cwd=folder, capture_output=True, env={"PATH": ""},
                                    timeout=3, preexec_fn=_limits)
            (folder / ("replay-" + str(ordinal) + ".stdout")).write_bytes(result.stdout)
            (folder / ("replay-" + str(ordinal) + ".stderr")).write_bytes(result.stderr)
            self.assertEqual(result.returncode, 0, result.stderr)
            observed = json.loads(result.stdout)
            self.assertEqual(observed["version"], version); self.assertEqual(observed["results"], expected)
            self.assertTrue(observed["loaded_permissions"].startswith("r-x"))
            RECORDS.append({"kind": "installed-native-abi-replay", "ordinal": ordinal,
                            "pid_isolation": True, **observed})
        # Corrupt installed bytes, preserving the frozen selection and metadata.
        image_path = folder / "sha-v8.elf"; original = image_path.read_bytes(); image_path.chmod(0o600)
        altered = bytearray(original); altered[-1] ^= 1; image_path.write_bytes(altered)
        result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", ABI_CHILD, str(folder)],
                                cwd=folder, capture_output=True, env={"PATH": ""},
                                timeout=3, preexec_fn=_limits)
        self.assertNotEqual(result.returncode, 0); self.assertEqual(result.stdout, b"")
        self.assertIn(b"installed image identity differs", result.stderr)
        image_path.write_bytes(original); image_path.chmod(0o400)
        RECORDS.append({"kind": "installed-corrupt-image-refusal", "before_entry": True})

    def test_real_SHA_syscalls_pair_owned_mappings_without_host_payload(self):
        tracer = shutil.which("strace")
        self.assertIsNotNone(tracer, "native syscall evidence requires strace")
        for version, (_, core) in self.sha.items():
            args = (97, 3, 0)
            image = emit_aarch64_memory_executable(core, entrypoint="digest", arguments=args)
            path = self.retain(core, image); log = self.root / ("sha-v" + str(version) + ".strace")
            result = subprocess.run([tracer, "-qq", "-e", "trace=%process,mmap,munmap,openat",
                                     "-o", str(log), str(path)], capture_output=True,
                                    env={"PATH": ""}, timeout=3, preexec_fn=_limits)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, sha256(b"aaa").digest()[:8], b""))
            text = log.read_text()
            self.assertEqual(len(re.findall(r"^execve\(", text, re.M)), 1)
            self.assertNotRegex(text, r"\b(openat|clone|clone3|fork|vfork|execveat)\(")
            allocations, frees = sha_owned_mapping_trace(text)
            RECORDS.append({"kind": "actual-owned-map-custody", "version": version,
                            "core_sha256": core.sha256, "elf_sha256": image.sha256,
                            "allocations": len(allocations), "frees": len(frees),
                            "trace_sha256": sha256(log.read_bytes()).hexdigest()})

    def test_actual_SHA_kernel_loaded_segments_before_entry(self):
        for version, (_, core) in self.sha.items():
            expected = int.from_bytes(sha256(b"aaa").digest()[:8], "little")
            image = emit_aarch64_memory_executable(core, entrypoint="digest", arguments=(97, 3, 0))
            path = self.retain(core, image)
            libc = ctypes.CDLL(None, use_errno=True)
            libc.ptrace.argtypes = [ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p]
            libc.ptrace.restype = ctypes.c_long
            def traced_child():
                _limits()
                if libc.ptrace(0, 0, None, None) != 0: os._exit(125)
            process = subprocess.Popen([str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       env={"PATH": ""}, preexec_fn=traced_child)
            segments = []
            try:
                deadline = time.monotonic() + 3; status = None
                while time.monotonic() < deadline:
                    pid, observed = os.waitpid(process.pid, os.WUNTRACED | os.WNOHANG)
                    if pid: status = observed; break
                    time.sleep(0.005)
                self.assertIsNotNone(status, "kernel exec stop absent")
                self.assertTrue(os.WIFSTOPPED(status), status)
                self.assertEqual(os.WSTOPSIG(status), signal.SIGTRAP)
                maps = Path("/proc/" + str(process.pid) + "/maps").read_text()
                fd = os.open("/proc/" + str(process.pid) + "/mem", os.O_RDONLY)
                try:
                    for index in range(struct.unpack_from("<H", image.elf_bytes, 56)[0]):
                        kind, flags, offset, address, _, filebytes, _, _ = struct.unpack_from(
                            "<IIQQQQQQ", image.elf_bytes, 64 + 56 * index)
                        if kind != 1: continue
                        observed = os.pread(fd, filebytes, address)
                        self.assertEqual(observed, image.elf_bytes[offset:offset + filebytes])
                        row = next(r for r in maps.splitlines() if int(r.split("-")[0], 16) <= address <
                                   int(r.split()[0].split("-")[1], 16))
                        self.assertEqual(row.split()[1][:3], "r-x" if flags & 1 else "r--")
                        self.assertEqual(int(row.split()[4]), path.stat().st_ino)
                        segments.append({"address": address, "bytes": filebytes, "flags": flags,
                                         "sha256": sha256(observed).hexdigest()})
                finally: os.close(fd)
                self.assertEqual(len(segments), 2)
                self.assertEqual(libc.ptrace(7, process.pid, None, None), 0)
                stdout, stderr = process.communicate(timeout=3)
                self.assertEqual((process.returncode, stdout, stderr),
                                 (0, struct.pack("<Q", expected), b""))
            finally:
                if process.poll() is None:
                    process.kill(); process.communicate(timeout=3)
            RECORDS.append({"kind": "kernel-loaded-segments", "version": version,
                            "elf_sha256": image.sha256, "core_sha256": core.sha256,
                            "segments": segments, "readback_before_entry": True, "entry_result": expected})


if __name__ == "__main__":
    unittest.main()
