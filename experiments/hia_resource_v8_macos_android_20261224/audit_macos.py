"""Independent full Mac Mach-O object-to-native-dylib branch+stub/GOT relation."""
from pathlib import Path
import hashlib,struct,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from object_rows import MachO,mac_rows as object_rows,need

PUBLIC={"source_plan_byte_length","source_plan_word_count","source_plan_word"}
IMPORTS={"_abort"}


def signed(x,n):return x-(1<<n) if x&(1<<(n-1)) else x


def audit(raw,linked):
    old,funcs,rels=object_rows(raw)
    m=MachO(linked,6)
    need({"_"+n for n in funcs}==set(m.defs),"all and only original function symbols linked")
    need({n[1:] for n,(_,g) in m.defs.items() if g}==PUBLIC,"exact linked C exports")
    linked_text=m.data(("__TEXT","__text"));start=m.sections[("__TEXT","__text")][2]
    need(len(linked_text)==len(old),"complete original text extent")
    dynamic=struct.unpack("<20I",m.single(0xb))
    off,count=dynamic[14:16]
    need(off+4*count<=len(linked),"indirect symbol table extent")
    indirect=struct.unpack_from("<"+"I"*count,linked,off)

    def indirect_entries(key,kind,step):
        s=m.sections[key];addr,size=s[2:4];flags,first,entry=s[8:11]
        need(flags&0xff==kind and size%step==0 and first+size//step<=count,"exact indirect section")
        if kind==8:need(entry==step,"actual 3-instruction stubs")
        rows={}
        for i in range(size//step):
            index=indirect[first+i]
            need(index<len(m.symbols),"valid indirect name index")
            name,t,sect,desc,val=m.symbols[index]
            need(t&0xf==1 and sect==val==0,"actual unresolved external libSystem C symbol")
            rows[addr+i*step]=name
        return rows

    stubs=indirect_entries(("__TEXT","__stubs"),8,12)
    got=indirect_entries(("__DATA_CONST","__got"),6,8)
    need(set(stubs.values())==set(got.values())==IMPORTS and len(stubs)==len(got)==1,"exact Darwin C import slots")
    def verify_stub(addr,target):
        need(stubs.get(addr)==target,"actual BL resolves exact named stub")
        a,b,c=struct.unpack("<3I",m.virtual(addr,12))
        need(a&0x9f00001f==0x90000010 and b&0xffc003ff==0xf9400210 and c==0xd61f0200,
             "exact ADRP/LDR/BR x16 stub")
        pages=signed(((a>>29)&3)|(((a>>5)&0x7ffff)<<2),21)
        slot=(addr&~4095)+(pages<<12)+8*((b>>10)&0xfff)
        need(got.get(slot)==target,"actual corresponding GOT indirect symbol")

    fixed=bytearray(linked_text);internal=external=0
    for name,(pos,size,g) in funcs.items():
        va,global_=m.defs["_"+name]
        need(bool(g)==global_ and va==start+pos and va+size<=start+len(linked_text),
             "complete linked function positions")
    for pos,target in rels.items():
        word=struct.unpack_from("<I",fixed,pos)[0]
        need(word>>26==37,"actual linked BL")
        addr=start+pos+4*signed(word&0x3ffffff,26)
        if target in funcs:
            need(addr==m.defs["_"+target][0],"actual internal BL target")
            internal+=1
        else:
            verify_stub(addr,"_"+target);external+=1
        fixed[pos:pos+4]=old[pos:pos+4]
    need(fixed==old and internal==external==12 and len(old)==136336,"all linked nonrelocation text bytes exact")
    libs=[]
    for cmd in (0xc,0x80000018,0x8000001f,0x20,0x80000023):
        for d in m.commands.get(cmd,[]):
            offset=struct.unpack_from("<I",d,8)[0]
            libs.append(d[offset:d.index(0,offset)].decode())
    need(libs==["/usr/lib/libSystem.B.dylib"],"only actual Darwin C runtime library")
    need(not any(prot&6==6 for _,_,_,_,_,_,prot in m.segments),"no W+X initial segment")
    need("__TEXT" in {seg for seg,_,_,_,_,_,_ in m.segments},"actual executable text segment")
    # The actual loader, not this decoder, authenticates the signature.
    sign=m.single(0x1d);sigoff,sigsize=struct.unpack_from("<II",sign,8)
    need(sigsize>0 and sigoff+sigsize<=len(linked),"actual ARM64 code signature extent")
    return {"target":"arm64-apple-macos13","object_sha256":hashlib.sha256(raw).hexdigest(),
            "linked_sha256":hashlib.sha256(linked).hexdigest(),"actual_complete_function_spans":len(funcs),
            "actual_body_bytes":len(old),"nonrelocation_bytes":len(old)-4*len(rels),
            "internal_calls":internal,"darwin_stub_got_calls":external,"actual_total_calls":len(rels),
            "darwin_c_imports":sorted(x[1:] for x in IMPORTS),"public_exports":sorted(PUBLIC),
            "actual_macos_minimum":"13.0","actual_linker_signature_extent":sigsize,
            "only_runtime_dependency":libs[0],"initial_segments_no_wx":True,"actual_device_execution":False}


if __name__=="__main__":print(json.dumps(audit(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes()),sort_keys=True))
