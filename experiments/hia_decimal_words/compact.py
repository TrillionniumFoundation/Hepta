"""A64 direct branch threading, redundant fallthrough removal and MUL/ADD fusion."""
from collections import Counter
import struct
from shared import require
from flow import simplify


def compact(raw,labels):
    words=[n for n, in struct.iter_unpack("<I",raw)]
    first=labels["root"]//4
    keep=set(range(len(words)))
    edges={}
    stats=Counter()
    for i in range(first,len(words)):
        v=words[i]
        if v&0xfc000000==0x14000000:
            bits,offset=26,0
        elif v&0xff000010==0x54000000 or v&0x7e000000==0x34000000:
            bits,offset=19,5
        else:
            continue
        step=(v>>offset)&((1<<bits)-1)
        target=i+step-(1<<bits if step&(1<<(bits-1)) else 0)
        require(first<=target<len(words),"branch outside body")
        edges[i]=(target,bits,offset)
    for i,(target,bits,offset) in edges.items():
        seen={i}
        while target not in seen and target in edges and edges[target][1]==26:
            seen.add(target)
            target=edges[target][0]
            stats["threaded"]+=1
        edges[i]=(target,bits,offset)
    incoming={target for target,_,_ in edges.values()}
    for i in range(first,len(words)-1):
        if i not in keep or i+1 in incoming:
            continue
        left,right=words[i:i+2]
        if i in edges and edges[i][:2]==(i+2,19) and i+1 in edges and edges[i+1][1]==26:
            words[i]^=1 if left&0xff000010==0x54000000 else 1<<24
            edges[i]=(edges[i+1][0],19,5)
            keep.remove(i+1)
            stats["inverted"]+=1
        elif left&0xffe0fc00==0x9b007c00 and right&0xffe0fc00==0x8b000000:
            d=left&31
            x,y=(right>>5)&31,(right>>16)&31
            if d==right&31 and x!=y and d in (x,y) and d<31:
                words[i]=(left&~(31<<10))+((y if x==d else x)<<10)
                keep.remove(i+1)
                stats["madd"]+=1
    simplify(words,edges,first,keep,stats,[labels[k]//4 for k in ("exit","trap")])
    for i in reversed(range(first,len(words))):
        if i in keep and i in edges and edges[i][1]==26:
            dest=edges[i][0]
            if dest>i and not any(k in keep for k in range(i+1,dest)):
                keep.remove(i)
                stats["fallthrough"]+=1
    mapped=[0]
    for i in range(len(words)):
        mapped.append(mapped[-1]+int(i in keep))
    output=bytearray()
    for i,v in enumerate(words):
        if i not in keep:
            continue
        if i in edges:
            target,bits,offset=edges[i]
            delta=mapped[target]-mapped[i]
            require(-(1<<(bits-1))<=delta<1<<(bits-1),"branch displacement")
            mask=(1<<bits)-1
            v=(v&~(mask<<offset))+((delta&mask)<<offset)
        output+=struct.pack("<I",v)
    for key,value in labels.items():
        labels[key]=4*mapped[value//4]
    require(output[:4*first]==raw[:4*first],"ABI header changed")
    return bytes(output),dict(stats)
