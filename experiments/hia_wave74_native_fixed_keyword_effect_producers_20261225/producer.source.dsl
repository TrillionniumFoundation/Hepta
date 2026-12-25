# Fixed detached original compiler keyword/effect text producers only.
# Raw original literal/table custody externally bound. No workspace stores.
# Both render passes identical over immutable disjoint input, first dry.
def produce(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if geometry(s,o,w)==0:
        return FAIL
    if valid_keywords(s)==0:
        return FAIL
    mode=load_word(s,16)
    if mode==0:
        if ascii_range(s,5072,557)==0:
            return FAIL
    else:
        if ascii_range(s,5504,867)==0 or valid_masks(s)==0:
            return FAIL
    packed=render(s,o,mode,0)
    pos=packed>>32
    groups=packed&4294967295
    if pos<64 or pos>65600 or pos>length(o) or groups==0:
        return FAIL
    store_word(o,0,MAGIC)
    store_word(o,8,1)
    store_word(o,16,mode)
    store_word(o,24,pos-64)
    store_word(o,32,groups)
    count=103
    if mode==1:
        count=27
    store_word(o,40,count)
    store_word(o,48,0)
    store_word(o,56,0)
    render(s,o,mode,1)
    return pos

def geometry(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<128 or length(s)>1048576 or length(o)<64 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=MAGIC or load_word(s,8)!=1 or load_word(s,16)>1:
        return 0
    if load_word(s,24)!=103 or load_word(s,32)!=48 or load_word(s,40)!=4944 or load_word(s,56)!=16:
        return 0
    if load_word(s,16)==0:
        if load_word(s,48)!=0 or load_word(s,64)!=0 or load_word(s,72)!=557 or length(s)!=5629:
            return 0
    else:
        if load_word(s,48)!=27 or load_word(s,64)!=432 or load_word(s,72)!=867 or length(s)!=6371:
            return 0
    i=80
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

def valid_keywords(s:readbuf)->u64:
    i=0
    while i<103:
        if valid_keyword(s,i)==0 or unique_keyword(s,i)==0:
            return 0
        i=i+1
    return 1

def name_matches(s:readbuf,p:u64,id:u64)->u64:
    n=literal_len(id)
    if n!=load_word(s,p+8):
        return 0
    j=0
    while j<n:
        if byte(s,p+16+j)!=literal_byte(id,j):
            return 0
        j=j+1
    return 1

def lookup_name(s:readbuf,id:u64)->u64:
    i=0
    while i<103:
        p=128+48*i
        if name_matches(s,p,id)!=0:
            return load_word(s,p)
        i=i+1
    return 0

def effect_first(s:readbuf)->u64:
    return lookup_name(s,19)

def effect_last(s:readbuf)->u64:
    last=lookup_name(s,20)
    if last==0:
        return 0
    i=0
    while i<27:
        k=load_word(s,5072+16*i)
        if k>last:
            last=k
        i=i+1
    return last

def mask_unique(s:readbuf,i:u64,k:u64)->u64:
    j=0
    while j<i:
        if load_word(s,5072+16*j)==k:
            return 0
        j=j+1
    return 1

def valid_masks(s:readbuf)->u64:
    first=effect_first(s)
    last=effect_last(s)
    if first<300 or first>402 or last<first or last>402:
        return 0
    i=0
    while i<27:
        p=5072+16*i
        k=load_word(s,p)
        if k<first or k>402 or load_word(s,p+8)>15 or mask_unique(s,i,k)==0:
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

def emit_decimal(o:mutbuf,p:u64,v:u64,write:u64)->u64:
    n=decimal_len(v)
    if write==0:
        return p+n
    j=n
    while j>0:
        q=power10(j-1)
        d=0
        while v>=q:
            v=v-q
            d=d+1
        store(o,p+n-j,48+d)
        j=j-1
    return p+n

def emit_literal(o:mutbuf,p:u64,id:u64,write:u64)->u64:
    n=literal_len(id)
    if write==0:
        return p+n
    j=0
    while j<n:
        store(o,p+j,literal_byte(id,j))
        j=j+1
    return p+n

def emit_raw(s:readbuf,o:mutbuf,p:u64,d:u64,n:u64,write:u64)->u64:
    if write==0:
        return d+n
    j=0
    while j<n:
        store(o,d+j,byte(s,p+j))
        j=j+1
    return d+n

def bucket_count(s:readbuf,n:u64)->u64:
    count=0
    i=0
    while i<103:
        if load_word(s,128+48*i+8)==n:
            count=count+1
        i=i+1
    return count

def emit_keyword_record(s:readbuf,o:mutbuf,d:u64,i:u64,write:u64)->u64:
    p=128+48*i
    n=load_word(s,p+8)
    q=(n+7)>>3
    d=emit_literal(o,d,3,write)
    j=0
    while j<q:
        if j!=0:
            d=emit_literal(o,d,4,write)
        d=emit_literal(o,d,5+j,write)
        d=emit_decimal(o,d,load_word(s,p+16+8*j),write)
        j=j+1
    d=emit_literal(o,d,9,write)
    d=emit_decimal(o,d,load_word(s,p),write)
    return emit_literal(o,d,10,write)

def emit_bucket(s:readbuf,o:mutbuf,d:u64,n:u64,write:u64)->u64:
    d=emit_literal(o,d,1,write)
    d=emit_decimal(o,d,n,write)
    d=emit_literal(o,d,2,write)
    i=0
    while i<103:
        if load_word(s,128+48*i+8)==n:
            d=emit_keyword_record(s,o,d,i,write)
        i=i+1
    return emit_literal(o,d,11,write)

def render_keywords(s:readbuf,o:mutbuf,write:u64)->u64:
    p=emit_raw(s,o,5072,64,557,write)
    groups=0
    n=1
    while n<=32:
        if bucket_count(s,n)!=0:
            p=emit_bucket(s,o,p,n,write)
            groups=groups+1
        n=n+1
    p=emit_literal(o,p,12,write)
    return (p<<32)|groups

def mask_for(s:readbuf,k:u64)->u64:
    i=0
    while i<27:
        p=5072+16*i
        if load_word(s,p)==k:
            return load_word(s,p+8)
        i=i+1
    return 0

def packed_group(s:readbuf,a:u64,b:u64)->u64:
    p=0
    j=a
    while j<=b:
        p=p|(mask_for(s,j)<<(4*(j-a)))
        j=j+1
    return p

def emit_effect_group(s:readbuf,o:mutbuf,d:u64,a:u64,b:u64,write:u64)->u64:
    d=emit_literal(o,d,14,write)
    d=emit_decimal(o,d,a,write)
    d=emit_literal(o,d,15,write)
    d=emit_decimal(o,d,b,write)
    d=emit_literal(o,d,16,write)
    d=emit_decimal(o,d,packed_group(s,a,b),write)
    d=emit_literal(o,d,17,write)
    d=emit_decimal(o,d,a,write)
    return emit_literal(o,d,18,write)

def render_effects(s:readbuf,o:mutbuf,write:u64)->u64:
    p=emit_raw(s,o,5504,64,867,write)
    p=emit_literal(o,p,13,write)
    a=effect_first(s)
    last=effect_last(s)
    groups=0
    while a<=last:
        b=a+15
        if b>last:
            b=last
        p=emit_effect_group(s,o,p,a,b,write)
        groups=groups+1
        a=a+16
    p=emit_literal(o,p,21,write)
    return (p<<32)|groups

def render(s:readbuf,o:mutbuf,mode:u64,write:u64)->u64:
    if mode==0:
        return render_keywords(s,o,write)
    return render_effects(s,o,write)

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

def literal_len(i:u64)->u64:
    if i==1:
        return 15
    if i==2:
        return 2
    if i==3:
        return 24
    if i==4:
        return 5
    if i==5:
        return 5
    if i==6:
        return 5
    if i==7:
        return 5
    if i==8:
        return 5
    if i==9:
        return 2
    if i==10:
        return 10
    if i==11:
        return 22
    if i==12:
        return 18
    if i==13:
        return 41
    if i==14:
        return 13
    if i==15:
        return 11
    if i==16:
        return 18
    if i==17:
        return 11
    if i==18:
        return 13
    if i==19:
        return 5
    if i==20:
        return 14
    if i==21:
        return 13
    return 0

def literal_word_0(i:u64,j:u64)->u64:
    if i==1:
        if j==0:
            return 8295743115313029152
        if j==1:
            return 9074532000561769
        return 0
    if i==2:
        if j==0:
            return 2618
        return 0
    if i==3:
        if j==0:
            return 2314885530818453536
        if j==1:
            return 4404648444744131954
        if j==2:
            return 2910859656612569888
        return 0
    if i==4:
        if j==0:
            return 139123908896
        return 0
    if i==5:
        if j==0:
            return 138466369633
        return 0
    if i==6:
        if j==0:
            return 138466369634
        return 0
    return 0

def literal_word_1(i:u64,j:u64)->u64:
    if i==7:
        if j==0:
            return 138466369635
        return 0
    if i==8:
        if j==0:
            return 138466369636
        return 0
    if i==9:
        if j==0:
            return 8236
        return 0
    if i==10:
        if j==0:
            return 8389209344368058412
        if j==1:
            return 2601
        return 0
    if i==11:
        if j==0:
            return 2314885530818453536
        if j==1:
            return 8223694357454415218
        if j==2:
            return 11495152120677
        return 0
    if i==12:
        if j==0:
            return 8463501140575658016
        if j==1:
            return 7815279607914983026
        if j==2:
            return 2676
        return 0
    return 0

def literal_word_2(i:u64,j:u64)->u64:
    if i==13:
        if j==0:
            return 8317701149677675530
        if j==1:
            return 7957695015192719988
        if j==2:
            return 8319383698820982111
        if j==3:
            return 2969057931463520040
        if j==4:
            return 4194037029668793632
        if j==5:
            return 10
        return 0
    if i==14:
        if j==0:
            return 8007512739161317408
        if j==1:
            return 138466435184
        return 0
    if i==15:
        if j==0:
            return 2337490391519879456
        if j==1:
            return 2112828
        return 0
    if i==16:
        if j==0:
            return 2314885530818447930
        if j==1:
            return 7958552634295722016
        if j==2:
            return 10272
        return 0
    if i==17:
        if j==0:
            return 8101738407467564576
        if j==1:
            return 2108704
        return 0
    if i==18:
        if j==0:
            return 2317428787113500713
        if j==1:
            return 43842084902
        return 0
    return 0

def literal_word_3(i:u64,j:u64)->u64:
    if i==19:
        if j==0:
            return 500152823651
        return 0
    if i==20:
        if j==0:
            return 7307141447157901411
        if j==1:
            return 128047694963809
        return 0
    if i==21:
        if j==0:
            return 8463501140575658016
        if j==1:
            return 43757104754
        return 0
    return 0

def literal_word(i:u64,j:u64)->u64:
    if i<=6:
        return literal_word_0(i,j)
    if i<=12:
        return literal_word_1(i,j)
    if i<=18:
        return literal_word_2(i,j)
    if i<=21:
        return literal_word_3(i,j)
    return 0
def literal_byte(i:u64,j:u64)->u64:
    return (literal_word(i,j>>3)>>(8*(j&7)))&255

