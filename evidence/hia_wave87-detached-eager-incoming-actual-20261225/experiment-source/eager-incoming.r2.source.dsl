def project(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<BASE or length(s)>MAXIN:
        return INVALID
    if length(o)<96 or length(o)>CAP or length(w)<16 or length(w)>64:
        return LIMIT
    if valid_header(s)==0:
        return INVALID
    n=load_word(s,56)
    if length(s)!=BASE+96*n:
        return INVALID
    if valid_routes(s)==0 or valid_token(s)==0:
        return INVALID
    if valid_rows(s,n,load_word(s,48))==0:
        return INVALID
    which=find_key(s,n)
    if which==0:
        return ABSENT
    at=BASE+96*(which-1)
    if load_word(s,at+24)!=1:
        return INVALID
    # Every byte, index, row and output bound has been checked before first write.
    store_word(o,0,OUTMAG)
    store_word(o,8,1)
    store_word(o,16,load_word(s,16))
    store_word(o,24,load_word(s,24))
    store_word(o,32,load_word(s,32))
    store_word(o,40,load_word(s,40))
    store_word(o,48,load_word(s,48))
    store_word(o,56,which)
    store_word(o,64,load_word(s,at+16))
    store_word(o,72,load_word(s,at+24))
    store_word(o,80,load_word(s,64))
    store_word(o,88,load_word(s,72))
    return 96

def valid_header(s:readbuf)->u64:
    if load_word(s,0)!=MAGIC or load_word(s,8)!=1:
        return 0
    if load_word(s,16)<1 or load_word(s,16)>31:
        return 0
    if load_word(s,24)<1 or load_word(s,24)>126 or load_word(s,32)<1 or load_word(s,32)>512:
        return 0
    if load_word(s,40)<1 or load_word(s,40)>256 or load_word(s,48)<1 or load_word(s,48)>2048:
        return 0
    if load_word(s,56)>64 or load_word(s,64)<1 or load_word(s,64)>=TOKEN_COUNT:
        return 0
    if load_word(s,72)<1 or load_word(s,72)>load_word(s,48) or load_word(s,80)!=5:
        return 0
    if load_word(s,88)!=128 or load_word(s,96)!=192 or load_word(s,104)!=32 or load_word(s,112)!=SOURCE_BYTES or load_word(s,120)!=0:
        return 0
    return 1

def valid_routes(s:readbuf)->u64:
    # Old action receipt, direct action6 NO ELSE only; no reauthentication of action semantics.
    if load_word(s,128)!=ACTMAG or load_word(s,136)!=6 or load_word(s,144)!=load_word(s,32):
        return 0
    arm=load_word(s,152)
    if arm<1 or arm>512 or arm==load_word(s,32) or load_word(s,160)!=0 or load_word(s,168)!=load_word(s,64):
        return 0
    if load_word(s,176)!=1 or load_word(s,184)<1 or load_word(s,184)>24576 or load_word(s,192)!=1:
        return 0
    i=200
    while i<256:
        if load_word(s,i)!=0:
            return 0
        i=i+8
    # Actual old topology output HIASTI01 mode1 and same action/arm/slot/stmt.
    if load_word(s,256)!=ROUTEMAG or load_word(s,264)!=1 or load_word(s,272)!=1 or load_word(s,280)!=load_word(s,24) or load_word(s,288)!=load_word(s,32) or load_word(s,296)!=1 or load_word(s,304)!=6:
        return 0
    if load_word(s,312)<1 or load_word(s,312)>128 or load_word(s,320)>512:
        return 0
    i=328
    while i<360:
        if load_word(s,i)!=0:
            return 0
        i=i+8
    if load_word(s,360)!=arm or load_word(s,368)<1 or load_word(s,368)>128:
        return 0
    i=376
    while i<448:
        if load_word(s,i)!=0:
            return 0
        i=i+8
    return 1

def valid_type(t:u64)->u64:
    if t==1 or t==6 or t==7:
        return 1
    return 0

def alpha(c:u64)->u64:
    if c>=65 and c<=90 or c>=97 and c<=122 or c==95:
        return 1
    return 0

def lexical_name(s:readbuf,at:u64,n:u64)->u64:
    if n<1 or n>64:
        return 0
    if alpha(byte(s,at))==0:
        return 0
    i=1
    while i<n:
        c=byte(s,at+i)
        if alpha(c)==0 and (c<48 or c>57):
            return 0
        i=i+1
    return 1

def valid_token(s:readbuf)->u64:
    # Exact actual captured lexical token record geometry, source span controls.
    if load_word(s,448)!=1 or load_word(s,472)!=0:
        return 0
    span=load_word(s,456)
    lo=span&4294967295
    hi=span>>32
    if lo>=hi or hi>SOURCE_BYTES or hi-lo>64:
        return 0
    c=load_word(s,464)
    line=c&65535
    col=(c>>16)&65535
    endline=(c>>32)&65535
    endcol=c>>48
    if line==0 or endline!=line or endcol<col:
        return 0
    if endcol-col!=hi-lo:
        return 0
    return lexical_name(s,SOURCE_AT+lo,hi-lo)

def valid_name(s:readbuf,at:u64,n:u64)->u64:
    if lexical_name(s,at,n)==0:
        return 0
    i=n
    while i<64:
        if byte(s,at+i)!=0:
            return 0
        i=i+1
    return 1

def same_bytes(s:readbuf,a:u64,b:u64,n:u64)->u64:
    i=0
    while i<n:
        if byte(s,a+i)!=byte(s,b+i):
            return 0
        i=i+1
    return 1

def valid_rows(s:readbuf,n:u64,serial:u64)->u64:
    i=0
    while i<n:
        at=BASE+96*i
        if load_word(s,at)!=i+1:
            return 0
        k=load_word(s,at+8)
        v=load_word(s,at+16)
        t=load_word(s,at+24)
        if k<1 or k>64 or v<1 or v>serial or valid_type(t)==0:
            return 0
        if valid_name(s,at+32,k)==0:
            return 0
        j=0
        while j<i:
            other=BASE+96*j
            if load_word(s,other+8)==k:
                if same_bytes(s,other+32,at+32,k)!=0:
                    return 0
            j=j+1
        i=i+1
    return 1

def find_key(s:readbuf,n:u64)->u64:
    span=load_word(s,456)
    lo=span&4294967295
    k=(span>>32)-lo
    i=0
    while i<n:
        at=BASE+96*i
        if load_word(s,at+8)==k:
            if same_bytes(s,at+32,SOURCE_AT+lo,k)!=0:
                return i+1
        i=i+1
    return 0
