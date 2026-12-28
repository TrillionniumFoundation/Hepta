"""Lower portable optimized compiler controls with the Rust toolchain's LLVM."""
from pathlib import Path
from ctypes import CDLL,POINTER,byref,c_char_p,c_int,c_void_p
import subprocess
from hashlib import sha256

HERE=Path(__file__).resolve().parent
TARGET=b"aarch64-linux-android"


def produce(ir,path,library):
    """Link the named vector adapters with the optimized Rust control."""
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
    adapter=c_void_p()
    checked("CreateMemoryBufferWithContentsOfFile",[c_char_p,pointer],bytes(HERE/"adapters.ll"),byref(buf))
    checked("ParseIRInContext",[c_void_p,c_void_p,pointer],ctx,buf,byref(adapter))
    call("SetModuleDataLayout",None,[c_void_p,c_void_p],adapter,layout)
    call("SetTarget",None,[c_void_p,c_char_p],adapter,TARGET)
    checked("VerifyModule",[c_void_p,c_int],adapter,2)
    if call("LinkModules2",c_int,[c_void_p,c_void_p],module,adapter):
        raise RuntimeError("cannot link intrinsic adapters")
    options=call("CreatePassBuilderOptions",c_void_p,[])
    if call("RunPasses",c_void_p,[c_void_p,c_char_p,c_void_p,c_void_p],module,b"default<O3>",machine,options):
        raise RuntimeError("optimization failed")
    call("DisposePassBuilderOptions",None,[c_void_p],options)
    checked("VerifyModule",[c_void_p,c_int],module,2)
    checked("PrintModuleToFile",[c_void_p,c_char_p],module,bytes(path.with_suffix(".ll")))
    checked("TargetMachineEmitToFile",[c_void_p,c_void_p,c_char_p,c_int],machine,module,bytes(path),1)
    call("DisposeTargetData",None,[c_void_p],layout)
    call("DisposeTargetMachine",None,[c_void_p],machine)
    call("DisposeModule",None,[c_void_p],module)
    call("ContextDispose",None,[c_void_p],ctx)



COMMON=["--edition=2021","--crate-type=lib","-C","opt-level=3","-C","target-cpu=generic",
        "-C","panic=abort","-C","relocation-model=pic","-C","force-unwind-tables=no"]


def build(tmp,rustc):
    from hepta.hia_machine_aarch64_elf import write_elf_object
    from images import header,symbols,body,digest,require
    from decode import decode
    import re
    rustc=Path(rustc).resolve()
    root=Path(subprocess.check_output([rustc,"--print","sysroot"],text=True).strip())
    library,=(root/"lib").glob("libLLVM.so.*-rust-*")
    lld=root/"lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld"
    raw=tmp/"raw.ll"
    a64=tmp/"a64.o"
    ir=tmp/"a64.ll"
    linked=tmp/"counter.bin"
    cmd=[*COMMON,"--cfg","neon_ir","--emit=llvm-ir","rust_table.rs"]
    subprocess.run([rustc,*cmd,"-o",raw],cwd=HERE,check=True)
    for bad in (b"@llvm.x86",b" asm ",b"target-features",b"panic_bounds",b'"target-cpu"="x86'):
        require(bad not in raw.read_bytes(),"host-specific IR")
    produce(raw,a64,library)
    require(not subprocess.check_output(["nm","-u",a64]).strip(),"undefined symbols")
    # Only direct PC-relative ADR references to in-image constants can be
    # retained when this freestanding body is wrapped in a single ELF symbol.
    rel=subprocess.check_output(["readelf","-rW",a64],text=True)
    code_refs=[line for line in rel.splitlines() if "R_AARCH64_" in line and "PREL32" not in line]
    require(len(code_refs)==6 and all("R_AARCH64_ADR_PREL_LO21" in row and ".rodata.cst16" in row
            for row in code_refs),"non-PC-relative constant relocation")
    obj=a64.read_bytes()
    sections,*_=header(obj,1)
    symbol,=[r for r in symbols(obj,sections) if r[1]>>4==1]
    key,info,section,start,length=symbol
    require((key,info,start)==("rust_table",18,0) and sections[section][5]==length,"unexpected extent")
    subprocess.run([lld,"-flavor","gnu","--oformat=binary","-T",HERE/"counter.ld",a64,"-o",linked],check=True)
    data=linked.read_bytes()
    rows=list(decode(data[:length]))
    require(len(data)==((length+15)//16)*16+96,"unexpected constants")
    for i,line in enumerate(rows):
        require(not re.search(r"\b[wx]18\b",line) and not line.startswith(("adrp ","bl ","blr ")),"platform register or call")
        if line.startswith("adr "):
            address=i*4+int(line.split("#")[1])
            require(address%16==0 and length<=address<=len(data)-16,"constant out of range")
    counts={op:sum(row.startswith(op+" ") for row in rows)
            for op in ("tbl","tbx","ext","shrn","uaddlp","uadalp","addv","cnt","rbit","clz")}
    require(all(counts.values()),"unexpected register selection")
    final=write_elf_object(data,[{"name":key,"offset":0,"size":len(data),"global":True}],[],text_alignment=64)
    require(body(final,key)==data,"changed object body")
    info={"library":library.name,"rustc":subprocess.check_output([rustc,"--version"],text=True).strip(),
          "command":cmd,"source_sha256":digest((HERE/"rust_table.rs").read_bytes()),
          "adapter_sha256":digest((HERE/"adapters.ll").read_bytes()),"script_sha256":digest((HERE/"counter.ld").read_bytes()),
          "ir_sha256":digest(raw.read_bytes()),"optimized_sha256":digest(ir.read_bytes().split(b"\n",1)[1]),
          "llvm_object":digest(obj),"object_sha256":digest(final),"text_sha256":digest(data),
          "bytes":len(data),"instructions":len(rows),"counts":counts}
    return final,info
