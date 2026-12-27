"""Static GNU ld experiment. None of the files here are ever loaded."""
from collections import Counter
from pathlib import Path
from struct import iter_unpack,unpack_from
from inputs import sha,wire,need
from plan import PREFIX,symbol

FLAGS=["-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro","-z","now",
       "--build-id=none","--hash-style=both","--version-script=visible.list"]
SCRIPT=b"SECTIONS { .text : SUBALIGN(1) { first.o(.text) second.o(.text) wrappers.o(.text) } } INSERT AFTER .plt;\n"
TOOLS={"ld":Path("/usr/bin/ld").resolve(strict=True),"objdump":Path("/usr/bin/objdump").resolve(strict=True)}


def identity():
    from hepta.native_tool_identity import digest_executable
    return {k:digest_executable(path) for k,path in TOOLS.items()}


def tool(cwd,name,args,*,failure=False,limit=65536):
    from hepta.clang_capture import run_bounded
    result=run_bounded([str(TOOLS[name]),*args],cwd=cwd,timeout=60,stdout_limit=limit,stderr_limit=1<<20)
    if failure:
        need(result.returncode==1 and result.raw_stderr and not result.raw_stdout,"linker negative test")
        return result.raw_stderr
    need(result.returncode==0 and not result.raw_stderr,"GNU tool "+name)
    return result.raw_stdout


def publish_inputs(folder,inputs):
    for k,data in inputs.items():
        p=folder/k
        need(not p.exists() and p.parent==folder,"private path")
        p.write_bytes(data)
        p.chmod(0o600)


def symbols(sections,symtab,strtab):
    names=sections[strtab][1]
    for i,(at,info,vis,idx,addr,size) in enumerate(iter_unpack("<IBBHQQ",sections[symtab][1])):
        k=names[at:names.index(0,at)].decode("ascii")
        yield i,k,info,vis,idx,addr,size


def check(data,elf,pieces,entry,shared):
    from hepta.elf_shared_abi import inspect_owned_shared_elf
    abi=inspect_owned_shared_elf(data,(entry,))
    sections=elf.sections(data,3)
    need({k for k,(s,b) in sections.items() if s[2]&4}=={".text",".plt"},"executable sections")
    header,text=sections[".text"]
    base=header[3]
    need(base%16==0,"text start")
    text_index=list(sections).index(".text")
    layout={}
    for _,name,info,vis,idx,addr,length in symbols(sections,".symtab",".strtab"):
        if idx==text_index:
            expect=(18,0) if name==entry else (2,2) if name.startswith(PREFIX) and name not in shared else (2,0)
            need(name not in layout and (info,vis)==expect,"local binding")
            layout[name]=(addr,length)
    need(set(layout)==set(pieces),"one symbol per definition")
    dyn={i:name for i,name,info,vis,idx,addr,n in symbols(sections,".dynsym",".dynstr") if not idx}
    table,plt=sections[".plt"]
    targets={}
    slots=[]
    for i,(slot,tag,bias) in enumerate(iter_unpack("<QQq",sections[".rela.plt"][1]),start=1):
        name=dyn[tag>>32]
        pos=16*i
        need(name in elf.LIBC and name not in targets and slot not in slots and tag&0xffffffff==7 and bias==0
             and plt[pos:pos+2]==bytes.fromhex("ff25") and
             table[3]+pos+6+unpack_from("<i",plt,pos+2)[0]==slot,"PLT binding")
        slots.append(slot)
        targets[name]=table[3]+pos
    need(sorted(targets)==abi["unresolved_imports"] and len(plt)==16*(len(slots)+1),"libc only")
    links=[]
    imports=Counter()
    resolved={**targets,**{k:addr for k,(addr,_) in layout.items()}}
    cursor=0
    for name,(raw,edges) in pieces.items():
        addr,n=layout[name]
        need(addr==base+cursor and n==len(raw),"ordered owner ranges")
        fragment=text[cursor:cursor+n]
        done=0
        for off,target in edges:
            need(done<off<=n-4 and raw[off-1:off+4]==b"\xe8\x00\x00\x00\x00" and
                 fragment[done:off]==raw[done:off],"non-relocation byte")
            final=addr+off+4+unpack_from("<i",fragment,off)[0]
            need(final==resolved[target],"direct destination")
            links.append([name,off,target,final])
            if target in elf.LIBC:
                imports[target]+=1
            done=off+4
        need(fragment[done:]==raw[done:],"non-relocation suffix")
        cursor+=n
    need(cursor==len(text),"no executable padding")
    result=dict(image=sha(data),bytes=len(data),abi=abi,text=sha(text),plt=sha(plt),
            start=base,text_bytes=len(text),text_alignment=header[8],plt_start=table[3],length_plt=len(plt),
            exact_non_relocation_bytes=len(text)-len(links)*4,edges=sha(wire(links)),calls=len(links),
            definition_count=len(layout),libc_calls=dict(imports))
    return result,layout,resolved


def duplicate_or_missing(folder):
    missing=tool(folder,"ld",FLAGS+["first.o","wrappers.o","-lc","-o","missing.so"],failure=True)
    duplicate=tool(folder,"ld",FLAGS+["first.o","second.o","second.o","wrappers.o","-lc","-o","duplicate.so"],
                   failure=True)
    need(b"undefined reference" in missing and b"multiple definition" in duplicate and
         not (folder/"missing.so").exists() and not (folder/"duplicate.so").exists(),"link controls")
    return ["missing_second_undefined","duplicate_second_definitions"]


def link(folder,pieces,closed,shards,entry,shared,elf):
    before=identity()
    files=dict(shards,**{"program.o":closed,"order.ld":SCRIPT,"visible.list":
                        ("{ global: "+entry+"; local: *; };\n").encode("ascii")})
    publish_inputs(folder,files)
    reports={}
    pair=[]
    for output,objects in [("private.so",["program.o"]),("linked.so",["-T","order.ld",*shards])]:
        opts=FLAGS+objects+["-lc","-o",output]
        need(not tool(folder,"ld",opts),"quiet link")
        path=folder/output
        path.chmod(0o600)
        data=path.read_bytes()
        info,layout,resolved=check(data,elf,pieces,entry,shared if output=="linked.so" else set())
        reports[output]=dict(info,flags=opts)
        sec=elf.sections(data,3)
        # GNU ld emits the entry name and libc names in different string-table
        # orders. Require the same decoded dynamic symbols and string multiset.
        allocated={k:(h[3],body) for k,(h,body) in sec.items() if h[2]&2 and k not in {".dynstr",".dynsym"}}
        dynamic=list(symbols(sec,".dynsym",".dynstr"))
        strings=sorted(sec[".dynstr"][1].split(b"\x00"))
        pair.append((layout,resolved,allocated,dynamic,strings))
    need(pair[0]==pair[1],"byte-identical executable sections and destinations")
    negatives=duplicate_or_missing(folder)
    disasm=tool(folder,"objdump",["-d","-M","intel","--insn-width=16","-j",".text","linked.so"],limit=32<<20)
    need(all((folder/k).read_bytes()==v for k,v in files.items()) and (folder/"linked.so").read_bytes()==data
         and before==identity(),"stable tool and input")
    return data,layout,resolved,disasm,dict(paths=reports,gnu=before,linker_rejections=negatives,
               exact_sections=sorted(pair[0][2]),order_script=SCRIPT.decode(),disassembly_sha256=sha(disasm))
