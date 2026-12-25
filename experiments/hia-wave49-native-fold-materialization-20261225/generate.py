"""HIAFMR01 narrow pure fold-receipt typed materialization; identity alias scope."""
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIAFMR01','little');OUT=int.from_bytes(b'HIAFMO01','little');FOLD=int.from_bytes(b'HIAFOLD1','little')
OP_NAMES=('const','int.add.checked','int.add.wrap','int.sub.checked','int.sub.wrap','int.mul.checked','int.mul.wrap','int.div.checked','int.rem.checked','int.shl.checked','int.shr.checked','bit.and','bit.or','bit.xor','bit.not','int.neg.checked','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','bool.not','bool.and','bool.or','int.cast','select','buffer.new','buffer.try_new','buffer.len','chain.empty','chain.try_push','chain.pop','chain.is_empty','chain.head_read','chain.head_mut','borrow.read','borrow.mut','loan.end','owner.move','owner.drop','buffer.load','buffer.store','buffer.fill','buffer.copy','buffer.move_within','buffer.swap','buffer.copy_range','buffer.fill_range','call','buffer.load.u64.le','buffer.load.u64.be','buffer.store.u64.le','buffer.store.u64.be')
TYPE_NAMES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
CLOSED_OPS=('bit.and','bit.or','bit.xor','bool.and','bool.or','buffer.fill_range','buffer.len','buffer.load','buffer.load.u64.le','buffer.store','buffer.store.u64.le','call','compare.eq','compare.ge','compare.gt','compare.le','compare.lt','compare.ne','const','int.add.wrap','int.cast','int.mul.wrap','int.shl.checked','int.shr.checked','int.sub.wrap','select')
SOURCE=r"""
def materialize(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<168 or length(s)>262144 or length(o)>262144 or length(w)>4096:
        return 4294967295
    if valid_shape(s)==0:
        return 4294967295
    if valid_slots(s)==0 or valid_rows(s)==0 or valid_terms(s)==0:
        return 4294967295
    extent=emit(s,o,0)
    if extent>length(o):
        return 4294967294
    emit(s,o,1)
    return extent
def h(s:readbuf,i:u64)->u64:
    return load_word(s,8*i)
def f(s:readbuf,i:u64)->u64:
    return load_word(s,64+8*i)
def rr(s:readbuf)->u64:
    return 128+8*h(s,7)
def rf(s:readbuf)->u64:
    return rr(s)+56*h(s,6)
def ro(s:readbuf)->u64:
    return 64+h(s,4)
def sm(s:readbuf)->u64:
    return ro(s)+h(s,5)
def om(s:readbuf)->u64:
    return sm(s)+16*h(s,7)
def row(s:readbuf,i:u64,j:u64)->u64:
    return load_word(s,rr(s)+56*i+8*j)
def meta(s:readbuf,i:u64,j:u64)->u64:
    return load_word(s,om(s)+32*i+8*j)
def choice(s:readbuf,i:u64,j:u64)->u64:
    return load_word(s,ro(s)+32+16*i+8*j)
def label(s:readbuf,slot:u64)->u64:
    return load_word(s,sm(s)+16*(slot-1))
def typ(s:readbuf,slot:u64)->u64:
    return load_word(s,sm(s)+16*(slot-1)+8)
def reference(s:readbuf,i:u64)->u64:
    return load_word(s,rf(s)+8*i)
def valid_shape(s:readbuf)->u64:
    if h(s,0)!=IN_MAGIC or h(s,1)!=1 or h(s,2)<1 or h(s,2)>126 or h(s,3)<1 or h(s,3)>256:
        return 0
    if h(s,6)>1024 or h(s,7)>1024 or h(s,4)<64 or h(s,4)>131136 or h(s,5)<40 or h(s,5)>24616:
        return 0
    if length(s)!=64+h(s,4)+h(s,5)+16*h(s,7)+32*h(s,6):
        return 0
    if f(s,0)!=FOLD_MAGIC or f(s,1)>16 or f(s,1)>h(s,7) or f(s,2)!=h(s,6) or f(s,3)!=h(s,7) or f(s,4)>8192 or f(s,5)>64 or f(s,5)>f(s,4) or f(s,6)!=0 or f(s,7)!=0:
        return 0
    if h(s,4)!=64+8*h(s,7)+56*h(s,6)+8*f(s,4) or h(s,5)!=32+16*h(s,6)+8*(h(s,7)+1):
        return 0
    if load_word(s,ro(s))!=FOLD_MAGIC or load_word(s,ro(s)+8)!=h(s,6) or load_word(s,ro(s)+16)!=h(s,7) or load_word(s,ro(s)+24)!=f(s,5):
        return 0
    return 1
def fold_type(t:u64)->u64:
    if t==1:
        return 4
    if t==2:
        return 5
    if t==3:
        return 3
    if t==4:
        return 1
    return 0
def previous_label(s:readbuf,i:u64,v:u64)->u64:
    j=1
    while j<i:
        if label(s,j)==v:
            return 1
        j=j+1
    return 0
def valid_slots(s:readbuf)->u64:
    # Narrow v1 deliberately accepts identity alias only; never silently
    # relabels unobserved duplicate/nonidentity original folding.
    i=0
    while i<=h(s,7):
        if load_word(s,ro(s)+32+16*h(s,6)+8*i)!=i:
            return 0
        if i!=0:
            v=label(s,i)
            t=typ(s,i)
            if v<1 or v>2048 or t<1 or t>7 or load_word(s,128+8*(i-1))!=fold_type(t) or previous_label(s,i,v)!=0:
                return 0
        i=i+1
    return 1
def no_result(op:u64)->u64:
    if op==43 or op==49 or op==53:
        return 1
    return 0
def opcode_kind(op:u64,t:u64)->u64:
    if t==0:
        return 0
    if op==1:
        return 1
    if op==26:
        return 2
    if op==3:
        return 3
    if op==5:
        return 4
    if op==7:
        return 5
    return 0
def valid_original_attrs(s:readbuf,i:u64,op:u64)->u64:
    k=meta(s,i,1)
    t=meta(s,i,2)
    v=meta(s,i,3)
    if op==1:
        if k==2 and t==1 and row(s,i,6)==0 and row(s,i,1)==4 and row(s,i,4)==v:
            return 1
        return 0
    if op==26:
        if k==1 and t==3 and v==1 and row(s,i,6)==1:
            return 1
        return 0
    if op==50:
        if k==3 and t==3 and v>=1 and v<=125:
            return 1
        return 0
    if k==0 and t==0 and v==0:
        return 1
    return 0
def valid_result_row(s:readbuf,i:u64,nxt:u64,op:u64)->u64:
    first=row(s,i,2)
    count=row(s,i,3)
    tag=row(s,i,1)
    if no_result(op)!=0:
        if first==0 and count==0 and tag==0:
            return 1
        return 0
    if first!=nxt or count!=1 or first>h(s,7):
        return 0
    if typ(s,first)>5 or tag!=fold_type(typ(s,first)):
        return 0
    return 1
def valid_receipt_action(s:readbuf,i:u64)->u64:
    action=choice(s,i,0)
    value=choice(s,i,1)
    if action==0:
        if value==0:
            return 1
        return 0
    # Original structural guard: only foldable single integer outputs.
    # No duplicate action or nonidentity alias in this selected v1 domain.
    if action!=1 and action!=3:
        return 0
    if row(s,i,0)<1 or row(s,i,0)>5 or row(s,i,3)!=1 or row(s,i,1)==0:
        return 0
    if action==1:
        t=typ(s,row(s,i,2))
        if t==3 and value>4294967295:
            return 0
        if t==4 and value>255:
            return 0
    return 1
def valid_refs(s:readbuf,start:u64,n:u64,nxt:u64)->u64:
    j=0
    while j<n:
        slot=reference(s,start+j)
        if slot<1 or slot>=nxt:
            return 0
        j=j+1
    return 1
def valid_rows(s:readbuf)->u64:
    i=0
    nxt=f(s,1)+1
    start=0
    while i<h(s,6):
        op=meta(s,i,0)
        if valid_op(op)==0 or valid_result_row(s,i,nxt,op)==0 or valid_original_attrs(s,i,op)==0:
            return 0
        if row(s,i,0)!=opcode_kind(op,row(s,i,1)):
            return 0
        if op!=1 and row(s,i,4)!=0:
            return 0
        n=row(s,i,6)
        if n>16 or row(s,i,5)!=start or start+n>f(s,4)-f(s,5):
            return 0
        if valid_refs(s,start,n,nxt)==0 or valid_receipt_action(s,i)==0:
            return 0
        start=start+n
        nxt=nxt+row(s,i,3)
        i=i+1
    if nxt!=h(s,7)+1 or start!=f(s,4)-f(s,5):
        return 0
    return 1
def valid_terms(s:readbuf)->u64:
    return valid_refs(s,f(s,4)-f(s,5),f(s,5),h(s,7)+1)
def put(o:mutbuf,m:u64,p:u64,v:u64)->u64:
    if m!=0:
        store_word(o,p,v)
    return p+8
def typed_slot(s:readbuf,o:mutbuf,m:u64,p:u64,slot:u64)->u64:
    if slot==0:
        p=put(o,m,p,0)
        return put(o,m,p,0)
    p=put(o,m,p,label(s,slot))
    return put(o,m,p,typ(s,slot))
def emit_refs(s:readbuf,o:mutbuf,m:u64,p:u64,start:u64,n:u64)->u64:
    j=0
    while j<n:
        p=typed_slot(s,o,m,p,reference(s,start+j))
        j=j+1
    return p
def emit_row(s:readbuf,o:mutbuf,m:u64,p:u64,i:u64)->u64:
    action=choice(s,i,0)
    p=put(o,m,p,i+1)
    if action==1:
        p=put(o,m,p,1)
        p=typed_slot(s,o,m,p,row(s,i,2))
        p=put(o,m,p,0)
        p=put(o,m,p,2)
        p=put(o,m,p,1)
        return put(o,m,p,choice(s,i,1))
    p=put(o,m,p,meta(s,i,0))
    p=typed_slot(s,o,m,p,row(s,i,2))
    p=put(o,m,p,row(s,i,6))
    p=put(o,m,p,meta(s,i,1))
    p=put(o,m,p,meta(s,i,2))
    p=put(o,m,p,meta(s,i,3))
    return emit_refs(s,o,m,p,row(s,i,5),row(s,i,6))
def emitted(s:readbuf)->u64:
    count=0
    i=0
    while i<h(s,6):
        if choice(s,i,0)!=3:
            count=count+1
        i=i+1
    return count
def emit(s:readbuf,o:mutbuf,m:u64)->u64:
    p=put(o,m,0,OUT_MAGIC)
    p=put(o,m,p,1)
    p=put(o,m,p,h(s,2))
    p=put(o,m,p,h(s,3))
    p=put(o,m,p,h(s,6))
    p=put(o,m,p,emitted(s))
    p=put(o,m,p,f(s,5))
    p=put(o,m,p,0)
    i=0
    while i<h(s,6):
        if choice(s,i,0)!=3:
            p=emit_row(s,o,m,p,i)
        i=i+1
    return emit_refs(s,o,m,p,f(s,4)-f(s,5),f(s,5))
"""
SOURCE+='\ndef valid_op(op:u64)->u64:\n'
for name in CLOSED_OPS:SOURCE+=f'    if op=={OP_NAMES.index(name)+1}:\n        return 1\n'
SOURCE+='    return 0\n'
def generate(root,output):
 sys.path.insert(0,str(Path(root).resolve()))
 from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 nodes=ast.parse(SOURCE.replace('IN_MAGIC',str(MAGIC)).replace('OUT_MAGIC',str(OUT)).replace('FOLD_MAGIC',str(FOLD))).body
 names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sigs,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_fold_materialization','functions':fs}))
 mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions'])
 raw=render_assembly(doc).encode();core=assemble_program(raw);Path(output).write_bytes(raw)
 return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'maximum_block_arity':mx,'functions':len(fs),'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
