"""Compile one fixed Linux ABI probe with the system LLVM 19 C API, no JIT."""
import ctypes as ct

TARGETS = ("x86_64-unknown-linux-gnu","aarch64-unknown-linux-gnu")
IR = b'''target triple = "%s"
declare i64 @weighted(i64, i64, i64, i64)
define i64 @hia_probe(i64 %%x, i64 %%gain, i64 %%bias, i64 %%charge) nounwind "frame-pointer"="non-leaf" {
entry:
  %%answer = notail call i64 @weighted(i64 %%x, i64 %%gain, i64 %%bias, i64 %%charge)
  ret i64 %%answer
}
'''


def compile_probe(target):
    if target not in TARGETS:
        raise ValueError("target")
    arch = "X86" if target==TARGETS[0] else "AArch64"
    triple = target.encode()
    ir = IR % triple
    lib = ct.CDLL("libLLVM.so.19.1")
    ptr, u32, u64, string = ct.c_void_p, ct.c_uint, ct.c_size_t, ct.c_char_p
    ref = ct.POINTER(ptr)

    def api(name, result, *args):
        f = getattr(lib, "LLVM" + name)
        f.restype, f.argtypes = result, args
        return f

    def check(status, label):
        if status:
            raise RuntimeError("LLVM " + label + " failed")

    major, minor, patch = u32(), u32(), u32()
    api("GetVersion", None, *[ct.POINTER(u32)]*3)(major, minor, patch)
    version = (major.value, minor.value, patch.value)
    if version[:2] != (19, 1):
        raise RuntimeError("LLVM 19.1 required")
    for layer in ("TargetInfo", "Target", "TargetMC", "AsmPrinter"):
        api("Initialize"+arch+layer, None)()
    context = api("ContextCreate", ptr)()
    target, module, result, error = ptr(), ptr(), ptr(), ptr()
    machine = None
    try:
        src = api("CreateMemoryBufferWithMemoryRangeCopy", ptr, string, u64, string)(
            ir, len(ir), b"probe.ll")
        # LLVMParseIRInContext consumes the buffer.
        check(api("ParseIRInContext", u32, ptr, ptr, ref, ref)(context, src, module, error), "parse")
        check(api("GetTargetFromTriple", u32, string, ref, ref)(triple, target, error), "target")
        machine = api("CreateTargetMachine", ptr, ptr, string, string, string, u32, u32, u32)(
            target, triple, b"generic", b"", 2, 2, 0)
        if not machine:
            raise RuntimeError("target machine unavailable")
        check(api("TargetMachineEmitToMemoryBuffer", u32, ptr, ptr, u32, ref, ref)(
            machine, module, 1, error, result), "ELF emission")
        size = api("GetBufferSize", u64, ptr)(result)
        if not 0 < size < 4096:
            raise RuntimeError("unexpected ELF size")
        return version, ct.string_at(api("GetBufferStart", ptr, ptr)(result), size)
    finally:
        if error.value:
            api("DisposeMessage", None, ptr)(error)
        if result.value:
            api("DisposeMemoryBuffer", None, ptr)(result)
        if machine:
            api("DisposeTargetMachine", None, ptr)(machine)
        if module.value:
            api("DisposeModule", None, ptr)(module)
        api("ContextDispose", None, ptr)(context)


def disassemble(text,x86):
    """Inspect the fixed functions with the host LLVM disassembler."""
    arch = "X86" if x86 else "AArch64"
    lib = ct.CDLL("libLLVM.so.19.1")
    ptr, word = ct.c_void_p, ct.c_ulonglong
    for layer in ("TargetInfo","TargetMC","Disassembler"):
        getattr(lib,"LLVMInitialize"+arch+layer)()
    create = lib.LLVMCreateDisasm
    create.restype = ptr
    create.argtypes = (ct.c_char_p,ptr,ct.c_int,ptr,ptr)
    ctx = create(TARGETS[0 if x86 else 1].encode(),None,0,None,None)
    if not ctx:
        raise RuntimeError("LLVM disassembler unavailable")
    try:
        decode = lib.LLVMDisasmInstruction
        decode.restype = ct.c_size_t
        decode.argtypes = (ptr,ct.c_char_p,word,word,ct.c_char_p,ct.c_size_t)
        lines = {}
        pos = 0
        while pos < len(text):
            buf = ct.create_string_buffer(256)
            width = decode(ctx,text[pos:],len(text)-pos,pos,buf,len(buf))
            if width == 0 or (not x86 and width!=4):
                raise ValueError("LLVM could not decode instruction")
            lines[pos] = " ".join(buf.value.decode("ascii").split())
            pos += width
        return lines
    finally:
        lib.LLVMDisasmDispose.argtypes = (ptr,)
        lib.LLVMDisasmDispose.restype = None
        lib.LLVMDisasmDispose(ctx)
