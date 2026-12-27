"""Use Hepta's existing HIA authoring builder. This generator never sees a submitted program."""
import ast

SOURCE=r'''
def joined(a:readbuf,b:readbuf,d:readbuf,o:mutbuf,w:mutbuf,m:u64,q:u64,l:u64,s:u64) -> u32:
    # m,q,l,s are validated module, alias, provider and symbol widths.
    store_word(w,0,0)
    store_word(w,8,0)
    store_word(w,16,0)
    store_word(w,24,m+7)
    store_word(w,32,q)
    store_word(w,40,0)
    if matches(a,33+m,length(a),'exports(entry)\n')==0:
        return 30
    if equal(d,0,m,m+8+q,m+8+q+l)==1 or equal(d,m+1,m+6,m+7,m+7+q)==1:
        return 33
    emit(o,w,'{"schema":"hepta.hia.program.v8","module":"core_workspace","exports":["entry"],"functions":[{"name":"entry","params":[')
    first=definition(a,d,o,w,48+m,0,0)
    if first!=0:
        return first
    if load_word(w,40)==0:
        return 33
    emit(o,w,',{"name":"f1","params":[')
    second=definition(b,d,o,w,33+l,m+q+l+9,s)
    if second!=0:
        return second
    emit(o,w,']}')
    if load_word(w,8)!=0:
        return 34
    return 0

def definition(t:readbuf,d:readbuf,o:mutbuf,w:mutbuf,at:u64,ref:u64,width:u64) -> u64:
    end=length(t)
    if matches(t,at,end,'fn ')==0:
        return 31
    ident=at+3
    stop=name_end(t,ident,end)
    if stop==ident or stop==end or byte(t,stop)!=40:
        return 31
    if width==0:
        if stop-ident!=5 or matches(t,ident,end,'entry')==0:
            return 33
    else:
        if stop-ident!=width:
            return 33
        if equal_bytes(t,ident,d,ref,width)==False:
            return 33
    left=stop+1
    right=parens(t,stop,end,1)
    if right>=end:
        return 31
    if matches(t,right,end,') -> (u64) effects() entry(b0)\nblock b0(')==0:
        return 31
    block=right+40
    pos=block+(right-left)
    if matches(t,pos,end,')\n')==0:
        return 31
    if equal(t,left,right,block,pos)==0:
        return 31
    if values(t,o,w,left,right,1)==0:
        return 31
    emit(o,w,'],"returns":["u64"],"effects":[],"entry":"b0","blocks":[{"id":"b0","params":[')
    if values(t,o,w,block,pos,1)==0:
        return 31
    emit(o,w,'],"ops":[')
    return body(t,d,o,w,pos+2,width)

def values(t:readbuf,o:mutbuf,w:mutbuf,i:u64,end:u64,typed:u64) -> u64:
    start=i
    while i<end:
        stop=name_end(t,i,end)
        if stop==i:
            return 0
        if start!=i:
            emit(o,w,',')
        if typed==1:
            if matches(t,stop,end,':u64')==0 and matches(t,stop,end,':u32')==0:
                return 0
            emit(o,w,'{"name":"')
            copy(t,o,w,i,stop)
            emit(o,w,'","type":"')
            copy(t,o,w,stop+1,stop+4)
            emit(o,w,'"}')
            stop=stop+4
        else:
            emit(o,w,'"')
            copy(t,o,w,i,stop)
            emit(o,w,'"')
        if stop==end:
            return 1
        if byte(t,stop)!=44 or stop+1==end:
            return 0
        i=stop+1
    return 1

def body(t:readbuf,d:readbuf,o:mutbuf,w:mutbuf,first:u64,width:u64) -> u64:
    end=length(t)
    i=first
    while i<end:
        if matches(t,i,end,'ret(')==1:
            stop=name_end(t,i+4,end)
            if stop==i+4 or stop+6!=end or matches(t,stop,end,')\nend\n')==0:
                return 31
            emit(o,w,'],"term":{"op":"ret","values":["')
            copy(t,o,w,i+4,stop)
            emit(o,w,'"]}}]}')
            return 0
        at=name_end(t,i,end)
        if at==i or matches(t,at,end,':u64 = ')==0:
            return 31
        if i!=first:
            emit(o,w,',')
        emit(o,w,'{"out":[{"name":"')
        copy(t,o,w,i,at)
        emit(o,w,'","type":"u64"}],"op":"')
        next=operation(t,d,o,w,at+7,width)
        if next==0:
            return 31
        if next==1:
            return 33
        if next<=i:
            return 31
        i=next
    return 31

def operation(t:readbuf,d:readbuf,o:mutbuf,w:mutbuf,start:u64,width:u64) -> u64:
    end=length(t)
    if matches(t,start,end,'const() {"value":')==1:
        val=start+17
        stop=val
        while stop<end and byte(t,stop)>=48 and byte(t,stop)<=57:
            stop=stop+1
        if stop==val or stop-val>20 or matches(t,stop,end,'}\n')==0:
            return 0
        if byte(t,val)==48 and stop!=val+1:
            return 0
        emit(o,w,'const","args":[],"attrs":{"value":')
        copy(t,o,w,val,stop)
        emit(o,w,'}}')
        return stop+2
    call=matches(t,start,end,'call(')
    if call==0:
        if matches(t,start,end,'int.add.wrap(')==0 and matches(t,start,end,'int.sub.wrap(')==0 and matches(t,start,end,'int.mul.wrap(')==0:
            return 0
    begin=start+choose(call==1,4,12)
    close=parens(t,begin,end,0)
    if close>=end:
        return 0
    copy(t,o,w,start,begin)
    emit(o,w,'","args":[')
    if values(t,o,w,begin+1,close,0)==0:
        return 0
    if call==0:
        if matches(t,close,end,')\n')==0:
            return 0
        emit(o,w,'],"attrs":{}}')
        return close+2
    if matches(t,close,end,') {"function":"')==0:
        return 0
    alias=close+15
    last=name_end(t,alias,end)
    if matches(t,last,end,'"}\n')==0:
        return 0
    n=load_word(w,32)
    if width!=0 or last-alias!=n or load_word(w,40)>=2:
        return 1
    if equal_bytes(t,alias,d,load_word(w,24),n)==False:
        return 1
    store_word(w,40,load_word(w,40)+1)
    emit(o,w,'],"attrs":{"function":"f1"}}')
    return last+3
'''


def expanded():
    def chunks(s):
        return [s[i:i+24].encode("ascii") for i in range(0,len(s),24)]
    def literals(raw):
        return [ast.Constant(n) for n in [len(raw),*(int.from_bytes(raw[j:j+8],"little") for j in (0,8,16))]]
    class Expand(ast.NodeTransformer):
        def visit_Expr(self,node):
            v=node.value
            if isinstance(v,ast.Call) and v.func.id=="emit":
                return [ast.Expr(ast.Call(v.func,v.args[:-1]+literals(raw),[]))
                        for raw in chunks(v.args[-1].value)]
            return self.generic_visit(node)
        def visit_Call(self,node):
            if node.func.id!="matches":
                return self.generic_visit(node)
            a,p,end,s=node.args
            items=[ast.Call(node.func,[a,ast.BinOp(p,ast.Add(),ast.Constant(k*24)),end]+literals(raw),[])
                   for k,raw in enumerate(chunks(s.value))]
            value=items[0]
            for test in items[1:]:
                value=ast.BinOp(value,ast.BitAnd(),test)
            return value
    return Expand().visit(ast.parse(SOURCE)).body


def helper_functions(deps):
    from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
    from tools.generate_hia_assembly_v2_frontend import source_program
    upstream=ast.parse(source_program()).body
    names={fn.name:"v2_f"+str(i) for i,fn in enumerate(upstream)}
    names["equal_bytes"]="equal_bytes"
    signatures={k:([p["type"] for p in deps[v]["params"]],deps[v]["returns"][0]) for k,v in names.items()}
    nodes=expanded()
    for node in nodes:
        names[node.name]="joint_"+node.name
        signatures[node.name]=([a.annotation.id for a in node.args.args],node.returns.id)
    total=total_scalar_functions(nodes)
    helpers=[]
    for node in nodes:
        b=Builder(node,names,signatures,total)
        b.statements(node.body)
        helpers.append(dict(name=names[node.name],params=[b.param(x) for x in b.params],
                        returns=[b.returns],effects=["read","write","trap"],entry="b0",blocks=b.blocks))
    full=dict(schema="hepta.hia.program.v9",module="joint_materializer",functions=helpers+list(deps.values()))
    return compact_authoring_cfg(full)["functions"][:len(helpers)]
