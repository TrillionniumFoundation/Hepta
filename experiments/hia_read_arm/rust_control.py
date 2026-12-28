"""Lower portable optimized compiler controls with the Rust toolchain's LLVM."""
from pathlib import Path
from ctypes import CDLL,POINTER,byref,c_char_p,c_int,c_void_p
import subprocess
from hashlib import sha256

HERE=Path(__file__).resolve().parent
TARGET=b"aarch64-linux-android"


def produce(ir,path,library):
    """Use the local LLVM C API only on compiler-generated control IR."""
    lib=CDLL(str(library))
    pointer=POINTER(c_void_p)
    error=POINTER(c_char_p)
    def call(name,restype,args,*values):
        f=getattr(lib,"LLVM"+name)
        f.restype=restype
        f.argtypes=args
        return f(*values)
    for tag in ("TargetInfo","Target","TargetMC","AsmPrinter"):
        call("InitializeAArch64"+tag,None,[])
    ctx=call("ContextCreate",c_void_p,[])
    message=c_char_p()
    buf=c_void_p()
    module=c_void_p()
    target=c_void_p()
    def checked(name,args,*values):
        if call(name,c_int,[*args,error],*values,byref(message)):
            raise RuntimeError(name+" "+str(message.value))
    checked("CreateMemoryBufferWithContentsOfFile",[c_char_p,pointer],bytes(ir),byref(buf))
    checked("ParseIRInContext",[c_void_p,c_void_p,pointer],ctx,buf,byref(module))
    checked("GetTargetFromTriple",[c_char_p,pointer],TARGET,byref(target))
    machine=call("CreateTargetMachine",c_void_p,[c_void_p,c_char_p,c_char_p,c_char_p,c_int,c_int,c_int],
                 target,TARGET,b"generic",b"+neon,+reserve-x18",3,2,0)
    if not machine:
        raise RuntimeError("no A64 code generator")
    layout=call("CreateTargetDataLayout",c_void_p,[c_void_p],machine)
    call("SetModuleDataLayout",None,[c_void_p,c_void_p],module,layout)
    call("SetTarget",None,[c_void_p,c_char_p],module,TARGET)
    checked("TargetMachineEmitToFile",[c_void_p,c_void_p,c_char_p,c_int],machine,module,bytes(path),1)
    call("DisposeTargetData",None,[c_void_p],layout)
    call("DisposeTargetMachine",None,[c_void_p],machine)
    call("DisposeModule",None,[c_void_p],module)
    call("ContextDispose",None,[c_void_p],ctx)


def build(tmp,rustc):
    rustc=Path(rustc).resolve()
    sysroot=Path(subprocess.check_output([rustc,"--print","sysroot"]).decode().strip())
    library,=(sysroot/"lib").glob("libLLVM.so.*-rust-*")
    lld=sysroot/"lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld"
    info={}
    for key in ("scalar","swar"):
        src=HERE/"android"/("rust_"+key+".rs")
        ir=tmp/(src.stem+".ll")
        obj=tmp/(src.stem+".o")
        link=tmp/(src.stem+".so")
        cmd=["--edition=2021","--crate-type=lib","--emit=llvm-ir","-C","opt-level=3","-C","target-cpu=generic",
             "-C","panic=abort","-C","relocation-model=pic","-C","force-unwind-tables=no"]
        subprocess.run([rustc,*cmd,src.name,"-o",ir],cwd=src.parent,check=True)
        raw=ir.read_bytes()
        if any(token in raw for token in (b"@llvm.x86",b" asm ",b"target-features",b"panic_bounds")):
            raise RuntimeError("not a portable scalar IR stream")
        produce(ir,obj,library)
        if subprocess.check_output(["nm","-u",obj]).strip():
            raise RuntimeError("cross-control dependency")
        subprocess.run([lld,"-flavor","gnu","-shared","-z","defs","-Bsymbolic",obj,"-o",link],check=True)
        info[key]={"command":cmd,"library":library.name,
                   "rustc":subprocess.check_output([rustc,"--version"]).decode().strip(),
                   "source_sha256":sha256(src.read_bytes()).hexdigest(),"ir_sha256":sha256(raw).hexdigest(),
                   "object_sha256":sha256(obj.read_bytes()).hexdigest()}
    return info
