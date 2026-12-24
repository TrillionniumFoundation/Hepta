"""Direct deterministic AMD64 COFF with ordinary unwind tables; no ELF input."""
from __future__ import annotations
import re,struct
NAME=re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,191}\Z")

def need(v,msg):
    if not v:raise ValueError(msg)


def write_coff(text,functions,calls):
    """Functions provide exact text extents and per-prologue unwind actions.

    REL32 text calls use zero addend in the actual field. .pdata references
    begin/end/unwind static symbols via ADDR32NB with zero in each field.
    """
    need(type(text) is bytes and 0<len(text)<=16<<20,"bounded actual text")
    names=set();syms=[];indexes={};strings=bytearray(b"\0"*4)
    def symbol(name,value,section,typ,storage):
        need(type(name) is str and NAME.fullmatch(name) and name not in names,
             "ordinary unique COFF symbol")
        names.add(name);indexes[name]=len(syms)
        raw=name.encode("ascii")
        field=raw.ljust(8,b"\0") if len(raw)<=8 else struct.pack("<II",0,len(strings))
        if len(raw)>8:strings.extend(raw+b"\0")
        syms.append(struct.pack("<8sIhHBB",field,value,section,typ,storage,0))
    xdata=bytearray();pdata=bytearray();pr=[]
    cursor=0;defined=set()
    for i,row in enumerate(functions):
        name,begin,size,public,frame,prolog,offset=row
        need(begin==cursor and size>0 and begin+size<=len(text) and frame%16==0
             and 32<=frame<=65536 and prolog==offset and prolog<=255 and type(public) is bool,
             "complete ordered fixed function and unwind extent")
        cursor+=size;defined.add(name)
        symbol(name,begin,1,0x20,2 if public else 3)
        end_name="__hia_win_end_"+str(i);unwind_name="__hia_win_unwind_"+str(i)
        symbol(end_name,cursor,1,0,3);symbol(unwind_name,len(xdata),2,0,3)
        # version 1, no handler, no official frame register; the fixed stack
        # uses RBP privately. Actual pushes RDI,RSI,RBP, one stack allocation.
        if frame<=128:
            codes=bytes((offset,((frame//8-1)<<4)|2,3,0x50,2,0x60,1,0x70))
        else:
            codes=bytes((offset,1))+struct.pack("<H",frame//8)+bytes((3,0x50,2,0x60,1,0x70))
        count=len(codes)//2
        xdata.extend(bytes((1,prolog,count,0))+codes+bytes(2*(count%2)))
        at=len(pdata);pdata.extend(bytes(12))
        for j,t in enumerate((name,end_name,unwind_name)):
            pr.append((at+4*j,t,3)) # IMAGE_REL_AMD64_ADDR32NB
    need(cursor==len(text),"full exact text partition")
    cr=[]
    for offset,name in calls:
        need(0<offset<=len(text)-4 and text[offset-1:offset+4]==b"\xe8\0\0\0\0","actual REL32 call field")
        cr.append((offset,name,4))
    need(len({r[0] for r in cr})==len(cr) and len(cr)<65535 and len(pr)<65535,"bounded actual relocation inventory")
    for name in sorted({r[1] for r in cr}-defined):symbol(name,0,0,0,2)
    def reloc(rows):return b"".join(struct.pack("<IIH",o,indexes[n],t) for o,n,t in rows)
    sections=[(".text",text,reloc(cr),0x60500020),(".xdata",bytes(xdata),b"",0x40300040),
              (".pdata",bytes(pdata),reloc(pr),0x40300040)]
    raw=bytearray(bytes(20+40*len(sections)));headers=[]
    for name,data,rel,ch in sections:
        raw.extend(bytes((-len(raw))%4));at=len(raw);raw.extend(data)
        rat=len(raw) if rel else 0;raw.extend(rel)
        headers.append(struct.pack("<8sIIIIIIHHI",name.encode().ljust(8,b"\0"),0,0,len(data),at,rat,0,len(rel)//10,0,ch))
    raw.extend(bytes((-len(raw))%4));symoff=len(raw);raw.extend(b"".join(syms))
    struct.pack_into("<I",strings,0,len(strings));raw.extend(strings)
    raw[:20]=struct.pack("<HHIIIHH",0x8664,len(sections),0,symoff,len(syms),0,0)
    raw[20:20+40*len(sections)]=b"".join(headers)
    need(len(raw)<=64<<20,"retained maximum object bytes")
    return bytes(raw)
