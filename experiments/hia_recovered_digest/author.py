"""HIA authoring shorthand. These declarations are transformed to verified Core, never run as Python."""
import ast

PROGRAM='''
def batch(source:readbuf,previous:readbuf,work:mutbuf,out:mutbuf) -> u32:
    total=length(source)
    remain=length(previous)-16
    count=remain//40
    if count*40!=remain:
        return 84
    position=load_word(previous,0)
    start=load_word(previous,8)
    if start>=count or (start&31)!=0:
        return 85
    stop=choose(start+32<count,start+32,count)
    i=0
    cursor=0
    while i<count:
        if cursor>total or total-cursor<16:
            return 86
        ordinal=load_word(source,cursor)
        n=load_word(source,cursor+8)
        if ordinal!=i or n>total-cursor-16:
            return 87
        slot=16+40*i
        if i<start:
            if load_word(previous,slot)!=i:
                return 88
        else:
            if i==start and position!=cursor:
                return 89
            if load_word(previous,slot)!=0 or load_word(previous,slot+8)!=0 or load_word(previous,slot+16)!=0 or load_word(previous,slot+24)!=0 or load_word(previous,slot+32)!=0:
                return 90
        cursor=cursor+16+n
        i=i+1
    if cursor!=total:
        return 91
    i=start
    while i<stop:
        n=load_word(source,position+8)
        slot=16+40*i
        code=hash_item(source,position+16,n,work,out,slot+8)
        if code!=0:
            return code
        store_word(out,slot,i)
        position=position+16+n
        i=i+1
    store_word(out,0,position)
    store_word(out,8,stop)
    return choose(stop==count,0,1)
'''

def build():
    from tools.generate_hia_selfhost import Builder,total_scalar_functions
    from hepta.hia_agent_assembly import _render_assembly_document
    nodes=ast.parse(PROGRAM).body
    sigs={"hash_item":(["readbuf","u64","u64","mutbuf","mutbuf","u64"],"u32")}
    sigs.update({n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes})
    names={k:k for k in sigs}
    total=total_scalar_functions(nodes)
    n,=nodes
    class Author(Builder):
        def expr(self,e):
            if isinstance(e,ast.BinOp) and isinstance(e.op,ast.FloorDiv):
                return self.op("int.div.checked",[self.expr(e.left),self.expr(e.right)],"u64")
            value=super().expr(e)
            if isinstance(e,ast.Call) and e.func.id=="hash_item":
                return self.cast(value,"u64")
            return value
    b=Author(n,names,sigs,total)
    b.statements(n.body)
    fn=dict(name=n.name,params=[b.param(x) for x in b.params],returns=[b.returns],
            effects=["alloc","read","write","trap"],entry="b0",blocks=b.blocks)
    doc=dict(schema="hepta.hia.program.v9",module="digest_batches",functions=[fn])
    return _render_assembly_document(doc).encode().split(b"\n",1)[1]
