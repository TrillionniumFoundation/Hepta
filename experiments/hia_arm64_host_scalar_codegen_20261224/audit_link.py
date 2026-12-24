"""Independent exact Linux AArch64 glibc DSO object/relocation/PLT/GOT relation."""
from pathlib import Path
import json,struct,hashlib,sys
ROOT=Path(__file__).resolve().parents[2]
if __package__ in {None,""}:sys.path.insert(0,str(ROOT))
# The common parser is solely ELF64 structure; its Android-specific audit
# function is never used here. This path strictly checks GNU/Linux glibc.
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf,need,signed
PUBLIC={"f0"}
IMPORTS={"abort"}
INVENTORIES={"arm64_scalar_packet":(39,381,37),"arm64_scalar_lowering":(18,103,16),"arm64_object_container":(15,103,12)}

def sha(b):return hashlib.sha256(b).hexdigest()

def audit(original,linked,role):
    spans,expect_internal,expect_external=INVENTORIES[role]
    obj=Elf(original,1);dso=Elf(linked,3)
    rel=obj.relocs(".rela.text",obj.symbols)
    need(len(obj.defs)==spans and set(obj.defs)<=set(dso.defs),"all exact original Linux definitions retained")
    need(PUBLIC<={n for n,v in obj.defs.items() if v[3]>>4},"original selected and incidental wrappers")
    dyn=dso.symbol_rows(".dynsym")
    need({n for n,info,vis,sh,val,size in dyn if sh and info&15==2 and info>>4}==PUBLIC,"exact only original f0 dynamic export")
    plt=dso.relocs(".rela.plt",dyn)
    need({name for kind,name,addend in plt.values()}==IMPORTS and
         len(plt)==1 and all(kind==1026 and addend==0 for kind,name,addend in plt.values()),"exact glibc JUMP_SLOT")
    def plt_target(addr,name):
        a,b,c,d=struct.unpack("<4I",dso.virtual(addr,16))
        need(a&0x9f00001f==0x90000010 and b&0xffc003ff==0xf9400211 and
             c&0xffc003ff==0x91000210 and d==0xd61f0220,"actual Linux A64 PLT ADRP/LDR/ADD/BR")
        pages=signed(((a>>29)&3)|(((a>>5)&0x7ffff)<<2),21)
        base=(addr&~4095)+(pages<<12)
        got=base+(((b>>10)&0xfff)<<3)
        need(got==base+((c>>10)&0xfff) and plt.get(got)==(1026,name,0),"exact actual glibc GOT target")
    internal=external=total=0;matched=set()
    for name,(oval,size,_,_) in obj.defs.items():
        lval,lsize,_,_=dso.defs[name];need(lsize==size,"complete Linux linked function span")
        a=bytearray(obj.body(name));b=bytearray(dso.body(name))
        for off,(kind,target,addend) in rel.items():
            if not oval<=off<oval+size:continue
            i=off-oval;need(kind==283 and addend==0 and a[i:i+4]==b"\0\0\0\x94","actual original CALL26")
            w=struct.unpack_from("<I",b,i)[0];need(w>>26==37,"actual linked BL")
            dest=lval+i+4*signed(w&0x3ffffff,26)
            if target in obj.defs:
                need(dest==dso.defs[target][0],"exact actual internal BL")
                internal+=1
            else:
                need(target in IMPORTS,"closed original libc")
                plt_target(dest,target);external+=1
            b[i:i+4]=a[i:i+4];matched.add(off)
        need(a==b,"all actual Linux linked nonrelocation function bytes")
        total+=size
    need(matched==set(rel) and internal==expect_internal and external==expect_external,"all original relocations, exact source inventory")
    _,dynsh=dso.by_name[".dynamic"];names=dso.data(dso.sections[dynsh[6]])
    dynamic=list(struct.iter_unpack("<qQ",dso.data(dynsh)))
    need([dso.string(names,v) for k,v in dynamic if k==1]==["libc.so.6"],"only actual glibc dependency")
    # Actual imported symbol versions must resolve to GLIBC_2.17 from libc.so.6.
    versions=dso.data(dso.by_name[".gnu.version"][1]);need(len(versions)==2*len(dyn),"complete symbol versions")
    vr=dso.data(dso.by_name[".gnu.version_r"][1])
    ver,cnt,file,aux,next_=struct.unpack_from("<HHIII",vr)
    need(ver==1 and cnt==1 and dso.string(names,file)=="libc.so.6" and next_==0,"exact glibc requirement owner")
    h,flags,other,nm,nxt=struct.unpack_from("<IHHII",vr,aux)
    need(flags==nxt==0 and dso.string(names,nm)=="GLIBC_2.17","actual imported GLIBC version")
    for i,row in enumerate(dyn):
        if row[0] in IMPORTS:need(struct.unpack_from("<H",versions,2*i)[0]==other,"actual import symbol version")
    need(not any(k==22 or k==30 and v&4 for k,v in dynamic),"no text relocation")
    need(any(k==24 or k==30 and v&8 or k==0x6ffffffb and v&1 for k,v in dynamic),"NOW binding")
    need(all(not (p[0]==1 and p[1]&3==3) for p in dso.phdrs),"no RWX load")
    need(any(p[0]==0x6474e552 for p in dso.phdrs),"RELRO")
    stack=[p for p in dso.phdrs if p[0]==0x6474e551];need(len(stack)==1 and not stack[0][1]&1,"nonexec stack")
    need(".note.android.ident" not in dso.by_name,"not Android runtime")
    return {"target":"aarch64-unknown-linux-gnu","object_sha256":sha(original),"linked_sha256":sha(linked),
            "actual_defined_spans":len(obj.defs),"actual_body_bytes":total,"actual_nonrelocation_bytes":total-4*len(rel),
            "actual_internal_calls":internal,"actual_glibc_plt_got_calls":external,"public_exports":sorted(PUBLIC),
            "closed_glibc_imports":sorted(IMPORTS),"glibc_required_symbol_version":"GLIBC_2.17",
            "needed":["libc.so.6"],"no_rwx":True,"relro_now":True,"nonexec_stack":True,
            "emulated_execution":False,"physical_execution":False}
if __name__=="__main__":print(json.dumps(audit(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes(),sys.argv[3]),sort_keys=True))
