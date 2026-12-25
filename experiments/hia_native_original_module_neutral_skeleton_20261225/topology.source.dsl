
def tape(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if valid(s,o,w)==0:
        return FAIL
    a=walk(s,o,0)
    if a==0 or pos(a)>length(o) or depth(a)!=0:
        return FAIL
    b=walk(s,o,1)
    store_word(o,0,MAGIC)
    store_word(o,8,1)
    store_word(o,16,role(s))
    store_word(o,24,slot(s))
    store_word(o,32,count(b))
    store_word(o,40,pos(b)-64)
    store_word(o,48,splices(s))
    store_word(o,56,0)
    return pos(b)
def role(s:readbuf)->u64:
    return load_word(s,16)
def slot(s:readbuf)->u64:
    return load_word(s,24)
def hdr(s:readbuf,i:u64)->u64:
    return 192+384*(i-1)
def hf(s:readbuf,i:u64,k:u64)->u64:
    return load_word(s,hdr(s,i)+8*k)
def h(s:readbuf,k:u64)->u64:
    return hf(s,slot(s),k)
def stmt(s:readbuf)->u64:
    return 128+48448
def rows(s:readbuf)->u64:
    return load_word(s,stmt(s)+8)
def row(s:readbuf,i:u64)->u64:
    return stmt(s)+64+128*(i-1)
def f(s:readbuf,i:u64,k:u64)->u64:
    return load_word(s,row(s,i)+8*k)
def lex(s:readbuf)->u64:
    return stmt(s)+load_word(s,40)
def tok(s:readbuf,i:u64)->u64:
    return lex(s)+32*(i-load_word(s,48))
def src(s:readbuf)->u64:
    return lex(s)+load_word(s,64)
def ts(s:readbuf,i:u64)->u64:
    return load_word(s,tok(s,i)+8)&4294967295
def te(s:readbuf,i:u64)->u64:
    return load_word(s,tok(s,i)+8)>>32
def tp(s:readbuf,i:u64)->u64:
    return load_word(s,tok(s,i)+16)
def inlex(s:readbuf,i:u64)->u64:
    if i>=load_word(s,48) and i<load_word(s,48)+load_word(s,56):
        return 1
    return 0
def ascii_alpha(c:u64)->u64:
    if (c>=65 and c<=90) or (c>=97 and c<=122) or c==95:
        return 1
    return 0
def name_ok(s:readbuf,i:u64)->u64:
    if inlex(s,i)==0:
        return 0
    a=ts(s,i)
    b=te(s,i)
    if load_word(s,tok(s,i))!=1 or load_word(s,tok(s,i)+24)!=0 or a>=b or b-a>4096 or b>109674:
        return 0
    if ascii_alpha(byte(s,src(s)+a))==0:
        return 0
    j=a+1
    while j<b:
        c=byte(s,src(s)+j)
        if ascii_alpha(c)==0 and (c<48 or c>57):
            return 0
        j=j+1
    return 1
def valid_headers(s:readbuf)->u64:
    if load_word(s,128)!=MOD or load_word(s,136)!=126 or load_word(s,144)!=109674 or load_word(s,152)!=32495 or load_word(s,160)!=384 or load_word(s,168)!=0 or load_word(s,176)!=0 or load_word(s,184)!=0:
        return 0
    i=1
    prev=0
    while i<=126:
        a=hf(s,i,0)
        n=hf(s,i,1)
        t=hf(s,i,2)
        c=hf(s,i,3)
        d=hf(s,i,4)
        e=hf(s,i,5)
        first=hf(s,i,6)
        last=hf(s,i,7)
        k=hf(s,i,8)
        if (i>1 and a<=prev) or a>=n or n>=t or t>=c or c>=d or d>first or first>last or last>=e or e>=32495 or k>16:
            return 0
        if hf(s,i,9)>=hf(s,i,10) or hf(s,i,10)>109674 or hf(s,i,13)!=0 or hf(s,i,14)!=0 or hf(s,i,15)!=0:
            return 0
        j=0
        pn=n
        while j<k:
            x=hf(s,i,16+2*j)
            y=hf(s,i,17+2*j)
            if x<=pn or y<=x or y>=t:
                return 0
            pn=y
            j=j+1
        j=16+2*k
        while j<48:
            if hf(s,i,j)!=0:
                return 0
            j=j+1
        prev=e
        i=i+1
    return 1
def valid(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<48576 or length(s)>1048576 or length(o)<64 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=MAGIC or load_word(s,8)!=1 or load_word(s,32)!=48448:
        return 0
    j=10
    while j<16:
        if load_word(s,8*j)!=0:
            return 0
        j=j+1
    if valid_headers(s)==0:
        return 0
    if role(s)==0:
        if slot(s)!=0 or length(s)!=48576 or load_word(s,40)!=0 or load_word(s,48)!=0 or load_word(s,56)!=0 or load_word(s,64)!=0 or load_word(s,72)!=0:
            return 0
        return 1
    if role(s)!=1 or slot(s)==0 or slot(s)>126:
        return 0
    q=load_word(s,40)
    b=load_word(s,48)
    n=load_word(s,56)
    if q<192 or q>65600 or n==0 or n>2304 or b!=h(s,0) or b+n!=h(s,5)+1 or load_word(s,64)!=32*n or load_word(s,72)!=109674 or 48576+q+32*n+109674!=length(s):
        return 0
    if load_word(s,stmt(s))!=STM or rows(s)==0 or rows(s)>512 or q!=64+128*rows(s) or load_word(s,stmt(s)+16)!=h(s,5)-h(s,4)+1 or load_word(s,stmt(s)+16)>2048 or load_word(s,stmt(s)+24)!=h(s,4) or load_word(s,stmt(s)+32)!=128 or load_word(s,stmt(s)+40)!=0 or load_word(s,stmt(s)+48)!=0 or load_word(s,stmt(s)+56)!=0:
        return 0
    if valid_lex(s)==0 or valid_fn_names(s)==0 or valid_rows(s)==0:
        return 0
    return 1
def valid_lex(s:readbuf)->u64:
    i=load_word(s,48)
    end=i+load_word(s,56)
    old=0
    while i<end:
        a=ts(s,i)
        b=te(s,i)
        c=tp(s,i)&4294967295
        d=tp(s,i)>>32
        if a<old or b<a or b>109674 or (c&65535)==0 or (d&65535)==0 or (c&65535)>(d&65535) or ((c&65535)==(d&65535) and (c>>16)>(d>>16)):
            return 0
        old=b
        i=i+1
    return 1
def valid_fn_names(s:readbuf)->u64:
    if name_ok(s,h(s,1))==0 or name_ok(s,h(s,2))==0:
        return 0
    i=0
    while i<h(s,8):
        if name_ok(s,h(s,16+2*i))==0 or name_ok(s,h(s,17+2*i))==0:
            return 0
        i=i+1
    return 1
def child(s:readbuf,p:u64,b:u64,after:u64)->u64:
    i=after+1
    while i<=rows(s):
        if f(s,i,0)!=6 and f(s,i,7)==p and f(s,i,8)==b:
            return i
        i=i+1
    return 0
def last_child(s:readbuf,p:u64,b:u64)->u64:
    i=rows(s)
    while i>p:
        if f(s,i,0)!=6 and f(s,i,7)==p and f(s,i,8)==b:
            return i
        i=i-1
    return 0
def else_row(s:readbuf,p:u64)->u64:
    i=p+1
    found=0
    while i<=rows(s):
        if f(s,i,0)==6 and f(s,i,10)==p:
            if found!=0:
                return 513
            found=i
        i=i+1
    return found
def body_branch(s:readbuf,p:u64)->u64:
    if f(s,p,0)==4:
        return 1
    return 3
def effective_end(s:readbuf,i:u64)->u64:
    step=0
    while step<rows(s):
        k=f(s,i,0)
        if k<4:
            return f(s,i,2)
        q=last_child(s,i,2)
        if q==0:
            q=last_child(s,i,body_branch(s,i))
        if q<=i or q>rows(s):
            return 0
        i=q
        step=step+1
    return 0
def valid_rows(s:readbuf)->u64:
    i=1
    prev=0
    while i<=rows(s):
        k=f(s,i,0)
        a=f(s,i,1)
        z=f(s,i,2)
        x=f(s,i,3)
        y=f(s,i,4)
        t=f(s,i,5)
        nl=f(s,i,6)
        p=f(s,i,7)
        b=f(s,i,8)
        d=f(s,i,9)
        if k==0 or k>6 or f(s,i,15)!=0 or p>=i or a<=prev or a<h(s,6) or z<a or z>h(s,7) or nl!=z+1 or nl>h(s,5):
            return 0
        if inlex(s,a)==0 or inlex(s,z)==0 or f(s,i,11)!=ts(s,a) or f(s,i,12)!=te(s,z) or f(s,i,13)!=(tp(s,a)&4294967295) or f(s,i,14)!=(tp(s,z)>>32):
            return 0
        if p==0:
            if b!=0 or d!=0:
                return 0
        else:
            q=f(s,p,0)
            if d!=f(s,p,9)+1 or d>128 or (q==4 and b!=1 and b!=2) or (q==5 and b!=3) or (q!=4 and q!=5):
                return 0
        if k==6:
            at=f(s,i,10)
            if x!=0 or y!=0 or t!=0 or at==0 or at>=i:
                return 0
            if f(s,at,0)!=4 or p!=f(s,at,7) or b!=f(s,at,8) or d!=f(s,at,9) or else_row(s,at)!=i:
                return 0
        else:
            if f(s,i,10)!=0 or x<a or y<x or y>z or y-x>=128:
                return 0
            if k==1:
                if t<a or t>=x or name_ok(s,t)==0:
                    return 0
            else:
                if t!=0:
                    return 0
            if k<4:
                if y!=z:
                    return 0
            else:
                if z!=y+1 or child(s,i,body_branch(s,i),i)==0:
                    return 0
                e=else_row(s,i)
                c=child(s,i,2,i)
                if e==513 or (k==5 and (e!=0 or c!=0)) or (e==0 and c!=0) or (e!=0 and (c==0 or c<=e)):
                    return 0
        prev=a
        i=i+1
    tail=last_child(s,0,0)
    if tail==0:
        return 0
    v=effective_end(s,tail)
    if v==0 or inlex(s,v)==0 or (tp(s,v)>>32)!=(tp(s,h(s,7))>>32):
        return 0
    return 1
def splices(s:readbuf)->u64:
    if role(s)==0:
        return 126
    i=1
    n=0
    while i<=rows(s):
        if f(s,i,0)!=6:
            n=n+1
        i=i+1
    return n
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
    if n>1048576-p or c==65535:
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
    n=te(s,i)-ts(s,i)
    next=emit(o,m,st,3,n,0)
    if next!=0 and m!=0:
        p=src(s)+ts(s,i)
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
def raw_string(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64)->u64:
    st=begin(o,m,st)
    st=lit_str(o,m,st)
    st=raw_text(s,o,m,st,i)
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
def empty_list(o:mutbuf,m:u64,st:u64)->u64:
    st=list_start(o,m,st)
    return list_end(o,m,st)
def node_start(o:mutbuf,m:u64,st:u64,k:u64)->u64:
    st=begin(o,m,st)
    st=lit_ast(o,m,st)
    st=node_kind(o,m,st,k)
    return begin(o,m,st)
def no_attributes(o:mutbuf,m:u64,st:u64)->u64:
    st=end(o,m,st)
    st=begin(o,m,st)
    st=end(o,m,st)
    return end(o,m,st)
def walk(s:readbuf,o:mutbuf,m:u64)->u64:
    if role(s)==0:
        return module(s,o,m,64)
    return function(s,o,m,64)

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

def lit_Module(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,77)
        store(o,p+1,111)
        store(o,p+2,100)
        store(o,p+3,117)
        store(o,p+4,108)
        store(o,p+5,101)
    return next

def lit_FunctionDef(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,11,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,70)
        store(o,p+1,117)
        store(o,p+2,110)
        store(o,p+3,99)
        store(o,p+4,116)
        store(o,p+5,105)
        store(o,p+6,111)
        store(o,p+7,110)
        store(o,p+8,68)
        store(o,p+9,101)
        store(o,p+10,102)
    return next

def lit_arguments(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,9,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,97)
        store(o,p+1,114)
        store(o,p+2,103)
        store(o,p+3,117)
        store(o,p+4,109)
        store(o,p+5,101)
        store(o,p+6,110)
        store(o,p+7,116)
        store(o,p+8,115)
    return next

def lit_arg(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,3,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,97)
        store(o,p+1,114)
        store(o,p+2,103)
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

def lit_Load(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,76)
        store(o,p+1,111)
        store(o,p+2,97)
        store(o,p+3,100)
    return next

def lit_Store(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,5,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,83)
        store(o,p+1,116)
        store(o,p+2,111)
        store(o,p+3,114)
        store(o,p+4,101)
    return next

def lit_Assign(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,65)
        store(o,p+1,115)
        store(o,p+2,115)
        store(o,p+3,105)
        store(o,p+4,103)
        store(o,p+5,110)
    return next

def lit_Return(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,82)
        store(o,p+1,101)
        store(o,p+2,116)
        store(o,p+3,117)
        store(o,p+4,114)
        store(o,p+5,110)
    return next

def lit_Expr(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,69)
        store(o,p+1,120)
        store(o,p+2,112)
        store(o,p+3,114)
    return next

def lit_If(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,2,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,73)
        store(o,p+1,102)
    return next

def lit_While(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,5,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,87)
        store(o,p+1,104)
        store(o,p+2,105)
        store(o,p+3,108)
        store(o,p+4,101)
    return next

def lit_body(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,98)
        store(o,p+1,111)
        store(o,p+2,100)
        store(o,p+3,121)
    return next

def lit_type_ignores(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,12,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,116)
        store(o,p+1,121)
        store(o,p+2,112)
        store(o,p+3,101)
        store(o,p+4,95)
        store(o,p+5,105)
        store(o,p+6,103)
        store(o,p+7,110)
        store(o,p+8,111)
        store(o,p+9,114)
        store(o,p+10,101)
        store(o,p+11,115)
    return next

def lit_name(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,110)
        store(o,p+1,97)
        store(o,p+2,109)
        store(o,p+3,101)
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

def lit_decorator_list(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,14,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,100)
        store(o,p+1,101)
        store(o,p+2,99)
        store(o,p+3,111)
        store(o,p+4,114)
        store(o,p+5,97)
        store(o,p+6,116)
        store(o,p+7,111)
        store(o,p+8,114)
        store(o,p+9,95)
        store(o,p+10,108)
        store(o,p+11,105)
        store(o,p+12,115)
        store(o,p+13,116)
    return next

def lit_returns(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,7,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,114)
        store(o,p+1,101)
        store(o,p+2,116)
        store(o,p+3,117)
        store(o,p+4,114)
        store(o,p+5,110)
        store(o,p+6,115)
    return next

def lit_type_comment(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,12,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,116)
        store(o,p+1,121)
        store(o,p+2,112)
        store(o,p+3,101)
        store(o,p+4,95)
        store(o,p+5,99)
        store(o,p+6,111)
        store(o,p+7,109)
        store(o,p+8,109)
        store(o,p+9,101)
        store(o,p+10,110)
        store(o,p+11,116)
    return next

def lit_type_params(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,11,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,116)
        store(o,p+1,121)
        store(o,p+2,112)
        store(o,p+3,101)
        store(o,p+4,95)
        store(o,p+5,112)
        store(o,p+6,97)
        store(o,p+7,114)
        store(o,p+8,97)
        store(o,p+9,109)
        store(o,p+10,115)
    return next

def lit_posonlyargs(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,11,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,112)
        store(o,p+1,111)
        store(o,p+2,115)
        store(o,p+3,111)
        store(o,p+4,110)
        store(o,p+5,108)
        store(o,p+6,121)
        store(o,p+7,97)
        store(o,p+8,114)
        store(o,p+9,103)
        store(o,p+10,115)
    return next

def lit_vararg(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,118)
        store(o,p+1,97)
        store(o,p+2,114)
        store(o,p+3,97)
        store(o,p+4,114)
        store(o,p+5,103)
    return next

def lit_kwonlyargs(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,10,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,107)
        store(o,p+1,119)
        store(o,p+2,111)
        store(o,p+3,110)
        store(o,p+4,108)
        store(o,p+5,121)
        store(o,p+6,97)
        store(o,p+7,114)
        store(o,p+8,103)
        store(o,p+9,115)
    return next

def lit_kw_defaults(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,11,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,107)
        store(o,p+1,119)
        store(o,p+2,95)
        store(o,p+3,100)
        store(o,p+4,101)
        store(o,p+5,102)
        store(o,p+6,97)
        store(o,p+7,117)
        store(o,p+8,108)
        store(o,p+9,116)
        store(o,p+10,115)
    return next

def lit_kwarg(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,5,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,107)
        store(o,p+1,119)
        store(o,p+2,97)
        store(o,p+3,114)
        store(o,p+4,103)
    return next

def lit_defaults(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,8,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,100)
        store(o,p+1,101)
        store(o,p+2,102)
        store(o,p+3,97)
        store(o,p+4,117)
        store(o,p+5,108)
        store(o,p+6,116)
        store(o,p+7,115)
    return next

def lit_annotation(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,10,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,97)
        store(o,p+1,110)
        store(o,p+2,110)
        store(o,p+3,111)
        store(o,p+4,116)
        store(o,p+5,97)
        store(o,p+6,116)
        store(o,p+7,105)
        store(o,p+8,111)
        store(o,p+9,110)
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

def lit_targets(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,7,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,116)
        store(o,p+1,97)
        store(o,p+2,114)
        store(o,p+3,103)
        store(o,p+4,101)
        store(o,p+5,116)
        store(o,p+6,115)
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

def lit_test(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,4,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,116)
        store(o,p+1,101)
        store(o,p+2,115)
        store(o,p+3,116)
    return next

def lit_orelse(o:mutbuf,m:u64,st:u64)->u64:
    next=emit(o,m,st,3,6,0)
    if next!=0 and m!=0:
        p=pos(st)+24
        store(o,p+0,111)
        store(o,p+1,114)
        store(o,p+2,101)
        store(o,p+3,108)
        store(o,p+4,115)
        store(o,p+5,101)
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
        return lit_Assign(o,m,st)
    if k==2:
        return lit_Return(o,m,st)
    if k==3:
        return lit_Expr(o,m,st)
    if k==4:
        return lit_If(o,m,st)
    if k==5:
        return lit_While(o,m,st)
    if k==6:
        return lit_Module(o,m,st)
    if k==7:
        return lit_FunctionDef(o,m,st)
    if k==8:
        return lit_arguments(o,m,st)
    if k==9:
        return lit_arg(o,m,st)
    if k==10:
        return lit_Name(o,m,st)
    if k==11:
        return lit_Load(o,m,st)
    if k==12:
        return lit_Store(o,m,st)
    return 0
def attributes(o:mutbuf,m:u64,st:u64,a:u64,z:u64)->u64:
    st=end(o,m,st)
    st=begin(o,m,st)
    st=begin(o,m,st)
    st=lit_lineno(o,m,st)
    st=raw_integer(o,m,st,a&65535)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_col_offset(o,m,st)
    st=raw_integer(o,m,st,a>>16)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_end_lineno(o,m,st)
    st=raw_integer(o,m,st,z&65535)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_end_col_offset(o,m,st)
    st=raw_integer(o,m,st,z>>16)
    st=end(o,m,st)
    st=end(o,m,st)
    return end(o,m,st)
def name_node(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64,k:u64)->u64:
    st=node_start(o,m,st,10)
    st=begin(o,m,st)
    st=lit_id(o,m,st)
    st=raw_string(s,o,m,st,i)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_ctx(o,m,st)
    st=node_start(o,m,st,k)
    st=no_attributes(o,m,st)
    st=end(o,m,st)
    p=tp(s,i)
    return attributes(o,m,st,p&4294967295,p>>32)
def arg_node(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64,t:u64)->u64:
    st=node_start(o,m,st,9)
    st=begin(o,m,st)
    st=lit_arg(o,m,st)
    st=raw_string(s,o,m,st,i)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_annotation(o,m,st)
    st=name_node(s,o,m,st,t,11)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_type_comment(o,m,st)
    st=none_value(o,m,st)
    st=end(o,m,st)
    return attributes(o,m,st,tp(s,i)&4294967295,tp(s,t)>>32)
def module(s:readbuf,o:mutbuf,m:u64,st:u64)->u64:
    st=begin(o,m,st)
    st=lit_schema(o,m,st)
    st=node_start(o,m,st,6)
    st=begin(o,m,st)
    st=lit_body(o,m,st)
    st=list_start(o,m,st)
    i=1
    while i<=126:
        st=emit(o,m,st,7,i,0)
        i=i+1
    st=list_end(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_type_ignores(o,m,st)
    st=empty_list(o,m,st)
    st=end(o,m,st)
    st=no_attributes(o,m,st)
    return end(o,m,st)
def arguments(s:readbuf,o:mutbuf,m:u64,st:u64)->u64:
    st=node_start(o,m,st,8)
    st=begin(o,m,st)
    st=lit_posonlyargs(o,m,st)
    st=empty_list(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_args(o,m,st)
    st=list_start(o,m,st)
    i=0
    while i<h(s,8):
        st=arg_node(s,o,m,st,h(s,16+2*i),h(s,17+2*i))
        i=i+1
    st=list_end(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_vararg(o,m,st)
    st=none_value(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_kwonlyargs(o,m,st)
    st=empty_list(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_kw_defaults(o,m,st)
    st=empty_list(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_kwarg(o,m,st)
    st=none_value(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_defaults(o,m,st)
    st=empty_list(o,m,st)
    st=end(o,m,st)
    return no_attributes(o,m,st)
def statement_begin(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64)->u64:
    k=f(s,i,0)
    st=node_start(o,m,st,k)
    if k==1:
        st=begin(o,m,st)
        st=lit_targets(o,m,st)
        st=list_start(o,m,st)
        st=name_node(s,o,m,st,f(s,i,5),12)
        st=list_end(o,m,st)
        st=end(o,m,st)
    if k<4:
        st=begin(o,m,st)
        st=lit_value(o,m,st)
        st=emit(o,m,st,6,slot(s),i)
        st=end(o,m,st)
    else:
        st=begin(o,m,st)
        st=lit_test(o,m,st)
        st=emit(o,m,st,6,slot(s),i)
        st=end(o,m,st)
        st=begin(o,m,st)
        st=lit_body(o,m,st)
        st=list_start(o,m,st)
    if k==1:
        st=begin(o,m,st)
        st=lit_type_comment(o,m,st)
        st=none_value(o,m,st)
        st=end(o,m,st)
    return st
def statement_end(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64)->u64:
    z=effective_end(s,i)
    if z==0:
        return 0
    return attributes(o,m,st,tp(s,f(s,i,1))&4294967295,tp(s,z)>>32)
def start_else(o:mutbuf,m:u64,st:u64)->u64:
    st=list_end(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_orelse(o,m,st)
    st=list_start(o,m,st)
    return st
def finish_branch(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64,b:u64)->u64:
    st=list_end(o,m,st)
    st=end(o,m,st)
    if b==3:
        st=begin(o,m,st)
        st=lit_orelse(o,m,st)
        st=empty_list(o,m,st)
        st=end(o,m,st)
    return statement_end(s,o,m,st,i)
def statements(s:readbuf,o:mutbuf,m:u64,st:u64)->u64:
    i=child(s,0,0,0)
    phase=0
    expected=1
    steps=0
    while steps<3*rows(s)+1:
        if phase==0:
            if i!=expected or i==0 or f(s,i,0)==6:
                return 0
            expected=expected+1
            st=statement_begin(s,o,m,st,i)
            if f(s,i,0)>=4:
                i=child(s,i,body_branch(s,i),i)
            else:
                st=statement_end(s,o,m,st,i)
                phase=1
        else:
            p=f(s,i,7)
            b=f(s,i,8)
            q=child(s,p,b,i)
            if q!=0:
                i=q
                phase=0
            else:
                if p==0:
                    if expected==rows(s)+1:
                        return st
                    return 0
                if f(s,p,0)==4 and b==1:
                    st=start_else(o,m,st)
                    e=else_row(s,p)
                    if e!=0:
                        if e!=expected:
                            return 0
                        expected=expected+1
                        i=child(s,p,2,p)
                        phase=0
                    else:
                        st=finish_branch(s,o,m,st,p,2)
                        i=p
                else:
                    st=finish_branch(s,o,m,st,p,b)
                    i=p
        if st==0:
            return 0
        steps=steps+1
    return 0
def function(s:readbuf,o:mutbuf,m:u64,st:u64)->u64:
    st=node_start(o,m,st,7)
    st=begin(o,m,st)
    st=lit_name(o,m,st)
    st=raw_string(s,o,m,st,h(s,1))
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_args(o,m,st)
    st=arguments(s,o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_body(o,m,st)
    st=list_start(o,m,st)
    st=statements(s,o,m,st)
    st=list_end(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_decorator_list(o,m,st)
    st=empty_list(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_returns(o,m,st)
    st=name_node(s,o,m,st,h(s,2),11)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_type_comment(o,m,st)
    st=none_value(o,m,st)
    st=end(o,m,st)
    st=begin(o,m,st)
    st=lit_type_params(o,m,st)
    st=empty_list(o,m,st)
    st=end(o,m,st)
    return attributes(o,m,st,tp(s,h(s,0))&4294967295,tp(s,h(s,7))>>32)
