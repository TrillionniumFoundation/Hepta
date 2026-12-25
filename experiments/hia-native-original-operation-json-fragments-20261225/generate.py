"""Pure closed-original ordered JSON op-row writer from actual HIAOPO01."""
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIAOPJ01','little');RECORD=int.from_bytes(b'HIAOPO01','little')
OP_NAMES=('const','int.add.checked','int.add.wrap','int.sub.checked','int.sub.wrap','int.mul.checked','int.mul.wrap','int.div.checked','int.rem.checked','int.shl.checked','int.shr.checked','bit.and','bit.or','bit.xor','bit.not','int.neg.checked','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','bool.not','bool.and','bool.or','int.cast','select','buffer.new','buffer.try_new','buffer.len','chain.empty','chain.try_push','chain.pop','chain.is_empty','chain.head_read','chain.head_mut','borrow.read','borrow.mut','loan.end','owner.move','owner.drop','buffer.load','buffer.store','buffer.fill','buffer.copy','buffer.move_within','buffer.swap','buffer.copy_range','buffer.fill_range','call','buffer.load.u64.le','buffer.load.u64.be','buffer.store.u64.le','buffer.store.u64.be')
TYPE_NAMES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
CLOSED_OPS=('bit.and','bit.or','bit.xor','bool.and','bool.or','buffer.fill_range','buffer.len','buffer.load','buffer.load.u64.le','buffer.store','buffer.store.u64.le','call','compare.eq','compare.ge','compare.gt','compare.le','compare.lt','compare.ne','const','int.add.wrap','int.cast','int.mul.wrap','int.shl.checked','int.shr.checked','int.sub.wrap','select')
# exact original observed spelling scope; type IDs are shared HIAOPO01.
CODES=tuple(OP_NAMES.index(x)+1 for x in CLOSED_OPS)
LITERALS={'start':'{"op":"','args':'","args":[','out':'],"out":[','out_name':'{"name":"','out_type':'","type":"','out_end':'"}','attrs':'],"attrs":{','end':'}}','value':'"value":','call':'"function":"f','mode':'"mode":"wrap"','true':'true','false':'false','quote':'"','comma':','}
SOURCE=r'''
def writer(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<136 or length(s)>392 or length(o)>1048576 or length(w)>1048576:
        return 4294967295
    if valid(s)==0:
        return 4294967295
    if field(s,2)==0:
        return 0
    n=emit(s,o,0)
    if n>length(o):
        return 4294967294
    emit(s,o,1)
    return n
def field(s:readbuf,i:u64)->u64:
    return load_word(s,32+8*i)
def valid(s:readbuf)->u64:
    if load_word(s,0)!=IN_MAGIC or load_word(s,8)!=1 or field(s,0)!=REC_MAGIC or field(s,1)!=1:
        return 0
    emit=field(s,2)
    if emit>1 or field(s,3)<1 or field(s,3)>256 or field(s,4)<1 or field(s,4)>2048 or field(s,7)>16:
        return 0
    n=field(s,8)
    if n>16 or length(s)!=136+16*n:
        return 0
    if emit==0:
        if field(s,5)!=0 or field(s,6)<1 or field(s,6)>2048 or field(s,7)==0 or n!=0 or field(s,9)!=0 or field(s,10)!=0 or field(s,11)!=0 or field(s,12)!=0 or load_word(s,16)!=0 or load_word(s,24)!=0:
            return 0
        return 1
    op=field(s,5)
    if valid_op(op)==0:
        return 0
    if valid_result(s)==0 or valid_attrs(s)==0 or valid_args(s,n)==0:
        return 0
    return 1
def valid_result(s:readbuf)->u64:
    result=field(s,6)
    typ=field(s,7)
    if typ==0:
        if result!=0:
            return 0
        return 1
    if result<1 or result>2048:
        return 0
    return 1
def valid_attrs(s:readbuf)->u64:
    op=field(s,5)
    key=field(s,9)
    kind=field(s,10)
    value=field(s,12)
    if field(s,11)!=0:
        return 0
    if op==50:
        if key!=3 or kind!=3 or value<3 or value>2048 or load_word(s,16)!=value or load_word(s,24)<1 or load_word(s,24)>125:
            return 0
        return 1
    if load_word(s,16)!=0 or load_word(s,24)!=0:
        return 0
    if op==26:
        if key==1 and kind==3 and value==1:
            return 1
        return 0
    if op==1:
        if key!=2 or field(s,8)!=0 or field(s,7)==0:
            return 0
        if kind==1:
            return 1
        if kind==2 and value<=1 and field(s,7)==5:
            return 1
        return 0
    if key==0 and kind==0 and value==0:
        return 1
    return 0
def valid_args(s:readbuf,n:u64)->u64:
    i=0
    while i<n:
        slot=load_word(s,136+16*i)
        typ=load_word(s,144+16*i)
        if slot<1 or slot>2048 or typ<1 or typ>16:
            return 0
        if field(s,6)!=0 and slot>=field(s,6):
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
def decimal(o:mutbuf,m:u64,p:u64,v:u64)->u64:
    d=10000000000000000000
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
def args_text(s:readbuf,o:mutbuf,m:u64,p:u64)->u64:
    i=0
    while i<field(s,8):
        if i!=0:
            p=j_comma(o,m,p)
        p=j_quote(o,m,p)
        p=slot_text(o,m,p,load_word(s,136+16*i))
        p=j_quote(o,m,p)
        i=i+1
    return p
def out_text(s:readbuf,o:mutbuf,m:u64,p:u64)->u64:
    if field(s,7)!=0:
        p=j_out_name(o,m,p)
        p=slot_text(o,m,p,field(s,6))
        p=j_out_type(o,m,p)
        p=type_text(o,m,p,field(s,7))
        p=j_out_end(o,m,p)
    return p
def attrs_text(s:readbuf,o:mutbuf,m:u64,p:u64)->u64:
    k=field(s,9)
    if k==1:
        return j_mode(o,m,p)
    if k==3:
        p=j_call(o,m,p)
        p=decimal(o,m,p,load_word(s,24))
        return j_quote(o,m,p)
    if k==2:
        p=j_value(o,m,p)
        if field(s,10)==2:
            if field(s,12)==0:
                return j_false(o,m,p)
            return j_true(o,m,p)
        return decimal(o,m,p,field(s,12))
    return p
def emit(s:readbuf,o:mutbuf,m:u64)->u64:
    p=j_start(o,m,0)
    p=op_text(o,m,p,field(s,5))
    p=j_args(o,m,p)
    p=args_text(s,o,m,p)
    p=j_out(o,m,p)
    p=out_text(s,o,m,p)
    p=j_attrs(o,m,p)
    p=attrs_text(s,o,m,p)
    return j_end(o,m,p)
'''
def lit(name,value):
 a=value.encode('ascii');s=f'def j_{name}(o:mutbuf,m:u64,p:u64)->u64:\n'
 for i in range(0,len(a),8):
  b=a[i:i+8];s+=f'    p=put(o,m,p,{len(b)},{int.from_bytes(b,"little")})\n'
 return s+'    return p\n'
SOURCE+='\ndef next_decimal(d:u64)->u64:\n'
for i in range(19,0,-1):SOURCE+=f'    if d=={10**i}:\n        return {10**(i-1)}\n'
SOURCE+='    return 0\n'
for n,x in LITERALS.items():SOURCE+='\n'+lit(n,x)
for i in CODES:SOURCE+='\n'+lit('op_'+str(i),OP_NAMES[i-1])
for i,t in enumerate(TYPE_NAMES,1):SOURCE+='\n'+lit('type_'+str(i),t)
SOURCE+='\ndef valid_op(op:u64)->u64:\n'
for i in CODES:SOURCE+=f'    if op=={i}:\n        return 1\n'
SOURCE+='    return 0\n\ndef op_text(o:mutbuf,m:u64,p:u64,t:u64)->u64:\n'
for i in CODES:SOURCE+=f'    if t=={i}:\n        return j_op_{i}(o,m,p)\n'
SOURCE+='    return p\n\ndef type_text(o:mutbuf,m:u64,p:u64,t:u64)->u64:\n'
for i in range(1,17):SOURCE+=f'    if t=={i}:\n        return j_type_{i}(o,m,p)\n'
SOURCE+='    return p\n'
def generate(root,output):
 sys.path.insert(0,str(Path(root).resolve()))
 from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 nodes=ast.parse(SOURCE.replace('IN_MAGIC',str(MAGIC)).replace('REC_MAGIC',str(RECORD))).body
 names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sigs,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_operation_json_fragment','functions':fs}))
 mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions'])
 raw=render_assembly(doc).encode();core=assemble_program(raw);Path(output).write_bytes(raw)
 return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'maximum_block_arity':mx,'functions':len(fs),'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
