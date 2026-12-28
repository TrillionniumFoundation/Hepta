"""Local LLVM integrated assembler fallback for host tests without any Android SDK."""
import ctypes as c
import os
from pathlib import Path


def assemble(llvm, asm, output):
    lib = c.CDLL(os.fspath(Path(llvm).resolve()))
    ptr, chars, number = c.c_void_p, c.c_char_p, c.c_int

    def fn(name, returns, *signature):
        func = getattr(lib, "LLVM"+name)
        func.argtypes, func.restype = signature, returns
        return func

    for name in ("TargetInfo", "Target", "TargetMC", "AsmParser", "AsmPrinter"):
        fn("InitializeAArch64"+name,None)()
    triple = b"aarch64-linux-android26"
    target, error = ptr(), chars()
    lookup = fn("GetTargetFromTriple",number,chars,c.POINTER(ptr),c.POINTER(chars))
    if lookup(triple, c.byref(target), c.byref(error)):
        raise ValueError(error.value)
    machine = fn("CreateTargetMachine",ptr,ptr,chars,chars,chars,number,number,number)(
        target,triple,b"generic",b"",2,2,0)
    if not machine:
        raise ValueError("missing AArch64 target machine")
    module = fn("ModuleCreateWithName",ptr,chars)(b"pair-jni")
    try:
        fn("SetTarget",None,ptr,chars)(module,triple)
        fn("SetModuleInlineAsm2",None,ptr,chars,c.c_size_t)(module,asm,len(asm))
        emit = fn("TargetMachineEmitToFile",number,ptr,ptr,chars,number,c.POINTER(chars))
        if emit(machine,module,os.fsencode(output),1,c.byref(error)):
            raise ValueError(error.value)
    finally:
        fn("DisposeModule",None,ptr)(module)
        fn("DisposeTargetMachine",None,ptr)(machine)
