"""Read back ld output, including every relocated .text byte and every call target."""
from hashlib import sha256
from pathlib import Path
import re
from struct import unpack_from,iter_unpack
from copy import deepcopy


def need(ok,why):
    if not ok:
        raise ValueError(why)


def sha(b):
    return sha256(b).hexdigest()


def verify(data,pieces,elf):
    from hepta.elf_shared_abi import inspect_owned_shared_elf
    abi=inspect_owned_shared_elf(data,("handoff",))
    sections=elf.sections(data,3)
    header,text=sections[".text"]
    base=header[3]
    names=list(sections)
    def symbols(symtab,strtab):
        strings=sections[strtab][1]
        for i,(at,info,vis,idx,vaddr,size) in enumerate(iter_unpack("<IBBHQQ",sections[symtab][1])):
            name=strings[at:strings.index(0,at)].decode("ascii")
            yield i,name,info,vis,idx,vaddr,size
    actual={}
    for _,name,info,vis,idx,vaddr,n in symbols(".symtab",".strtab"):
        if idx==names.index(".text"):
            need(name not in actual and (info,vis)==((18,0) if name=="handoff" else (2,2)),"private or public function")
            actual[name]=(vaddr,n)
    need(set(actual)==set(pieces),"closed body set")
    table={i:name for i,name,info,vis,idx,vaddr,n in symbols(".dynsym",".dynstr") if not idx}
    plt,sled=sections[".plt"]
    targets={}
    for i,(slot,tag,bias) in enumerate(iter_unpack("<QQq",sections[".rela.plt"][1]),start=1):
        name=table[tag>>32]
        start=i*16
        expected=plt[3]+start
        need(name in elf.LIBC and name not in targets and tag&0xffffffff==7 and bias==0 and
             sled[start:start+2]==bytes.fromhex("ff25") and
             expected+6+unpack_from("<i",sled,start+2)[0]==slot,"PLT resolution")
        targets[name]=expected
    need(sorted(targets)==abi["unresolved_imports"],"dynamic imports")
    offset=0
    edges=0
    private=0
    for name,(f,calls) in pieces.items():
        start,n=actual[name]
        need(start==base+offset and len(f)==n,"exact symbol layout")
        emitted=text[offset:offset+n]
        last=0
        for pos,to in calls:
            need(last<pos<=n-4 and f[pos-1]==232 and f[pos:pos+4]==bytes(4) and
                 emitted[last:pos]==f[last:pos],"function bytes")
            target=actual[to][0] if to in actual else targets[to]
            need(start+pos+4+unpack_from("<i",emitted,pos)[0]==target,"direct call target")
            last=pos+4
            edges+=1
            private+=int(to in actual)
        need(emitted[last:]==f[last:],"trailing function bytes")
        offset+=n
    need(offset==len(text) and edges==4142 and private==3652,"complete coverage")
    return dict(abi=abi,functions=len(actual),resolved_calls=edges,local_calls=private,libc_calls=edges-private,
                linked_text_sha256=sha(text),non_relocation_bytes_compared=len(text)-4*edges,
                image_sha256=sha(data),image_bytes=len(data),entrypoints={k:list(actual[k]) for k in
                ("handoff","controller","A_0","B_0","B_1","B_77")})


def bad_maps(data,pieces,elf):
    outcomes={}
    def attempt(name,changed,why):
        try:
            verify(data,changed,elf)
        except ValueError as exc:
            need(str(exc)==why,"wrong negative reason")
            outcomes[name]=why
        else:
            raise ValueError("unexpectedly admitted mapping")
    for label,at,to in (("b_before_a","A_0","B_0"),("bypass_gate","B_0","B_77"),("duplicate_a","B_0","A_0")):
        copy=deepcopy(pieces)
        body,edges=copy["controller"]
        copy["controller"]=(body,[(p,to if fn==at else fn) for p,fn in edges])
        attempt(label,copy,"direct call target")
    missing=dict(pieces)
    del missing["B_0"]
    attempt("missing_gate",missing,"closed body set")
    swapped=dict(pieces)
    swapped["A_0"],swapped["B_0"]=pieces["B_0"],pieces["A_0"]
    attempt("wrong_owner_range",swapped,"exact symbol layout")
    return outcomes


def link(path,obj,pieces,elf):
    from hepta.clang_capture import run_bounded
    from hepta.native_tool_identity import digest_executable
    ld=Path("/usr/bin/ld").resolve(strict=True)
    dis=Path("/usr/bin/objdump").resolve(strict=True)
    before=[digest_executable(p) for p in (ld,dis)]
    flags=["-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro","-z","now",
           "--build-id=none","--hash-style=both","closed.o","-lc","-o","closed.so"]
    path=path.resolve()
    src=path/"closed.o"
    image=path/"closed.so"
    src.write_bytes(obj)
    res=run_bounded([str(ld),*flags],cwd=path,timeout=60,stdout_limit=65536,stderr_limit=1<<20)
    need(not res.returncode and not res.stderr and not res.stdout and src.read_bytes()==obj,"GNU ld")
    data=image.read_bytes()
    audit=verify(data,pieces,elf)
    negative=bad_maps(data,pieces,elf)
    blocks={}
    for name in ("handoff","controller","B_0"):
        disas=run_bounded([str(dis),"-d","--no-show-raw-insn","--disassemble="+name,"closed.so"],
                cwd=path,timeout=10,stdout_limit=65536,stderr_limit=65536)
        need(not disas.returncode and not disas.stderr,"GNU objdump")
        entries=re.findall(r'^\s*([0-9a-f]+):\s+call\s+([0-9a-f]+) <(\w+)(?:@plt)?>\s*$',disas.stdout,re.M)
        targets=[(int(pos,16)-audit["entrypoints"][name][0]+1,label) for pos,addr,label in entries]
        need(targets==pieces[name][1],"independent disassembly")
        blocks[name]=dict(output_sha256=sha(disas.stdout.encode()),non_libc_targets=[v for p,v in targets if v not in elf.LIBC])
    need(blocks["B_0"]["non_libc_targets"]==["B_1","B_77"],"admission then original controller")
    need(before==[digest_executable(p) for p in (ld,dis)] and image.read_bytes()==data,"stable GNU tools and image")
    audit.update(negative=negative,disassembly=blocks,ld_sha256=before[0],objdump_sha256=before[1],flags=flags)
    return image,audit
