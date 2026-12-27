"""Compile one fixed Apple arm64 ABI probe with the system LLVM 19 C API, no JIT."""
import ctypes as ct

TARGETS = {
    "macos": ("arm64-apple-macos13.0.0", 1, 13, "arm64-apple-macos13"),
    "ios": ("arm64-apple-ios16.0.0", 2, 16, "arm64-apple-ios16"),
    "ios-simulator": ("arm64-apple-ios16.0.0-simulator", 7, 16, "arm64-apple-ios16-simulator"),
}
IR = b'''target triple = "%s"
declare i64 @weighted(i64, i64, i64, i64)
define i64 @hia_probe(i64 %%x, i64 %%gain, i64 %%bias, i64 %%charge) nounwind "frame-pointer"="non-leaf" {
entry:
  %%answer = notail call i64 @weighted(i64 %%x, i64 %%gain, i64 %%bias, i64 %%charge)
  ret i64 %%answer
}
'''


def compile_probe(platform):
    triple = TARGETS[platform][0].encode()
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
        api("InitializeAArch64"+layer, None)()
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
            machine, module, 1, error, result), "Mach-O emission")
        size = api("GetBufferSize", u64, ptr)(result)
        if not 0 < size < 4096:
            raise RuntimeError("unexpected Mach-O size")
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


def disassemble(text):
    """Read every 4-byte word including alignment padding via LLVM's disassembler."""
    lib = ct.CDLL("libLLVM.so.19.1")
    ptr, word = ct.c_void_p, ct.c_ulonglong
    for layer in ("TargetInfo","TargetMC","Disassembler"):
        getattr(lib,"LLVMInitializeAArch64"+layer)()
    create = lib.LLVMCreateDisasm
    create.restype = ptr
    create.argtypes = (ct.c_char_p,ptr,ct.c_int,ptr,ptr)
    ctx = create(b"arm64-apple-ios16",None,0,None,None)
    if not ctx:
        raise RuntimeError("LLVM disassembler unavailable")
    try:
        decode = lib.LLVMDisasmInstruction
        decode.restype = ct.c_size_t
        decode.argtypes = (ptr,ct.c_char_p,word,word,ct.c_char_p,ct.c_size_t)
        lines = {}
        for pos in range(0,len(text),4):
            buf = ct.create_string_buffer(256)
            if decode(ctx,text[pos:pos+4],4,pos,buf,len(buf)) != 4:
                raise ValueError("LLVM could not decode instruction")
            lines[pos] = " ".join(buf.value.decode("ascii").split())
        return lines
    finally:
        lib.LLVMDisasmDispose.argtypes = (ptr,)
        lib.LLVMDisasmDispose.restype = None
        lib.LLVMDisasmDispose(ctx)
