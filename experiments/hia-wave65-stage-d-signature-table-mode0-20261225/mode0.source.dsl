def project(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if valid(s,o,w)==0:
        return FAIL
    store_word(o,0,MAGIC)
    store_word(o,8,1)
    store_word(o,16,0)
    store_word(o,24,126)
    store_word(o,32,224)
    store_word(o,40,0)
    store_word(o,48,0)
    store_word(o,56,0)
    i=0
    a=OCC
    while i<126:
        n=field(s,i,8)
        p=64+224*i
        store_word(o,p,i+1)
        store_word(o,p+8,span_len(s,a))
        store_word(o,p+16,n)
        store_word(o,p+24,type_code(s,a+40))
        j=0
        while j<64:
            c=0
            if j<span_len(s,a):
                c=byte(s,span_pos(s,a)+j)
            store(o,p+32+j,c)
            j=j+1
        j=0
        while j<16:
            t=0
            if j<n:
                t=type_code(s,a+120+80*j)
            store_word(o,p+96+8*j,t)
            j=j+1
        a=a+80+80*n
        i=i+1
    return 28288
def field(s:readbuf,i:u64,k:u64)->u64:
    return load_word(s,192+384*i+8*k)
def span_pos(s:readbuf,a:u64)->u64:
    return SRC+(load_word(s,a+16)&4294967295)
def span_len(s:readbuf,a:u64)->u64:
    r=load_word(s,a+16)
    return (r>>32)-(r&4294967295)
def alpha(c:u64)->u64:
    if c>=65 and c<=90 or c>=97 and c<=122 or c==95:
        return 1
    return 0
def valid_name(s:readbuf,a:u64,index:u64)->u64:
    if a+40>length(s) or index>=32495 or load_word(s,a)!=index:
        return 0
    if (load_word(s,a+8)&255)!=1 or load_word(s,a+32)!=0:
        return 0
    v=load_word(s,a+16)
    lo=v&4294967295
    hi=v>>32
    if lo>=hi or hi>109674 or hi-lo>64:
        return 0
    if alpha(byte(s,SRC+lo))==0:
        return 0
    j=lo+1
    while j<hi:
        c=byte(s,SRC+j)
        if alpha(c)==0 and (c<48 or c>57):
            return 0
        j=j+1
    return 1
def packed(s:readbuf,a:u64)->u64:
    n=span_len(s,a)
    if n>8:
        return 0
    q=0
    j=0
    while j<n:
        q=q|(byte(s,span_pos(s,a)+j)<<(8*j))
        j=j+1
    return q
def type_code(s:readbuf,a:u64)->u64:
    q=packed(s,a)
    if q==T1:
        return 1
    if q==T2:
        return 2
    if q==T3:
        return 3
    if q==T4:
        return 4
    if q==T5:
        return 5
    if q==T6:
        return 6
    if q==T7:
        return 7
    if q==T8:
        return 8
    if q==T9:
        return 9
    if q==T10:
        return 10
    if q==T11:
        return 11
    if q==T12:
        return 12
    if q==T13:
        return 13
    if q==T14:
        return 14
    if q==T15:
        return 15
    if q==T16:
        return 16
    return 0
def same(s:readbuf,a:u64,b:u64)->u64:
    n=span_len(s,a)
    if n!=span_len(s,b):
        return 0
    j=0
    while j<n:
        if byte(s,span_pos(s,a)+j)!=byte(s,span_pos(s,b)+j):
            return 0
        j=j+1
    return 1
def valid_row(s:readbuf,i:u64,prior:u64,a:u64)->u64:
    first=field(s,i,0)
    name=field(s,i,1)
    ret=field(s,i,2)
    colon=field(s,i,3)
    indent=field(s,i,4)
    dedent=field(s,i,5)
    if first>=name or name>=ret or ret>=colon or colon>=indent or indent>field(s,i,6) or field(s,i,6)>field(s,i,7) or field(s,i,7)>=dedent or dedent>=32495:
        return 0
    if i!=0 and first<=prior:
        return 0
    if field(s,i,9)>=field(s,i,10) or field(s,i,10)>109674 or field(s,i,8)>16 or field(s,i,13)!=0 or field(s,i,14)!=0 or field(s,i,15)!=0:
        return 0
    if valid_name(s,a,name)==0 or valid_name(s,a+40,ret)==0 or type_code(s,a+40)==0:
        return 0
    if i==0 and packed(s,a)!=COMPILE:
        return 0
    return valid_params(s,i,a,name,ret)
def valid_params(s:readbuf,i:u64,a:u64,name:u64,ret:u64)->u64:
    n=field(s,i,8)
    j=0
    while j<n:
        ni=field(s,i,16+2*j)
        ti=field(s,i,17+2*j)
        p=a+80+80*j
        if name>=ni or ni>=ti or ti>=ret:
            return 0
        if valid_name(s,p,ni)==0 or valid_name(s,p+40,ti)==0 or type_code(s,p+40)==0:
            return 0
        k=0
        while k<j:
            if same(s,p,a+80+80*k)!=0:
                return 0
            k=k+1
        j=j+1
    j=16+2*n
    while j<48:
        if field(s,i,j)!=0:
            return 0
        j=j+1
    return 1
def unique(s:readbuf,i:u64,a:u64)->u64:
    k=0
    b=OCC
    while k<i:
        if same(s,a,b)!=0:
            return 0
        b=b+80+80*field(s,k,8)
        k=k+1
    return 1
def valid(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<OCC or length(s)>329610 or length(o)<28288 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=MAGIC or load_word(s,8)!=1 or load_word(s,16)!=0 or load_word(s,24)!=48448 or load_word(s,32)!=109674 or load_word(s,40)!=32495:
        return 0
    k=load_word(s,48)
    if k<252 or k>4284 or load_word(s,56)!=40*k or OCC+40*k!=length(s):
        return 0
    j=64
    while j<128:
        if load_word(s,j)!=0:
            return 0
        j=j+8
    if load_word(s,128)!=HEADER or load_word(s,136)!=126 or load_word(s,144)!=109674 or load_word(s,152)!=32495 or load_word(s,160)!=384 or load_word(s,168)!=0 or load_word(s,176)!=0 or load_word(s,184)!=0:
        return 0
    i=0
    a=OCC
    prior=0
    while i<126:
        if valid_row(s,i,prior,a)==0 or unique(s,i,a)==0:
            return 0
        prior=field(s,i,5)
        a=a+80+80*field(s,i,8)
        i=i+1
    if a!=length(s):
        return 0
    return 1
