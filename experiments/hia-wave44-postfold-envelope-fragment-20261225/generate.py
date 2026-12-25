"""Source-only HIAFEN01 canonical postfold graph envelope (no op/term rows)."""
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIAFEN01','little')
TYPES={1:'u64',3:'u32',5:'bool',6:'readbuf',7:'mutbuf'}
LITERALS={'module_begin':'{"functions":[','module_end':'],"module":"selfhost","schema":"hepta.hia.program.v9"}',
          'function_begin':'{"blocks":[','function_end':'],"effects":["read","write","trap"],"entry":"b0","name":"f',
          'func_params':'","params":[','param_begin':'{"name":"v','param_type':'","type":"','param_end':'"}',
          'func_returns':'],"returns":["','func_close':'"]}','block_begin':'{"id":"b','block_ops':'","ops":[',
          'ops_close':'],','comma':',','brace':'}'}
SOURCE=r'''
def writer(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<96 or length(s)>352 or length(o)>4096 or length(w)>4096:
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
def param_type_ok(t:u64)->u64:
    if t==1 or t==5 or t==6 or t==7:
        return 1
    return 0
def valid(s:readbuf)->u64:
    if h(s,0)!=MAGIC or h(s,1)!=1 or h(s,10)!=0 or h(s,11)!=0:
        return 0
    k=h(s,2)
    f=h(s,3)
    b=h(s,4)
    i=h(s,5)
    n=h(s,6)
    t=h(s,7)
    e=h(s,8)
    entry=h(s,9)
    if n>16 or length(s)!=96+16*n:
        return 0
    if k==1 or k==2:
        if f!=0 or b!=0 or i!=0 or n!=0 or t!=0 or e!=0 or entry!=0:
            return 0
        return 1
    if f<1 or f>126:
        return 0
    if k==3 or k==4:
        if b!=0 or i!=f:
            return 0
        if k==3:
            if n!=0 or t!=0 or e!=0 or entry!=0:
                return 0
            return 1
        if e!=14 or entry!=1 or (t!=1 and t!=3):
            return 0
        j=0
        while j<n:
            slot=load_word(s,96+16*j)
            if slot<1 or slot>2048 or param_type_ok(load_word(s,104+16*j))==0:
                return 0
            q=0
            while q<j:
                if load_word(s,96+16*q)==slot:
                    return 0
                q=q+1
            j=j+1
        return 1
    if k<5 or k>8 or b<1 or b>256 or i<1 or i>256 or n!=0 or t!=0 or e!=0 or entry!=0:
        return 0
    if k==8 and i<2:
        return 0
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
def params(s:readbuf,o:mutbuf,m:u64,p:u64)->u64:
    i=0
    while i<h(s,6):
        if i!=0:
            p=j_comma(o,m,p)
        p=j_param_begin(o,m,p)
        p=decimal(o,m,p,load_word(s,96+16*i)-1)
        p=j_param_type(o,m,p)
        p=type_text(o,m,p,load_word(s,104+16*i))
        p=j_param_end(o,m,p)
        i=i+1
    return p
def emit(s:readbuf,o:mutbuf,m:u64)->u64:
    k=h(s,2)
    p=0
    if k==1:
        return j_module_begin(o,m,p)
    if k==2:
        return j_module_end(o,m,p)
    if k==3:
        if h(s,5)>1:
            p=j_comma(o,m,p)
        return j_function_begin(o,m,p)
    if k==4:
        p=j_function_end(o,m,p)
        p=decimal(o,m,p,h(s,3)-1)
        p=j_func_params(o,m,p)
        p=params(s,o,m,p)
        p=j_func_returns(o,m,p)
        p=type_text(o,m,p,h(s,7))
        return j_func_close(o,m,p)
    if k==5:
        if h(s,5)>1:
            p=j_comma(o,m,p)
        p=j_block_begin(o,m,p)
        p=decimal(o,m,p,h(s,4)-1)
        return j_block_ops(o,m,p)
    if k==6:
        return j_ops_close(o,m,p)
    if k==7:
        return j_brace(o,m,p)
    return j_comma(o,m,p)
'''
def lit(name,value):
    a=value.encode('ascii');s=f'def j_{name}(o:mutbuf,m:u64,p:u64)->u64:\n'
    for i in range(0,len(a),8):
        b=a[i:i+8];s+=f'    p=put(o,m,p,{len(b)},{int.from_bytes(b,"little")})\n'
    return s+'    return p\n'
for name,value in LITERALS.items():SOURCE+='\n'+lit(name,value)
for i,t in TYPES.items():SOURCE+='\n'+lit('type_'+str(i),t)
SOURCE+='\ndef type_text(o:mutbuf,m:u64,p:u64,t:u64)->u64:\n'
for i in TYPES:SOURCE+=f'    if t=={i}:\n        return j_type_{i}(o,m,p)\n'
SOURCE+='    return p\n'
def generate(root,output):
    sys.path.insert(0,str(Path(root).resolve()))
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    nodes=ast.parse(SOURCE.replace('MAGIC',str(MAGIC))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sigs,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_postfold_envelope_fragment','functions':fs}))
    mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions'])
    raw=render_assembly(doc).encode();core=assemble_program(raw);Path(output).write_bytes(raw)
    return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'maximum_block_arity':mx,'functions':len(fs),'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),'native_compiled':False,'native_executed':False}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
