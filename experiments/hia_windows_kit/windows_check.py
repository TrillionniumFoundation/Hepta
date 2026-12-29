"""Independent, closed readers for Windows leaf objects, two-index .lib and PE32+ probes."""
from __future__ import annotations

from hashlib import sha256
from struct import pack, unpack_from

X64, ARM64 = 0x8664,0xaa64
TARGETS = {X64:("x64","x86_64-pc-windows-msvc"),ARM64:("arm64","aarch64-pc-windows-msvc")}
SIZES = {X64:(8,11,14,18,22),ARM64:(12,16,20,24,28)}
# LLD 19.1.7 with /timestamp:0, two exports, three sections and no
# imports, no startup or libraries. Only .text.VirtualSize varies.
HEADERS = {
    X64:"980141fb1c4a3f105e732d5a63de264d20a2544cf628a4288e6b8aba923954c9",
    ARM64:"375754a4c017f1227ef9c6e207b7fa2faa8d126d14c17575fa7bc2d93d04944c",
}


def need(test,label):
    if not test:
        raise ValueError(label)


def read_object(obj,machine):
    need(machine in TARGETS and len(obj)-82 in SIZES[machine],"target and extent")
    size = len(obj)-82
    need(unpack_from("<HHIIIHH",obj)==(machine,1,0,60+size,1,0,0),"COFF header")
    need(unpack_from("<8sIIIIIIHHI",obj,20)==
         (b".text\0\0\0",0,0,size,60,0,0,0,0,0x60500020),"one RX section without relocations")
    need(unpack_from("<8sIhHBBI",obj,60+size)==(b"combine\0",0,1,0x20,2,0,4),
         "one exported function symbol")
    return obj[60:60+size]


def read_library(lib,machine):
    need(316<=len(lib)<=336 and len(lib)%2==0 and lib[:8]==b"!<arch>\n","COFF library")
    size = unpack_from("<I",lib,226+36)[0]+82
    need(len(lib)==226+size+(size&1) and lib[226+size:]==b"\n"*(size&1),"member and padding")
    for start,name,length,mode in ((8,b"/",16,b"0"),(84,b"/",22,b"0"),(166,b"combine.obj/",size,b"644")):
        need(unpack_from("<16s12s6s6s8s10s2s",lib,start)==
             (name.ljust(16),b"0".ljust(12),b"0".ljust(6),b"0".ljust(6),mode.ljust(8),
              str(length).encode().ljust(10),bytes((96,10))),"COFF archive member")
    need(unpack_from(">II8s",lib,68)==(1,166,b"combine\0"),"first linker member")
    need(unpack_from("<IIIH8s",lib,144)==(1,166,1,1,b"combine\0"),"second linker member")
    obj = lib[226:226+size]
    return obj,read_object(obj,machine)


def x64_body(code,n):
    # MOV EAX,ECX, then ADD or SUB EAX with each register argument.
    # 5th/6th arguments live in stack slots. Read only the low byte.
    need(2<=n<=6 and len(code)==SIZES[X64][n-2] and code[:2]==b"\x89\xc8","x64 arity and RCX")
    at,signs = 2,[]
    for i in range(1,n):
        if i in (2,3):
            need(code[at]==0x44,"REX.R")
            at += 1
        op = code[at]
        if i<=3:
            need(op in (0x01,0x29) and code[at+1]==(0xd0,0xc0,0xc8)[i-1],"EDX/R8D/R9D")
            at += 2
        else:
            need(op in (0x02,0x2a) and code[at+1:at+4]==bytes((0x44,0x24,8*(i+1))),
                 "ADD/SUB AL,byte [RSP+40/48]")
            at += 4
        signs.append("+" if op in (0x01,0x02) else "-")
    need(code[at:]==bytes.fromhex("0fb6c0 c3"),"MOVZX EAX,AL and RET")
    return signs


def x64_probe(code,n):
    # Clang receives six unsigned int arguments and narrows to u8.
    # It forwards the first four registers unchanged. The stack reads
    # refer to entry SP+40/48. The stores target outgoing SP+32/40.
    frame = 56 if n==6 else 40
    need(code[:4]==bytes((0x48,0x83,0xec,frame)),"reserve home area and align stack")
    moves = {5:"0fb6442450 88442420",6:"0fb6442460 440fb6542468 4488542428 88442420"}
    setup = bytes.fromhex(moves.get(n,""))
    site = 4+len(setup)
    need(code[4:site]==setup and code[site]==0xe8,"stack argument moves and CALL")
    delta = 48 if n==6 else 32
    need(unpack_from("<i",code,site+1)[0]+site+5==delta,"direct CALL to combine")
    epilogue = bytes.fromhex("0fb6c0 4883c4")+bytes((frame,0xc3))
    stop = site+5+len(epilogue)
    need(code[site+5:stop]==epilogue and code[stop:delta]==b"\xcc"*(delta-stop),"RSP restore and RET")
    return site,delta,stop,frame


def arm_probe(code):
    # STR LR,[SP,#-16]!, BL, AND W0,W0,#255, LDR LR,[SP],#16, RET.
    need(unpack_from("<5I",code)==(0xf81f0ffe,0x94000007,0x12001c00,0xf84107fe,0xd65f03c0),
         "Windows ARM64 frame and forward BL to combine")
    need(not any(code[20:32]),"ARM64 alignment")
    return 4,32,20,16


def probe(image,machine,n,body):
    need(machine in TARGETS and 2<=n<=6 and len(body)==SIZES[machine][n-2],"known PE profile")
    need(len(image)==2560 and image[:2]==b"MZ" and image[120:124]==b"PE\0\0","PE bounds")
    need(sha256(image[:392]+image[396:1024]).hexdigest()==HEADERS[machine],"pinned PE headers")
    need(unpack_from("<HHIIIHHH",image,124)==(machine,3,0,0,0,240,0x2022,0x20b),"PE32+ DLL")
    x64 = machine==X64
    pdata = 12 if x64 else 8
    dirs = [unpack_from("<II",image,256+8*i) for i in range(16)]
    need(dirs==[(8192,88),(0,0),(0,0),(12288,pdata)]+[(0,0)]*12,"only exports and unwind data")
    length, = unpack_from("<I",image,392)
    need(40<=length<=70,"bounded linked code")
    sections = [(b".text",length,0x60000020),(b".rdata",96 if x64 else 88,0x40000040),
                (b".pdata",pdata,0x40000040)]
    for i,(name,size,flags) in enumerate(sections):
        off = 1024+i*512
        need(unpack_from("<8sIIIIIIHHI",image,384+i*40)==
             (name.ljust(8,b"\0"),size,(i+1)*4096,512,off,0,0,0,0,flags),"PE section")
        fill = 204 if i==0 and x64 else 0
        need(image[off+size:off+512]==bytes((fill,))*(512-size),"PE padding")
    code = image[1024:1024+length]
    site,delta,stop,frame = x64_probe(code,n) if x64 else arm_probe(code)
    need(code[delta:]==body,"unchanged linked function")
    table = pack("<10I",0,0,0,0x2028,1,2,2,0x2032,0x203a,0x2042)+b"probe.dll\0"
    table += pack("<4IHH",0x1000+delta,0x1000,0x2046,0x204e,0,1)+b"combine\0hia_probe\0"
    need(image[1536:1624]==table,"complete named and ordinal exports")
    if x64:
        need(image[1624:1632]==bytes((1,4,1,0,4,((frame//8-1)<<4)|2,0,0)) and
             unpack_from("<III",image,2048)==(0x1000,0x1000+stop,0x2058),"x64 unwind metadata")
    else:
        need(unpack_from("<II",image,2048)==(0x1000,0x00a00015),"ARM64 packed unwind metadata")
    return code,dict(call_rva=0x1000+site,callee_rva=0x1000+delta,frame=frame)
