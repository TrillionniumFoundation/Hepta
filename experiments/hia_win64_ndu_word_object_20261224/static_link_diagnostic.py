"""Independent GNU PE-format link of supplied COFF with trap-only placeholders.

This nonfunctional diagnostic image MUST NOT be executed. It only observes
actual linker application of REL32 and .pdata ADDR32NB. No Windows loader,
CRT, app, deployment or runnable PE claim.
"""
import argparse,hashlib,json,struct,subprocess,sys
from pathlib import Path
from audit_object import parse,need,IMPORTS

def sha(b):return hashlib.sha256(b).hexdigest()

def trap_object():
    names=tuple(sorted(IMPORTS));raw=b"\x0f\x0b"*len(names)
    head=struct.pack("<HHIIIHH",0x8664,1,0,60+len(raw),len(names),0,0)
    section=struct.pack("<8sIIIIIIHHI",b".text\0\0\0",0,0,len(raw),60,0,0,0,0,0x60500020)
    syms=b"".join(struct.pack("<8sIhHBB",n.encode().ljust(8,b"\0"),2*i,1,0x20,2,0) for i,n in enumerate(names))
    return head+section+raw+syms+struct.pack("<I",4)

def verify_pe(raw,pe):
    text,rows,rel=parse(raw)
    need(pe[:2]==b"MZ","actual PE-format linker result")
    e=struct.unpack_from("<I",pe,60)[0];need(pe[e:e+4]==b"PE\0\0","PE signature")
    machine,nsec,time,symoff,num,opt,flags=struct.unpack_from("<HHIIIHH",pe,e+4)
    need(machine==0x8664 and opt>=112 and struct.unpack_from("<H",pe,e+24)[0]==0x20b,"PE32+ AMD64")
    optbase=e+24;need(struct.unpack_from("<I",pe,optbase+16)[0]==0,"intentionally no executable entry point")
    section_base=optbase+opt;sections={}
    for i in range(nsec):
        n,vs,va,rs,off,*_=struct.unpack_from("<8sIIIIIIHHI",pe,section_base+40*i)
        sections[n.rstrip(b"\0").decode()]=(vs,va,rs,off)
    def bytes_at(n):
        vs,va,rs,off=sections[n];need(off+rs<=len(pe) and vs<=rs,"actual PE section extent")
        return va,pe[off:off+vs]
    va,linked_text=bytes_at(".text");xva,xdata=bytes_at(".xdata");pva,pdata=bytes_at(".pdata")
    need(len(pdata)==12*len(rows),"actual linked .pdata exact row count")
    for (name,begin,end,g,frame,prolog,uw),actual in zip(rows,struct.iter_unpack("<III",pdata)):
        need(actual==(va+begin,va+end,xva+uw),"actual linked unwind start/end/address RVAs")
    orig_xdata=None
    for i in range(3):
        n,_,_,size,off,*_=struct.unpack_from("<8sIIIIIIHHI",raw,20+40*i)
        if n.rstrip(b"\0")==b".xdata":orig_xdata=raw[off:off+size]
    need(xdata==orig_xdata,"actual linked full unwind info bytes")
    # PE symbol table remains for this isolated static diagnostic. C placeholders
    # must resolve only to actual trap bytes from the separate stub object.
    need(symoff+18*num+4<=len(pe),"linked COFF symbols")
    strings=pe[symoff+18*num:];symbols={};i=0
    while i<num:
        name,val,sec,typ,storage,aux=struct.unpack_from("<8sIhHBB",pe,symoff+18*i)
        if name[:4]==bytes(4):
            at=struct.unpack_from("<I",name,4)[0];name=strings[at:strings.index(0,at)]
        else:name=name.rstrip(b"\0")
        symbols[name.decode()]=(val,sec);i+=1+aux
    text_index=list(sections).index(".text")+1
    linked=bytearray(linked_text[:len(text)]);defs={n:va+begin for n,begin,*_ in rows}
    count=0
    for at,(name,typ) in rel.items():
        dest=va+at+4+struct.unpack_from("<i",linked,at)[0]
        if name in defs:need(dest==defs[name],"actual static PE local REL32")
        else:
            value,sec=symbols[name];need(sec==text_index and dest==va+value and linked_text[value:value+2]==b"\x0f\x0b","actual stub REL32 targets trap-only placeholder")
        linked[at:at+4]=bytes(4);count+=1
    need(linked==text,"actual static PE nonrelocation HIA bytes")
    # Directory 3 exception table, directory 1 imports must be empty (trap-only).
    exceptions=struct.unpack_from("<II",pe,optbase+112+3*8)
    imports=struct.unpack_from("<II",pe,optbase+112+8)
    need(exceptions==(pva,len(pdata)),"actual linked exception directory")
    if imports!=(0,0):
        iva,idata=bytes_at(".idata")
        need(imports==(iva,len(idata)) and len(idata)>=20 and idata==bytes(len(idata)),
             "actual import directory is only NULL terminator, no Windows CRT")
    eva,edata=bytes_at(".edata")
    _,_,_,_,_,ordinal_base,nfunc,nname,eat,npt,ordptr=struct.unpack_from("<IIHHIIIIIII",edata)
    need(nfunc==nname==2,"actual static PE only two exports")
    exports={}
    for i in range(nname):
        off=struct.unpack_from("<I",edata,npt-eva+4*i)[0]-eva
        name=edata[off:edata.index(0,off)].decode()
        index=struct.unpack_from("<H",edata,ordptr-eva+2*i)[0]
        exports[name]=struct.unpack_from("<I",edata,eat-eva+4*index)[0]
    need(exports=={n:v for n,v in defs.items() if n.startswith("final_response_owner_")},
         "actual export RVAs exact selected entries")
    return {"actual_static_linked_sha256":sha(pe),"actual_static_linked_bytes":len(pe),
            "all_unwind_rvas":3*len(rows),"linked_unwind_rows":len(rows),"actual_rel32":count,
            "linked_nonrelocation_hia_bytes":len(text)-4*len(rel),"trap_only_placeholders":sorted(IMPORTS),
            "no_entry_point":True,"no_windows_crt":True,"nonfunctional_diagnostic_image":True,"actual_windows_execution":False}

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("object",type=Path);a.add_argument("output",type=Path)
    n=a.parse_args();raw=n.object.read_bytes();out=n.output.resolve();out.mkdir(exist_ok=False)
    stub=out/"nonfunctional-trap-placeholders.obj";stub.write_bytes(trap_object())
    exports=out/"diagnostic.def";exports.write_text("LIBRARY hia_diagnostic_nonfunctional\nEXPORTS\n final_response_owner_128k\n final_response_owner_1m\n")
    image=out/"NONFUNCTIONAL_DO_NOT_EXECUTE.dll"
    r=subprocess.run(["ld","-mi386pep","--dll","--entry","0","--no-insert-timestamp","--dynamicbase","--nxcompat",
        "--exclude-all-symbols","-o",str(image),str(n.object.resolve()),str(stub),str(exports)],capture_output=True,timeout=45)
    (out/"link.stdout").write_bytes(r.stdout);(out/"link.stderr").write_bytes(r.stderr)
    need(r.returncode==0,"actual PE-format static linker failed: "+r.stderr.decode(errors="replace"))
    report=verify_pe(raw,image.read_bytes());report["object_sha256"]=sha(raw);report["placeholder_coff_sha256"]=sha(stub.read_bytes())
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
