"""Independent exact Android ELF object-to-DSO and CALL26/PLT/GOT relation."""
from __future__ import annotations
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

EXPECTED_PUBLIC={"final_response_owner_128k","final_response_owner_1m"}
EXPECTED_IMPORTS={"abort","calloc","free","memcpy","memset"}
NDK_CRT_IMPORTS={"__cxa_finalize","__cxa_atexit","__register_atfork"}


def need(v,msg):
    if not v:raise ValueError(msg)


def signed(x,bits):return x-(1<<bits) if x&(1<<(bits-1)) else x


class Elf:
    def __init__(self,raw,kind):
        self.raw=raw
        need(raw[:7]==b"\x7fELF\x02\x01\x01","ELF64 little endian")
        need(struct.unpack_from("<HH",raw,16)==(kind,183),"AArch64 exact ELF kind")
        phoff,shoff=struct.unpack_from("<QQ",raw,32)
        phents,phnum,shents,shnum,names=struct.unpack_from("<5H",raw,54)
        need(shents==64 and shoff+64*shnum<=len(raw),"ELF section table")
        self.sections=[struct.unpack_from("<IIQQQQIIQQ",raw,shoff+i*64) for i in range(shnum)]
        shnames=self.data(self.sections[names])
        self.by_name={self.string(shnames,s[0]):(i,s) for i,s in enumerate(self.sections)}
        self.symbols=self.symbol_rows(".symtab")
        self.defs={n:(val,size,sh,info) for n,info,vis,sh,val,size in self.symbols
                   if sh and info&15==2 and size and sh<len(self.sections)}
        self.phdrs=[]
        if phnum:
            need(phents==56 and phoff+56*phnum<=len(raw),"program header extent")
            self.phdrs=[struct.unpack_from("<IIQQQQQQ",raw,phoff+i*56) for i in range(phnum)]

    @staticmethod
    def string(tbl,i):
        need(0<=i<len(tbl),"string index")
        return tbl[i:tbl.index(0,i)].decode("ascii")

    def data(self,s):
        off,size=s[4:6]
        need(0<=off<=off+size<=len(self.raw),"section file extent")
        return self.raw[off:off+size]

    def symbol_rows(self,name):
        _,s=self.by_name[name]
        need(s[9]==24 and s[5]%24==0,"symbol table entry size")
        names=self.data(self.sections[s[6]])
        return [(self.string(names,off),info,vis,sh,val,size) for off,info,vis,sh,val,size
                in struct.iter_unpack("<IBBHQQ",self.data(s))]

    def virtual(self,v,n):
        hit=[s for s in self.sections if s[1]!=8 and s[3]<=v and v+n<=s[3]+s[5] and s[2]&2]
        need(len(hit)==1,"unique file-backed virtual address")
        s=hit[0];offset=s[4]+v-s[3]
        return self.raw[offset:offset+n]

    def body(self,name):
        val,size,sh,info=self.defs[name];s=self.sections[sh]
        need(s[3]<=val and val+size<=s[3]+s[5],"function belongs to exact section")
        i=s[4]+val-s[3]
        return self.raw[i:i+size]

    def relocs(self,name, symbols):
        _,s=self.by_name[name]
        need(s[9]==24 and s[5]%24==0,"RELA shape")
        ret={}
        for addr,info,addend in struct.iter_unpack("<QQq",self.data(s)):
            need(addr not in ret and info>>32<len(symbols),"unique relocation and symbol")
            ret[addr]=(info&0xffffffff,symbols[info>>32][0],addend)
        return ret


def audit(original,linked):
    obj=Elf(original,1);dso=Elf(linked,3)
    rel=obj.relocs(".rela.text",obj.symbols)
    need(len(obj.defs)==203 and set(obj.defs)<=set(dso.defs),"all exact object definitions retained")
    need({n for n,(_,_,_,info) in obj.defs.items() if info>>4}==EXPECTED_PUBLIC,"exact object C exports")
    dyn=dso.symbol_rows(".dynsym")
    need({n for n,info,vis,sh,val,size in dyn if sh and info&15==2 and info>>4}==EXPECTED_PUBLIC,
         "exact dynamic C exports")
    plt=dso.relocs(".rela.plt",dyn)
    need({name for kind,name,addend in plt.values()}==(EXPECTED_IMPORTS|NDK_CRT_IMPORTS) and
         all(kind==1026 and addend==0 for kind,name,addend in plt.values()),"closed Bionic JUMP_SLOT inventory")

    def plt_target(addr,name):
        words=struct.unpack("<4I",dso.virtual(addr,16))
        adrp,ldr,add,br=words
        need(adrp&0x9f00001f==0x90000010,"exact PLT ADRP x16")
        need(ldr&0xffc003ff==0xf9400211 and add&0xffc003ff==0x91000210
             and br==0xd61f0220,"exact PLT x16/x17 load/add/branch")
        pages=signed(((adrp>>29)&3)|(((adrp>>5)&0x7ffff)<<2),21)
        base=(addr&~4095)+(pages<<12)
        got=base+(((ldr>>10)&0xfff)<<3)
        need(got==base+((add>>10)&0xfff),"PLT GOT exact address")
        need(plt.get(got)==(1026,name,0),"actual GOT slot targets named Bionic import")

    counts=Counter();matched=set();body_bytes=0
    for name,(oval,size,_,_) in obj.defs.items():
        lval,lsize,_,_=dso.defs[name]
        need(lsize==size,"actual complete linked function extent")
        a=bytearray(obj.body(name));b=bytearray(dso.body(name))
        for off,(kind,target,addend) in rel.items():
            if not oval<=off<oval+size:continue
            i=off-oval
            need(kind==283 and addend==0 and a[i:i+4]==b"\0\0\0\x94","original CALL26 slot")
            w=struct.unpack_from("<I",b,i)[0]
            need(w>>26==37,"linked actual BL instruction")
            dest=lval+i+4*signed(w&0x3ffffff,26)
            if target in obj.defs:
                need(dest==dso.defs[target][0],"actual internal linked call target")
                counts["internal"]+=1
            else:
                need(target in EXPECTED_IMPORTS,"original HIA code cannot call NDK CRT hooks")
                plt_target(dest,target);counts["external"]+=1
            b[i:i+4]=a[i:i+4];matched.add(off)
        need(a==b,"all linked nonrelocation function body bytes match")
        body_bytes+=size
    need(matched==set(rel),"all original relocation sites checked")
    need(all(not (p[0]==1 and p[1]&3==3) for p in dso.phdrs),"no RWX PT_LOAD")
    stack=[p for p in dso.phdrs if p[0]==0x6474e551]
    need(len(stack)==1 and not stack[0][1]&1,"nonexecuting stack")
    need(any(p[0]==0x6474e552 for p in dso.phdrs),"RELRO")
    _,dynsh=dso.by_name[".dynamic"];dynstr=dso.data(dso.sections[dynsh[6]])
    dynamic=list(struct.iter_unpack("<qQ",dso.data(dynsh)))
    needed=[dso.string(dynstr,val) for tag,val in dynamic if tag==1]
    need("libc.so" in needed and set(needed)<={"libc.so","libdl.so","libm.so"},"closed Android system libraries")
    need(not any(tag==22 or (tag==30 and val&4) for tag,val in dynamic),"no text relocation")
    need(any(tag==24 or tag==30 and val&8 or tag==0x6ffffffb and val&1 for tag,val in dynamic),"eager binding")
    _,notesh=dso.by_name[".note.android.ident"];note=dso.data(notesh)
    namesize,descsize,kind=struct.unpack_from("<3I",note)
    ni=12;di=ni+((namesize+3)&-4)
    need(note[ni:ni+namesize].rstrip(b"\0")==b"Android" and kind==1 and descsize>=4,
         "actual Android SDK identity note")
    sdk=struct.unpack_from("<I",note,di)[0]
    need(sdk==24,"actual Android API24 target note")
    return {"object_sha256":hashlib.sha256(original).hexdigest(),"linked_sha256":hashlib.sha256(linked).hexdigest(),
            "actual_android_api":sdk,"defined_function_spans":len(obj.defs),
            "all_body_bytes":body_bytes,"nonrelocation_bytes":body_bytes-4*len(rel),
            "internal_calls":counts["internal"],"external_calls":counts["external"],
            "total_calls":len(rel),"dynamic_exports":sorted(EXPECTED_PUBLIC),
            "hia_bionic_imports":sorted(EXPECTED_IMPORTS),"ndk_crt_imports":sorted(NDK_CRT_IMPORTS),"needed":needed,
            "no_rwx":True,"nonexecuting_stack":True,"relro_now":True,
            "android_target_link_qualified":True,"actual_device_execution":False}


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes()),sort_keys=True))
