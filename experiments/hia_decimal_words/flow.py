"""Conservative A64 GPR liveness for a limited direct instruction stream."""
from shared import require


def transfers(v):
    # Unsupported operations conservatively use every register.
    d,a,b,h=v&31,(v>>5)&31,(v>>16)&31,(v>>10)&31
    if v&0xffff0fe0==0x9a9f07e0:
        return set(),{d}
    if v&0xffe00000 in (0x8b000000,0xcb000000,0xab000000,0xeb000000,
                        0xaa000000,0x8a000000,0x9a800000):
        return {a,b},{d}
    if v&0xffe00000==0x9b000000:
        return {a,b,h},{d}
    if v&0xffc00000 in (0x91000000,0xd1000000,0xf1000000,0xd3400000):
        return {a},{d}
    if v&0xff800000==0xd2800000:
        return set(),{d}
    if v&0xff800000==0xf2800000:
        return {d},{d}
    if v&0xffe0fc00 in (0x38606800,0x78606800,0xb8606800,0xf8606800):
        return {a,b},{d}
    if v&0xffe0fc00 in (0x38206800,0x78206800,0xb8206800,0xf8206800):
        return {a,b,d},set()
    if v&0xffe00c10==0xfa400000:
        return {a,b},set()
    if v&0xffc00000==0xf9000000:
        return {a,d},set()
    if v&0xffc00000==0xa8c00000:
        return {a},{h,d}
    if v in (0xd65f03c0,0xd4200000):
        return set(range(18,31)) if v==0xd65f03c0 else set(),set()
    return set(range(32)),set()


def simplify(words,edges,first,keep,stats,required):
    outgoing={}
    uses={}
    for i in range(first,len(words)):
        if i not in keep:
            continue
        v=words[i]
        next_=i+1
        while next_<len(words) and next_ not in keep:
            next_+=1
        if i in edges:
            target,bits,shift=edges[i]
            outgoing[i]={target,next_} if bits==19 else {target}
            uses[i]=({v&31} if bits==19 and v&0x7e000000==0x34000000 else set(),set())
        else:
            outgoing[i]=set() if v in (0xd65f03c0,0xd4200000) else {next_}
            uses[i]=transfers(v)
        require(outgoing[i]<=keep,"dangling edge")
    # A closed leaf has only one incoming call and no indirect entries.
    seen=set()
    todo=[first,*required]
    while todo:
        i=todo.pop()
        if i not in seen:
            seen.add(i)
            todo.extend(outgoing[i])
    dead=set(outgoing)-seen
    stats["unreachable"]=len(dead)
    keep.difference_update(dead)
    # Compute all values which could be used after the condition branch.
    live={i:set() for i in seen}
    order=sorted(seen,reverse=True)
    for _ in range(128):
        changed=False
        for i in order:
            read,write=uses[i]
            before=read|(set().union(*(live[k] for k in outgoing[i]))-write)
            if before!=live[i]:
                live[i]=before
                changed=True
        if not changed:
            break
    else:
        return
    incoming={dst for i,(dst,_,_) in edges.items() if i in seen}
    for i in sorted(seen):
        v=words[i]
        if v&0xffff0fe0!=0x9a9f07e0:
            continue
        reg=v&31
        for j in range(i+1,min(i+9,len(words))):
            if j not in keep:
                continue
            if j in incoming:
                break
            w=words[j]
            if j in edges and w&0x7e000000==0x34000000 and w&31==reg:
                if all(reg not in live[k] for k in outgoing[j]):
                    cond=((v>>12)&15)^((w>>24)&1)
                    require(cond<14,"unsupported condition")
                    words[j]=0x54000000+cond
                    keep.remove(i)
                    stats["direct_condition"]+=1
                break
            # Skip only flag-neutral arithmetic with no dependency on rd.
            if reg in set.union(*uses[j]):
                break
            if (w&0xffe00000 not in (0x8b000000,0xcb000000,0x9b000000,0xaa000000)
                    and w&0xff800000!=0xd2800000
                    and w&0xffc00000 not in (0x91000000,0xd1000000,0xd3400000)):
                break
