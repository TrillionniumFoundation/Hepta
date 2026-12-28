"""Bounded direct emission of regularly spelled version-one SSA instructions."""


def literal(data):
    data=data.encode("ascii")
    chunks=[]
    if len(data)<8:
        chunks.extend(f"store(o,out+{i},{ch})" for i,ch in enumerate(data))
    else:
        for i in sorted(set(range(0,len(data)-7,8))|{len(data)-8}):
            chunks.append(f"store_word(o,out+{i},{int.from_bytes(data[i:i+8],'little')})")
    chunks.append(f"out = out+{len(data)}")
    return "\n    ".join(chunks)


def fused():
    return f'''
def regular(s:readbuf,o:mutbuf,w:mutbuf,start:u64,end:u64) -> u64:
    if load_word(w,136)==1 or byte(s,start)!=118:
        return 0
    if load_word(w,40) >= 16384:
        return 0
    out = load_word(w,0)
    bound = out + 96 + 4*(end-start)
    if bound > 8388608 or bound > length(o):
        return 0
    stop = name_end(s,start,end)
    if stop==start or stop==end or byte(s,stop)!=58:
        return 0
    last = name_end(s,stop+1,end)
    if last == stop+1 or last+3 >= end or byte(s,last)!=32 or byte(s,last+1)!=61 or byte(s,last+2)!=32:
        return 0
    rhs = last+3
    op = opcode_end(s,rhs,end)
    if op==rhs or op==end or byte(s,op)!=40:
        return 0
    a = op+1
    b = op+1
    c = op+1
    if op+1<end and byte(s,op+1)!=41:
        a = name_end(s,op+1,end)
        if a==op+1:
            return 0
        b = a
        c = a
        if a<end and byte(s,a)==44:
            b = name_end(s,a+1,end)
            if b==a+1:
                return 0
            c = b
            if b<end and byte(s,b)==44:
                c = name_end(s,b+1,end)
                if c==b+1:
                    return 0
    if c==end or byte(s,c)!=41:
        return 0
    width = 8 + last-start + op-rhs + c-op-1
    if c+1!=end:
        if c+2>=end or byte(s,c+1)!=32 or attribute(s,w,c+2,end)==0:
            return 0
        width = width+end-c-1
    block_count = load_word(w,104)
    if block_count!=0:
        store(o,out,44)
        out = out+1
    {literal('{"out":[{"name":"')}
    transfer(o,s,out,start,stop-start)
    out = out+stop-start
    {literal('","type":"')}
    transfer(o,s,out,stop+1,last-stop-1)
    out = out+last-stop-1
    {literal('"}],"op":"')}
    transfer(o,s,out,rhs,op-rhs)
    out = out+op-rhs
    {literal('","args":[')}
    if a!=op+1:
        store(o,out,34)
        transfer(o,s,out+1,op+1,a-op-1)
        out = out+a-op
        if b!=a:
            store(o,out,34)
            store(o,out+1,44)
            store(o,out+2,34)
            transfer(o,s,out+3,a+1,b-a-1)
            out = out+2+b-a
            if c!=b:
                store(o,out,34)
                store(o,out+1,44)
                store(o,out+2,34)
                transfer(o,s,out+3,b+1,c-b-1)
                out = out+2+c-b
        store(o,out,34)
        out = out+1
    {literal('],"attrs":')}
    if c+1==end:
        store(o,out,123)
        store(o,out+1,125)
        out = out+2
    else:
        transfer(o,s,out,c+2,end-c-2)
        out = out+end-c-2
    store(o,out,125)
    store_word(w,0,out+1)
    store_word(w,232,c-op-1)
    store_word(w,216,width)
    store_word(w,40,load_word(w,40)+1)
    store_word(w,104,block_count+1)
    return 1
'''
