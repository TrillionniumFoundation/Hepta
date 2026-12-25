"""Prospective pure numeric record relay for existing native memo decisions."""
from pathlib import Path
import ast,hashlib,json,argparse,sys
MAGIC=int.from_bytes(b'HIAOPR01','little');OUT=int.from_bytes(b'HIAOPO01','little')
MEMO=int.from_bytes(b'HIACCH01','little')
SOURCE=r'''
def materialize(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=400 or length(o)>1048576 or length(w)>1048576:
        return 4294967295
    if load_word(s,0)!=IN_MAGIC or load_word(s,8)!=1:
        return 4294967295
    nxt=load_word(s,16)
    hist=load_word(s,24)
    if nxt<1 or nxt>2048 or hist<1 or hist>2048:
        return 4294967295
    block=load_word(s,40)
    opcode=load_word(s,48)
    typ=load_word(s,56)
    n=load_word(s,64)
    if block<1 or block>256 or opcode<1 or opcode>54 or typ>16:
        return 4294967295
    if n>16 or load_word(s,72)>1:
        return 4294967294
    if load_word(s,104)!=0 or valid_args(s,n,nxt)==0 or valid_attrs(s)==0:
        return 4294967295
    # The upstream selected image owns the actual reuse decision. Only its
    # already-issued neutral receipt fields are relayed, never recomputed.
    if load_word(s,368)!=MEMO_MAGIC or load_word(s,392)!=hist:
        return 4294967295
    reuse=load_word(s,376)
    result=load_word(s,384)
    if reuse>1:
        return 4294967295
    emit=1
    if reuse==1:
        if typ==0 or result<1 or result>=nxt:
            return 4294967295
        emit=0
        opcode=0
        n=0
    elif typ==0:
        if result!=0:
            return 4294967295
    else:
        if result!=nxt:
            return 4294967295
    if length(o)<104+16*n:
        return 4294967294
    store_word(o,0,OUT_MAGIC)
    store_word(o,8,1)
    store_word(o,16,emit)
    store_word(o,24,block)
    store_word(o,32,hist)
    store_word(o,40,opcode)
    store_word(o,48,result)
    store_word(o,56,typ)
    store_word(o,64,n)
    if emit==0:
        clear_attr(o)
    else:
        emit_attr(s,o)
        emit_args(s,o,n)
    return 104+16*n

def valid_args(s:readbuf,n:u64,nxt:u64) -> u64:
    i=0
    while i<16:
        a=load_word(s,112+8*i)
        if i<n:
            slot=a>>8
            typ=a&255
            if slot<1 or slot>=nxt or typ<1 or typ>16:
                return 0
        elif a!=0:
            return 0
        i=i+1
    return 1

def valid_attrs(s:readbuf) -> u64:
    c=load_word(s,32)
    op=load_word(s,48)
    typ=load_word(s,56)
    n=load_word(s,64)
    attrs=load_word(s,72)
    ck=load_word(s,80)
    sign=load_word(s,88)
    val=load_word(s,96)
    if c>1:
        return 0
    if c==1:
        if op!=1 or n!=0 or attrs!=0 or sign!=0:
            return 0
        if ck==1:
            if typ!=1:
                return 0
        elif ck==2:
            if typ!=5 or val>1:
                return 0
        else:
            return 0
    else:
        if op==1 or ck!=0 or sign!=0 or val!=0:
            return 0
        if op==26 or op==50:
            if attrs!=1:
                return 0
        elif attrs!=0:
            return 0
    i=0
    while i<16:
        if i>=attrs*4 and load_word(s,240+8*i)!=0:
            return 0
        i=i+1
    if attrs==1:
        key=load_word(s,240)
        kind=load_word(s,248)
        neg=load_word(s,256)
        value=load_word(s,264)
        if kind!=3 or neg!=0:
            return 0
        if op==26:
            if key!=1 or value<1 or value>2:
                return 0
        elif op==50:
            if key!=3 or value<3 or value>2048:
                return 0
        else:
            return 0
    return 1

def clear_attr(o:mutbuf) -> u64:
    store_word(o,72,0)
    store_word(o,80,0)
    store_word(o,88,0)
    store_word(o,96,0)
    return 0

def emit_attr(s:readbuf,o:mutbuf) -> u64:
    if load_word(s,32)==1:
        store_word(o,72,2)
        store_word(o,80,load_word(s,80))
        store_word(o,88,load_word(s,88))
        store_word(o,96,load_word(s,96))
    elif load_word(s,72)==1:
        store_word(o,72,load_word(s,240))
        store_word(o,80,load_word(s,248))
        store_word(o,88,load_word(s,256))
        store_word(o,96,load_word(s,264))
    else:
        clear_attr(o)
    return 0

def emit_args(s:readbuf,o:mutbuf,n:u64) -> u64:
    i=0
    while i<n:
        a=load_word(s,112+8*i)
        store_word(o,104+16*i,a>>8)
        store_word(o,112+16*i,a&255)
        i=i+1
    return 0
'''
def generate(root):
 sys.path.insert(0,str(root.resolve()))
 from hepta.hia_agent_assembly import assemble_program,render_assembly
 from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
 nodes=ast.parse(SOURCE.replace('IN_MAGIC',str(MAGIC)).replace('OUT_MAGIC',str(OUT)).replace('MEMO_MAGIC',str(MEMO))).body
 names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
 sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sigs,total);b.statements(n.body)
  fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_memo_operation_record','functions':fs}))
 raw=render_assembly(doc).encode();assemble_program(raw)
 arity=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert arity<=16 and all(len(f['params'])<=16 for f in doc['functions'])
 return raw,{'source_sha256':hashlib.sha256(raw).hexdigest(),'maximum_block_arity':arity,'functions':names,
    'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raw,meta=generate(a.root);a.output.write_bytes(raw);print(json.dumps(meta,sort_keys=True))
