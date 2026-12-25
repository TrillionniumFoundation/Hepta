"""Generate pure bounded HIAEXT01, source-only until explicitly invoked."""
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIAEXT01','little')
PARSER=int.from_bytes(b'HIAEXP02','little')
FAIL=0xfffffffd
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
    store_word(o,16,nodes(s))
    store_word(o,24,root(s))
    store_word(o,32,count(b))
    store_word(o,40,pos(b)-64)
    store_word(o,48,0)
    store_word(o,56,0)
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
    if load_word(s,0)!=MAGIC or load_word(s,8)!=1 or load_word(s,48)!=0 or load_word(s,56)!=0:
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
    st=begin(o,m,64)
    st=lit_schema(o,m,st)
    i=root(s)
    q=i
    n=nodes(s)
    phase=0
    steps=0
    while steps<2*n:
        st=segment(s,o,m,st,i,phase)
        if st==0:
            return 0
        if phase<field(s,i,5):
            i=child(s,i,phase)
            phase=0
        else:
            if i==q:
                return end(o,m,st)
            p=parent(s,i,n)
            i=p>>8
            phase=p&255
        steps=steps+1
    return 0
'''
KINDS=('Name','Constant','BinOp','Compare','BoolOp','Call')
ATOMS={0:{0:'Load'},3:{6:'Add',7:'Sub',8:'Mult',9:'BitAnd',10:'BitOr',11:'BitXor',19:'LShift',20:'RShift'},4:{12:'Lt',13:'Gt',15:'Eq',16:'NotEq',17:'LtE',18:'GtE'},5:{6:'And',7:'Or'}}
LITERALS={k:k for k in ('ast','int','bool','str','none','list','lineno','col_offset','end_lineno','end_col_offset','id','ctx','value','kind','left','op','right','ops','comparators','values','func','args','keywords',*KINDS,*[v for m in ATOMS.values() for v in m.values()])}
LITERALS['schema']='hepta.hia.author-ast-canonical.v1'
def line(name,args=''):
    return f'st={name}(o,m,st{","+args if args else ""})'
def field_start(f):return [line('begin'),line('lit_'+f)]
def field_end():return [line('end')]
def value(f,expr):return [*field_start(f),expr,*field_end()]
def emitlines(out,seq,indent):
    out.extend(' '*indent+x for x in seq)
def source():
    s=BASE
    for k,v in LITERALS.items():
        b=v.encode('ascii')
        s+=f'\ndef lit_{k}(o:mutbuf,m:u64,st:u64)->u64:\n    next=emit(o,m,st,3,{len(b)},0)\n    if next!=0 and m!=0:\n        p=pos(st)+24\n'
        for j,x in enumerate(b):s+=f'        store(o,p+{j},{x})\n'
        s+='    return next\n'
    s+='\ndef node_kind(o:mutbuf,m:u64,st:u64,k:u64)->u64:\n'
    for k,v in enumerate(KINDS,1):s+=f'    if k=={k}:\n        return lit_{v}(o,m,st)\n'
    s+='    return 0\n\ndef atom_kind(o:mutbuf,m:u64,st:u64,k:u64,op:u64)->u64:\n'
    for k,ops in ATOMS.items():
        for op,v in ops.items():s+=f'    if k=={k} and op=={op}:\n        return lit_{v}(o,m,st)\n'
    s+='    return 0\n'
    a=['def segment(s:readbuf,o:mutbuf,m:u64,st:u64,i:u64,phase:u64)->u64:','    k=field(s,i,0)','    op=field(s,i,1)','    c=field(s,i,5)','    if phase==0:','        st=node_start(o,m,st,k)']
    a+=['    if k==1:']
    emitlines(a,value('id','st=raw_string(s,o,m,st,field(s,i,4))')+value('ctx',line('atom','0,0')) ,8)
    a+=['    if k==2:','        leaf=field(s,i,4)']
    emitlines(a,field_start('value'),8)
    a+=['        if op==3:','            b=0','            if ts(s,leaf)==8:','                b=1','            st=raw_bool(o,m,st,b)','        else:','            st=raw_integer(o,m,st,load_word(s,tok(s,leaf)+24))']
    emitlines(a,field_end()+value('kind',line('none_value')),8)
    a+=['    if k==3:','        if phase==0:'];emitlines(a,field_start('left'),12);a+=['        if phase==1:'];emitlines(a,field_end()+value('op',line('atom','3,op'))+field_start('right'),12);a+=['        if phase==2:'];emitlines(a,field_end(),12)
    a+=['    if k==4:','        if phase==0:'];emitlines(a,field_start('left'),12);a+=['        if phase==1:'];emitlines(a,field_end()+field_start('ops')+[line('list_start'),line('atom','4,op'),line('list_end')]+field_end()+field_start('comparators')+[line('list_start')],12);a+=['        if phase==2:'];emitlines(a,[line('list_end')]+field_end(),12)
    a+=['    if k==5:','        if phase==0:'];emitlines(a,value('op',line('atom','5,op'))+field_start('values')+[line('list_start')],12);a+=['        if phase==c:'];emitlines(a,[line('list_end')]+field_end(),12)
    a+=['    if k==6:','        if phase==0:'];emitlines(a,field_start('func'),12);a+=['        if phase==1:'];emitlines(a,field_end()+field_start('args')+[line('list_start')],12);a+=['        if phase==c:'];emitlines(a,[line('list_end')]+field_end()+value('keywords',line('empty_list')),12)
    a+=['    if phase==c:','        st=node_finish(s,o,m,st,i)','    return st']
    return s+'\n'+'\n'.join(a)+'\n'
def generate(root,output):
    R,O=map(lambda p:Path(p).resolve(),(root,output));sys.path.insert(0,str(R));from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    constants={'MAGIC':MAGIC,'PARSER':PARSER,'FAIL':FAIL}
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):return ast.copy_location(ast.Constant(constants[n.id]),n) if n.id in constants else n
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(source()))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_original_expression_neutral_tape','functions':fs});mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();core=assemble_program(raw);O.write_bytes(raw);return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'max_block_params':mx,'native_functions':len(fs),'core_blocks':sum(len(f['blocks']) for f in doc['functions'])}
if __name__=='__main__':
    if sys.argv[1]=='--source-only':
        p=Path(sys.argv[2]);assert not p.exists();s=source();nodes=ast.parse(s).body;assert all(isinstance(x,ast.FunctionDef) for x in nodes);p.write_text(s);print(json.dumps({'dsl_sha256':hashlib.sha256(s.encode()).hexdigest(),'functions':len(nodes),'native_compile':False}))
    else:print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
