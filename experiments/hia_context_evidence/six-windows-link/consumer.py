"""Compile one fixed Win64 consumer with the system LLVM 19 C API, no JIT."""
import ctypes as ct

IR = b'''target triple = "x86_64-pc-windows-msvc"
declare dllimport i64 @weighted(i64, i64, i64, i64)
define dllexport i64 @invoke(i64 %x, i64 %gain, i64 %bias, i64 %charge) uwtable {
entry:
  %answer = notail call i64 @weighted(i64 %x, i64 %gain, i64 %bias, i64 %charge)
  ret i64 %answer
}
'''


def compile_consumer():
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
        api("InitializeX86"+layer, None)()
    context = api("ContextCreate", ptr)()
    target, module, result, error = ptr(), ptr(), ptr(), ptr()
    machine = None
    try:
        src = api("CreateMemoryBufferWithMemoryRangeCopy", ptr, string, u64, string)(
            IR, len(IR), b"consumer.ll")
        # LLVMParseIRInContext consumes the buffer.
        check(api("ParseIRInContext", u32, ptr, ptr, ref, ref)(context, src, module, error), "parse")
        triple = b"x86_64-pc-windows-msvc"
        check(api("GetTargetFromTriple", u32, string, ref, ref)(triple, target, error), "target")
        machine = api("CreateTargetMachine", ptr, ptr, string, string, string, u32, u32, u32)(
            target, triple, b"x86-64", b"", 2, 0, 0)
        if not machine:
            raise RuntimeError("target machine unavailable")
        check(api("TargetMachineEmitToMemoryBuffer", u32, ptr, ptr, u32, ref, ref)(
            machine, module, 1, error, result), "COFF emission")
        size = api("GetBufferSize", u64, ptr)(result)
        if not 0 < size < 4096:
            raise RuntimeError("unexpected COFF size")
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
