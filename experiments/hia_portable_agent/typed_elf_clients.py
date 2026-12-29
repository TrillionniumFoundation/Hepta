"""Offline AArch64 C link checks on the exact typed native products."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
from struct import unpack_from,iter_unpack
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1])]
from typed_abi import (ANDROID,BASE,X64,JNI_NAME,interfaces,client,tool,java_check,
                       getstr,fixed,pin,need,p)

TARGETS=("aarch64-linux-gnu","aarch64-linux-android26")
SONAME=b"libhiacombine.so"
JAVA_SYMBOL=JNI_NAME.encode("ascii")


class Elf:
    def __init__(self,blob):
        self.raw=blob
        need(blob[:7]==b"\x7fELF\x02\x01\x01" and unpack_from("<HHI",blob,16)==(3,183,1),
             "expected AArch64 shared object")
        ph,sh=unpack_from("<QQ",blob,32)
        entsize,count,step,number,strings=unpack_from("<5H",blob,54)
        need((entsize,step)==(56,64) and ph+count*56<=len(blob) and sh+number*64<=len(blob),
             "ELF extents")
        programs=[unpack_from("<IIQQQQQQ",blob,ph+56*i) for i in range(count)]
        loads=[row for row in programs if row[0]==1]
        self.loads=loads
        need(all(flags in (4,5,6) and off%16384==addr%16384 and align>=16384 and
                 length<=memory and off+length<=len(blob)
                 for _,flags,off,addr,_,length,memory,align in loads),"load alignment and permissions")
        need([r[1] for r in programs if r[0]==0x6474e551]==[6],"non-executable stack")
        need(sum(r[0]==0x6474e552 for r in programs)==1,"RELRO segment")
        sections=[unpack_from("<IIQQQQIIQQ",blob,sh+i*64) for i in range(number)]
        start,size=sections[strings][4:6]
        names=blob[start:start+size]
        self.sections={getstr(names,s[0]).decode("ascii"):s for s in sections}
        self.strings=self.section(".dynstr")
        self.symbols=[]
        for off,info,other,idx,addr,size in iter_unpack("<IBBHQQ",self.section(".dynsym")):
            self.symbols.append((getstr(self.strings,off),info,other,idx,addr,size))
        self.dynamic={}
        for tag,value in iter_unpack("<QQ",self.section(".dynamic")):
            if not tag:
                break
            self.dynamic.setdefault(tag,[]).append(value)
        need(self.dynamic.get(5)==[self.sections[".dynstr"][3]]
             and self.dynamic.get(6)==[self.sections[".dynsym"][3]],"dynamic lookup tables")

    def section(self,name):
        s=self.sections[name]
        return self.raw[s[4]:s[4]+s[5]]

    def read(self,addr,length,access):
        matches=[off+addr-base for _,flags,off,base,_,count,_,_ in self.loads
                 if access==flags and base<=addr and addr+length<=base+count]
        need(len(matches)==1,"unique file-backed VA")
        return self.raw[matches[0]:matches[0]+length]

    def function(self,label):
        rows=[r for r in self.symbols if r[0]==label]
        need(len(rows)==1 and rows[0][1:3]==(18,0) and rows[0][3]!=0,"one exported function")
        address,size=rows[0][4:]
        return address,self.read(address,size,5)


def call_target(image):
    """Only permit saving/restoring the frame and LR around one direct call."""
    address,code=image.function(b"hia_probe")
    need(len(code)==20,"C caller length "+code.hex())
    a,b,bl,c,d=unpack_from("<5I",code)
    need((a,b,c,d)==(0xa9bf7bfd,0x910003fd,0xa8c17bfd,0xd65f03c0)
         and bl>>26==0x25,"C prologue, BL, epilogue "+code.hex())
    imm26=bl&0x3ffffff
    if imm26&(1<<25):
        imm26-=1<<26
    return address+8+4*imm26,code


def check_direct(raw,body):
    image=Elf(raw)
    need(1 not in image.dynamic and 23 not in image.dynamic,"no direct dependency or PLT relocation")
    target,caller=call_target(image)
    va,text=image.function(b"combine")
    need(target==va and text==body,"direct BL to unchanged HIA function")
    return caller


def jump_slot(entry,stub):
    """ADRP x16, LDR x17, ADD x16, BR x17. No argument register is overwritten."""
    adrp,ldr,add,br=unpack_from("<4I",stub)
    need(adrp&0x9f00001f==0x90000010 and ldr&0xffc003ff==0xf9400211
         and add&0xffc003ff==0x91000210 and br==0xd61f0220,"unrecognized PLT "+stub.hex())
    pages=((adrp>>5)&0x7ffff)*4+((adrp>>29)&3)
    if pages&(1<<20):
        pages-=1<<21
    address=(entry&~4095)+4096*pages
    off=((ldr>>10)&4095)*8
    need(off==((add>>10)&4095),"PLT LDR/ADD disagreement")
    return address+off


def check_dynamic(raw,jni):
    image,provider=Elf(raw),Elf(jni)
    deps=[getstr(image.strings,off) for off in image.dynamic.get(1,[])]
    need(deps==[SONAME] and [getstr(provider.strings,off) for off in provider.dynamic[14]]==deps,
         "exact SONAME and dependency")
    entry,caller=call_target(image)
    stub=image.read(entry,16,5)
    slot=jump_slot(entry,stub)
    table=image.sections[".rela.plt"]
    need(image.dynamic.get(23)==[table[3]] and image.dynamic.get(2)==[24] and
         image.dynamic.get(20)==[7] and table[5]==24,"one RELA PLT entry")
    pos,info,addend=unpack_from("<QQq",image.section(".rela.plt"))
    need((pos,info&0xffffffff,addend)==(slot,1026,0),"AArch64 JUMP_SLOT does not match stub")
    got=image.sections[".got.plt"]
    need(got[3]<=slot and slot+8<=got[3]+got[5],"slot in GOT")
    image.read(slot,8,6)
    imported=image.symbols[info>>32]
    need(imported[:4]==(JAVA_SYMBOL,18,0,0),"expected one native method import")
    va,bridge=provider.function(JAVA_SYMBOL)
    wrapper,body=p.jni_text(jni)
    need(va==17008 and bridge==wrapper,"JNI export placement")
    return caller,stub,body


def cross_c(paths,d,triple,source):
    (d/"client.c").write_bytes(source)
    tool(paths,d,"clang","--target="+triple,"-O2","-ffreestanding","-nostdlibinc",
         "-fPIC","-fno-optimize-sibling-calls","-fno-stack-protector",
         "-fno-asynchronous-unwind-tables","-fno-unwind-tables","-fno-omit-frame-pointer",
         "-mbranch-protection=none","-Werror","-std=c11","-I.","-c","client.c","-o","client.o")
    return (d/"client.o").read_bytes()


def link(paths,d,caller,payload,shared):
    (d/"client.o").write_bytes(caller)
    name="libhiacombine.so" if shared else "combine.o"
    (d/name).write_bytes(payload)
    (d/"caller.so").unlink(missing_ok=True)
    tool(paths,d,"lld","-shared","--build-id=none","-z","defs","-z","now","-z","relro",
         "-z","noexecstack","-z","max-page-size=16384","--hash-style=both","-Bsymbolic",
         "client.o",name,"-o","caller.so")
    need((d/"client.o").read_bytes()==caller and (d/name).read_bytes()==payload,"unchanged inputs")
    return (d/"caller.so").read_bytes()


def projection(width,n):
    # Register-class projection only. No Android system headers are synthesized.
    # The actual declaration from javac is type-checked separately with the JDK.
    typ=f"int{width}_t"
    names="abcdef"[:n]
    params="void *env, void *klass, "+", ".join(f"{typ} {c}" for c in names)
    args="env, klass, "+", ".join(names)
    return (f'#include <stdint.h>\n'
            f'extern {typ} {JNI_NAME}({params});\n'
            f'{typ} hia_probe({params}) {{return {JNI_NAME}({args});}}\n').encode()


def run(paths,root,d):
    tools={k:pin(v.read_bytes()) for k,v in paths.items()}
    index=fixed(root/"index.json",p.INDEX_SHA256,1<<20)
    shapes={}
    clients={}
    for w in (32,64):
        for n in range(2,7):
            tag=f"{w}-{n}"
            files=interfaces(w,n,[ANDROID,X64])
            head=files["include/HIACombine.h"]
            (d/"HIACombine.h").write_bytes(head)
            source=client(w,n)
            java=java_check(paths,d,w,n,files[f"targets/{ANDROID}/{BASE}.java"])
            cc=projection(w,n)
            clients[tag]=[cross_c(paths,d,target,source) for target in TARGETS]
            clients[tag].append(cross_c(paths,d,TARGETS[1],cc))
            shapes[tag]=dict(header=pin(head),java=java,c_source=pin(source),
                             projection=pin(cc),objects=list(map(pin,clients[tag])))
    records=[]
    rejected=0
    for i,plan in enumerate(p.PLANS):
        for w in (32,64):
            n=(len(plan)+1)//2
            tag=f"{w}-{n}"
            expected=p.locked(index,plan,w)
            def read(key):
                size,sha=expected[key]
                data=fixed(root/f"{i}-{w}-{key}",sha,32768)
                need(len(data)==size,"size")
                return data
            arm=read("arm")
            jni=read("jni")
            _,body,_=p.unpack_product("arm",arm,expected)
            raw=[]
            for caller in clients[tag][:2]:
                image=link(paths,d,caller,arm,False)
                code=check_direct(image,body)
                raw.append([pin(image),code.hex()])
            probe=link(paths,d,clients[tag][2],jni,True)
            code,stub,leaf=check_dynamic(probe,jni)
            need(body==leaf,"identical direct and JNI leaf")
            wrapper,_=p.jni_text(jni)
            p.jni_registers(wrapper,w,tuple(p.z.BitVec("x"+str(j),64) for j in range(8)))
            # Reject a changed transfer register even if the rest of PLT and
            # the imported name still refer to the expected dynamic method.
            changed=stub[:12]+bytes([stub[12]^32])+stub[13:]
            try:
                jump_slot(0,changed)
            except ValueError:
                rejected+=1
            else:
                raise ValueError("accepted modified PLT transfer")
            records.append([plan,w,raw,pin(probe),code.hex(),stub.hex(),pin(jni)])
    need(len(records)==rejected==124,"all typed plans")
    need(tools=={k:pin(v.read_bytes()) for k,v in paths.items()},"tool identity")
    return dict(schema="hepta.hia.typed-elf-clients.v1",status="PASS",index=p.INDEX_SHA256,
                sources={name:pin((HERE/name).read_bytes()) for name in
                         (Path(__file__).name,"typed_abi.py","typed_portable.py","typed_proof.py")},
                tools=tools,targets=TARGETS,direct_links=248,jni_dynamic_links=124,
                rejected_plt_mutations=rejected,signatures=shapes,
                ordered_records_sha256=pin(json.dumps(records,separators=(",",":")).encode()),
                projected_jni_c_types=True,jdk_header_checked_on_linux=True,
                android_ndk_used=False,android_loader_executed=False,
                shared_libraries_executed=False,installed=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--products",type=Path,required=True)
    names={"clang":"clang","lld":"ld.lld","javac":"javac","javap":"javap"}
    for key,name in names.items():
        cli.add_argument("--"+key,default=name)
    args=cli.parse_args()
    paths={k:Path(shutil.which(getattr(args,k))).absolute() for k in names}
    with TemporaryDirectory(prefix="hia-aapcs-") as d:
        print(json.dumps(run(paths,args.products,Path(d)),sort_keys=True,indent=2))
