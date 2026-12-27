"""HIA authoring shorthand for an exact, bounded next slice. No Python implementation of the service."""
import ast
PROGRAM='''
def batch(source:readbuf,previous:readbuf,work:mutbuf,out:mutbuf) -> u32:
    size=length(source)
    begin=load_word(previous,0)
    first=load_word(previous,8)
    offset=load_word(previous,16)
    total=load_word(previous,24)
    count=load_word(previous,32)
    if total>4194304 or size>1048576 or size==0 or count==0 or count>620:
        return 84
    if first>=count or (first&31)!=0 or first*16>begin:
        return 85
    if (first==0 and begin!=0) or begin!=offset or begin>total or size>total-begin:
        return 86
    stop=choose(first+32<count,first+32,count)
    if length(previous)!=16+40*(stop-first):
        return 87
    nextpos=begin+size
    if (stop==count and nextpos!=total) or (stop<count and nextpos+16*(count-stop)>total):
        return 88
    j=40
    while j<length(previous):
        if load_word(previous,j)!=0:
            return 89
        j=j+8
    i=first
    pos=0
    while i<stop:
        if pos>size or size-pos<16:
            return 90
        tag=load_word(source,pos)
        amount=load_word(source,pos+8)
        if tag!=i or amount>size-pos-16:
            return 91
        pos=pos+16+amount
        i=i+1
    if pos!=size:
        return 92
    i=first
    pos=0
    while i<stop:
        amount=load_word(source,pos+8)
        slot=16+40*(i-first)
        code=hash_item(source,pos+16,amount,work,out,slot+8)
        if code!=0:
            return code
        store_word(out,slot,i)
        pos=pos+16+amount
        i=i+1
    store_word(out,0,nextpos)
    store_word(out,8,stop)
    return choose(stop==count,0,1)
'''
def build():
    from tools.generate_hia_selfhost import Builder,total_scalar_functions
    from hepta.hia_agent_assembly import _render_assembly_document
    class Typing(Builder):
        def expr(self,node):
            value=super().expr(node)
            if isinstance(node,ast.Call) and node.func.id=="hash_item":
                return self.cast(value,"u64")
            return value
    nodes=ast.parse(PROGRAM).body
    n,=nodes
    sigs={"hash_item":(["readbuf","u64","u64","mutbuf","mutbuf","u64"],"u32"),
          n.name:([a.annotation.id for a in n.args.args],n.returns.id)}
    builder=Typing(n,{k:k for k in sigs},sigs,total_scalar_functions(nodes))
    builder.statements(n.body)
    fn=dict(name=n.name,params=[builder.param(x) for x in builder.params],returns=[builder.returns],
            effects=["alloc","read","write","trap"],entry="b0",blocks=builder.blocks)
    doc=dict(schema="hepta.hia.program.v9",module="digest_batches",functions=[fn])
    return _render_assembly_document(doc).encode().split(b"\n",1)[1]
