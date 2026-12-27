"""Independent ELF64 readback of the original slots and the HIA-generated outputs."""
from struct import unpack_from,iter_unpack
from collections import Counter
from hashlib import sha256
from material import need,sha


def parse(raw):
    e=unpack_from("<16sHHIQQQIHHHHHH",raw)
    need(e[1:4]==(1,62,1) and e[-3:]==(64,7,5) and e[6]+448==len(raw),"relocatable ELF")
    headers=list(iter_unpack("<IIQQQQIIQQ",raw[e[6]:]))
    def read(index):
        row=headers[index]
        start,n=row[4:6]
        need(start+n<=e[6],"section range")
        return raw[start:start+n]
    need([r[1] for r in headers]==[0,1,4,2,3,3,1] and headers[1][4]==64 and
         headers[2][6:]==(3,1,8,24),"section inventory")
    strings=read(4)
    syms=[]
    defs=[]
    for i,(at,typ,vis,idx,p,n) in enumerate(iter_unpack("<IBBHQQ",read(3))):
        label=strings[at:strings.index(0,at)].decode("ascii")
        syms.append((i,label,typ,vis,idx,p,n))
        if i>=2 and idx:
            need(idx==1 and n>0 and (typ,vis) in {(2,2),(18,0)},"function declaration")
            defs.append((p,n,i))
    rel=list(iter_unpack("<QQq",read(2)))
    code=read(1)
    lo=j=0
    bodies={}
    for p,n,i in sorted(defs):
        need(p==lo and p+n<=len(code) and i not in bodies,"nonoverlapping symbols")
        calls=[]
        pending=p
        while j<len(rel) and rel[j][0]<p+n:
            pos,tag,bias=rel[j]
            need(pending<pos<=p+n-4 and bias==-4 and tag&0xffffffff==4 and 2<=tag>>32<len(syms)
                 and code[pos-1:pos+4]==b"\xe8\0\0\0\0","E8 PLT32")
            calls.append((pos,tag>>32))
            pending=pos+4
            j+=1
        bodies[i]=(p,n,calls)
        lo=p+n
    need(j==len(rel) and lo==len(code),"closed text coverage")
    return code,bodies,syms


def audit(h,a,b,merged,linked):
    def q(n):
        return unpack_from("<Q",h,n)[0]
    n0,n1,nw=q(8),q(16),q(24)
    total=n0+n1+nw
    names={}
    targets={}
    for i in range(total+5):
        pos=32768+i*80
        k=q(pos)
        names[k]=h[pos+24:pos+24+q(pos+8)].decode("ascii")
        if k>=total:
            targets[k]=q(pos+16)
    original={}
    dropped=Counter()
    for page,raw in enumerate([a,b]):
        base=(128,16384)[page]
        code,bodies,syms=parse(raw)
        need(len(bodies)==q(base) and len(syms)==q(base+8),"source inventory")
        for j,(idx,(start,n,calls)) in enumerate(bodies.items()):
            role=q(base+4096+24*j+8)
            logical=q(base+64+8*idx)
            need(idx==q(base+4096+24*j) and len(calls)==q(base+4096+24*j+16),"source ordinal")
            if role in (2,3):
                dropped["witnesses" if role==2 else "wrapper_duplicates"]+=1
                continue
            need(logical not in original and logical<total,"unique owner")
            original[logical]=(code[start:start+n],[(off-start,q(base+64+8*dest)) for off,dest in calls])
    code,bodies,syms=parse(merged)
    need(len(code)==len(linked) and len(bodies)==len(original)==total,"all bodies")
    for i,(idx,(start,n,edges)) in enumerate(bodies.items()):
        targets[i]=4192+start
        need(names[i]==syms[idx][1] and syms[idx][2]==(2 if i<n0+n1 else 18),"canonical symbol")
    counts=Counter()
    flow=sha256()
    for i,(_, (start,n,edges)) in enumerate(bodies.items()):
        source,refs=original[i]
        need(code[start:start+n]==source,"unchanged original body")
        cursor=start
        for (pos,sym),(old,target) in zip(edges,refs,strict=True):
            need(old+start==pos and syms[sym][1]==names[target],"canonical relocation identity")
            need(linked[cursor:pos]==code[cursor:pos],"unchanged interval")
            delta=unpack_from("<i",linked,pos)[0]
            need(delta+4192+pos+4==targets[target],"signed relative target")
            counts["unchanged_bytes"]+=pos-cursor
            counts["relocation_slots"]+=1
            counts["negative_displacements"]+=int(delta<0)
            counts["positive_displacements"]+=int(delta>0)
            if i>=n0+n1:
                counts["wrapper_calls"]+=1
            elif target>=total:
                counts["external_calls"]+=1
            else:
                counts["core_calls"]+=1
                if (i<n0)!=(target<n0):
                    counts["cross_calls"]+=1
            cursor=pos+4
            flow.update((f"{i} {pos} {target} {sym} {delta}\n").encode())
        need(linked[cursor:start+n]==code[cursor:start+n],"unchanged suffix")
        counts["unchanged_bytes"]+=start+n-cursor
    need(counts["unchanged_bytes"]+4*counts["relocation_slots"]==len(linked),"complete byte coverage")
    return dict(counts=dict(counts),dropped=dict(dropped),rebased=flow.hexdigest(),
                relocatable_bytes=len(merged),text_bytes=len(linked),relocatable_sha256=sha(merged),
                original_text_sha256=sha(code),linked_text_sha256=sha(linked))


