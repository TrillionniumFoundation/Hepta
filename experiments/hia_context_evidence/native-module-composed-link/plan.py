"""Repack only actual owner bodies. No new instruction or handwritten displacement."""
from collections import Counter
from struct import iter_unpack
from inputs import need,wire,sha

PREFIX="__hia_native_fn_"


def symbol(i):
    return PREFIX+str(i)


def translate(elf,piece,labels):
    raw,edges=piece
    need(all(target in elf.LIBC or target in labels for _,target in edges),"closed labeling")
    return raw,tuple((off,labels.get(target,target)) for off,target in edges)


def gather(elf,donors,docs,sizes,entry,rows):
    owners=[f for doc,n in zip(docs,sizes,strict=True) for f in doc["functions"][:n]]
    index={f["name"]:symbol(i) for i,f in enumerate(owners)}
    need(len(index)==sum(sizes) and list(index)==[r["name"] for r in rows],"owner coverage")
    byname={r["name"]:r for r in rows}
    pieces={}
    frames={}
    wrappers={}
    discarded=[]
    repeats=[]
    for i,(image,doc,n) in enumerate(zip(donors,docs,sizes,strict=True)):
        need(sha(wire(doc))==image.core_sha256 and sha(image.object_bytes)==image.sha256,"donor binding")
        parsed=elf.read(image.object_bytes)
        fns=doc["functions"]
        labels={symbol(j):index[f["name"]] for j,f in enumerate(fns)}
        exports=[f["name"] for f in fns if f["name"] in image.exports]
        need(list(parsed)==list(labels)+exports and set(exports)==set(image.exports) and
             [k for k,_ in image.function_frames]==[f["name"] for f in fns],"direct physical order")
        for j,f in enumerate(fns):
            k=f["name"]
            key=index[k]
            raw,calls=translate(elf,parsed[symbol(j)],labels)
            if j>=n:
                need([t for _,t in calls]==["abort"] and f["blocks"][0]["term"]==dict(op="trap",code="user"),
                     "only placeholders discarded")
                discarded.append((k,raw))
            else:
                need(key not in pieces and byname[k]["body"]==sha(wire(f)),"unique implementation")
                # The verifier records BFS order. Stock emission follows source block order.
                order={b["id"]:pos for pos,b in enumerate(f["blocks"])}
                sites=sorted(byname[k]["calls"],key=lambda p:(order[p[0]],p[1]))
                expected=[index[t] for _,_,t in sites]
                need([t for _,t in calls if t not in elf.LIBC]==expected,"source call order")
                pieces[key]=(raw,calls)
                frames[key]=image.function_frames[j][1]
            if k in exports:
                wrapper=translate(elf,parsed[k],labels)
                need([t for _,t in wrapper[1]]==[key],"single wrapper destination")
                if j>=n:
                    repeats.append((k,wrapper))
                else:
                    need(k not in wrappers,"unique wrapper")
                    wrappers[k]=wrapper
    need(all(pieces[index[k]][0]!=placeholder for k,placeholder in discarded),"real body retained")
    need(all(wrappers[k]==v for k,v in repeats),"redundant wrapper matches")
    need(list(pieces)==list(index.values()) and entry in wrappers,"complete private layout")
    pieces.update(wrappers)
    return pieces,frames,dict(dropped_witnesses=[k for k,_ in discarded],dropped_wrapper_copies=[k for k,_ in repeats],
                             wrappers=list(wrappers),owners=len(index),source_calls=sum(len(r["calls"]) for r in rows))


def make_object(parts,public):
    from hepta.hia_machine_elf import write_elf_object
    data=bytearray()
    definitions=[]
    relocations=[]
    for k,(raw,edges) in parts.items():
        start=len(data)
        definitions.append({"name":k,"offset":start,"size":len(raw),"global":k in public})
        data.extend(raw)
        relocations.extend(dict(offset=start+off,symbol=t,type=4,addend=-4) for off,t in edges)
    return write_elf_object(bytes(data),definitions,relocations)


def object_check(elf,raw,expected,public):
    """Independently account for all symbols and unresolved shard-only names."""
    parts=elf.sections(raw,1)
    need(list(parts)==["",".text",".rela.text",".symtab",".strtab",".shstrtab",".note.GNU-stack"],"section set")
    text=parts[".text"][1]
    names=parts[".strtab"][1]
    lookup={}
    defined={}
    external=set()
    for i,(at,info,vis,idx,offset,length) in enumerate(iter_unpack("<IBBHQQ",parts[".symtab"][1])):
        if i<2:
            continue
        k=names[at:names.index(0,at)].decode("ascii")
        need(k and k not in lookup.values(),"unique symbols")
        lookup[i]=k
        if idx==0:
            need((info,vis,offset,length)==(16,0,0,0),"undefined symbol")
            external.add(k)
        else:
            need(idx==1 and (info,vis)==((18,0) if k in public else (2,2)),"visibility")
            defined[k]=(offset,length)
    need(set(defined)==set(expected) and public<=set(defined),"object coverage")
    rel=[]
    for off,tag,addend in iter_unpack("<QQq",parts[".rela.text"][1]):
        need(tag&0xffffffff==4 and addend==-4 and tag>>32 in lookup and off>=1 and
             text[off-1:off+4]==b"\xe8\x00\x00\x00\x00","PLT32 slots")
        rel.append((off,lookup[tag>>32]))
    pos=0
    calls=[]
    for k,(body,edges) in expected.items():
        need(defined[k]==(pos,len(body)) and text[pos:pos+len(body)]==body,"exact body extent")
        calls.extend((pos+off,dest) for off,dest in edges)
        pos+=len(body)
    need(pos==len(text) and calls==rel and external=={target for _,target in calls}-set(expected),
         "exact relocation closure")
    need(make_object(expected,public)==raw,"canonical object representation")
    return dict(sha256=sha(raw),text=sha(text),bytes=len(raw),text_bytes=len(text),definitions=len(defined),
                imports=sorted(external),public=sorted(public),relocations=len(rel))


def construct(elf,pieces,sizes):
    from hepta.hia_program_native import _inspect_object
    m=sum(sizes)
    labels=list(pieces)
    wrappers=set(labels[m:])
    need(all(not k.startswith(PREFIX) for k in wrappers) and
         labels[:m]==[symbol(i) for i in range(m)],"assembly order")
    closed=make_object(pieces,wrappers)
    whole=object_check(elf,closed,pieces,wrappers)
    whole["abi"]=_inspect_object(closed,tuple(sorted(wrappers)))
    groups=[labels[:sizes[0]],labels[sizes[0]:m],labels[m:]]
    bucket={k:i for i,g in enumerate(groups) for k in g}
    shared={dest for k,(_,edges) in pieces.items() for _,dest in edges if dest not in elf.LIBC and bucket[k]!=bucket[dest]}
    shards={}
    reports={}
    for file,group in zip(["first.o","second.o","wrappers.o"],groups,strict=True):
        selected={k:pieces[k] for k in group}
        boundary=(shared|wrappers)&set(selected)
        obj=make_object(selected,boundary)
        reports[file]=object_check(elf,obj,selected,boundary)
        shards[file]=obj
    need(all((set(r["imports"])-elf.LIBC)<=shared for r in reports.values()),"shard-only dependencies")
    need(sum(r["definitions"] for r in reports.values())==len(pieces) and
         sum(r["text_bytes"] for r in reports.values())==whole["text_bytes"],"one physical copy")
    return closed,shards,dict(canonical=whole,shards=reports,shared=sorted(shared))
