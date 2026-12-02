"""Independent assembler bytes and actual Darwin AArch64 instruction diagnostics."""
import ctypes
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
import random
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("a64_encoder", ROOT / "hia_machine_aarch64.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
Code = mod.Code
MASK = (1 << 64) - 1
lib = ctypes.CDLL(None, use_errno=True)
lib.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_longlong]
lib.mmap.restype = ctypes.c_void_p
lib.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]; lib.mprotect.restype = ctypes.c_int
lib.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]; lib.munmap.restype = ctypes.c_int
lib.sys_icache_invalidate.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
PAGESIZE = os.sysconf("SC_PAGE_SIZE")


def execute(raw, cases, oracle):
    length = (len(raw) + PAGESIZE - 1) // PAGESIZE * PAGESIZE
    address = lib.mmap(None, length, 3, 0x1002, -1, 0)
    assert address != ctypes.c_void_p(-1).value, ctypes.get_errno()
    try:
        ctypes.memmove(address, raw, len(raw))
        assert lib.mprotect(address, length, 5) == 0, ctypes.get_errno()
        lib.sys_icache_invalidate(address, len(raw))
        assert ctypes.string_at(address, len(raw)) == raw
        function = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64)(address)
        for a, b in cases:
            observed = function(a & MASK, b & MASK)
            expected = oracle(a & MASK, b & MASK) & MASK
            assert observed == expected, (raw.hex(), a, b, observed, expected)
    finally:
        assert lib.munmap(address, length) == 0
    return len(cases)


def text_section(data):
    assert data[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", data, 18)[0] == 183
    shoff = struct.unpack_from("<Q", data, 40)[0]
    count, string_index = struct.unpack_from("<HH", data, 60)
    header = shoff + 64 * string_index
    start, size = struct.unpack_from("<QQ", data, header + 24)
    names = data[start:start + size]
    for i in range(count):
        header = shoff + 64 * i
        offset = struct.unpack_from("<I", data, header)[0]
        if names[offset:].split(b"\0", 1)[0] == b".text":
            start, size = struct.unpack_from("<QQ", data, header + 24)
            return data[start:start + size]
    raise AssertionError("assembler object has no text")


def assembler_control():
    c = Code(); lines = []
    def emit(line, method, *args, **kw):
        lines.append(line); getattr(c, method)(*args, **kw)
    c.mov_imm(9, 0x123400000000abcd)
    lines += ["movz x9, #0xabcd", "movk x9, #0x1234, lsl #48"]
    emit("mov x10, x9", "mov", 10, 9)
    emit("add sp, sp, #4096", "immediate", "add", 31, 31, 4096)
    emit("sub x11, sp, #4095", "immediate", "sub", 11, 31, 4095)
    for op in ("add", "sub"):
        for flags in (False, True):
            emit(op + ("s" if flags else "") + " x9, x10, x11",
                 "arithmetic", op, 9, 10, 11, flags=flags)
    for op, asm in (("and", "and"), ("or", "orr"), ("xor", "eor"), ("orn", "orn")):
        emit(asm + " x9, x10, x11", "logical", op, 9, 10, 11)
    for op in ("mul", "smulh", "umulh"):
        emit(op + " x9, x10, x11", "multiply", op, 9, 10, 11)
    emit("sdiv x9, x10, x11", "divide", True, 9, 10, 11)
    emit("udiv x9, x10, x11", "divide", False, 9, 10, 11)
    emit("msub x9, x10, x11, x12", "msub", 9, 10, 11, 12)
    for op in ("lsl", "lsr", "asr"):
        emit(op + " x9, x10, x11", "shift", op, 9, 10, 11)
    emit("ubfm x9, x10, #0, #7", "bitfield", False, 9, 10, 0, 7)
    emit("sbfm x9, x10, #63, #63", "bitfield", True, 9, 10, 63, 63)
    for condition in mod.CONDITIONS:
        emit("cset x9, " + condition, "cset", 9, condition)
        emit("csel x9, x10, x11, " + condition, "csel", 9, 10, 11, condition)
    emit("ldr x9, [sp, #32760]", "memory", True, 9, 31, 32760)
    emit("str x10, [x29, #16]", "memory", False, 10, 29, 16)
    c.label(".Lback"); lines += [".Lback:"]
    c.conditional("eq", ".Ldone"); lines += ["b.ne .Lskip", "b .Ldone", ".Lskip:"]
    c.branch(".Lback", link=True); lines += ["bl .Lback"]
    c.label(".Ldone"); lines += [".Ldone:"]
    emit("svc #0", "svc")
    emit("brk #0", "brk")
    emit("ret", "ret")
    raw = c.finalize()
    with tempfile.TemporaryDirectory(prefix="hia-a64-assembler-control-") as folder:
        source = Path(folder) / "control.S"; obj = Path(folder) / "control.o"
        source.write_text(".text\n" + "\n".join(lines) + "\n")
        command = ["/usr/bin/clang", "-target", "aarch64-unknown-linux-gnu",
                   "-x", "assembler", "-c", str(source), "-o", str(obj)]
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        assert result.returncode == 0, result.stderr
        oracle = text_section(obj.read_bytes())
        assert raw == oracle, (raw.hex(), oracle.hex())
    return {"instruction_words": len(raw) // 4, "text_sha256": sha256(raw).hexdigest()}


def native_controls():
    rng = random.Random(741953)
    cases = [(0, 0), (0, 1), (1, MASK), (MASK, 1), (1 << 63, MASK),
             ((1 << 63) - 1, 1), (MASK, MASK)]
    cases += [(rng.getrandbits(64), rng.getrandbits(64)) for _ in range(128)]
    count = 0
    def signed(v):
        return v - (1 << 64) if v & (1 << 63) else v
    for action, oracle in (("add", lambda a,b:a+b), ("sub", lambda a,b:a-b)):
        c = Code(); c.arithmetic(action, 0, 0, 1); c.ret()
        count += execute(c.finalize(), cases, oracle)
    for op, oracle in (("mul",lambda a,b:a*b), ("umulh",lambda a,b:(a*b)>>64),
                       ("smulh",lambda a,b:(signed(a)*signed(b))>>64)):
        c=Code(); c.multiply(op,0,0,1); c.ret(); count+=execute(c.finalize(),cases,oracle)
    for action, oracle in (("and",lambda a,b:a&b),("or",lambda a,b:a|b),("xor",lambda a,b:a^b)):
        c=Code();c.logical(action,0,0,1);c.ret();count+=execute(c.finalize(),cases,oracle)
    for action,oracle in (("lsl",lambda a,b:a<<(b&63)),("lsr",lambda a,b:a>>(b&63)),
                         ("asr",lambda a,b:signed(a)>>(b&63))):
        c=Code();c.shift(action,0,0,1);c.ret();count+=execute(c.finalize(),cases,oracle)
    comparisons={"eq":lambda a,b:a==b,"ne":lambda a,b:a!=b,"cs":lambda a,b:a>=b,
                 "cc":lambda a,b:a<b,"hi":lambda a,b:a>b,"ls":lambda a,b:a<=b,
                 "ge":lambda a,b:signed(a)>=signed(b),"lt":lambda a,b:signed(a)<signed(b),
                 "gt":lambda a,b:signed(a)>signed(b),"le":lambda a,b:signed(a)<=signed(b)}
    for cond,oracle in comparisons.items():
        c=Code();c.compare(0,1);c.cset(0,cond);c.ret();count+=execute(c.finalize(),cases,oracle)
    for bits in (1,8,16,32):
        for sign in (False,True):
            c=Code();c.bitfield(sign,0,0,0,bits-1);c.ret()
            def oracle(a,b,bits=bits,sign=sign):
                v=a&((1<<bits)-1)
                return v-(1<<bits) if sign and v&(1<<(bits-1)) else v
            count+=execute(c.finalize(),cases,oracle)
    for action in ("add","sub"):
        c=Code();c.arithmetic(action,9,0,1,flags=True);c.cset(0,"vs");c.ret()
        def oracle(a,b,action=action):
            v=signed(a)+signed(b) if action=="add" else signed(a)-signed(b)
            return int(not -(1<<63)<=v<(1<<63))
        count+=execute(c.finalize(),cases,oracle)
    divisors=[(a,b or 1) for a,b in cases]
    c=Code();c.divide(False,0,0,1);c.ret();count+=execute(c.finalize(),divisors,lambda a,b:a//b)
    c=Code();c.divide(True,0,0,1);c.ret()
    def quotient(a,b):
        a,b=signed(a),signed(b)
        v=abs(a)//abs(b)
        return -v if (a<0)!=(b<0) else v
    count+=execute(c.finalize(),divisors,quotient)
    c=Code();c.immediate("sub",31,31,32);c.memory(False,0,31,0)
    c.memory(False,1,31,8);c.memory(True,9,31,0);c.memory(True,10,31,8)
    c.arithmetic("add",0,9,10);c.immediate("add",31,31,32);c.ret()
    count+=execute(c.finalize(),cases,lambda a,b:a+b)
    c=Code();c.mov_imm(9,0);c.label("loop");c.compare(0,31);c.conditional("eq","done")
    c.arithmetic("add",9,9,0);c.immediate("sub",0,0,1);c.branch("loop")
    c.label("done");c.mov(0,9);c.ret()
    count+=execute(c.finalize(),[(i,0) for i in range(65)],lambda a,b:a*(a+1)//2)
    return count


assert platform.system()=="Darwin" and platform.machine()=="arm64"
receipt={"status":"PASS","executor_kind":"physical-darwin-aarch64-instruction-diagnostic",
         "node":platform.node(),"platform":platform.platform(),"linux_execution":False,
         "source_sha256":sha256((ROOT/"hia_machine_aarch64.py").read_bytes()).hexdigest(),
         "assembler_control":assembler_control(),"native_case_count":native_controls(),
         "loaded_text_readback":True,"writable_executable_mapping":False}
(ROOT/"encoder-diagnostic.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
print(json.dumps(receipt,sort_keys=True))
