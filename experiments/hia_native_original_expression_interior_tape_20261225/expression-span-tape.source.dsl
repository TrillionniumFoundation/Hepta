
def tape(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if valid(s,o,w)==0:
        return FAIL
    a=walk(s,o,0)
    if a==0 or pos(a)>length(o) or depth(a)!=0:
        return FAIL
    b=walk(s,o,1)
    store_word(o,0,MAGIC)
    store_word(o,8,2)
    store_word(o,16,nodes(s))
    store_word(o,24,root(s))
    store_word(o,32,count(b))
    store_word(o,40,pos(b)-tape_start(s))
    store_word(o,48,32)
    store_word(o,56,tape_start(s))
    return pos(b)
def start_result(s:readbuf)->u64:
    return 64+load_word(s,16)
def start_source(s:readbuf)->u64:
    return start_result(s)+load_word(s,24)
def tokens(s:readbuf)->u64:
    return load_word(s,72)
def base(s:readbuf)->u64:
    return load_word(s,80)
def nodes(s:readbuf)->u64:
    return load_word(s,start_result(s)+8)
def root(s:readbuf)->u64:
    return load_word(s,start_result(s)+16)
def tok(s:readbuf,i:u64)->u64:
    return 128+32*(i-base(s))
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
    return start_source(s)+tstart(s,i)-load_word(s,32)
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
    if length(s)<64 or length(s)>1048576 or length(o)<64 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=MAGIC or load_word(s,8)!=2 or load_word(s,48)!=0 or load_word(s,56)!=0:
        return 0
    pl=load_word(s,16)
    rl=load_word(s,24)
    ss=load_word(s,32)
    sl=load_word(s,40)
    if pl<96 or pl>4160 or rl<320 or rl>32832 or sl==0 or sl>1048576 or ss>1048576 or 64+pl+rl+sl!=length(s):
        return 0
    if load_word(s,64)!=PARSER or load_word(s,96)!=0 or load_word(s,104)!=0 or load_word(s,112)!=0 or load_word(s,120)!=0:
        return 0
    t=tokens(s)
    b=base(s)
    size=load_word(s,88)
    if t==0 or t>128 or b==0 or b>32766 or b+t>32766 or size==0 or size>1048576 or pl!=64+32*t:
        return 0
    r=start_result(s)
    n=nodes(s)
    q=root(s)
    if load_word(s,r)!=PARSER or n==0 or n>128 or q==0 or q>n or rl!=64+256*n or load_word(s,r+24)!=t or load_word(s,r+32)!=b or load_word(s,r+40)!=size or load_word(s,r+48)!=256 or load_word(s,r+56)!=0:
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
def pos(st:u64)->u64:
    return st&2097151
def count(st:u64)->u64:
    return (st>>21)&65535
def depth(st:u64)->u64:
    return (st>>37)&1023
def emit(o:mutbuf,m:u64,st:u64,k:u64,a:u64,b:u64)->u64:
    if st==0:
        return 0
    p=pos(st)
    c=count(st)
    d=depth(st)
    n=24
    if k==3:
        n=n+a
    if p+n>1048576 or c==65535:
        return 0
    if k==1:
        if d==512:
            return 0
        d=d+1
    if k==2:
        if d==0:
            return 0
        d=d-1
    if m!=0:
        store_word(o,p,k)
        store_word(o,p+8,a)
        store_word(o,p+16,b)
    return p+n+((c+1)<<21)+(d<<37)
def begin(o:mutbuf,m:u64,st:u64)->u64:
    return emit(o,m,st,1,0,0)
def end(o:mutbuf,m:u64,st:u64)->u64:
    return emit(o,m,st,2,0,0)
def raw_text(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64)->u64:
    n=tend(s,i)-tstart(s,i)
    next=emit(o,m,st,3,n,0)
    if next!=0 and m!=0:
        p=source_pos(s,i)
        q=pos(st)+24
        j=0
        while j<n:
            store(o,q+j,byte(s,p+j))
            j=j+1
    return next
def raw_integer(o:mutbuf,m:u64,st:u64,v:u64)->u64:
    st=begin(o,m,st)
    st=lit_int(o,m,st)
    st=emit(o,m,st,4,0,v)
    return end(o,m,st)
def raw_bool(o:mutbuf,m:u64,st:u64,v:u64)->u64:
    st=begin(o,m,st)
    st=lit_bool(o,m,st)
    st=emit(o,m,st,5,0,v)
    return end(o,m,st)
def raw_string(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64)->u64:
    st=begin(o,m,st)
    st=lit_str(o,m,st)
    st=raw_text(s,o,m,st,i)
    return end(o,m,st)
def empty_list(o:mutbuf,m:u64,st:u64)->u64:
    st=begin(o,m,st)
    st=lit_list(o,m,st)
    st=begin(o,m,st)
    st=end(o,m,st)
    return end(o,m,st)
def none_value(o:mutbuf,m:u64,st:u64)->u64:
    st=begin(o,m,st)
    st=lit_none(o,m,st)
    return end(o,m,st)
def list_start(o:mutbuf,m:u64,st:u64)->u64:
    st=begin(o,m,st)
    st=lit_list(o,m,st)
    return begin(o,m,st)
def list_end(o:mutbuf,m:u64,st:u64)->u64:
    st=end(o,m,st)
    return end(o,m,st)
def node_start(o:mutbuf,m:u64,st:u64,k:u64)->u64:
    st=begin(o,m,st)
    st=lit_ast(o,m,st)
    st=node_kind(o,m,st,k)
    return begin(o,m,st)
def node_finish(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64)->u64:
    st=end(o,m,st)
    st=begin(o,m,st)
    a=tposition(s,field(s,i,2))
    z=tposition(s,field(s,i,3))
    st=begin(o,m,st)
    st=lit_lineno(o,m,st)
    st=raw_integer(o,m,st,a&65535)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_col_offset(o,m,st)
    st=raw_integer(o,m,st,(a>>16)&65535)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_end_lineno(o,m,st)
    st=raw_integer(o,m,st,(z>>32)&65535)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_end_col_offset(o,m,st)
    st=raw_integer(o,m,st,z>>48)
    st=end(o,m,st)
    st=end(o,m,st)
    return end(o,m,st)
def atom(o:mutbuf,m:u64,st:u64,k:u64,op:u64)->u64:
    st=begin(o,m,st)
    st=lit_ast(o,m,st)
    st=atom_kind(o,m,st,k,op)
    st=begin(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=end(o,m,st)
    return end(o,m,st)
def walk(s:readbuf,o:mutbuf,m:u64)->u64:
    st=begin(o,m,tape_start(s))
    st=lit_schema(o,m,st)
    i=root(s)
    q=i
    n=nodes(s)
    phase=0
    steps=0
    while steps<2*n:
        if m!=0 and phase==0:
            span_begin(s,o,st,i)
        st=segment(s,o,m,st,i,phase)
        if st==0:
            return 0
        if phase<field(s,i,5):
            i=child(s,i,phase)
            phase=0
        else:
            if m!=0:
                span_end(s,o,st,i)
            if i==q:
                if steps+1!=2*n-1:
                    return 0
                return end(o,m,st)
            p=parent(s,i,n)
            i=p>>8
            phase=p&255
        steps=steps+1
    return 0

def lit_ast(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,97)
        store(o,p+1,115)
        store(o,p+2,116)
    return next

def lit_int(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,105)
        store(o,p+1,110)
        store(o,p+2,116)
    return next

def lit_bool(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,98)
        store(o,p+1,111)
        store(o,p+2,111)
        store(o,p+3,108)
    return next

def lit_str(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,115)
        store(o,p+1,116)
        store(o,p+2,114)
    return next

def lit_none(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,110)
        store(o,p+1,111)
        store(o,p+2,110)
        store(o,p+3,101)
    return next

def lit_list(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,108)
        store(o,p+1,105)
        store(o,p+2,115)
        store(o,p+3,116)
    return next

def lit_lineno(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,108)
        store(o,p+1,105)
        store(o,p+2,110)
        store(o,p+3,101)
        store(o,p+4,110)
        store(o,p+5,111)
    return next

def lit_col_offset(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,10,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,99)
        store(o,p+1,111)
        store(o,p+2,108)
        store(o,p+3,95)
        store(o,p+4,111)
        store(o,p+5,102)
        store(o,p+6,102)
        store(o,p+7,115)
        store(o,p+8,101)
        store(o,p+9,116)
    return next

def lit_end_lineno(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,10,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,101)
        store(o,p+1,110)
        store(o,p+2,100)
        store(o,p+3,95)
        store(o,p+4,108)
        store(o,p+5,105)
        store(o,p+6,110)
        store(o,p+7,101)
        store(o,p+8,110)
        store(o,p+9,111)
    return next

def lit_end_col_offset(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,14,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,101)
        store(o,p+1,110)
        store(o,p+2,100)
        store(o,p+3,95)
        store(o,p+4,99)
        store(o,p+5,111)
        store(o,p+6,108)
        store(o,p+7,95)
        store(o,p+8,111)
        store(o,p+9,102)
        store(o,p+10,102)
        store(o,p+11,115)
        store(o,p+12,101)
        store(o,p+13,116)
    return next

def lit_id(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,2,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,105)
        store(o,p+1,100)
    return next

def lit_ctx(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,99)
        store(o,p+1,116)
        store(o,p+2,120)
    return next

def lit_value(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,5,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,118)
        store(o,p+1,97)
        store(o,p+2,108)
        store(o,p+3,117)
        store(o,p+4,101)
    return next

def lit_kind(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,107)
        store(o,p+1,105)
        store(o,p+2,110)
        store(o,p+3,100)
    return next

def lit_left(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,108)
        store(o,p+1,101)
        store(o,p+2,102)
        store(o,p+3,116)
    return next

def lit_op(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,2,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,111)
        store(o,p+1,112)
    return next

def lit_right(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,5,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,114)
        store(o,p+1,105)
        store(o,p+2,103)
        store(o,p+3,104)
        store(o,p+4,116)
    return next

def lit_ops(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,111)
        store(o,p+1,112)
        store(o,p+2,115)
    return next

def lit_comparators(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,11,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,99)
        store(o,p+1,111)
        store(o,p+2,109)
        store(o,p+3,112)
        store(o,p+4,97)
        store(o,p+5,114)
        store(o,p+6,97)
        store(o,p+7,116)
        store(o,p+8,111)
        store(o,p+9,114)
        store(o,p+10,115)
    return next

def lit_values(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,118)
        store(o,p+1,97)
        store(o,p+2,108)
        store(o,p+3,117)
        store(o,p+4,101)
        store(o,p+5,115)
    return next

def lit_func(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,102)
        store(o,p+1,117)
        store(o,p+2,110)
        store(o,p+3,99)
    return next

def lit_args(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,97)
        store(o,p+1,114)
        store(o,p+2,103)
        store(o,p+3,115)
    return next

def lit_keywords(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,8,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,107)
        store(o,p+1,101)
        store(o,p+2,121)
        store(o,p+3,119)
        store(o,p+4,111)
        store(o,p+5,114)
        store(o,p+6,100)
        store(o,p+7,115)
    return next

def lit_Name(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,78)
        store(o,p+1,97)
        store(o,p+2,109)
        store(o,p+3,101)
    return next

def lit_Constant(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,8,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,67)
        store(o,p+1,111)
        store(o,p+2,110)
        store(o,p+3,115)
        store(o,p+4,116)
        store(o,p+5,97)
        store(o,p+6,110)
        store(o,p+7,116)
    return next

def lit_BinOp(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,5,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,66)
        store(o,p+1,105)
        store(o,p+2,110)
        store(o,p+3,79)
        store(o,p+4,112)
    return next

def lit_Compare(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,7,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,67)
        store(o,p+1,111)
        store(o,p+2,109)
        store(o,p+3,112)
        store(o,p+4,97)
        store(o,p+5,114)
        store(o,p+6,101)
    return next

def lit_BoolOp(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,66)
        store(o,p+1,111)
        store(o,p+2,111)
        store(o,p+3,108)
        store(o,p+4,79)
        store(o,p+5,112)
    return next

def lit_Call(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,67)
        store(o,p+1,97)
        store(o,p+2,108)
        store(o,p+3,108)
    return next

def lit_Load(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,76)
        store(o,p+1,111)
        store(o,p+2,97)
        store(o,p+3,100)
    return next

def lit_Add(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,65)
        store(o,p+1,100)
        store(o,p+2,100)
    return next

def lit_Sub(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,83)
        store(o,p+1,117)
        store(o,p+2,98)
    return next

def lit_Mult(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,77)
        store(o,p+1,117)
        store(o,p+2,108)
        store(o,p+3,116)
    return next

def lit_BitAnd(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,66)
        store(o,p+1,105)
        store(o,p+2,116)
        store(o,p+3,65)
        store(o,p+4,110)
        store(o,p+5,100)
    return next

def lit_BitOr(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,5,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,66)
        store(o,p+1,105)
        store(o,p+2,116)
        store(o,p+3,79)
        store(o,p+4,114)
    return next

def lit_BitXor(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,66)
        store(o,p+1,105)
        store(o,p+2,116)
        store(o,p+3,88)
        store(o,p+4,111)
        store(o,p+5,114)
    return next

def lit_LShift(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,76)
        store(o,p+1,83)
        store(o,p+2,104)
        store(o,p+3,105)
        store(o,p+4,102)
        store(o,p+5,116)
    return next

def lit_RShift(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,82)
        store(o,p+1,83)
        store(o,p+2,104)
        store(o,p+3,105)
        store(o,p+4,102)
        store(o,p+5,116)
    return next

def lit_Lt(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,2,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,76)
        store(o,p+1,116)
    return next

def lit_Gt(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,2,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,71)
        store(o,p+1,116)
    return next

def lit_Eq(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,2,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,69)
        store(o,p+1,113)
    return next

def lit_NotEq(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,5,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,78)
        store(o,p+1,111)
        store(o,p+2,116)
        store(o,p+3,69)
        store(o,p+4,113)
    return next

def lit_LtE(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,76)
        store(o,p+1,116)
        store(o,p+2,69)
    return next

def lit_GtE(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,71)
        store(o,p+1,116)
        store(o,p+2,69)
    return next

def lit_And(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,65)
        store(o,p+1,110)
        store(o,p+2,100)
    return next

def lit_Or(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,2,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,79)
        store(o,p+1,114)
    return next

def lit_schema(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,33,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,104)
        store(o,p+1,101)
        store(o,p+2,112)
        store(o,p+3,116)
        store(o,p+4,97)
        store(o,p+5,46)
        store(o,p+6,104)
        store(o,p+7,105)
        store(o,p+8,97)
        store(o,p+9,46)
        store(o,p+10,97)
        store(o,p+11,117)
        store(o,p+12,116)
        store(o,p+13,104)
        store(o,p+14,111)
        store(o,p+15,114)
        store(o,p+16,45)
        store(o,p+17,97)
        store(o,p+18,115)
        store(o,p+19,116)
        store(o,p+20,45)
        store(o,p+21,99)
        store(o,p+22,97)
        store(o,p+23,110)
        store(o,p+24,111)
        store(o,p+25,110)
        store(o,p+26,105)
        store(o,p+27,99)
        store(o,p+28,97)
        store(o,p+29,108)
        store(o,p+30,46)
        store(o,p+31,118)
        store(o,p+32,49)
    return next

def node_kind(o:mutbuf,m:u64,st:u64,k:u64)->u64:
    if k==1:
        return lit_Name(o,m,st)
    if k==2:
        return lit_Constant(o,m,st)
    if k==3:
        return lit_BinOp(o,m,st)
    if k==4:
        return lit_Compare(o,m,st)
    if k==5:
        return lit_BoolOp(o,m,st)
    if k==6:
        return lit_Call(o,m,st)
    return 0

def atom_kind(o:mutbuf,m:u64,st:u64,k:u64,op:u64)->u64:
    if k==0 and op==0:
        return lit_Load(o,m,st)
    if k==3 and op==6:
        return lit_Add(o,m,st)
    if k==3 and op==7:
        return lit_Sub(o,m,st)
    if k==3 and op==8:
        return lit_Mult(o,m,st)
    if k==3 and op==9:
        return lit_BitAnd(o,m,st)
    if k==3 and op==10:
        return lit_BitOr(o,m,st)
    if k==3 and op==11:
        return lit_BitXor(o,m,st)
    if k==3 and op==19:
        return lit_LShift(o,m,st)
    if k==3 and op==20:
        return lit_RShift(o,m,st)
    if k==4 and op==12:
        return lit_Lt(o,m,st)
    if k==4 and op==13:
        return lit_Gt(o,m,st)
    if k==4 and op==15:
        return lit_Eq(o,m,st)
    if k==4 and op==16:
        return lit_NotEq(o,m,st)
    if k==4 and op==17:
        return lit_LtE(o,m,st)
    if k==4 and op==18:
        return lit_GtE(o,m,st)
    if k==5 and op==6:
        return lit_And(o,m,st)
    if k==5 and op==7:
        return lit_Or(o,m,st)
    return 0

def segment(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64,phase:u64)->u64:
    k=field(s,i,0)
    op=field(s,i,1)
    c=field(s,i,5)
    if phase==0:
        st=node_start(o,m,st,k)
    if k==1:
        st=begin(o,m,st)
        st=lit_id(o,m,st)
        st=raw_string(s,o,m,st,field(s,i,4))
        st=end(o,m,st)
        st=begin(o,m,st)
        st=lit_ctx(o,m,st)
        st=atom(o,m,st,0,0)
        st=end(o,m,st)
    if k==2:
        leaf=field(s,i,4)
        st=begin(o,m,st)
        st=lit_value(o,m,st)
        if op==3:
            b=0
            if ts(s,leaf)==8:
                b=1
            st=raw_bool(o,m,st,b)
        else:
            st=raw_integer(o,m,st,load_word(s,tok(s,leaf)+24))
        st=end(o,m,st)
        st=begin(o,m,st)
        st=lit_kind(o,m,st)
        st=none_value(o,m,st)
        st=end(o,m,st)
    if k==3:
        if phase==0:
            st=begin(o,m,st)
            st=lit_left(o,m,st)
        if phase==1:
            st=end(o,m,st)
            st=begin(o,m,st)
            st=lit_op(o,m,st)
            st=atom(o,m,st,3,op)
            st=end(o,m,st)
            st=begin(o,m,st)
            st=lit_right(o,m,st)
        if phase==2:
            st=end(o,m,st)
    if k==4:
        if phase==0:
            st=begin(o,m,st)
            st=lit_left(o,m,st)
        if phase==1:
            st=end(o,m,st)
            st=begin(o,m,st)
            st=lit_ops(o,m,st)
            st=list_start(o,m,st)
            st=atom(o,m,st,4,op)
            st=list_end(o,m,st)
            st=end(o,m,st)
            st=begin(o,m,st)
            st=lit_comparators(o,m,st)
            st=list_start(o,m,st)
        if phase==2:
            st=list_end(o,m,st)
            st=end(o,m,st)
    if k==5:
        if phase==0:
            st=begin(o,m,st)
            st=lit_op(o,m,st)
            st=atom(o,m,st,5,op)
            st=end(o,m,st)
            st=begin(o,m,st)
            st=lit_values(o,m,st)
            st=list_start(o,m,st)
        if phase==c:
            st=list_end(o,m,st)
            st=end(o,m,st)
    if k==6:
        if phase==0:
            st=begin(o,m,st)
            st=lit_func(o,m,st)
        if phase==1:
            st=end(o,m,st)
            st=begin(o,m,st)
            st=lit_args(o,m,st)
            st=list_start(o,m,st)
        if phase==c:
            st=list_end(o,m,st)
            st=end(o,m,st)
            st=begin(o,m,st)
            st=lit_keywords(o,m,st)
            st=empty_list(o,m,st)
            st=end(o,m,st)
    if phase==c:
        st=node_finish(s,o,m,st,i)
    return st

def tape_start(s:readbuf)->u64:
    return 64+32*nodes(s)
def span_begin(s:readbuf,o:mutbuf,st:u64,i:u64)->u64:
    p=64+32*(i-1)
    store_word(o,p,pos(st)-tape_start(s))
    store_word(o,p+16,count(st))
    return 1
def span_end(s:readbuf,o:mutbuf,st:u64,i:u64)->u64:
    p=64+32*(i-1)
    store_word(o,p+8,pos(st)-tape_start(s))
    store_word(o,p+24,count(st))
    return 1
