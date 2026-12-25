# Closed detached original false source transformation data only.
# No generic pattern or runtime use. Exact original table/stream custody is external.
# Output second scan only after dry size/match/cap checks; workspace untouched.
def transform(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if geometry(s,o,w)==0:
        return FAIL
    if valid_tables(s)==0:
        return FAIL
    z=load_word(s,24)
    b=load_word(s,32)
    start=6224+b
    if ascii_range(s,6224,b)==0 or ascii_range(s,start,z)==0:
        return FAIL
    st=load_word(s,16)
    packed=dry(s,st,start,z)
    if packed==0:
        return FAIL
    n=packed>>32
    if n>131072 or 64+n>length(o):
        return FAIL
    store_word(o,0,MAGIC)
    store_word(o,8,1)
    store_word(o,16,st)
    store_word(o,24,st+1)
    store_word(o,32,n)
    store_word(o,40,packed&4294967295)
    final=0
    if st==172:
        final=1
    store_word(o,48,final)
    store_word(o,56,0)
    commit(s,o,st,start,z)
    return 64+n

def geometry(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<6224 or length(s)>1048576 or length(o)<64 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=MAGIC or load_word(s,8)!=1 or load_word(s,16)>172:
        return 0
    n=load_word(s,24)
    b=load_word(s,32)
    if n==0 or n>131072 or b>16384:
        return 0
    if load_word(s,16)==0:
        if b==0:
            return 0
    else:
        if b!=0:
            return 0
    if load_word(s,40)!=103 or load_word(s,48)!=24 or load_word(s,56)!=48 or load_word(s,64)!=6096 or length(s)!=6224+b+n:
        return 0
    i=72
    while i<128:
        if load_word(s,i)!=0:
            return 0
        i=i+8
    return 1

def ascii_range(s:readbuf,p:u64,n:u64)->u64:
    i=0
    while i<n:
        x=byte(s,p+i)
        if x==0 or x>127:
            return 0
        i=i+1
    return 1

def alpha(c:u64)->u64:
    if c>=65 and c<=90 or c>=97 and c<=122 or c==95:
        return 1
    return 0

def digit_char(c:u64)->u64:
    if c>=48 and c<=57:
        return 1
    return 0

def word_char(c:u64)->u64:
    if alpha(c)!=0 or digit_char(c)!=0 or c==46 or c==45:
        return 1
    return 0

def padded(s:readbuf,p:u64,n:u64)->u64:
    i=n
    while i<32:
        if byte(s,p+i)!=0:
            return 0
        i=i+1
    return 1

def valid_keyword(s:readbuf,i:u64)->u64:
    p=128+48*i
    n=load_word(s,p+8)
    if load_word(s,p)!=300+i or n==0 or n>32:
        return 0
    if n>=2:
        x=byte(s,p+16)
        if x==118 or x==102 or x==98:
            if digit_char(byte(s,p+17))!=0:
                return 0
    j=0
    while j<n:
        if word_char(byte(s,p+16+j))==0:
            return 0
        j=j+1
    return padded(s,p+16,n)

def same_name(s:readbuf,p:u64,q:u64)->u64:
    n=load_word(s,p+8)
    if n!=load_word(s,q+8):
        return 0
    j=0
    while j<n:
        if byte(s,p+16+j)!=byte(s,q+16+j):
            return 0
        j=j+1
    return 1

def unique_keyword(s:readbuf,i:u64)->u64:
    j=0
    while j<i:
        if same_name(s,128+48*i,128+48*j)!=0:
            return 0
        j=j+1
    return 1

def valid_constant(s:readbuf,i:u64)->u64:
    p=5072+48*i
    n=load_word(s,p+8)
    if n!=constant_key_len(i) or n==0 or n>32:
        return 0
    j=0
    while j<n:
        if byte(s,p+16+j)!=constant_key_byte(i,j):
            return 0
        j=j+1
    return padded(s,p+16,n)

def valid_tables(s:readbuf)->u64:
    i=0
    while i<103:
        if valid_keyword(s,i)==0 or unique_keyword(s,i)==0:
            return 0
        i=i+1
    i=0
    while i<24:
        if valid_constant(s,i)==0:
            return 0
        i=i+1
    return 1

def decimal_len(v:u64)->u64:
    n=1
    while n<20:
        if v<power10(n):
            return n
        n=n+1
    return n

def match_decimal(s:readbuf,p:u64,end:u64,v:u64)->u64:
    n=decimal_len(v)
    if p>end or n>end-p:
        return 0
    j=n
    while j>0:
        q=power10(j-1)
        d=0
        while v>=q:
            v=v-q
            d=d+1
        if byte(s,p+n-j)!=48+d:
            return 0
        j=j-1
    return n

def write_decimal(o:mutbuf,p:u64,v:u64)->u64:
    n=decimal_len(v)
    j=n
    while j>0:
        q=power10(j-1)
        d=0
        while v>=q:
            v=v-q
            d=d+1
        store(o,p+n-j,48+d)
        j=j-1
    return n

def match_raw(s:readbuf,p:u64,end:u64,q:u64,n:u64)->u64:
    if p>end or n>end-p:
        return 0
    j=0
    while j<n:
        if byte(s,p+j)!=byte(s,q+j):
            return 0
        j=j+1
    return n

def match_static(s:readbuf,p:u64,end:u64,id:u64)->u64:
    n=literal_len(id)
    if n==0 or p>end or n>end-p:
        return 0
    j=0
    while j<n:
        if byte(s,p+j)!=literal_byte(id,j):
            return 0
        j=j+1
    return n

def match_keyword(s:readbuf,p:u64,end:u64,st:u64)->u64:
    if p>=end or byte(s,p)!=64:
        return 0
    q=128+48*(st-1)
    n=load_word(s,q+8)
    if end-p<n+2:
        return 0
    if byte(s,p+n+1)!=64:
        return 0
    if match_raw(s,p+1,end,q+16,n)==0:
        return 0
    return n+2

def match_constant(s:readbuf,p:u64,end:u64,st:u64)->u64:
    q=5072+48*(st-104)
    return match_raw(s,p,end,q+16,load_word(s,q+8))

def is_put(st:u64)->u64:
    if st>=128 and st<168:
        return (st-128)&1
    return 0

def private_number(s:readbuf,st:u64)->u64:
    if st>=128 and st<138:
        return small_offset((st-128)>>1)
    if st>=138 and st<168:
        return word_offset((st-138)>>1)
    if st>=168 and st<171:
        return extra_offset(st-168)
    if st==171:
        return load_word(s,5072+48*4)
    return load_word(s,5072+48*9)

def private_prefix(st:u64)->u64:
    if is_put(st)!=0:
        return 3
    return 2

def pattern_tail(st:u64)->u64:
    if st==171:
        return 5
    return 6

def identifier_end(s:readbuf,p:u64,end:u64)->u64:
    if p>=end:
        return 0
    if alpha(byte(s,p))==0:
        return 0
    j=p+1
    while j<end:
        c=byte(s,j)
        if alpha(c)==0 and digit_char(c)==0:
            return j
        j=j+1
    return j

def match_pattern_rest(s:readbuf,p:u64,end:u64,st:u64)->u64:
    if match_static(s,p,end,4)==0:
        return 0
    j=identifier_end(s,p+3,end)
    if j==0:
        return 0
    n=match_static(s,j,end,pattern_tail(st))
    if n==0:
        return 0
    return j+n

def match_private(s:readbuf,p:u64,end:u64,st:u64)->u64:
    if match_static(s,p,end,private_prefix(st))==0:
        return 0
    n=match_decimal(s,p+7,end,private_number(s,st))
    if n==0:
        return 0
    q=p+7+n
    if st>=171:
        z=match_pattern_rest(s,q,end,st)
        if z==0:
            return 0
        return z-p
    if q>=end:
        return 0
    want=41
    if is_put(st)!=0:
        want=44
    if byte(s,q)!=want:
        return 0
    return q+1-p

def match_at(s:readbuf,p:u64,end:u64,st:u64)->u64:
    if st==0:
        return match_static(s,p,end,1)
    if st<104:
        return match_keyword(s,p,end,st)
    if st<128:
        return match_constant(s,p,end,st)
    if p>=end:
        return 0
    if byte(s,p)!=103 and byte(s,p)!=112:
        return 0
    return match_private(s,p,end,st)

def selected_number(s:readbuf,st:u64)->u64:
    if st<104:
        return load_word(s,128+48*(st-1))
    return load_word(s,5072+48*(st-104))

def replacement_name(st:u64)->u64:
    if st>=138 and st<168:
        if is_put(st)!=0:
            return 10
        return 9
    if is_put(st)!=0:
        return 8
    return 7

def replaced_length(s:readbuf,st:u64,matched:u64)->u64:
    if st==0:
        return load_word(s,32)
    if st<128:
        return decimal_len(selected_number(s,st))
    return matched-3+literal_len(replacement_name(st))

def dry(s:readbuf,st:u64,start:u64,n:u64)->u64:
    p=start
    end=start+n
    size=0
    count=0
    while p<end:
        m=match_at(s,p,end,st)
        if m==0:
            if size>=131072:
                return 0
            size=size+1
            p=p+1
        else:
            r=replaced_length(s,st,m)
            if r>131072-size:
                return 0
            size=size+r
            count=count+1
            p=p+m
    return (size<<32)|count

def copy_raw(s:readbuf,o:mutbuf,p:u64,d:u64,n:u64)->u64:
    j=0
    while j<n:
        store(o,d+j,byte(s,p+j))
        j=j+1
    return n

def write_literal(o:mutbuf,d:u64,id:u64)->u64:
    n=literal_len(id)
    j=0
    while j<n:
        store(o,d+j,literal_byte(id,j))
        j=j+1
    return n

def write_replacement(s:readbuf,o:mutbuf,p:u64,d:u64,st:u64,m:u64)->u64:
    if st==0:
        return copy_raw(s,o,6224,d,load_word(s,32))
    if st<128:
        return write_decimal(o,d,selected_number(s,st))
    n=write_literal(o,d,replacement_name(st))
    return n+copy_raw(s,o,p+3,d+n,m-3)

def commit(s:readbuf,o:mutbuf,st:u64,start:u64,n:u64)->u64:
    p=start
    end=start+n
    d=64
    while p<end:
        m=match_at(s,p,end,st)
        if m==0:
            store(o,d,byte(s,p))
            d=d+1
            p=p+1
        else:
            d=d+write_replacement(s,o,p,d,st,m)
            p=p+m
    return d

def power10(i:u64)->u64:
    if i==0:
        return 1
    if i==1:
        return 10
    if i==2:
        return 100
    if i==3:
        return 1000
    if i==4:
        return 10000
    if i==5:
        return 100000
    if i==6:
        return 1000000
    if i==7:
        return 10000000
    if i==8:
        return 100000000
    if i==9:
        return 1000000000
    if i==10:
        return 10000000000
    if i==11:
        return 100000000000
    if i==12:
        return 1000000000000
    if i==13:
        return 10000000000000
    if i==14:
        return 100000000000000
    if i==15:
        return 1000000000000000
    if i==16:
        return 10000000000000000
    if i==17:
        return 100000000000000000
    if i==18:
        return 1000000000000000000
    if i==19:
        return 10000000000000000000
    return 0

def small_offset(i:u64)->u64:
    if i==0:
        return 32
    if i==1:
        return 48
    if i==2:
        return 64
    if i==3:
        return 72
    if i==4:
        return 232
    return 0

def word_offset(i:u64)->u64:
    if i==0:
        return 0
    if i==1:
        return 8
    if i==2:
        return 24
    if i==3:
        return 40
    if i==4:
        return 56
    if i==5:
        return 80
    if i==6:
        return 88
    if i==7:
        return 96
    if i==8:
        return 104
    if i==9:
        return 112
    if i==10:
        return 120
    if i==11:
        return 136
    if i==12:
        return 224
    if i==13:
        return 240
    if i==14:
        return 248
    return 0

def extra_offset(i:u64)->u64:
    if i==0:
        return 264
    if i==1:
        return 360
    if i==2:
        return 432
    return 0

def constant_key_len(i:u64)->u64:
    if i==0:
        return 5
    if i==1:
        return 7
    if i==2:
        return 5
    if i==3:
        return 7
    if i==4:
        return 5
    if i==5:
        return 4
    if i==6:
        return 7
    if i==7:
        return 5
    if i==8:
        return 6
    if i==9:
        return 7
    if i==10:
        return 5
    if i==11:
        return 6
    if i==12:
        return 5
    if i==13:
        return 10
    if i==14:
        return 11
    if i==15:
        return 16
    if i==16:
        return 14
    if i==17:
        return 15
    if i==18:
        return 14
    if i==19:
        return 12
    if i==20:
        return 14
    if i==21:
        return 13
    if i==22:
        return 9
    if i==23:
        return 12
    return 0

def constant_key_word_0(i:u64,j:u64)->u64:
    if i==0:
        if j==0:
            return 297749529158
        return 0
    if i==1:
        if j==0:
            return 19496855097594694
        return 0
    if i==2:
        if j==0:
            return 297749529154
        return 0
    if i==3:
        if j==0:
            return 19496855097594690
        return 0
    if i==4:
        if j==0:
            return 297749529174
        return 0
    if i==5:
        if j==0:
            return 1397183041
        return 0
    if i==6:
        if j==0:
            return 19513313144097094
        return 0
    if i==7:
        if j==0:
            return 297749529155
        return 0
    return 0

def constant_key_word_1(i:u64,j:u64)->u64:
    if i==8:
        if j==0:
            return 76228175614787
        return 0
    if i==9:
        if j==0:
            return 19513313143570755
        return 0
    if i==10:
        if j==0:
            return 297749529163
        return 0
    if i==11:
        if j==0:
            return 88293057249603
        return 0
    if i==12:
        if j==0:
            return 297749529169
        return 0
    if i==13:
        if j==0:
            return 4702407037563785807
        if j==1:
            return 17747
        return 0
    if i==14:
        if j==0:
            return 5283372497529424962
        if j==1:
            return 5130567
        return 0
    if i==15:
        if j==0:
            return 6076286399292129613
        if j==1:
            return 6002822529696355666
        return 0
    return 0

def constant_key_word_2(i:u64,j:u64)->u64:
    if i==16:
        if j==0:
            return 4995142087488323917
        if j==1:
            return 91556963896927
        return 0
    if i==17:
        if j==0:
            return 5714018247315571021
        if j==1:
            return 23448525506625859
        return 0
    if i==18:
        if j==0:
            return 4922226994203089236
        if j==1:
            return 91539867066181
        return 0
    if i==19:
        if j==0:
            return 6007592228066181971
        if j==1:
            return 1163149652
        return 0
    if i==20:
        if j==0:
            return 6866935353439439180
        if j==1:
            return 91557248909654
        return 0
    if i==21:
        if j==0:
            return 6866935353439439180
        if j==1:
            return 357677747270
        return 0
    if i==22:
        if j==0:
            return 6146359430676496722
        if j==1:
            return 69
        return 0
    if i==23:
        if j==0:
            return 5283653994451321170
        if j==1:
            return 1313818964
        return 0
    return 0

def constant_key_word(i:u64,j:u64)->u64:
    if i<8:
        return constant_key_word_0(i,j)
    if i<16:
        return constant_key_word_1(i,j)
    if i<24:
        return constant_key_word_2(i,j)
    return 0

def constant_key_byte(i:u64,j:u64)->u64:
    return (constant_key_word(i,j>>3)>>(8*(j&7)))&255

def literal_len(i:u64)->u64:
    if i==1:
        return 16
    if i==2:
        return 7
    if i==3:
        return 7
    if i==4:
        return 3
    if i==5:
        return 6
    if i==6:
        return 11
    if i==7:
        return 4
    if i==8:
        return 5
    if i==9:
        return 11
    if i==10:
        return 11
    return 0

def literal_word_0(i:u64,j:u64)->u64:
    if i==1:
        if j==0:
            return 6864702232740840779
        if j==1:
            return 5642809484373808454
        return 0
    if i==2:
        if j==0:
            return 9056089546188135
        return 0
    if i==3:
        if j==0:
            return 9056089546192240
        return 0
    if i==4:
        if j==0:
            return 2108192
        return 0
    if i==5:
        if j==0:
            return 45312729164320
        return 0
    if i==6:
        if j==0:
            return 2317981841763609120
        if j==1:
            return 2700849
        return 0
    if i==7:
        if j==0:
            return 1702132066
        return 0
    if i==8:
        if j==0:
            return 435711603827
        return 0
    return 0

def literal_word_1(i:u64,j:u64)->u64:
    if i==9:
        if j==0:
            return 7306913809780798579
        if j==1:
            return 3289972
        return 0
    if i==10:
        if j==0:
            return 8462368589178041459
        if j==1:
            return 3289972
        return 0
    return 0

def literal_word(i:u64,j:u64)->u64:
    if i<9:
        return literal_word_0(i,j)
    if i<11:
        return literal_word_1(i,j)
    return 0

def literal_byte(i:u64,j:u64)->u64:
    return (literal_word(i,j>>3)>>(8*(j&7)))&255

