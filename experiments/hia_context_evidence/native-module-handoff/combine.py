"""Closed, two-owner link plan for unmodified HIA-generated functions."""
from hashlib import sha256
from struct import unpack_from,iter_unpack
from collections import Counter
import json

PREFIX="__hia_native_fn_"
LIBC={"abort","malloc","calloc","free","memcpy","memset","memmove"}


def need(ok,label):
    if not ok:
        raise ValueError(label)


def sha(b):
    return sha256(b).hexdigest()


def sections(data,kind):
    need(data[:7]==b"\x7fELF\x02\x01\x01" and unpack_from("<HHI",data,16)==(kind,62,1),"x86-64 ELF")
    off=unpack_from("<Q",data,40)[0]
    width,count,strings=unpack_from("<HHH",data,58)
    need(width==64 and 0<strings<count<200 and off+count*width==len(data),"section table")
    sections=[unpack_from("<IIQQQQIIQQ",data,off+i*64) for i in range(count)]
    def content(s):
        start,n=s[4:6]
        need(start+n<=len(data),"section extent")
        return data[start:start+n]
    names=content(sections[strings])
    result={}
    for s in sections:
        key=names[s[0]:names.index(0,s[0])].decode("ascii")
        need(key not in result,"section collision")
        result[key]=(s,content(s) if s[1]!=8 else b"")
    return result


def read(data):
    """Decode and round-trip exactly through the upstream writer."""
    from hepta.hia_machine_elf import write_elf_object
    parts=sections(data,1)
    need(list(parts)==["",".text",".rela.text",".symtab",".strtab",".shstrtab",".note.GNU-stack"],"sections")
    code=parts[".text"][1]
    names=parts[".strtab"][1]
    symbols=[]
    table={}
    for i,(at,info,vis,idx,start,n) in enumerate(iter_unpack("<IBBHQQ",parts[".symtab"][1])):
        if i<2:
            continue
        name=names[at:names.index(0,at)].decode("ascii")
        table[i]=name
        if idx==0:
            need(name in LIBC,"unexpected unresolved symbol")
            continue
        need(info in (2,18) and idx==1,"function")
        symbols.append({"name":name,"global":info==18,"offset":start,"size":n})
    rel=[dict(offset=off,symbol=table[tag>>32],type=tag&0xffffffff,addend=bias)
         for off,tag,bias in iter_unpack("<QQq",parts[".rela.text"][1])]
    need(write_elf_object(code,symbols,rel)==data,"exact object representation")
    symbols.sort(key=lambda r:r["offset"])
    at=0
    ri=0
    cases={}
    for symbol in symbols:
        end=at+symbol["size"]
        need(symbol["offset"]==at,"gap in emitted functions")
        edges=[]
        while ri<len(rel) and rel[ri]["offset"]<end:
            r=rel[ri]
            need(at<r["offset"]<=end-4,"call spans function boundary")
            edges.append((r["offset"]-at,r["symbol"]))
            ri+=1
        cases[symbol["name"]]=(code[at:end],edges)
        at=end
    need(at==len(code) and ri==len(rel),"trailing bytes or calls")
    return cases


def normalized(pair,translate):
    return pair[0],[(off,name if name in LIBC else translate[name]) for off,name in pair[1]]


def plan(objects):
    common=None
    owners={}
    for i,(original,projection,receipt) in enumerate(objects):
        m=receipt["owner_functions"]
        need(i in (0,1) and i==receipt["stage"] and m==(161,211)[i] and
             sha(original)==receipt["owner_object"] and sha(projection)==receipt["projection_object"],"component identity")
        owner=read(original)
        candidate=read(projection)
        base=("A_","B_")[i]
        names={PREFIX+str(j):base+str(j) for j in range(m)}
        active={PREFIX+str(1+i):base+"0",**{PREFIX+str(j+2):base+str(j) for j in range(1,m)}}
        supervisor={PREFIX+"0":"controller",PREFIX+"1":"A_0",PREFIX+"2":"B_0"}
        need(set(owner)==set(names)|set(receipt["owner_exports"]) and
             set(candidate)==set(active)|set(supervisor)|set(receipt["projection_exports"]),"complete inventory")
        # Only enter the chosen real owner, never a declaration trap. Both
        # checked projections must produce identical code and call layout.
        retained={name:normalized(owner[key],names) for key,name in names.items()}
        expanded={name:normalized(candidate[key],active) for key,name in active.items()}
        need(retained==expanded,"owner implementation differs from contextual verification")
        owners.update(retained)
        pair=dict(controller=normalized(candidate[PREFIX+"0"],supervisor),
                  handoff=normalized(candidate["handoff"],supervisor))
        need(common is None or common==pair,"supervisor differs between projections")
        common=pair
    need([name for _,name in common["controller"][1] if name not in LIBC]==["A_0","B_0"] and
         [name for _,name in common["handoff"][1]]==["controller"],"handoff edge order")
    return dict(controller=common["controller"],**owners,handoff=common["handoff"])


def combine(objects):
    from hepta.hia_machine_elf import write_elf_object
    from hepta.hia_program_native import _inspect_object
    pieces=plan(objects)
    code=bytearray()
    symbols=[]
    rel=[]
    for name,(function,edges) in pieces.items():
        start=len(code)
        symbols.append({"name":name,"global":name=="handoff","size":len(function),"offset":start})
        code.extend(function)
        rel.extend(dict(offset=start+off,symbol=target,type=4,addend=-4) for off,target in edges)
    obj=write_elf_object(bytes(code),symbols,rel)
    need(read(obj)==pieces,"closed relocations")
    inventory=_inspect_object(obj,("handoff",))
    need(len(pieces)==374,"374 symbols")
    return obj,pieces,dict(abi=inventory,object_sha256=sha(obj),text_sha256=sha(bytes(code)),text_bytes=len(code),
        functions=len(symbols),relocations=len(rel),owner_bodies_checked=372,discarded_declarations=2,
        supervisor_matches_both_projections=True,
        supervisor_calls=[dict(offset=k,target=v) for k,v in pieces["controller"][1]],
        libc_calls=dict(Counter(r["symbol"] for r in rel if r["symbol"] in LIBC)))
