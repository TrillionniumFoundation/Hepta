"""Independent local disassembly. The optional LLVM decoder emits no HIA code."""
from ctypes import CDLL,POINTER,byref,c_char_p,c_size_t,c_uint64,c_void_p,create_string_buffer


def decode(data,library="libLLVM-19.so"):
    lib=CDLL(library)
    for tag in ("TargetInfo","Target","TargetMC","Disassembler"):
        getattr(lib,"LLVMInitializeAArch64"+tag)()
    create=lib.LLVMCreateDisasm
    create.argtypes=[c_char_p,c_void_p,c_size_t,c_void_p,c_void_p]
    create.restype=c_void_p
    context=create(b"aarch64-linux-android",None,0,None,None)
    assert context
    single=lib.LLVMDisasmInstruction
    single.argtypes=[c_void_p,c_char_p,c_uint64,c_uint64,c_char_p,c_size_t]
    single.restype=c_size_t
    buf=create_string_buffer(512)
    try:
        for i in range(0,len(data),4):
            if single(context,data[i:i+4],4,i,buf,len(buf))!=4:
                raise ValueError(f"bad instruction at {i:#x} bytes {data[i:i+4].hex()}")
            yield " ".join(buf.value.decode().split())
    finally:
        lib.LLVMDisasmDispose(c_void_p(context))
