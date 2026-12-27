"""libclang type checks and independent LLVM emission of the fixed ABI caller only."""
import ctypes as c
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEVICE = "arm64-apple-ios16.0.0"
SIM = "arm64-apple-ios16.0.0-simulator"
P, S, I, U = c.c_void_p, c.c_char_p, c.c_int, c.c_uint


def bind(lib, name, result, *args):
    f = getattr(lib,name)
    f.restype = result
    f.argtypes = args
    return f


def syntax(target, work=HERE):
    clang = c.CDLL("libclang-19.so.19")
    idx = bind(clang,"clang_createIndex",P,I,I)(0,0)
    parse = bind(clang,"clang_parseTranslationUnit2",I,P,S,c.POINTER(S),I,P,U,U,c.POINTER(P))
    args = ("-x","c","-std=c11","-ffreestanding","-nostdinc","-Werror","-target",target)
    argv = (S*len(args))(*(x.encode() for x in args))
    tu = P()
    try:
        err = parse(idx,str(work/"Probe.c").encode(),argv,len(args),None,0,0,c.byref(tu))
        if err or not tu:
            raise ValueError("libclang failed to parse caller")
        return bind(clang,"clang_getNumDiagnostics",U,P)(tu) == 0
    finally:
        if tu:
            bind(clang,"clang_disposeTranslationUnit",None,P)(tu)
        bind(clang,"clang_disposeIndex",None,P)(idx)


def emit():
    llvm = c.CDLL("libLLVM.so.19.1")
    for what in ("TargetInfo","Target","TargetMC","AsmPrinter"):
        bind(llvm,"LLVMInitializeAArch64"+what,None)()
    version = [U(),U(),U()]
    bind(llvm,"LLVMGetVersion",None,*([c.POINTER(U)]*3))(*(c.byref(x) for x in version))
    ctx = bind(llvm,"LLVMContextCreate",P)()
    mod, target, obj, err = P(), P(), P(), S()
    tm = None
    try:
        ir = (HERE/"probe.ll").read_bytes()
        buf = bind(llvm,"LLVMCreateMemoryBufferWithMemoryRangeCopy",P,S,c.c_size_t,S)(ir,len(ir),b"probe")
        parse = bind(llvm,"LLVMParseIRInContext",I,P,P,c.POINTER(P),c.POINTER(S))
        lookup = bind(llvm,"LLVMGetTargetFromTriple",I,S,c.POINTER(P),c.POINTER(S))
        if parse(ctx,buf,c.byref(mod),c.byref(err)) or lookup(DEVICE.encode(),c.byref(target),c.byref(err)):
            raise ValueError("caller IR or target rejected")
        create = bind(llvm,"LLVMCreateTargetMachine",P,P,S,S,S,I,I,I)
        tm = create(target,DEVICE.encode(),b"generic",b"",2,2,0)
        send = bind(llvm,"LLVMTargetMachineEmitToMemoryBuffer",I,P,P,I,c.POINTER(S),c.POINTER(P))
        if not tm or send(tm,mod,1,c.byref(err),c.byref(obj)):
            raise ValueError("failed to emit caller object")
        pos = bind(llvm,"LLVMGetBufferStart",P,P)(obj)
        n = bind(llvm,"LLVMGetBufferSize",c.c_size_t,P)(obj)
        return c.string_at(pos,n),".".join(str(x.value) for x in version)
    finally:
        if obj:
            bind(llvm,"LLVMDisposeMemoryBuffer",None,P)(obj)
        if tm:
            bind(llvm,"LLVMDisposeTargetMachine",None,P)(tm)
        if mod:
            bind(llvm,"LLVMDisposeModule",None,P)(mod)
        if err.value:
            bind(llvm,"LLVMDisposeMessage",None,S)(err)
        bind(llvm,"LLVMContextDispose",None,P)(ctx)
