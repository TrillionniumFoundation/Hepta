"""Closed ELF input and output checks for the two Android arm64 link modes."""
from hashlib import sha256
from io import BytesIO
import struct
from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection
from probe import disassemble

PROBE = "7a675c83f0a6ee536bc23c4b498eeb14b02210b0f0c791d8063e0fa41fe9813e"
BODY = "c0b48688bec2fa435e8d6a72fa866b1ca105914b5f6f47cd4682625873ea39ab"
PINS = {"local":"bcd5a4238f1f744b2def8d0586d1c9b981b26e1417927caf32a101f755f9e77c",
        "plt":"831a9e266ac2fd925e44ce742e5aa5231e4bfc425258dfc44df7aafa39cb9f9e"}


def sha(data):
    return sha256(data).hexdigest()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def parse(data, kind):
    e = ELFFile(BytesIO(data))
    need((e.elfclass,e.little_endian,e["e_machine"],e["e_type"],e["e_flags"],e["e_entry"])
         == (64,True,"EM_AARCH64",kind,0,0), "ELF header")
    return e


def symbol(s):
    return (s.name,s["st_info"]["bind"],s["st_info"]["type"],s["st_other"]["visibility"],
            s["st_shndx"],s["st_value"],s["st_size"])


def object_text(data, probe):
    e = parse(data,"ET_REL")
    text = e.get_section_by_name(".text")
    index = e.get_section_index(".text")
    sym = e.get_section_by_name(".symtab")
    need(not e.num_segments() and text["sh_flags"]==6 and text["sh_addr"]==0
         and e.get_section_by_name(".note.GNU-stack")["sh_flags"]==0,"object text")
    exports = [symbol(s) for s in sym.iter_symbols() if s["st_info"]["bind"]!="STB_LOCAL"]
    rel, = [s for s in e.iter_sections() if isinstance(s,RelocationSection)]
    need(rel.name==".rela.text" and rel.is_RELA() and rel["sh_info"]==index
         and rel["sh_link"]==e.get_section_index(".symtab"),"object relocation table")
    if probe:
        need(exports==[("hia_probe","STB_GLOBAL","STT_FUNC","STV_DEFAULT",index,0,20),
                       ("weighted","STB_GLOBAL","STT_NOTYPE","STV_DEFAULT","SHN_UNDEF",0,0)],"probe symbols")
        r, = rel.iter_relocations()
        need((r["r_offset"],r["r_info_type"],r["r_info_sym"],r["r_addend"])==(8,283,4,0)
             and sym.get_symbol(4).name=="weighted" and text.data()[8:12]==b"\0\0\0\x94","CALL26")
    else:
        need(exports==[("weighted","STB_GLOBAL","STT_FUNC","STV_DEFAULT",index,0,164)]
             and rel.num_relocations()==0,"HIA symbol or relocations")
    need(sha(data)==(PROBE if probe else BODY),"object identity")
    return text.data()


def segments(e, size):
    all_ph = list(e.iter_segments())
    need([p["p_type"] for p in all_ph]==["PT_PHDR","PT_LOAD","PT_LOAD","PT_LOAD","PT_DYNAMIC",
         "PT_GNU_RELRO","PT_GNU_STACK"] and all_ph[-1]["p_flags"]==6, "program headers")
    loads = all_ph[1:4]
    need([p["p_flags"] for p in loads]==[4,5,6] and all_ph[5]["p_flags"]==4, "permissions")
    for p in loads:
        need(p["p_align"]==16384 and (p["p_vaddr"]-p["p_offset"])%16384==0
             and 0<p["p_filesz"]<=p["p_memsz"] and p["p_filesz"]+p["p_offset"]<=size, "PT_LOAD layout")
    need(all(all_ph[5][k]==loads[2][k] for k in ("p_offset","p_vaddr","p_filesz","p_memsz")),
         "RELRO coverage")
    need(all_ph[4].data()==e.get_section_by_name(".dynamic").data()
         and all_ph[4]["p_vaddr"]==loads[2]["p_vaddr"],"PT_DYNAMIC")
    pages = {}
    for page in (4096,16384):
        intervals = [(p["p_vaddr"] & -page,(p["p_vaddr"]+p["p_memsz"]+page-1)&-page) for p in loads]
        need(intervals[0][0]==0 and intervals[-1][1]==0xc000 and
             all(end<=start for (_,end),(start,_) in zip(intervals,intervals[1:])), "page overlap")
        pages[page]=intervals
    for s in e.iter_sections():
        if s["sh_flags"] & 2 and s["sh_type"]!="SHT_NOBITS":
            need(sum(p["p_vaddr"]<=s["sh_addr"] and
                     s["sh_addr"]+s["sh_size"]<=p["p_vaddr"]+p["p_filesz"] and
                     s["sh_addr"]-p["p_vaddr"]==s["sh_offset"]-p["p_offset"] for p in loads)==1,
                 "section and segment disagree")
    return loads,pages


def inspect(data, mode, body, caller):
    dynamic = mode=="plt"
    e = parse(data,"ET_DYN")
    loads,pages = segments(e,len(data))
    sec = e.get_section_by_name
    text = sec(".text").data()
    start = sec(".text")["sh_addr"]
    need(start==loads[1]["p_vaddr"]==(0x4290 if dynamic else 0x4280)
         and sec(".text")["sh_flags"]==6 and len(text)==196 and text[20:32]==bytes(12)
         and text[32:]==body,"linked text")
    dyn = sec(".dynamic")
    tags = list(dyn.iter_tags())
    named = [t.soname for t in tags if t.entry.d_tag=="DT_SONAME"]
    need(named==["libcheck.so"],"SONAME")
    expected = {"DT_SONAME":20,"DT_FLAGS":8,"DT_FLAGS_1":1,"DT_SYMENT":24,
                "DT_SYMTAB":sec(".dynsym")["sh_addr"],"DT_STRTAB":sec(".dynstr")["sh_addr"],
                "DT_STRSZ":sec(".dynstr")["sh_size"],"DT_GNU_HASH":sec(".gnu.hash")["sh_addr"],
                "DT_HASH":sec(".hash")["sh_addr"],"DT_NULL":0}
    if dynamic:
        expected.update(DT_JMPREL=sec(".rela.plt")["sh_addr"],DT_PLTRELSZ=24,DT_PLTREL=7,
                        DT_PLTGOT=sec(".got.plt")["sh_addr"])
    need(len(tags)==len(expected) and dyn["sh_size"]==16*len(tags) and
         {t.entry.d_tag:t.entry.d_val for t in tags}==expected,"dynamic tags or binding")
    sym = sec(".dynsym")
    exports = {"hia_probe":start,"weighted":start+32}
    need(sym.num_symbols()==3,"dynamic export count")
    for i,(name,address) in enumerate(exports.items(),1):
        row = (name,"STB_GLOBAL","STT_FUNC","STV_DEFAULT",e.get_section_index(".text"),address,
               20 if i==1 else 164)
        need(symbol(sym.get_symbol(i))==row and all(symbol(sec(k).get_symbol(name))==row
             for k in (".hash",".gnu.hash")),"dynamic symbol resolution")
    rels = [s for s in e.iter_sections() if isinstance(s,RelocationSection)]
    need(len(rels)==int(dynamic),"dynamic relocation count")
    detail = dict(mode=mode,file_bytes=len(data),file_sha256=sha(data),exports=exports,text_sha256=sha(text),
                  pages=pages,load_flags=["R","RX","RW"],relro_covers_rw=True,needed=[],
                  bind_now=True,dynamic_relocations=int(dynamic))
    stub = None
    if dynamic:
        rel, = rels
        got = sec(".got.plt")
        need(rel.name==".rela.plt" and rel["sh_link"]==e.get_section_index(".dynsym")
             and rel["sh_info"]==e.get_section_index(".got.plt") and rel.is_RELA(),"RELA links")
        slot = got["sh_addr"]+24
        r, = rel.iter_relocations()
        need((r["r_info_type"],r["r_info_sym"],r["r_offset"],r["r_addend"]) == (1026,2,slot,0),
             "JUMP_SLOT")
        need(slot==0x8488 and loads[2]["p_vaddr"]<=slot and slot+8<=loads[2]["p_vaddr"]+loads[2]["p_filesz"]
             and got["sh_flags"]==3 and slot%8==0,"slot outside RELRO data")
        plt = sec(".plt")
        need(plt["sh_addr"]==0x4360 and plt["sh_flags"]==6 and plt["sh_size"]==48 and
             loads[1].data()==text+bytes(12)+plt.data(),"PLT layout")
        need(got.data()==bytes(24)+struct.pack("<Q",plt["sh_addr"]),"initial GOT")
        dest = plt["sh_addr"]+32
        stub = plt.data()[32:]
        detail.update(plt_entry=dest,plt_disassembly=disassemble(plt.data()),jump_slot=slot,
                      initial_slot=plt["sh_addr"],relocation_symbol="weighted",addend=r["r_addend"])
    else:
        need(loads[1].data()==text and not sec(".plt") and not sec(".got.plt"),"local-only call")
        dest = exports["weighted"]
    delta = dest-(start+8)
    need(delta%4==0 and -(1<<27)<=delta<(1<<27),"branch range")
    resolved = bytearray(caller)
    struct.pack_into("<I",resolved,8,0x94000000|((delta//4)&0x3ffffff))
    need(bytes(resolved)==text[:20],"CALL26 destination")
    need(sha(data)==PINS[mode],"linked image identity")
    detail.update(call_delta=delta,continuation=start+12)
    return text,stub,detail
