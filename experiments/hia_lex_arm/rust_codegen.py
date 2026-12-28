"""Retarget portable control IR, keeping the measured count body intact."""
from pathlib import Path
from base64 import b64decode
import subprocess
import re

from setup_lex import HERE,body,digest,require
from a64rust import COMMON
from decode import decode
from ctypes import CDLL,POINTER,byref,c_char_p,c_int,c_void_p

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
                 target,TARGET,b"generic",b"+neon,+reserve-x18",3,2,2)
    if not machine:
        raise RuntimeError("no A64 code generator")
    layout=call("CreateTargetDataLayout",c_void_p,[c_void_p],machine)
    call("SetModuleDataLayout",None,[c_void_p,c_void_p],module,layout)
    call("SetTarget",None,[c_void_p,c_char_p],module,TARGET)
    # Resolve the private embedded declaration locally. A GOT entry would
    # contain an absolute pointer that could not survive packing into one body.
    counter=call("GetNamedFunction",c_void_p,[c_void_p,c_char_p],module,b"rust_table")
    require(counter,"missing count declaration")
    call("SetVisibility",None,[c_void_p,c_int],counter,1)
    checked("TargetMachineEmitToFile",[c_void_p,c_void_p,c_char_p,c_int],machine,module,bytes(path),1)
    call("DisposeTargetData",None,[c_void_p],layout)
    call("DisposeTargetMachine",None,[c_void_p],machine)
    call("DisposeModule",None,[c_void_p],module)
    call("ContextDispose",None,[c_void_p],ctx)



def build(tmp,rustc,manifest):
    from hepta.hia_machine_aarch64_elf import write_elf_object
    from images import header,symbols
    root=Path(subprocess.check_output([rustc,"--print","sysroot"],text=True).strip())
    lib,=(root/"lib").glob("libLLVM.so.*-rust-*")
    lld=root/"lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld"
    ll=tmp/"lex.ll"
    obj=tmp/"lex.o"
    count=tmp/"rust_table.o"
    linked=tmp/"rust_lex.bin"
    counter=b64decode(manifest["objects"]["rust_table"]["elf"],validate=True)
    count.write_bytes(counter)
    cmd=[*COMMON,"--emit=llvm-ir","rust_lex.rs"]
    subprocess.run([rustc,*cmd,"-o",ll],check=True,cwd=HERE)
    require(not any(x in ll.read_bytes() for x in (b"@llvm.x86",b" asm ",b"target-features",b"panic_bounds")),
            "unexpected target-specific instruction")
    produce(ll,obj,lib)
    require(subprocess.check_output(["nm","-u",obj],text=True).split()==["U","rust_table"],"unexpected import")
    original=obj.read_bytes()
    sections,*_=header(original,1)
    key,typ,idx,start,length=next(x for x in symbols(original,sections) if x[0]=="rust_lex")
    require(typ==18 and start==0 and sections[idx][5]==length,"wrong symbol")
    subprocess.run([lld,"-flavor","gnu","--oformat=binary","-T",HERE/"lex.ld",obj,count,"-o",linked],check=True)
    blob=linked.read_bytes()
    needle=body(counter,"rust_table")
    off=blob.index(needle)
    require(off%64==0 and off>=length and blob.count(needle)==1,"count changed")
    decoded=list(decode(blob[:length]))
    require(not any(re.search(r"\b[wx]18\b",row) or row.startswith(("adrp ","blr ")) for row in decoded),"bad addressing")
    require([i*4+int(row.split("#")[1]) for i,row in enumerate(decoded) if row.startswith("bl ")]==[off],"counter target")
    result=write_elf_object(blob,[{"name":key,"offset":0,"size":len(blob),"global":True}],[],text_alignment=64)
    require(body(result,key)==blob,"body changed")
    return result,{"source_sha256":digest((HERE/"rust_lex.rs").read_bytes()),"ir_sha256":digest(ll.read_bytes()),
                   "llvm_object":digest(original),"object_sha256":digest(result),"text_sha256":digest(blob),
                   "counter_sha256":digest(needle),"counter_offset":off,"bytes":len(blob),"instructions":len(decoded),
                   "rustc":subprocess.check_output([rustc,"--version"],text=True).strip(),"library":lib.name,"command":cmd}
