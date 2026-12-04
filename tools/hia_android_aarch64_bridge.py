"""Explicit Android container for the frozen Linux v9 SHA-word object.

This is a reference artifact bridge, not a self-hosted Android compiler. The
original Core, all 36 original caller observations and complete object are
immutable. NDK compiles only the retained finite allocator and OS observer.
Every CALL26 and every other business byte is checked in the linked PIE.
No function in this module executes an ELF, opens a socket or contacts a device.
"""
from __future__ import annotations
from hashlib import sha1, sha256
import io
import json
from pathlib import PurePosixPath
import re
import struct
import tarfile
import zipfile

PROFILE = "hepta.hia.android-aarch64-linux-object-bridge.v1"
PACKAGE = "org.hepta.directarm64.v9"
SOURCE = "7c8ab109a90ef91361fef325013355bfa8e96462"
LEGACY_SOURCE = "0c58990a73875458c913a6639da910e5dac33af9"
ZIP_BYTES = 1230990
ZIP_SHA256 = "cc1eaaa34242fa73926918cbd4ee94473535e7870e43e1e34bb8618c2fa73901"
TAR_SHA256 = "3a8b533e149fb97dd03c75978f8ac1ca39cce9c2f9b0320b8eb70d867ec5fc97"
CORE_SHA256 = "628e1e4f9f6e5637ffd7e11b3230cb8462372a3def1969c48af77dac547a8454"
OBJECT_SHA256 = "b3e80b5133a3d98e199a89506581d0fc97035e02945a447ddd8d946993824fb3"
TEXT_SHA256 = "56e3743f0ca69e57d14c3b068865151c77c4f654d63c28e2acf287f9281218c7"
RUNTIME_SHA256 = "b00901121124318255e6996d88a505fb5d7d8123764fdef737b1aee2d2c9a690"
CALLER_SHA256 = "923dee11b77d495a1b127e446126f59531e6419afc62c75e36f03bff96e1ac0c"
JAVA_SHA256 = "35d2ccc48fb8ddbe606d9ab5b37e7c8a807ffc00dd2848f786d3de1f98b6e736"
MANIFEST_SHA256 = "cf650d03ab812163985dcf2ce6a13eece9731c6b79ff39096b3df9da22d87624"
PAIR_INPUTS = ((0,0),(0,1),(165,55),(165,56),(255,63),(97,64),(97,65),(127,127),(49,128))
IDENT = b"\x7fELF" + bytes((2,1,1,0)) + bytes(8)
MAX_IMAGE = 64 << 20
BEGIN, END = "__hia_arm_payload_begin", "__hia_arm_payload_end"


def need(condition, message):
    if not condition:
        raise ValueError("Android AArch64 bridge: " + message)


def pin(raw):
    need(type(raw) is bytes, "immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()


def original_inputs(raw):
    """Read the entire immutable original artifact before selecting the case."""
    need(type(raw) is bytes and len(raw)==ZIP_BYTES and sha256(raw).hexdigest()==ZIP_SHA256,
         "complete original Linux artifact identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        need(len(infos)==1 and infos[0].filename=="hia-direct-aarch64-native.tar.gz",
             "original ZIP inventory")
        archived=z.read(infos[0])
    need(len(archived)==1310006 and sha256(archived).hexdigest()==TAR_SHA256,
         "original complete tar identity")
    rows={}; selected={}; total=0
    with tarfile.open(fileobj=io.BytesIO(archived),mode="r:gz") as archive:
        for member in archive:
            name=member.name
            need(not PurePosixPath(name).is_absolute() and ".." not in PurePosixPath(name).parts,
                 "archive path")
            if member.isdir():
                continue
            need(member.isfile() and name not in rows and member.size<=16<<20,
                 "original ordinary unique archive member")
            content=archive.extractfile(member).read()
            need(len(content)==member.size, "complete archive member")
            rows[name]={**pin(content),"mode":member.mode};total+=len(content)
            prefix="hia-direct-aarch64-native/shipping-sha256-word/"
            if name.startswith(prefix):
                selected[name[len(prefix):]]=content
            elif name=="hia-direct-aarch64-native/REPORT.json":
                selected["parent-report.json"]=content
    need(len(rows)==904 and total==14222061, "complete original archive denominator")
    need(set(selected)=={"RESULT.json","SCENARIO.json","core.json","core.o",
         "input-execution.json","link.ld","object.json","program.elf","runtime.c",
         "runtime.o","parent-report.json"}, "original selected input inventory")
    for name,digest in (("core.json",CORE_SHA256),("core.o",OBJECT_SHA256),("runtime.c",RUNTIME_SHA256)):
        need(sha256(selected[name]).hexdigest()==digest, "original "+name)
    metadata=json.loads(selected["object.json"])
    need(metadata["object_sha256"]==OBJECT_SHA256 and metadata["supplied_core_sha256"]==CORE_SHA256
         and metadata["text_sha256"]==TEXT_SHA256 and metadata["exports"]==["digest"]
         and metadata["external_object_compiler_or_assembler"] is False
         and metadata["llvm_imported"] is False, "original object provenance")
    spec=json.loads(selected["SCENARIO.json"])
    need(spec["name"]=="shipping-sha256-word" and spec["expected_returncode"]==0
         and spec["counters"]==[104,104,0,0] and len(spec["rows"])==36,
         "original full finite observations")
    supplied=json.loads(selected["core.json"])
    need(supplied==spec["document"], "complete supplied Core relation")
    return selected, {"source":SOURCE,"zip":pin(raw),"tar":pin(archived),
                      "archive_members":904,"archive_bytes":total,"inventory":rows,
                      "selected":{name:pin(value) for name,value in selected.items()}}


def elf(raw,kind):
    need(type(raw) is bytes and 64<=len(raw)<=MAX_IMAGE,"complete bounded ELF")
    h=struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
    need(h[0]==IDENT and h[1:4]==(kind,183,1) and h[7]==0 and h[8]==64,"ELF identity")
    ph_at,sh_at,ph_size,ph_count,sh_size,sh_count,name_index=h[5],h[6],*h[9:]
    need(sh_size==64 and 1<=sh_count<=4096 and 0<name_index<sh_count and
         64<=sh_at<=len(raw) and sh_count<=(len(raw)-sh_at)//64,"section table")
    if kind==1:
        need(h[4]==ph_at==ph_size==ph_count==0,"relocatable header")
    else:
        need(ph_size==56 and 1<=ph_count<=4096 and 64<=ph_at<=len(raw) and
             ph_count<=(len(raw)-ph_at)//56,"program table")
    sections=[struct.unpack_from("<IIQQQQIIQQ",raw,sh_at+64*n) for n in range(sh_count)]
    need(sections[0]==(0,)*10,"null section")
    for s in sections[1:]:
        need(s[8]==0 or s[8]<=1<<30 and s[8]&(s[8]-1)==0,"section alignment")
        if s[1]!=8:need(s[4]<=len(raw) and s[5]<=len(raw)-s[4],"section file extent")
    def string(table,at):
        need(type(at) is int and 0<=at<len(table),"string offset")
        end=table.find(b"\0",at);need(end>=at,"string terminator")
        return table[at:end].decode("ascii")
    names=sections[name_index];need(names[1]==3,"section-name table")
    strings=raw[names[4]:names[4]+names[5]]
    named=[(string(strings,s[0]),s) for s in sections]
    tables=[(i,s) for i,s in enumerate(sections) if s[1]==2]
    need(len(tables)==1,"one complete static symbol table")
    sym_index,sym=tables[0]
    need(sym[9]==24 and sym[5]%24==0 and 1<=sym[5]//24<=65536 and
         0<sym[6]<len(sections) and sections[sym[6]][1]==3,"symbol/string table")
    t=sections[sym[6]];strings=raw[t[4]:t[4]+t[5]];symbols=[]
    for at in range(sym[4],sym[4]+sym[5],24):
        name,info,other,section,value,size=struct.unpack_from("<IBBHQQ",raw,at)
        symbols.append((string(strings,name),info,other,section,value,size))
    need(symbols[0]==("",0,0,0,0,0),"null symbol")
    programs=[struct.unpack_from("<IIQQQQQQ",raw,ph_at+56*n) for n in range(ph_count)]
    return h,sections,named,symbols,programs,sym_index


def object_contract(raw):
    need(pin(raw)=={"bytes":44680,"sha256":OBJECT_SHA256},"frozen complete original object")
    _,sections,named,symbols,_,sym_index=elf(raw,1)
    need([n for n,_ in named]==["",".text",".rela.text",".symtab",".strtab",
                              ".shstrtab",".note.GNU-stack"],"original section inventory")
    text=sections[1];rela=sections[2]
    need(text[1:4]==(1,6,0) and text[5]==40472 and rela[1]==4 and rela[6:8]==(sym_index,1)
         and rela[9]==24 and rela[5]%24==0,"original text/relocation relation")
    code=raw[text[4]:text[4]+text[5]];need(sha256(code).hexdigest()==TEXT_SHA256,"full original text")
    functions=[s for s in symbols if s[3]==1 and s[1]&15==2]
    ordered=sorted(functions,key=lambda s:s[4]);cursor=0
    for s in ordered:
        need(s[4]==cursor and s[5]>0 and s[4]%4==s[5]%4==0,"full function coverage")
        cursor+=s[5]
    need(cursor==len(code) and len(functions)==7,"complete function inventory")
    imports={s[0] for s in symbols if s[0] and s[3]==0}
    need(imports=={"abort","calloc","free","memset"},"closed allocator imports")
    relocs=[];seen=set();external=0
    for at in range(rela[4],rela[4]+rela[5],24):
        offset,info,addend=struct.unpack_from("<QQq",raw,at);index=info>>32
        need(info&0xffffffff==283 and addend==0 and index<len(symbols) and
             offset%4==0 and 0<=offset<=len(code)-4 and offset not in seen and
             code[offset:offset+4]==b"\0\0\0\x94","original exact CALL26")
        seen.add(offset);s=symbols[index];need(s[0] and s[3] in (0,1),"call target")
        external+=s[3]==0;relocs.append((offset,s[0]));
    need(len(relocs)==131 and external==13,"all 118 internal and 13 external relocations")
    return code,functions,relocs


def bind_payload(binary,original,*,kind=3,anchors=True):
    """Pure complete text relation; kind=2 is only for the retained Linux control."""
    need(type(kind) is int and kind in (2,3) and type(anchors) is bool,"explicit ELF profile")
    code,functions,relocs=object_contract(original)
    h,sections,named,symbols,programs,_=elf(binary,kind)
    def one(name):
        rows=[s for s in symbols if s[0]==name]
        need(len(rows)==1,"unique final symbol "+name)
        s=rows[0];need(0<s[3]<len(sections) and s[1]>>4 in (0,1),"defined nonweak symbol "+name)
        return s
    first=one(functions[0][0]);base=first[4]-functions[0][4]
    sec=sections[first[3]]
    need(sec[2]&7==6 and sec[3]<=base and len(code)<=sec[5] and
         base-sec[3]<=sec[5]-len(code),"whole allocated RX business section")
    file_at=sec[4]+base-sec[3]
    for name,info,other,index,value,size in functions:
        got=one(name)
        need(got[1]&15==2 and got[3]==first[3] and got[4]==base+value and got[5]==size,
             "all final function extents "+name)
    if anchors:
        b,e=one(BEGIN),one(END)
        need(b[3]==e[3]==first[3] and b[4]==base and e[4]==base+len(code)
             and b[5]==e[5]==0 and named[first[3]][0]==".hia_payload","explicit payload anchors")
    expected=bytearray(code);observed=[]
    for offset,name in relocs:
        target=one(name);ts=sections[target[3]]
        need(target[1]&15==2 and target[5]>0 and ts[2]&7==6 and
             ts[3]<=target[4] and target[5]<=ts[5] and target[4]-ts[3]<=ts[5]-target[5],
             "resolved CALL26 target is full ordinary code")
        displacement=target[4]-(base+offset)
        need(displacement%4==0 and -(1<<27)<=displacement<(1<<27),"CALL26 exact range")
        word=0x94000000|((displacement//4)&0x3ffffff)
        struct.pack_into("<I",expected,offset,word)
        observed.append({"offset":offset,"symbol":name,"target_vaddr":target[4],"word":word})
    payload=binary[file_at:file_at+len(code)]
    need(payload==bytes(expected),"every final business byte including all CALL26 words")
    return {"payload_bytes":len(payload),"payload_sha256":sha256(payload).hexdigest(),
            "payload_file_offset":file_at,"payload_vaddr":base,
            "public_entry_vaddrs":{"digest":one("digest")[4]},"relocations":observed,
            "original_text_sha256":TEXT_SHA256,"nonrelocated_bytes_equal":True},(h,sections,named,symbols,programs)


def inspect_android(binary,original):
    binding,parsed=bind_payload(binary,original,kind=3,anchors=True)
    h,sections,named,symbols,programs=parsed
    need(not any(p[0]==3 for p in programs),"no dynamic interpreter")
    need(not any(s[1] in (4,9,19) and s[5] for s in sections),"no runtime relocations")
    need(not any(s[0] and s[3]==0 for s in symbols),"no unresolved symbol")
    starts=[s for s in symbols if s[0]=="_start"]
    need(len(starts)==1 and starts[0][1]&15==2 and h[4]==starts[0][4],"bound process entry")
    loads=[];stacks=[]
    for p in programs:
        typ,flags,at,addr,physical,size,memory,align=p
        need(at<=len(binary) and size<=len(binary)-at and size<=memory,"complete segment")
        if typ==1:
            need(flags&3!=3 and align>=16384 and align&(align-1)==0 and
                 at%align==addr%align,"16-KiB compatible non-WX load")
            loads.append(p)
        if typ==0x6474e551:stacks.append(p)
    need(len(stacks)==1 and stacks[0][1]==6,"nonexecuting stack")
    for addr,size in ((h[4],starts[0][5]),(binding["payload_vaddr"],binding["payload_bytes"])):
        need(sum(p[1]==5 and p[3]<=addr and size<=p[5] and addr-p[3]<=p[5]-size
                 for p in loads)==1,"unique file-backed RX extent")
    dynamic=[p for p in programs if p[0]==2];dsects=[s for s in sections if s[1]==6]
    need(len(dynamic)==len(dsects)<=1,"dynamic metadata inventory")
    if dynamic:
        p,s=dynamic[0],dsects[0]
        need(p[2]==s[4] and p[5]==s[5] and 0<p[5]<=65536 and p[5]%16==0,"dynamic extent")
        allowed={0,4,5,6,10,11,16,21,30,0x6ffffef5,0x6ffffffb};ended=False
        for at in range(p[2],p[2]+p[5],16):
            tag,value=struct.unpack_from("<QQ",binary,at)
            need(tag in allowed and (not ended or (tag,value)==(0,0)),"no loader callbacks or dependencies")
            if tag==0:need(value==0,"dynamic null");ended=True
            if tag==21:need(value==0,"dynamic debugger pointer")
            if tag==30:need(value&4==0,"text relocations forbidden")
        need(ended,"dynamic terminator")
    return {"schema":PROFILE,**binding,"final_bytes":len(binary),
            "final_elf_sha256":sha256(binary).hexdigest(),"source":SOURCE,
            "original_object_sha256":OBJECT_SHA256,"core_sha256":CORE_SHA256,
            "no_dynamic_linker":True,"no_needed_libraries":True,"no_runtime_relocations":True,
            "host_runtime":"retained-finite-allocator-and-owned-syscall-observer",
            "business_host_compiler":False,"native_android_execution":False}
