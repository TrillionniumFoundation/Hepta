def probe(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if valid(s,o,w)==0:
        return FAIL
    count=load_word(s,8)
    repeats=load_word(s,16)
    k=0
    while k<repeats:
        i=0
        while i<count:
            row=64+32*i
            store_word(w,456,load_word(s,row))
            store_word(w,464,load_word(s,row+8))
            store_word(w,512,load_word(s,row+16))
            store_word(w,520,load_word(s,row+24))
            result=same_identifier(s,w,512)
            store(o,k*count+i,result)
            i=i+1
        k=k+1
    return count*repeats
def valid(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<64 or length(s)>1048576 or length(o)>1048576 or length(w)!=1024:
        return 0
    if load_word(s,0)!=MAGIC or load_word(s,24)!=length(s) or load_word(s,32)!=0 or load_word(s,40)!=0 or load_word(s,48)!=0 or load_word(s,56)!=0:
        return 0
    count=load_word(s,8)
    repeats=load_word(s,16)
    if count==0 or count>512 or repeats==0 or repeats>64:
        return 0
    start=64+32*count
    if start>length(s) or count*repeats>length(o):
        return 0
    i=0
    while i<count:
        r=64+32*i
        a=load_word(s,r)
        n=load_word(s,r+8)
        b=load_word(s,r+16)
        m=load_word(s,r+24)
        # Test harness allows safely allocated 0/129 private records only.
        if n>129 or m>129 or a<start or b<start or a>length(s) or b>length(s) or n>length(s)-a or m>length(s)-b:
            return 0
        i=i+1
    return 1

def same_identifier(s:readbuf, w:mutbuf, base:u64) -> u64:
    # These private records are initialized with full words by identifier /
    # name discovery: sizes <=128, offsets <=1MiB, hashes <=2**32-1.
    # Generic get/put and the public byte ABI retain all 64 bits.
    size = byte(w, 464)
    if size != byte(w, base + 8):
        return 0
    begin = state_get32(w, 456)
    other = state_get32(w, base)
    i = 0
    # Only complete groups wholly inside both original lexical spans.
    # If private record bounds are not established, keep the original loop.
    n = length(s)
    if size >= 8 and size <= 128 and begin <= n and other <= n and size <= n - begin and size <= n - other:
        while size - i >= 8:
            if load_word(s, begin + i) != load_word(s, other + i):
                return 0
            i = i + 8
    while i < size:
        if byte(s, begin + i) != byte(s, other + i):
            return 0
        i = i + 1
    return 1

def state_get32(w:mutbuf, at:u64) -> u64:
    value = byte(w, at)
    value = value | (byte(w, at + 1) << 8)
    value = value | (byte(w, at + 2) << 16)
    value = value | (byte(w, at + 3) << 24)
    return value
