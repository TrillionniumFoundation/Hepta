"""Source-only fixed original-author HIACTP01 proposal. No Builder/native import or execution."""
import ast,hashlib,json,sys
from pathlib import Path
CONSTANTS=dict(MAGIC=int.from_bytes(b'HIACTP01','little'),MOD=int.from_bytes(b'HIAMOD01','little'),STM=int.from_bytes(b'HIASTM01','little'),FAIL=0xfffffffd)
BASE='''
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
'''
LITERALS={k:k for k in ('ast','int','str','none','list','lineno','col_offset','end_lineno','end_col_offset','Module','FunctionDef','arguments','arg','Name','Load','Store','Assign','Return','Expr','If','While','body','type_ignores','name','args','decorator_list','returns','type_comment','type_params','posonlyargs','vararg','kwonlyargs','kw_defaults','kwarg','defaults','annotation','id','ctx','targets','value','test','orelse')}
LITERALS['schema']='hepta.hia.author-ast-canonical.v1'
KINDS=('Assign','Return','Expr','If','While','Module','FunctionDef','arguments','arg','Name','Load','Store')
def c(name,args=''):return f'st={name}(o,m,st{","+args if args else ""})'
def v(f,*body):return [c('begin'),c('lit_'+f),*body,c('end')]
def ld(f):return [c('begin'),c('lit_'+f),c('list_start')]
def close_list():return [c('list_end'),c('end')]
def lines(a,seq,indent=4):a.extend(' '*indent+x for x in seq)
def add(a,name,args,body):
    a.append(f'def {name}({args})->u64:');lines(a,body)
def source():
    s=BASE
    for k,v0 in LITERALS.items():
        b=v0.encode('ascii')
        s+=f'\ndef lit_{k}(o:mutbuf,m:u64,st:u64)->u64:\n    next=emit(o,m,st,3,{len(b)},0)\n    if next!=0 and m!=0:\n        p=pos(st)+24\n'
        for i,x in enumerate(b):s+=f'        store(o,p+{i},{x})\n'
        s+='    return next\n'
    a=['def node_kind(o:mutbuf,m:u64,st:u64,k:u64)->u64:']
    for i,k in enumerate(KINDS,1):a.extend([f'    if k=={i}:',f'        return lit_{k}(o,m,st)'])
    a.append('    return 0')
    add(a,'attributes','o:mutbuf,m:u64,st:u64,a:u64,z:u64',[c('end'),c('begin'),*v('lineno',c('raw_integer','a&65535')),*v('col_offset',c('raw_integer','a>>16')),*v('end_lineno',c('raw_integer','z&65535')),*v('end_col_offset',c('raw_integer','z>>16')),c('end'),'return end(o,m,st)'])
    add(a,'name_node','s:readbuf,o:mutbuf,m:u64,st:u64,i:u64,k:u64',[c('node_start','10'),*v('id','st=raw_string(s,o,m,st,i)'),*v('ctx',c('node_start','k'),c('no_attributes')),'p=tp(s,i)','return attributes(o,m,st,p&4294967295,p>>32)'])
    add(a,'arg_node','s:readbuf,o:mutbuf,m:u64,st:u64,i:u64,t:u64',[c('node_start','9'),*v('arg','st=raw_string(s,o,m,st,i)'),*v('annotation','st=name_node(s,o,m,st,t,11)'),*v('type_comment',c('none_value')),'return attributes(o,m,st,tp(s,i)&4294967295,tp(s,t)>>32)'])
    a.append('def module(s:readbuf,o:mutbuf,m:u64,st:u64)->u64:')
    lines(a,[c('begin'),c('lit_schema'),c('node_start','6'),*ld('body'),'i=1','while i<=126:'])
    lines(a,[c('emit','7,i,0'),'i=i+1'],8)
    lines(a,[*close_list(),*v('type_ignores',c('empty_list')),c('no_attributes'),'return end(o,m,st)'])
    a.append('def arguments(s:readbuf,o:mutbuf,m:u64,st:u64)->u64:')
    lines(a,[c('node_start','8'),*v('posonlyargs',c('empty_list')),*ld('args'),'i=0','while i<h(s,8):'])
    lines(a,['st=arg_node(s,o,m,st,h(s,16+2*i),h(s,17+2*i))','i=i+1'],8)
    lines(a,[*close_list(),*v('vararg',c('none_value')),*v('kwonlyargs',c('empty_list')),*v('kw_defaults',c('empty_list')),*v('kwarg',c('none_value')),*v('defaults',c('empty_list')),'return no_attributes(o,m,st)'])
    a.append('def statement_begin(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64)->u64:')
    lines(a,['k=f(s,i,0)',c('node_start','k'),'if k==1:'])
    lines(a,[*ld('targets'),'st=name_node(s,o,m,st,f(s,i,5),12)',*close_list()],8)
    lines(a,['if k<4:']);lines(a,v('value',c('emit','6,slot(s),i')),8)
    lines(a,['else:']);lines(a,[*v('test',c('emit','6,slot(s),i')),*ld('body')],8)
    lines(a,['if k==1:']);lines(a,v('type_comment',c('none_value')),8);lines(a,['return st'])
    add(a,'statement_end','s:readbuf,o:mutbuf,m:u64,st:u64,i:u64',['z=effective_end(s,i)','if z==0:','    return 0','return attributes(o,m,st,tp(s,f(s,i,1))&4294967295,tp(s,z)>>32)'])
    add(a,'start_else','o:mutbuf,m:u64,st:u64',[*close_list(),*ld('orelse'),'return st'])
    add(a,'finish_branch','s:readbuf,o:mutbuf,m:u64,st:u64,i:u64,b:u64',[*close_list(),'if b==3:'])
    lines(a,v('orelse',c('empty_list')),8);lines(a,['return statement_end(s,o,m,st,i)'])
    a.append('def statements(s:readbuf,o:mutbuf,m:u64,st:u64)->u64:')
    lines(a,['i=child(s,0,0,0)','phase=0','expected=1','steps=0','while steps<3*rows(s)+1:'])
    lines(a,['if phase==0:'],8)
    lines(a,['if i!=expected or i==0 or f(s,i,0)==6:','    return 0','expected=expected+1','st=statement_begin(s,o,m,st,i)','if f(s,i,0)>=4:','    i=child(s,i,body_branch(s,i),i)','else:','    st=statement_end(s,o,m,st,i)','    phase=1'],12)
    lines(a,['else:'],8)
    lines(a,['p=f(s,i,7)','b=f(s,i,8)','q=child(s,p,b,i)','if q!=0:','    i=q','    phase=0','else:','    if p==0:','        if expected==rows(s)+1:','            return st','        return 0','    if f(s,p,0)==4 and b==1:','        st=start_else(o,m,st)','        e=else_row(s,p)','        if e!=0:','            if e!=expected:','                return 0','            expected=expected+1','            i=child(s,p,2,p)','            phase=0','        else:','            st=finish_branch(s,o,m,st,p,2)','            i=p','    else:','        st=finish_branch(s,o,m,st,p,b)','        i=p'],12)
    lines(a,['if st==0:','    return 0','steps=steps+1'],8);lines(a,['return 0'])
    add(a,'function','s:readbuf,o:mutbuf,m:u64,st:u64',[c('node_start','7'),*v('name','st=raw_string(s,o,m,st,h(s,1))'),*v('args','st=arguments(s,o,m,st)'),*ld('body'),'st=statements(s,o,m,st)',*close_list(),*v('decorator_list',c('empty_list')),*v('returns','st=name_node(s,o,m,st,h(s,2),11)'),*v('type_comment',c('none_value')),*v('type_params',c('empty_list')),'return attributes(o,m,st,tp(s,h(s,0))&4294967295,tp(s,h(s,7))>>32)'])
    return s+'\n'+'\n'.join(a)+'\n'
if __name__=='__main__':
    assert sys.argv[1]=='--source-only'
    p=Path(sys.argv[2]);s=source();nodes=ast.parse(s).body;assert all(type(x) is ast.FunctionDef for x in nodes)
    assert len({x.name for x in nodes})==len(nodes)
    with p.open('x')as q:q.write(s)
    print(json.dumps(dict(dsl_sha256=hashlib.sha256(s.encode()).hexdigest(),functions=len(nodes),native_compile=False)))
