"""Static object and shared image binding for both Linux weighted wrappers."""
from hashlib import sha256
from io import BytesIO
import struct
from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection

# Indexed by whether this is the x86-64 pair.
CLIENT = {True:"2fc3debfa980d21f9928007513436389ea005be39339b3d5fa700e2ebb225365",
          False:"7a675c83f0a6ee536bc23c4b498eeb14b02210b0f0c791d8063e0fa41fe9813e"}
SHARED = {True:"2690b30095d21088f58375fd9ae24083ff679b6ef1ece35f85196cde8c9e2cfe",
          False:"545b8c2d3bcd0d79e93f1f1a6bd838b93d1c7281131d53ba70977b3d801badd7"}


def sha(data):
    return sha256(data).hexdigest()


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def parse(raw, x86, kind):
    elf = ELFFile(BytesIO(raw))
    need((elf.elfclass,elf.little_endian,elf["e_type"],elf["e_machine"],elf["e_entry"],elf["e_flags"])
         == (64,True,kind,"EM_X86_64" if x86 else "EM_AARCH64",0,0), "ELF identity")
    return elf


def sym(s):
    return (s.name,s["st_info"]["bind"],s["st_info"]["type"],s["st_other"]["visibility"],
            s["st_shndx"],s["st_value"],s["st_size"])


def object_fixups(raw,x86,probe,base,addresses):
    elf = parse(raw,x86,"ET_REL")
    sec = elf.get_section_by_name
    text = bytearray(sec(".text").data())
    table = sec(".symtab")
    index = elf.get_section_index(".text")
    need(not elf.num_segments() and sec(".text")["sh_flags"]==6 and sec(".text")["sh_addr"]==0
         and sec(".note.GNU-stack")["sh_flags"]==0,"object layout")
    internal = "__hia_native_fn_0" if x86 else "__hia_aarch64_fn_0"
    offset = 190 if x86 else 228
    expected = []
    if not probe:
        expected.append((internal,"STB_LOCAL","STT_FUNC","STV_HIDDEN",index,0,offset))
    expected += [("hia_probe" if probe else "weighted","STB_GLOBAL","STT_FUNC","STV_DEFAULT",index,
                  0 if probe else offset,len(text) if probe else len(text)-offset),
                 ("weighted" if probe else "abort","STB_GLOBAL","STT_NOTYPE","STV_DEFAULT","SHN_UNDEF",0,0)]
    need([sym(s) for s in table.iter_symbols() if s["st_info"]["type"]=="STT_FUNC" or
          s["st_info"]["bind"]=="STB_GLOBAL"] == expected,"object symbols")
    rel, = [s for s in elf.iter_sections() if isinstance(s,RelocationSection)]
    wanted = ["weighted"] if probe else ["abort",internal]
    need(rel.is_RELA() and rel["sh_link"]==elf.get_section_index(".symtab")
         and rel["sh_info"]==index and rel.num_relocations()==len(wanted),"object RELA")
    sites = []
    for r, name in zip(rel.iter_relocations(),wanted):
        at = r["r_offset"]
        need(table.get_symbol(r["r_info_sym"]).name==name and
             (r["r_info_type"],r["r_addend"])==((4,-4) if x86 else (283,0)),"call relocation")
        delta = addresses[name] + r["r_addend"] - (base + at)
        if x86:
            need(text[at-1:at+4]==b"\xe8"+bytes(4),"PLT32 placeholder")
            struct.pack_into("<i",text,at,delta)
        else:
            need(at%4==delta%4==0 and -(1<<27)<=delta<(1<<27) and
                 text[at:at+4]==b"\0\0\0\x94","CALL26 placeholder")
            struct.pack_into("<I",text,at,0x94000000|((delta//4)&0x3ffffff))
        sites.append(dict(symbol=name,site=base+at-int(x86),target=addresses[name],
                          relocation="R_X86_64_PLT32" if x86 else "R_AARCH64_CALL26",addend=r["r_addend"]))
    if probe:
        need(sha(raw)==CLIENT[x86],"probe identity")
    return bytes(text),sites


def inspect(raw,x86,weighted,probe):
    elf = parse(raw,x86,"ET_DYN")
    sec = elf.get_section_by_name
    ph = list(elf.iter_segments())
    need([p["p_type"] for p in ph]==["PT_PHDR","PT_LOAD","PT_LOAD","PT_LOAD","PT_DYNAMIC",
          "PT_GNU_RELRO","PT_GNU_STACK"] and ph[6]["p_flags"]==6,"ELF program headers")
    loads = ph[1:4]
    align = 4096 if x86 else 65536
    need([p["p_flags"] for p in loads]==[4,5,6] and ph[5]["p_flags"]==4,"load permissions")
    for i,p in enumerate(loads):
        need(p["p_align"]==align and p["p_vaddr"]-p["p_offset"]==align*i
             and 0<p["p_filesz"]<=p["p_memsz"] and p["p_offset"]+p["p_filesz"]<=len(raw)
             and p["p_vaddr"]+p["p_memsz"]<=(i+1)*align,"load range")
    need(all(ph[5][k]==loads[2][k] for k in ("p_offset","p_vaddr","p_filesz","p_memsz")),
         "RELRO coverage")
    for s in elf.iter_sections():
        if s["sh_flags"] & 2 and s["sh_type"]!="SHT_NOBITS":
            need(sum(p["p_vaddr"]<=s["sh_addr"] and s["sh_addr"]+s["sh_size"]<=p["p_vaddr"]+p["p_filesz"]
                     and s["sh_addr"]-p["p_vaddr"]==s["sh_offset"]-p["p_offset"] for p in loads)==1,
                 "section to segment")
    d = sec(".dynamic")
    tags = list(d.iter_tags())
    need(d.data()==ph[4].data() and d["sh_addr"]==ph[4]["p_vaddr"]==loads[2]["p_vaddr"]
         and [t.soname for t in tags if t.entry.d_tag=="DT_SONAME"]==["libweighted.so"],"SONAME")
    pointers = {"DT_SYMTAB":".dynsym","DT_STRTAB":".dynstr","DT_GNU_HASH":".gnu.hash","DT_HASH":".hash",
                "DT_PLTGOT":".got.plt","DT_JMPREL":".rela.plt"}
    needed = {tag:sec(s)["sh_addr"] for tag,s in pointers.items()}
    needed.update(DT_SYMENT=24,DT_SONAME=26,DT_STRSZ=41,DT_FLAGS=8,DT_FLAGS_1=1,
                  DT_PLTRELSZ=24,DT_PLTREL=7,DT_NULL=0)
    need({t.entry.d_tag:t.entry.d_val for t in tags}==needed and len(tags)==len(needed)
         and d["sh_size"]==16*len(tags),"dynamic inventory")
    idx = elf.get_section_index(".text")
    text = sec(".text").data()
    start = sec(".text")["sh_addr"]
    need(start==loads[1]["p_vaddr"]==align+0x2c0 and sec(".text")["sh_flags"]==6,"text address")
    entry, probe_at, size = (190,288,277) if x86 else (228,336,336)
    helper = "__hia_native_fn_0" if x86 else "__hia_aarch64_fn_0"
    hidden, = sec(".symtab").get_symbol_by_name(helper)
    need(sym(hidden)==(helper,"STB_LOCAL","STT_FUNC","STV_HIDDEN",idx,start,entry),"private function")
    exports = {"weighted":start+entry,"hia_probe":start+probe_at}
    dyn = sec(".dynsym")
    need(dyn.num_symbols()==4 and sym(dyn.get_symbol(1))==
         ("abort","STB_GLOBAL","STT_NOTYPE","STV_DEFAULT","SHN_UNDEF",0,0),"abort import")
    for n,(name,address) in enumerate(exports.items(),2):
        expected = (name,"STB_GLOBAL","STT_FUNC","STV_DEFAULT",idx,address,
                    size-entry if n==2 else len(text)-probe_at)
        need(sym(dyn.get_symbol(n))==expected and all(sym(sec(h).get_symbol(name))==expected
             for h in (".hash",".gnu.hash")),"dynamic export")
    rela, = [s for s in elf.iter_sections() if isinstance(s,RelocationSection)]
    need(rela.name==".rela.plt" and rela.is_RELA() and rela["sh_link"]==elf.get_section_index(".dynsym")
         and rela["sh_info"]==elf.get_section_index(".got.plt"),"dynamic relocation")
    row, = rela.iter_relocations()
    slot = sec(".got.plt")["sh_addr"]+24
    need((row["r_offset"],row["r_info_type"],row["r_info_sym"],row["r_addend"])==
         (slot,7 if x86 else 1026,1,0),"JUMP_SLOT")
    need(slot%8==0 and loads[2]["p_vaddr"]<=slot and slot+8<=loads[2]["p_vaddr"]+loads[2]["p_filesz"]
         and sec(".got.plt")["sh_flags"]==3 and sec(".got.plt")["sh_size"]==32,"GOT bounds")
    plt = sec(".plt")
    need(plt["sh_flags"]==6 and plt["sh_size"]==(32 if x86 else 48)
         and loads[1].data()==text+bytes(5 if x86 else 12)+plt.data(),"PLT layout")
    stub = plt["sh_addr"]+(16 if x86 else 32)
    if x86:
        delta, = struct.unpack_from("<i",plt.data(),18)
        need(plt.data()[16:18]==b"\xff\x25" and stub+6+delta==slot,"RIP-relative abort slot")
        initial = (d["sh_addr"],0,0,stub+6)
    else:
        adrp,ldr,add,br = struct.unpack_from("<4I",plt.data(),32)
        pages = ((adrp>>5 & 0x7ffff)<<2) | (adrp>>29 & 3)
        pages -= (1<<21) if pages & 0x100000 else 0
        dest = (stub & -4096) + pages*4096
        need(adrp&0x9f00001f==0x90000010 and ldr & 0xffc003ff==0xf9400211
             and add & 0xffc003ff==0x91000210 and br==0xd61f0220
             and dest+(ldr>>10&4095)*8==dest+(add>>10&4095)==slot,"A64 abort slot")
        initial = (0,0,0,plt["sh_addr"])
    need(struct.unpack("<4Q",sec(".got.plt").data())==initial,"initial GOT")
    addresses = {**exports,helper:start,"abort":stub}
    linked,fix = object_fixups(weighted,x86,False,start,addresses)
    client,extra = object_fixups(probe,x86,True,start+probe_at,addresses)
    need(text==linked+b"\xcc"*(probe_at-size)+client,"resolved text")
    need(sha(raw)==SHARED[x86],"shared identity")
    report = dict(sha256=sha(raw),bytes=len(raw),exports=exports,hidden_body=start,
                  abort_plt=stub,abort_slot=slot,dynamic_relocations=["abort:JUMP_SLOT"],
                  input_relocations=fix+extra,needed=[],imports=["abort"],bind_now=True,
                  page_alignment=align,relro_covers_rw=True,load_flags=["R","RX","RW"],
                  text_sha256=sha(text),linked_hia_sha256=sha(linked),probe_sha256=sha(probe),
                  padding_bytes=probe_at-size)
    return report,linked,client
