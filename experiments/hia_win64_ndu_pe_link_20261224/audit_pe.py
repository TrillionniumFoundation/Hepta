"""Independently bind the actual selected Win64 COFF to a CRT-importing PE DLL."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"hia_win64_ndu_word_object_20261224"))
from audit_object import parse,need,IMPORTS,PUBLIC
def sha(b):return hashlib.sha256(b).hexdigest()
def unpack(fmt,b,pos=0):return struct.unpack_from(fmt,b,pos)
def verify_pe(raw,pe):
    text,rows,rel=parse(raw)
    need(pe[:2]==b"MZ","MZ");e=unpack("<I",pe,60)[0];need(pe[e:e+4]==b"PE\0\0","PE signature")
    machine,nsec,time,symoff,num,opt,flags=unpack("<HHIIIHH",pe,e+4)
    b=e+24;need(machine==0x8664 and nsec==6 and time==0 and opt==240 and flags&0x2022==0x2022 and unpack("<H",pe,b)[0]==0x20b,"PE32+ AMD64 DLL")
    entry=unpack("<I",pe,b+16)[0];need(entry==0,"No DLL initializer")
    imagebase=unpack("<Q",pe,b+24)[0];align,filealign=unpack("<II",pe,b+32)
    image,headers=unpack("<II",pe,b+56);dllflags=unpack("<H",pe,b+70)[0]
    need(align==4096 and filealign==512 and imagebase%65536==0 and headers%filealign==0 and dllflags&0x160==0x160,"PE align and NX/DYNAMIC_BASE/HIGH_ENTROPY_VA flags")
    need(unpack("<I",pe,b+108)[0]==16,"16 PE directories")
    directories=[unpack("<II",pe,b+112+i*8) for i in range(16)]
    need(all(x==(0,0) for i,x in enumerate(directories) if i not in (0,1,3,12)),"Only exports/imports/exception/IAT; no TLS or base reloc")
    sections={}
    for i in range(nsec):
        name,vs,va,rs,off,pr,pl,nr,nl,character=unpack("<8sIIIIIIHHI",pe,b+opt+40*i)
        n=name.rstrip(b"\0").decode();need(n not in sections and va%align==0 and off%filealign==0 and rs%filealign==0 and 0<vs<=rs and headers<=off and off+rs<=symoff and va+vs<=image and pr==pl==nr==nl==0,"bounded aligned PE sections")
        need(character&0x80000000==0 and character&0x40000000 and (character&0x20000000!=0)==(n==".text"),"Only RX text, other sections read-only/nonexec")
        sections[n]=(va,vs,off,rs,character)
    need(set(sections)=={".text",".rdata",".pdata",".xdata",".edata",".idata"},"closed actual section names")
    for ranges in ([ (x[0],x[0]+x[1]) for x in sections.values() ],[(x[2],x[2]+x[3]) for x in sections.values()]):
        need(all(x[1]<=y[0] for x,y in zip(sorted(ranges),sorted(ranges)[1:])),"nonoverlapping PE sections")
    def region(n):
        va,vs,off,_,_=sections[n];return va,pe[off:off+vs]
    def at(rva,n):
        for va,vs,off,_,_ in sections.values():
            if va<=rva<=va+vs-n:return pe[off+rva-va:off+rva-va+n]
        raise ValueError("unmapped RVA")
    def string(rva):
        s=bytearray()
        for i in range(256):
            c=at(rva+i,1)
            if c==b"\0":return s.decode("ascii")
            s.extend(c)
        raise ValueError("unbounded PE string")
    va,linked=region(".text");pva,pdata=region(".pdata");xva,xdata=region(".xdata")
    need(directories[3]==(pva,len(pdata)) and len(pdata)==12*len(rows),"complete exception directory")
    for (_,begin,end,_,_,_,uw),actual in zip(rows,struct.iter_unpack("<III",pdata)):
        need(actual==(va+begin,va+end,xva+uw),"actual 609 unwind RVA references")
    orig=None
    for i in range(3):
        n,_,_,size,off,*_=unpack("<8sIIIIIIHHI",raw,20+40*i)
        if n.rstrip(b"\0")==b".xdata":orig=raw[off:off+size]
    need(xdata==orig,"complete exact unwind bytes")
    iva,idata=region(".idata");need(directories[1]==(iva,len(idata)),"exact import directory")
    lookup,time,chain,name,iat=unpack("<IIIII",idata,0);need(time==chain==0 and string(name)=="msvcrt.dll" and idata[20:40]==bytes(20),"sole genuine Windows CRT import descriptor")
    need(directories[12]==(iat,8*(len(IMPORTS)+1)),"exact IAT range")
    imports={}
    for i in range(len(IMPORTS)):
        rva=unpack("<Q",at(lookup+8*i,8))[0]
        need(rva>>32==0 and at(iat+8*i,8)==struct.pack("<Q",rva),"exact named import and initial IAT")
        n=string(rva+2);need(n in IMPORTS and n not in imports,"closed named CRT import")
        imports[n]=iat+8*i
    need(set(imports)==set(IMPORTS) and at(lookup+8*len(imports),8)==at(iat+8*len(imports),8)==bytes(8),"all five named CRT imports and terminators")
    # Every original call target must link either to exact internal symbol RVA
    # or a per-name actual JMP [RIP+disp32] thunk landing on the named IAT slot.
    defs={n:va+begin for n,begin,*_ in rows};thunks={};patched=bytearray(linked[:len(text)])
    for off,(name,kind) in rel.items():
        dest=va+off+4+unpack("<i",patched,off)[0]
        if name in defs:need(dest==defs[name],"actual original internal call RVA")
        else:
            need(dest>=va+len(text) and at(dest,2)==b"\xff\x25","actual CRT import thunk opcode")
            target=dest+6+unpack("<i",at(dest+2,4))[0]
            need(target==imports[name] and thunks.setdefault(name,dest)==dest,"actual per-name CRT IAT target")
        patched[off:off+4]=bytes(4)
    need(patched==text and set(thunks)==set(IMPORTS),"whole nonrelocation HIA body and all thunks")
    eva,edat=region(".edata");need(directories[0]==(eva,len(edat)),"complete export directory")
    fl,ts,maj,min_,dn,base,nfunc,nname,eat,npt,ordptr=unpack("<IIHHIIIIIII",edat)
    need(fl==ts==maj==min_==0 and base==1 and nfunc==nname==2 and string(dn)=="hia_ndu_win64.dll","exact selected DLL name/two exports")
    exports={}
    for i in range(nname):
        n=string(unpack("<I",at(npt+4*i,4))[0]);idx=unpack("<H",at(ordptr+2*i,2))[0]
        need(n not in exports and idx<nfunc,"unique export/ordinal");exports[n]=unpack("<I",at(eat+4*idx,4))[0]
    need(exports=={n:defs[n] for n in PUBLIC},"exact original exported entry RVAs")
    return {"object_sha256":sha(raw),"pe_sha256":sha(pe),"pe_bytes":len(pe),"machine":"AMD64 PE32+ DLL","actual_import_dll":"msvcrt.dll","named_import_iat_rvas":imports,"actual_thunk_rvas":thunks,"actual_exports":exports,
            "actual_unwind_rows":len(rows),"actual_unwind_rvas":3*len(rows),"actual_unwind_bytes":len(xdata),"actual_rel32":len(rel),"actual_internal_calls":sum(n in defs for n,_ in rel.values()),"actual_crt_calls":sum(n in imports for n,_ in rel.values()),"nonrelocation_hia_bytes":len(text)-4*len(rel),"hia_text_rva":va,"hia_text_bytes":len(text),"linked_hia_text_sha256":sha(linked[:len(text)]),"all_sections_nonwritable_no_rwx":True,"nx_dynamic_base_flags":True,"base_relocation_directory_absent":True,"no_initializer":True,"native_windows_execution":False}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("object",type=Path);ap.add_argument("pe",type=Path)
    a=ap.parse_args();print(json.dumps(verify_pe(a.object.read_bytes(),a.pe.read_bytes()),sort_keys=True))
if __name__=="__main__":main()
