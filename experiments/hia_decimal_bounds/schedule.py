"""Optional local scheduling choices on the closed A64 body only."""
from collections import Counter
import struct
from location import require
from flow import transfers
from proven import CheckedCode,ProvenPlan


def schedule(raw,labels,free):
    words=[v for v, in struct.iter_unpack("<I",raw)]
    first,last=labels["root"]//4,labels["exit"]//4
    require(words[first+4]==0xa9bf73fb and words[first+5]==0xaa0103f3,"unknown register save set")
    edges={}
    successors={}
    operations={}
    # Position 32 denotes NZCV. Model registers used after branch
    # destinations conservatively. All changes require single entry.
    for i in range(first,len(words)):
        v=words[i]
        if v&0xfc000000==0x14000000:
            bits,shift,reads=26,0,set()
        elif v&0xff000010==0x54000000:
            bits,shift,reads=19,5,{32}
        elif v&0x7e000000==0x34000000:
            bits,shift,reads=19,5,{v&31}
        else:
            read,write=transfers(v)
            if v&0xffe00000==0x9a800000:
                read.add(32)
            if v&0xff000000 in (0xeb000000,0xf1000000,0xab000000):
                write.add(32)
            if len(read)==32:
                read.add(32)
            operations[i]=read,write
            successors[i]=set() if v in (0xd65f03c0,0xd4200000) else {i+1}
            continue
        step=(v>>shift)&((1<<bits)-1)
        dst=i+step-(1<<bits if step&(1<<(bits-1)) else 0)
        require(first<=dst<len(words),"branch outside body")
        operations[i]=reads,set()
        successors[i]={dst,i+1} if bits==19 else {dst}
        edges[i]=(dst,bits,shift)
    incoming={dst for dst,_,_ in edges.values()}
    live={i:set() for i in operations}
    for turn in range(128):
        changed=False
        for i in reversed(range(first,len(words))):
            read,write=operations[i]
            before=read|(set().union(*(live[k] for k in successors[i]))-write)
            if before!=live[i]:
                live[i]=before
                changed=True
        if not changed:
            break
    else:
        raise ValueError("liveness budget")
    def dead(v,i):
        return all(v not in live[k] for k in successors[i])
    literals=Counter()
    def mul(i):
        a,b=words[i:i+2]
        return (a&0xffe0001f==0xd280000f and b&0xffff0000==0x9b0f0000
                and b>>5&31!=15 and b>>10&31!=15 and i+1 not in incoming and dead(15,i+1))
    for i in range(first+5,last):
        if mul(i):
            literals[words[i]]+=1
    preload=None
    if free and literals and max(literals.values())>1:
        preload=literals.most_common(1)[0][0]
    changes=Counter()
    omitted=set()
    for i in range(first+5,last):
        if i in omitted or i+1 in incoming:
            continue
        a,b=words[i:i+2]
        if a==preload and mul(i):
            words[i+1]=(b&~(31<<16))+(28<<16)
            omitted.add(i)
            changes["use_preloaded_multiplier"]+=1
        elif (a&0xffe0ffe0==0xaa0003e0 and b&0xffe0fc1f==0xeb00001f and
              (d:=a&31)==(b>>16)&31 and (b>>5)&31!=d and dead(d,i+1)):
            words[i+1]=(b&~(31<<16))+(a&(31<<16))
            omitted.add(i)
            changes["forward_compare"]+=1
        elif (a&0xfffffc1f==0xf100001f and b&0xff000010==0x54000000
                and (b&15) in (0,1,8,9) and dead(32,i+1)):
            words[i+1]=(0xb4000000 if b&15 in (0,9) else 0xb5000000)+((a>>5)&31)
            omitted.add(i)
            changes["compare_zero"]+=1
        elif (i+2<last and i+2 not in incoming and a&0xffe0fc00==0xf8606800 and
              b&0xfffffc00==0xd3407c00 and words[i+2]&0xfffffc00==0xd360fc00):
            c=words[i+2]
            high,low=a&31,b&31
            if (low!=high and (b>>5)&31==(c>>5)&31==c&31==high
                    and high<29 and low<29 and high!=17 and low!=17 and dead(17,i+2)):
                # Same eight bytes as an unscaled, little-endian u64 load.
                words[i]=0x8b000011+(a&0x001f03e0)
                words[i+1]=0x29400220+(high<<10)+low
                omitted.add(i+2)
                changes["load_pair"]+=1
    remap=[]
    out=bytearray()
    for i,v in enumerate(words):
        if preload is not None and i==first+5:
            out+=struct.pack("<I",(preload&~31)+28)
        remap.append(len(out)//4)
        if i not in omitted:
            out+=struct.pack("<I",v)
    for i,(dest,bits,shift) in edges.items():
        require(i not in omitted,"omitted branch")
        delta=remap[dest]-remap[i]
        require(-(1<<(bits-1))<=delta<1<<(bits-1),"branch displacement")
        mask=(1<<bits)-1
        struct.pack_into("<I",out,remap[i]*4,(words[i]&~(mask<<shift))+((delta&mask)<<shift))
    for name,value in labels.items():
        labels[name]=4*remap[value//4]
    require(out[:4*first]==raw[:4*first],"changed wrapper")
    return bytes(out),dict(changes)


class ScheduledCode(CheckedCode):
    def finish(self):
        raw=super().finish()
        result,self.edits=schedule(raw,self.labels,self.owner.live<23)
        return result


class ScheduledPlan(ProvenPlan):
    def __init__(self,program,entry):
        super().__init__(program,entry)
        self.c=ScheduledCode(self)

    def build(self,key):
        obj,meta=super().build(key)
        meta["edits"]=self.c.edits
        return obj,meta
