"""Source-only HIAFBT01 canonical postfold parameters and terminal format leaf."""
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIAFBT01','little')
# Numeric codes align with the earlier HIAOPO01 symbolic type table, but no
# precompact record or attribution is reused here. Final verified graph only.
TYPES={1:'u64',5:'bool',6:'readbuf',7:'mutbuf'}
LITERALS={'start':'"params":[','param_start':'{"name":"v','param_type':'","type":"','param_end':'"}',
          'term':'],"term":{','ret':'"op":"ret","values":[','jump_end':',"op":"jump","target":"b',
          'branch_start':'"cond":"v','else_start':'","else":{','then_start':'},"op":"branch","then":{',
          'edge_args':'"args":[','edge_target':',"target":"b','comma':',','quote':'"','arr_end':']','brace':'}'}
SOURCE=r'''
def writer(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<96 or length(s)>608 or length(o)>4096 or length(w)>4096:
        return 4294967295
    if valid(s)==0:
        return 4294967295
    n=emit(s,o,0)
    if n>length(o):
        return 4294967294
    emit(s,o,1)
    return n
def h(s:readbuf,i:u64)->u64:
    return load_word(s,8*i)
def slot_ok(v:u64)->u64:
    if v<1 or v>2048:
        return 0
    return 1
def block_ok(v:u64)->u64:
    if v<1 or v>256:
        return 0
    return 1
def type_ok(v:u64)->u64:
    if v==1 or v==5 or v==6 or v==7:
        return 1
    return 0
def a0(s:readbuf)->u64:
    return 96+16*h(s,4)
def a1(s:readbuf)->u64:
    return a0(s)+8*h(s,9)
def valid(s:readbuf)->u64:
    if h(s,0)!=MAGIC or h(s,1)!=1 or h(s,2)<1 or h(s,2)>126 or block_ok(h(s,3))==0 or h(s,11)!=0:
        return 0
    np=h(s,4)
    k=h(s,5)
    n0=h(s,9)
    n1=h(s,10)
    if np>16 or n0>16 or n1>16:
        return 0
    if length(s)!=96+16*np+8*n0+8*n1:
        return 0
    if k==1:
        if h(s,6)!=0 or h(s,7)!=0 or h(s,8)!=0 or n0!=1 or n1!=0:
            return 0
    else:
        if k==2:
            if h(s,6)!=0 or block_ok(h(s,7))==0 or h(s,8)!=0 or n1!=0:
                return 0
        else:
            if k!=3 or slot_ok(h(s,6))==0 or block_ok(h(s,7))==0 or block_ok(h(s,8))==0:
                return 0
    i=0
    while i<np:
        id=load_word(s,96+16*i)
        if slot_ok(id)==0 or type_ok(load_word(s,104+16*i))==0:
            return 0
        j=0
        while j<i:
            if load_word(s,96+16*j)==id:
                return 0
            j=j+1
        i=i+1
    i=0
    while i<n0+n1:
        if slot_ok(load_word(s,a0(s)+8*i))==0:
            return 0
        i=i+1
    return 1
def put(o:mutbuf,m:u64,p:u64,n:u64,v:u64)->u64:
    if m!=0:
        i=0
        while i<n:
            store(o,p+i,(v>>(8*i))&255)
            i=i+1
    return p+n
def next_decimal(d:u64)->u64:
    if d==1000:
        return 100
    if d==100:
        return 10
    if d==10:
        return 1
    return 0
def decimal(o:mutbuf,m:u64,p:u64,v:u64)->u64:
    d=1000
    seen=0
    while d>0:
        digit=0
        while v>=d:
            digit=digit+1
            v=v-d
        if digit!=0 or seen!=0 or d==1:
            p=put(o,m,p,1,48+digit)
            seen=1
        d=next_decimal(d)
    return p
def slot_text(o:mutbuf,m:u64,p:u64,v:u64)->u64:
    return decimal(o,m,put(o,m,p,1,118),v-1)
def params_text(s:readbuf,o:mutbuf,m:u64,p:u64)->u64:
    i=0
    while i<h(s,4):
        if i!=0:
            p=j_comma(o,m,p)
        p=j_param_start(o,m,p)
        p=decimal(o,m,p,load_word(s,96+16*i)-1)
        p=j_param_type(o,m,p)
        p=type_text(o,m,p,load_word(s,104+16*i))
        p=j_param_end(o,m,p)
        i=i+1
    return p
def args_text(s:readbuf,o:mutbuf,m:u64,p:u64,a:u64,n:u64)->u64:
    i=0
    while i<n:
        if i!=0:
            p=j_comma(o,m,p)
        p=j_quote(o,m,p)
        p=slot_text(o,m,p,load_word(s,a+8*i))
        p=j_quote(o,m,p)
        i=i+1
    return j_arr_end(o,m,p)
def edge(s:readbuf,o:mutbuf,m:u64,p:u64,a:u64,n:u64,t:u64)->u64:
    p=j_edge_args(o,m,p)
    p=args_text(s,o,m,p,a,n)
    p=j_edge_target(o,m,p)
    p=decimal(o,m,p,t-1)
    return j_quote(o,m,p)
def emit(s:readbuf,o:mutbuf,m:u64)->u64:
    p=j_start(o,m,0)
    p=params_text(s,o,m,p)
    p=j_term(o,m,p)
    if h(s,5)==1:
        p=j_ret(o,m,p)
        p=args_text(s,o,m,p,a0(s),h(s,9))
        return j_brace(o,m,p)
    if h(s,5)==2:
        p=j_edge_args(o,m,p)
        p=args_text(s,o,m,p,a0(s),h(s,9))
        p=j_jump_end(o,m,p)
        p=decimal(o,m,p,h(s,7)-1)
        p=j_quote(o,m,p)
        return j_brace(o,m,p)
    p=j_branch_start(o,m,p)
    p=decimal(o,m,p,h(s,6)-1)
    p=j_else_start(o,m,p)
    p=edge(s,o,m,p,a1(s),h(s,10),h(s,8))
    p=j_then_start(o,m,p)
    p=edge(s,o,m,p,a0(s),h(s,9),h(s,7))
    p=j_brace(o,m,p)
    return j_brace(o,m,p)
'''
def lit(name,value):
    a=value.encode('ascii');s=f'def j_{name}(o:mutbuf,m:u64,p:u64)->u64:\n'
    for i in range(0,len(a),8):
        b=a[i:i+8];s+=f'    p=put(o,m,p,{len(b)},{int.from_bytes(b,"little")})\n'
    return s+'    return p\n'
for name,value in LITERALS.items(): SOURCE+='\n'+lit(name,value)
for i,t in TYPES.items(): SOURCE+='\n'+lit('type_'+str(i),t)
SOURCE+='\ndef type_text(o:mutbuf,m:u64,p:u64,t:u64)->u64:\n'
for i in TYPES:SOURCE+=f'    if t=={i}:\n        return j_type_{i}(o,m,p)\n'
SOURCE+='    return p\n'
def generate(root,output):
    sys.path.insert(0,str(Path(root).resolve()))
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    nodes=ast.parse(SOURCE.replace('MAGIC',str(MAGIC))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sigs,total);b.statements(n.body)
        fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_postfold_final_fragment','functions':fs}))
    mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions'])
    raw=render_assembly(doc).encode();core=assemble_program(raw);Path(output).write_bytes(raw)
    return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'maximum_block_arity':mx,'functions':len(fs),'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),'native_compiled':False,'native_executed':False}
if __name__=='__main__': print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
