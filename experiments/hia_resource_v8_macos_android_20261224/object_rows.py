"""Independent actual object format, full symbol/call ranges and exact scalar wrappers."""
import struct
from experiments.hia_macos_ndu_word_object_20261224.macho_rows import MachO,need
from tests.test_hia_aarch64_word_memory import elf_rows
PUBLIC=("source_plan_byte_length","source_plan_word_count","source_plan_word")

def mac_rows(raw):
    m=MachO(raw,1);s=m.sections[("__TEXT","__text")];text=m.data(("__TEXT","__text"))
    need(s[2]==0 and len(text)%4==0,"actual Mach-O text section")
    rows=sorted((v,n,g) for n,(v,g) in m.defs.items());need(len(rows)==15 and rows[0][0]==0,"complete original 15 functions")
    functions={}
    for i,(value,name,g) in enumerate(rows):
        end=rows[i+1][0] if i+1<len(rows) else len(text)
        need(name.startswith("_") and value%4==end%4==0 and value<end,"exact Mach function span")
        functions[name[1:]]=(value,end-value,int(g))
    off,count=s[6:8];need(off+8*count<=len(raw),"bounded branch relocation area")
    calls={}
    for at,info in struct.iter_unpack("<II",raw[off:off+8*count]):
        index=info&0xffffff;need(info>>24==0x2d and index<len(m.symbols),"actual external PC-rel branch26")
        name=m.symbols[index][0]
        need(name.startswith("_") and at%4==0 and at+4<=len(text) and at not in calls and text[at:at+4]==b"\0\0\0\x94","exact actual branch26 operand")
        calls[at]=name[1:]
    return text,functions,calls

def verify_rows(text,defs,calls):
    need(set(defs)==set(PUBLIC)|{"__hia_aarch64_fn_"+str(i) for i in range(12)} and {n for n,(_,_,g) in defs.items() if g}==set(PUBLIC),"exact original 12 internal/3 public definitions")
    spans=sorted((a,a+s) for a,s,_ in defs.values());need(spans[0][0]==0 and spans[-1][1]==len(text) and all(a[1]==b[0] for a,b in zip(spans,spans[1:])),"complete disjoint text partition")
    need(len(text)==136336 and len(calls)==24 and set(calls.values())<=set(defs)|{"abort"} and sum(n=="abort" for n in calls.values())==12,"exact 12 internal/12 abort call sites")
    prefix=[0xa9bf7bfd,0x910003fd,0xd10043ff,0xf94003ec];suffix=[0xd10043b0,0x91000200,0xd10023b0,0x91000201,0x94000000,0xaa0003e9,0xd10023b0,0xf9400200,0x910003bf,0xa8c17bfd,0xd65f03c0]
    for i,n in enumerate(PUBLIC):
        a,s,_=defs[n];w=[x[0] for x in struct.iter_unpack("<I",text[a:a+s])]
        move=[0xaa0003e9,0xd10043b0,0xf9000209] if i==2 else []
        need(w==prefix+move+suffix and calls[a+4*(len(prefix)+len(move)+4)]=="__hia_aarch64_fn_"+str(i),"actual target 0/1-word full-width ABI wrapper")
    return {"function_spans":len(defs),"text_bytes":len(text),"direct_call_sites":len(calls),"internal_call_sites":12,"abort_only_external_calls":12,"three_actual_wrappers":list(PUBLIC),"wrapper_word_arguments":[0,0,1],"machine_scalar_return":"X0/u64","no_stack_arguments":True}

def bind(raw,target):
    if target=="arm64-apple-macos13":rows=mac_rows(raw)
    elif target=="aarch64-linux-android":rows=elf_rows(raw)
    else:raise ValueError("explicit selected Mac or Android target required")
    return rows,verify_rows(*rows)
