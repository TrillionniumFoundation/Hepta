def route(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if valid(s,o,w)==0:
        return FAIL
    i=load_word(s,40)
    k=field(s,i,0)
    n=field(s,i,5)
    f=0
    j=0
    if k==6:
        f=child(s,i,0)
        n=n-1
        j=1
    store_word(o,0,MAGIC)
    store_word(o,8,1)
    store_word(o,16,load_word(s,24))
    store_word(o,24,load_word(s,32))
    store_word(o,32,i)
    store_word(o,40,k)
    store_word(o,48,f)
    store_word(o,56,n)
    p=0
    while p<n:
        store_word(o,64+8*p,child(s,i,p+j))
        p=p+1
    while p<16:
        store_word(o,64+8*p,0)
        p=p+1
    return 192
def start_result(s:readbuf)->u64:
    return 128+load_word(s,48)
def start_source(s:readbuf)->u64:
    return start_result(s)+load_word(s,56)
def tokens(s:readbuf)->u64:
    return load_word(s,136)
def base(s:readbuf)->u64:
    return load_word(s,144)
def nodes(s:readbuf)->u64:
    return load_word(s,start_result(s)+8)
def root(s:readbuf)->u64:
    return load_word(s,start_result(s)+16)
def tok(s:readbuf,i:u64)->u64:
    return 192+32*(i-base(s))
def tk(s:readbuf,i:u64)->u64:
    return load_word(s,tok(s,i))&255
def ts(s:readbuf,i:u64)->u64:
    return load_word(s,tok(s,i))>>8
def tstart(s:readbuf,i:u64)->u64:
    return load_word(s,tok(s,i)+8)&4294967295
def tend(s:readbuf,i:u64)->u64:
    return load_word(s,tok(s,i)+8)>>32
def tposition(s:readbuf,i:u64)->u64:
    return load_word(s,tok(s,i)+16)
def row(s:readbuf,i:u64)->u64:
    return start_result(s)+64+256*(i-1)
def field(s:readbuf,i:u64,k:u64)->u64:
    return load_word(s,row(s,i)+8*k)
def child(s:readbuf,i:u64,j:u64)->u64:
    return field(s,i,6+j)
def source_pos(s:readbuf,i:u64)->u64:
    return start_source(s)+tstart(s,i)-load_word(s,64)
def alpha(c:u64)->u64:
    if c>=65 and c<=90 or c>=97 and c<=122 or c==95:
        return 1
    return 0
def ascii_name(s:readbuf,i:u64)->u64:
    n=tend(s,i)-tstart(s,i)
    if n==0 or n>4096:
        return 0
    p=source_pos(s,i)
    if alpha(byte(s,p))==0:
        return 0
    j=1
    while j<n:
        c=byte(s,p+j)
        if alpha(c)==0 and (c<48 or c>57):
            return 0
        j=j+1
    return 1
def valid(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<128 or length(s)>1048576 or length(o)<192 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=MAGIC or load_word(s,8)!=1 or load_word(s,16)!=1 or load_word(s,24)==0 or load_word(s,24)>126 or load_word(s,32)==0 or load_word(s,32)>512 or load_word(s,40)==0 or load_word(s,80)!=0 or load_word(s,88)!=0 or load_word(s,96)!=0 or load_word(s,104)!=0 or load_word(s,112)!=0 or load_word(s,120)!=0:
        return 0
    pl=load_word(s,48)
    rl=load_word(s,56)
    ss=load_word(s,64)
    sl=load_word(s,72)
    if pl<96 or pl>4160 or rl<320 or rl>32832 or sl==0 or sl>109674 or ss>109674 or 128+pl+rl+sl!=length(s):
        return 0
    if load_word(s,128)!=PARSER or load_word(s,160)!=0 or load_word(s,168)!=0 or load_word(s,176)!=0 or load_word(s,184)!=0:
        return 0
    t=tokens(s)
    b=base(s)
    size=load_word(s,152)
    if t==0 or t>128 or b==0 or b>32494 or b+t>32495 or size!=109674 or pl!=64+32*t:
        return 0
    r=start_result(s)
    n=nodes(s)
    q=root(s)
    if load_word(s,r)!=PARSER or n==0 or n>128 or q==0 or q>n or load_word(s,40)>n or rl!=64+256*n or load_word(s,r+24)!=t or load_word(s,r+32)!=b or load_word(s,r+40)!=size or load_word(s,r+48)!=256 or load_word(s,r+56)!=0:
        return 0
    if ss!=tstart(s,b) or ss+sl!=tend(s,b+t-1) or ss+sl>size:
        return 0
    p=b
    last=ss
    while p<b+t:
        if valid_token(s,p,last,ss+sl)==0:
            return 0
        last=tend(s,p)
        p=p+1
    p=1
    while p<=n:
        if valid_node(s,p,n,b,t)==0:
            return 0
        p=p+1
    p=1
    while p<=n:
        par=parent(s,p,n)
        if p==q:
            if par!=0:
                return 0
        else:
            if par==0 or par==65536:
                return 0
            if valid_path(s,p,n,q)==0:
                return 0
        p=p+1
    return selected_ok(s,n)
def selected_ok(s:readbuf,n:u64)->u64:
    target=load_word(s,40)
    par=parent(s,target,n)
    if par!=0 and (par&255)==1 and field(s,par>>8,0)==6:
        return 0
    return 1
def valid_path(s:readbuf,i:u64,n:u64,q:u64)->u64:
    cur=i
    step=0
    extra=1
    if field(s,i,0)==4:
        extra=2
    d=extra
    while cur!=q and step<n:
        par=parent(s,cur,n)
        if par==0 or par==65536:
            return 0
        cur=par>>8
        slot=par&255
        k=field(s,cur,0)
        d=d+1
        if k==5 or (k==4 or k==6) and slot==2 or k==6 and slot>2:
            d=d+1
        if d>128:
            return 0
        step=step+1
    if cur!=q:
        return 0
    return 1
def valid_token(s:readbuf,p:u64,prev:u64,end:u64)->u64:
    k=tk(s,p)
    a=ts(s,p)
    b=tstart(s,p)
    e=tend(s,p)
    pos=tposition(s,p)
    l=pos&4294967295
    r=pos>>32
    if k==0 or k>3 and k!=7 and k!=8 or b<prev or e<=b or e>end or (l&65535)==0 or (l&65535)!=(r&65535) or (r>>16)<(l>>16) or (r>>16)-(l>>16)!=e-b:
        return 0
    if k==1:
        if a!=0 and a<6 or a>9:
            return 0
    else:
        if k==2:
            if a<1 or a>2:
                return 0
        else:
            if k==3:
                if a<1 or a>20 or a==3 or a==5 or a==14:
                    return 0
            else:
                if a!=0:
                    return 0
    if k!=2 and load_word(s,tok(s,p)+24)!=0:
        return 0
    return 1
def valid_node(s:readbuf,i:u64,n:u64,b:u64,t:u64)->u64:
    k=field(s,i,0)
    op=field(s,i,1)
    a=field(s,i,2)
    z=field(s,i,3)
    leaf=field(s,i,4)
    c=field(s,i,5)
    if k<1 or k>6 or a<b or z<a or z>=b+t or c>17:
        return 0
    if k==1 or k==2:
        if c!=0 or a!=leaf or z!=leaf:
            return 0
        if k==1:
            if op!=0 or tk(s,leaf)!=1 or ts(s,leaf)!=0 or ascii_name(s,leaf)==0:
                return 0
        else:
            if op==3:
                if tk(s,leaf)!=1 or ts(s,leaf)<8 or ts(s,leaf)>9:
                    return 0
            else:
                if op<1 or op>2 or tk(s,leaf)!=2 or ts(s,leaf)!=op:
                    return 0
    else:
        if leaf!=0:
            return 0
        if k==3:
            if c!=2 or (op<6 or op>11) and op!=19 and op!=20:
                return 0
        if k==4:
            if c!=2 or op<12 or op>18 or op==14:
                return 0
        if k==5:
            if c<2 or c>16 or op!=6 and op!=7:
                return 0
        if k==6:
            if c<1 or op!=0:
                return 0
            f=child(s,i,0)
            if f==0 or f>n:
                return 0
            if field(s,f,0)!=1:
                return 0
    j=0
    prev=0
    while j<c:
        q=child(s,i,j)
        if q==0 or q>n or q==i:
            return 0
        qa=field(s,q,2)
        qz=field(s,q,3)
        if qa<a or qz<qa or qz>z or j!=0 and qa<=prev:
            return 0
        prev=qz
        j=j+1
    while j<26:
        if child(s,i,j)!=0:
            return 0
        j=j+1
    return 1
def parent(s:readbuf,i:u64,n:u64)->u64:
    p=1
    answer=0
    while p<=n:
        j=0
        while j<field(s,p,5):
            if child(s,p,j)==i:
                if answer!=0:
                    return 65536
                answer=(p<<8)+(j+1)
            j=j+1
        p=p+1
    return answer
