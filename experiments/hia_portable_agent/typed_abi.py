"""Offline link and decode checks for the exact typed portable MCP interfaces."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
from struct import pack,unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1])]
from typed_portable import interfaces,ANDROID,X64
import typed_proof as p
from typed_linux import fixed,need,pin,group

DARWIN={
    "macos":(1,"macos","arm64-apple-macos13",13),
    "ios":(2,"ios","arm64-apple-ios16.0",16),
    "simulator":(7,"ios-simulator","arm64-apple-ios16.0-simulator",16),
}
WIN={
    "winArm":(0xaa64,"arm64","aarch64-pc-windows-msvc"),
    "winX64":(0x8664,"x64","x86_64-pc-windows-msvc"),
}
JNI_NAME="Java_org_hepta_hia_HiaCombine_combine"
BASE="org/hepta/hia/HiaCombine"
TARGETS=(*DARWIN,*WIN)


def tool(paths,work,key,*args):
    env={"LC_ALL":"C","PATH":"/usr/bin:/bin","HOME":str(work),"TMPDIR":str(work)}
    result=subprocess.run([paths[key],*args],cwd=work,env=env,stdin=subprocess.DEVNULL,
                           capture_output=True,timeout=45)
    need(result.returncode==0,key+" "+repr((result.stderr+result.stdout)[:1000]))
    return result.stdout


def client(width,n):
    typ=f"uint{width}_t"
    names="abcdef"[:n]
    signature=", ".join(typ+" "+name for name in names)
    # A function-pointer type assertion detects mismatches even when C would
    # implicitly widen or narrow ordinary arguments at the call site.
    return (f'#include <HIACombine.h>\n'
            f'typedef {typ} (*expected_t)({signature});\n'
            f'_Static_assert(sizeof({typ})*8 == {width}, "width");\n'
            f'_Static_assert(__builtin_types_compatible_p(__typeof__(&combine),expected_t), "ABI");\n'
            f'{typ} hia_probe({signature}) {{ return combine({", ".join(names)}); }}\n').encode()


def java_check(paths,d,width,n,source):
    (d/"HiaCombine.java").write_bytes(source)
    opts=["-J-XX:-UsePerfData","-J-Duser.home="+str(d),"-J-Djava.io.tmpdir="+str(d)]
    tool(paths,d,"javac",*opts,"--release","21","-encoding","UTF-8","-g:none","-proc:none",
         "-classpath",".","-h",".","-d",".","HiaCombine.java")
    name=BASE.replace("/",".")
    desc=tool(paths,d,"javap",*opts,"-p","-s","-classpath",".",name).decode("utf-8")
    tag,jtype,c_type=("I","int","jint") if width==32 else ("J","long","jlong")
    descriptor="("+tag*n+")"+tag
    expected=f'public static native {jtype} combine({", ".join([jtype]*n)});'
    listing=[line.strip() for line in desc.splitlines() if line.strip()]
    need(listing.count(expected)==1 and listing[listing.index(expected)+1]=="descriptor: "+descriptor
         and sum(" native " in line for line in listing)==1,"JVM descriptor "+repr(desc[:800]))
    header=BASE.replace("/","_")+".h"
    h=(d/header).read_bytes()
    params=", ".join(["JNIEnv *","jclass",*([c_type]*n)])
    declaration=f"JNIEXPORT {c_type} JNICALL {JNI_NAME} ({params});"
    need(declaration in " ".join(h.decode("ascii").split()),"javac JNI signature "+repr(h[-400:]))
    raw=(d/(BASE+".class")).read_bytes()
    need(raw[:8]==bytes.fromhex("cafebabe00000041"),"Java 21 class")
    # Parse the actual javac header with its JDK's host JNI type declarations.
    # This check does not substitute for the NDK or an ART invocation.
    include=paths["javac"].resolve().parents[1]/"include"
    need((include/"jni.h").is_file() and (include/"linux/jni_md.h").is_file(),"JDK Linux headers")
    caller=(f'#include "{header}"\n'
            f'typedef {c_type} (JNICALL *method_t)({params});\n'
            f'_Static_assert(sizeof({c_type})*8 == {width}, "width");\n'
            f'_Static_assert(__builtin_types_compatible_p(__typeof__(&{JNI_NAME}),method_t), "JNI");\n')
    (d/"check_jni.c").write_text(caller,"ascii")
    tool(paths,d,"clang","-std=c11","-Werror","-I"+str(include),"-I"+str(include/"linux"),
         "-fsyntax-only","check_jni.c")
    return dict(source=pin(source),bytecode=pin(raw),generated_header=pin(h),descriptor=descriptor,
                javap=pin(desc.encode()),host_jni_header=pin((include/"jni.h").read_bytes()),
                host_jni_md=pin((include/"linux/jni_md.h").read_bytes()))


def compile_client(paths,d,target):
    if target in DARWIN:
        configuration=["-target",DARWIN[target][2],"-ffreestanding","-nostdlibinc","-O2",
                       "-fno-optimize-sibling-calls","-fno-stack-protector","-fno-unwind-tables",
                       "-fno-asynchronous-unwind-tables","-fno-omit-frame-pointer",
                       "-std=c11","-Werror","-I.","-c","client.c","-o","client.o"]
    else:
        configuration=["--driver-mode=cl","--target="+WIN[target][2],"/Brepro","/O2","/Gy-",
                       "/clang:-ffreestanding","/clang:-nostdlibinc","/clang:-fno-optimize-sibling-calls",
                       "/clang:-funwind-tables","/GS-","/WX","/I.","/c","client.c","/Foclient.o"]
    tool(paths,d,"clang",*configuration)
    return (d/"client.o").read_bytes()


def linked(paths,d,target,caller,payload,library):
    (d/"client.o").write_bytes(caller)
    if target in DARWIN:
        _,label,_,minimum=DARWIN[target]
        version=str(minimum)+".0"
        name="libHIACombine.a" if library else "combine.o"
        out="probe.dylib"
        args=["ld64","-arch","arm64","-platform_version",label,version,version,
              "-no_adhoc_codesign","-no_uuid","-fatal_warnings","-dylib","-install_name",
              "@rpath/HiaProbe.dylib","client.o",name,"-o",out]
    else:
        name="HIACombine.lib" if library else "combine.obj"
        out="probe.dll"
        args=["lldlink","/nodefaultlib","/noentry","/dll","/export:hia_probe","/export:combine",
              "/noimplib","/timestamp:0","/machine:"+WIN[target][1],"/out:"+out,"client.o",name]
    (d/name).write_bytes(payload)
    (d/out).unlink(missing_ok=True)
    tool(paths,d,*args)
    need((d/name).read_bytes()==payload and (d/"client.o").read_bytes()==caller,"link inputs changed")
    return (d/out).read_bytes()


def getstr(data,off):
    return data[off:data.index(b"\0",off)]


def macho(image,target):
    platform,_,_,minimum=DARWIN[target]
    magic,cpu,sub,kind,n,extent,flags,res=unpack_from("<8I",image)
    need((magic,cpu,sub,kind,res)==(0xfeedfacf,0x0100000c,0,6,0),"MH_DYLIB")
    cursor=32
    sections=[]
    tables=[]
    platforms=[]
    for _ in range(n):
        cmd,size=unpack_from("<II",image,cursor)
        need(size>=8 and size%8==0 and cursor+size<=32+extent,"load command")
        need(cmd not in (0x1d,0xc,0x80000018,0x8000001f,0x80000023),"code signature or dependency")
        if cmd==0x32:
            platforms.append(unpack_from("<II",image,cursor+8))
        if cmd==2:
            tables.append(unpack_from("<4I",image,cursor+8))
        if cmd==25:
            _,_,seg,_,_,_,_,_,prot,num,_=unpack_from("<II16sQQQQiiII",image,cursor)
            if prot&4:
                need(seg.rstrip(b"\0")==b"__TEXT" and prot==5 and num==1,"one RX text section")
                s=unpack_from("<16s16sQQIIIIIIII",image,cursor+72)
                need(s[0].rstrip(b"\0")==b"__text" and s[1].rstrip(b"\0")==b"__TEXT",
                     "Mach-O names")
                sections.append(s[2:5])
        cursor+=size
    need(cursor==32+extent and platforms==[(platform,minimum<<16)],"Mach-O target")
    (address,size,offset),=sections
    (symbol,count,strings,total),=tables
    labels={}
    for i in range(count):
        off,kind,section,_,addr=unpack_from("<IBBHQ",image,symbol+16*i)
        if kind & 1:
            need(kind==15 and section==1 and off<total,"Mach-O external")
            labels[getstr(image,strings+off)] = addr
    need(set(labels)=={b"_hia_probe",b"_combine"} and labels[b"_hia_probe"]==address,
         "two ordinary external symbols")
    return image[offset:offset+size],labels[b"_combine"]-address


def pe(image,target):
    nt,=unpack_from("<I",image,60)
    need(image[:2]==b"MZ" and image[nt:nt+4]==b"PE\0\0","DOS/PE identity")
    tag,count,stamp,_,_,size,flags=unpack_from("<HHIIIHH",image,nt+4)
    opt=nt+24
    need(tag==WIN[target][0] and count==3 and stamp==0 and size==240 and flags&0x2000
         and unpack_from("<H",image,opt)==(0x20b,),"PE32+ target")
    dirs=[unpack_from("<II",image,opt+112+8*i) for i in range(16)]
    need(dirs[0][0] and dirs[3][0] and all(dirs[i]==(0,0) for i in range(16) if i not in (0,3)),
         "only exports and unwind data")
    sections=[]
    for i in range(count):
        s=unpack_from("<8sIIIIIIHHI",image,opt+size+40*i)
        name=s[0].rstrip(b"\0")
        need(s[-1]==(0x60000020 if name==b".text" else 0x40000040) and s[1]<=s[3],
             "PE section protections")
        sections.append((name,s[1],s[2],s[4]))
    need([s[0] for s in sections]==[b".text",b".rdata",b".pdata"],"PE sections")
    def rva(value):
        matches=[pos+value-base for name,n,base,pos in sections if base<=value<base+n]
        need(len(matches)==1,"unique RVA")
        return matches[0]
    _,_,_,_,_,ordinal,nf,nn,entries,names,ordinals=unpack_from("<IIHHIIIIIII",image,rva(dirs[0][0]))
    need((ordinal,nf,nn)==(1,2,2),"two exports")
    labels={}
    for i in range(2):
        ptr,=unpack_from("<I",image,rva(names)+4*i)
        idx,=unpack_from("<H",image,rva(ordinals)+2*i)
        need(idx<2,"export index")
        labels[getstr(image,rva(ptr))]=unpack_from("<I",image,rva(entries)+4*idx)[0]
    _,length,base,off=sections[0]
    need(set(labels)=={b"hia_probe",b"combine"} and labels[b"hia_probe"]==base,"linked probe")
    return image[off:off+length],labels[b"combine"]-base


def arm_caller(text,delta):
    need(16<=delta<=48 and delta%16==0,"arm64 call placement")
    caller=text[:delta]
    if caller[:4]==pack("<I",0xa9bf7bfd):
        leading=(0xa9bf7bfd,0x910003fd)
        trailing=(0xa8c17bfd,0xd65f03c0)
    else:
        leading=(0xf81f0ffe,)
        trailing=(0xf84107fe,0xd65f03c0)
    site=4*len(leading)
    bl=0x94000000+((delta-site)//4)
    words=(*leading,bl,*trailing)
    fixed=pack("<"+"I"*len(words),*words)
    need(caller[:len(fixed)]==fixed and all(caller[j:j+4] in (bytes(4),pack("<I",0xd503201f))
         for j in range(len(fixed),delta,4)),"arm64 spill/BL/restore "+caller.hex())
    return dict(frame=16,site=site,delta=delta,spill=len(leading)*8,transfers=[])


def x64_caller(text,delta,n,w):
    """Decode the Clang caller, including every stack copy before CALL."""
    caller=text[:delta]
    need(len(caller)>=14 and caller[:3]==bytes.fromhex("4883ec"),"x64 prologue "+caller.hex())
    frame=caller[3]
    need(frame==(56 if n==6 else 40),"x64 home area and alignment")
    at=4
    registers={}
    moves=[]
    while at<len(caller) and caller[at]!=0xe8:
        prefix=0
        if caller[at] in (0x44,0x48,0x4c):
            prefix=caller[at]
            at+=1
        width=8 if prefix&8 else 4
        if caller[at] in (0x0f,0xf3,0x66):
            if caller[at]!=0x0f:
                at+=1
            need(caller[at]==0x0f,"x64 vector prefix")
            at+=1
            op=caller[at]
            need(w==64 and n==6 and op in (0x10,0x11,0x28,0x29,0x6f,0x7f),"XMM stack pair")
            load=op in (0x10,0x28,0x6f)
            width=16
        else:
            op=caller[at]
            need(op in (0x8b,0x89) and width==w//8,"Win64 stack move width "+caller.hex())
            load=op==0x8b
        modrm,sib,disp=caller[at+1:at+4]
        at+=4
        need(modrm&0xc7==0x44 and sib==0x24 and disp<128,"x64 [RSP+disp8]")
        reg=((modrm>>3)&7)+(8 if prefix&4 else 0)
        need(reg in (0,10,11) if width<16 else reg in range(6),"volatile scratch")
        key=(width,reg)
        if load:
            need(key not in registers,"clobbered input")
            registers[key]=disp
        else:
            need(key in registers,"uninitialized stack forwarding")
            src=registers.pop(key)
            for j in range(0,width,8):
                moves.append((src+j,disp+j,min(width,8)))
    need(not registers and sorted(moves)==[(frame+8*(i+1),8*i,w//8) for i in range(4,n)],
         "Win64 source and destination stack slots "+caller.hex())
    site=at
    need(caller[site]==0xe8 and site+5+unpack_from("<i",caller,site+1)[0]==delta,
         "x64 CALL target")
    after=site+5
    # Clang 21 can put one NOP between the return site and the unwindable
    # epilogue. Account for this exact fallthrough, not arbitrary padding.
    if caller[after:after+1]==b"\x90":
        after+=1
    epilogue=bytes((0x48,0x83,0xc4,frame,0xc3))
    need(caller[after:after+5]==epilogue and caller[after+5:]==b"\xcc"*(delta-after-5),
         "restore stack and RET "+caller.hex())
    return dict(frame=frame,site=site,delta=delta,spill=0,transfers=sorted(moves))


def stack_proof(target,n,info):
    sp=z.BitVec("caller_entry_sp",64)
    frame=info["frame"]
    after=sp-frame
    if target=="winX64":
        # Tightest endpoint is the last incoming slot, or the return word.
        top=8*n+7 if n>=5 else 7
        pre=z.And(sp&15==8,z.UGE(sp,frame+8),z.ULE(sp,(1<<64)-1-top))
        leaf=after-8
        bad=[after&15!=0,leaf&15!=8,z.ULT(after,leaf),leaf+8!=after,
             z.UGT(after+32,sp),after+frame!=sp]
        for src,dst,width in info["transfers"]:
            offset=dst+8
            bad.extend([after+src!=sp+offset,after+dst!=leaf+offset,
                        z.ULT(after+dst,after+32),z.UGE(after+dst+width-1,sp),
                        z.ULT(after+src,sp+40),z.UGT(after+src+width-1,sp+top)])
    else:
        pre=z.And(sp&15==0,z.UGE(sp,16))
        bad=[after&15!=0,after+16!=sp,z.UGE(after+info["spill"]-1,sp)]
    return p.obligation("caller_stack_layout",z.And(pre,z.Or(*bad)),(sp,))


def trial(args,d):
    paths={}
    for key in ("clang","ld64","lldlink","javac","javap"):
        val=shutil.which(getattr(args,key))
        need(val is not None,"missing "+key)
        # Preserve the lld driver name. Three driver names may resolve to one binary.
        paths[key]=Path(val).absolute()
    tools={key:pin(path.read_bytes()) for key,path in paths.items()}
    index=fixed(args.products/"index.json",p.INDEX_SHA256,1<<20)
    observed={}
    shapes={}
    clients={}
    details=[]
    counts=Counter()
    for w in (32,64):
        for n in range(2,7):
            tag=f"{w}-{n}"
            files=interfaces(w,n,[ANDROID,X64])
            header=files["include/HIACombine.h"]
            java=files[f"targets/{ANDROID}/{BASE}.java"]
            check=java_check(paths,d,w,n,java)
            body=client(w,n)
            (d/"HIACombine.h").write_bytes(header)
            (d/"client.c").write_bytes(body)
            shapes[tag]=dict(c_header=pin(header),c_consumer=pin(body),java=check,targets={})
            clients[tag]={target:compile_client(paths,d,target) for target in TARGETS}
            counts["java_signatures"]+=1
            counts["c_signatures"]+=len(TARGETS)
    for i,plan in enumerate(p.PLANS):
        n=(len(plan)+1)//2
        for w in (32,64):
            tag=f"{w}-{n}"
            expected=p.locked(index,plan,w)
            def read(name):
                size,sha=expected[name]
                data=fixed(args.products/f"{i}-{w}-{name}",sha,32768)
                need(size==len(data),"product size")
                return data
            jni=read("jni")
            wrapper,body=p.jni_text(jni)
            # Validate the physical JNI entry, including the unused moves.
            regs=tuple(z.BitVec(f"x{j}",64) for j in range(8))
            moved=p.jni_registers(wrapper,w,regs)
            p.arm_result(body,w,moved[:n])
            need(body==p.unpack_product("arm",read("arm"),expected)[1],"JNI to ARM leaf")
            counts["jni_libraries"]+=1
            links={}
            for target in TARGETS:
                caller=clients[tag][target]
                obj=read(target)
                lib=read(target+"Lib")
                _,entry,_=p.unpack_product(target,obj,expected)
                need(entry==p.unpack_product(target+"Lib",lib,expected)[1],"member identity")
                image=linked(paths,d,target,caller,lib,True)
                need(image==linked(paths,d,target,caller,obj,False),"archive and object link mismatch")
                text,delta=(macho if target in DARWIN else pe)(image,target)
                need(text[delta:]==entry,"linked body "+target+" "+str(delta)+" "+text.hex())
                if target=="winX64":
                    info=x64_caller(text,delta,n,w)
                else:
                    info=arm_caller(text,delta)
                identity=dict(caller_object=pin(caller),wrapper=text[:delta].hex(),layout=info)
                key=(w,n,target)
                if key not in observed:
                    observed[key]=identity
                    query=stack_proof(target,n,info)
                    shapes[tag]["targets"][target]=dict(**identity,stack_query=query)
                    counts["stack_queries"]+=1
                else:
                    need(observed[key]==identity,"inconsistent caller layout")
                counts["identical_link_pairs"]+=1
                if target=="winX64" and n>=5:
                    counts["x64_stack_callers"]+=1
                links[target]=pin(image)
            details.append([plan,w,pin(jni),links])
    need(dict(counts)==dict(java_signatures=10,c_signatures=50,jni_libraries=124,
                           stack_queries=50,identical_link_pairs=620,x64_stack_callers=96),"coverage")
    need(tools=={key:pin(path.read_bytes()) for key,path in paths.items()},"tool changed")
    return dict(schema="hepta.hia.typed-interface-abi.v1",status="PASS",
                sources={f.name:pin(f.read_bytes()) for f in
                         (Path(__file__),HERE/"typed_portable.py",HERE/"typed_proof.py",HERE/"typed_linux.py")},
                tools=tools,solver=z.get_version_string(),
                counts=dict(counts),index=p.INDEX_SHA256,signatures=shapes,
                linked_images_sha256=pin(json.dumps(details,sort_keys=True,separators=(",",":")).encode()),
                application_installed=False,jvm_native_method_executed=False,
                linked_target_executed=False,device_connected=False,code_signed=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--products",type=Path,required=True)
    for key,name in (("clang","clang"),("ld64","ld64.lld"),("lldlink","lld-link"),
                     ("javac","javac"),("javap","javap")):
        parser.add_argument("--"+key,default=name)
    opts=parser.parse_args()
    with TemporaryDirectory(prefix="hia-abi-") as d:
        print(json.dumps(trial(opts,Path(d)),sort_keys=True,indent=2))
