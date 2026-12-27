"""Compile-time shorthand only. No document bytes enter the authoring code."""
import ast

BODY=r'''
def extract(s:readbuf,h:mutbuf,w:mutbuf) -> u32:
    if length(s)<192 or length(s)>4194368 or length(w)!=131072 or length(h)!=131072:
        return 1
    end=length(s)-64
    n=load_word(h,0)
    pos=load_word(h,16)
    if n==0:
        if lit(s,0,'{"functions":[')==0:
            return 2
        check=end
        while check<end+64:
            if load_word(s,check)!=0:
                return 2
            check=check+8
        fill_range(h,0,131072,0)
        fill_range(w,0,131072,0)
        store_word(h,24,end)
        pos=14
    if n>=320 or pos<14 or pos>=end or load_word(h,24)!=end or load_word(w,0)!=0:
        return 3
    bound=pos+98304
    while pos<bound:
        if n>=320 or lit(s,pos,'{"blocks":[')==0:
            return 4
        row=128+192*n
        store_word(h,row,pos)
        store_word(h,row+24,load_word(h,8))
        pos=pos+11
        blocks=0
        running=1
        while running==1:
            if blocks>=4096 or pos>=end:
                return 5
            code=block(s,h,w,row,pos)
            if code<64:
                return code
            pos=code
            blocks=blocks+1
            if byte(s,pos)==44:
                pos=pos+1
            else:
                running=0
        if byte(s,pos)!=93:
            return 6
        nextpos=declaration(s,h,w,row,pos+1,n)
        if nextpos<64:
            return nextpos
        pos=nextpos
        n=n+1
        store_word(h,0,n)
        if byte(s,pos)==93:
            if lit(s,pos,'],"module":')==0:
                return 7
            width=identifier(s,pos+11)
            tail=pos+13+width
            if width==0 or tail+size(',"schema":"hepta.hia.program.v9"}')!=end:
                return 7
            if lit(s,tail,',"schema":"hepta.hia.program.v9"}')==0:
                return 7
            store_word(h,16,pos)
            store_word(w,0,1)
            return 100
        if byte(s,pos)!=44:
            return 8
        pos=pos+1
    store_word(h,16,pos)
    return 101

def identifier(s:readbuf,p:u64) -> u64:
    if byte(s,p)!=34:
        return 0
    i=0
    while i<32:
        v=load_word(s,p+1+i)^2459565876494606882
        q=(v-72340172838076673)&(v^18446744073709551615)&9259542123273814144
        if q!=0:
            if (q&4294967295)==0:
                i=i+4
                q=q>>32
            if (q&65535)==0:
                i=i+2
                q=q>>16
            return i+choose((q&255)==0,1,0)
        i=i+8
    return 0

def entry(s:readbuf,w:mutbuf,base:u64,ptr:u64,n:u64,bind:u64) -> u64:
    # Tables are private and disjoint, low ten bits of mixed prefix give the bucket.
    shift=choose(n<8,(8-n)*8,0)
    prefix=load_word(s,ptr+1)<<shift
    ix=((prefix^n)*11400714819323198485)>>54
    count=0
    while count<1024:
        slot=base+ix*32
        oldptr=load_word(w,slot)
        if oldptr==0:
            if bind==0:
                return 0
            store_word(w,slot,ptr)
            store_word(w,slot+8,n)
            store_word(w,slot+16,prefix)
            store_word(w,slot+24,bind)
            return 1
        if load_word(w,slot+8)==n and load_word(w,slot+16)==prefix:
            k=8
            while k<n and byte(s,ptr+1+k)==byte(s,oldptr+1+k):
                k=k+1
            if k>=n:
                if bind!=0:
                    return 0
                return load_word(w,slot+24)
        ix=(ix+1)&1023
        count=count+1
    return 0

def typed(s:readbuf,w:mutbuf,p:u64,order:u64) -> u64:
    if lit(s,p,'{"name":')==0:
        return 0
    ptr=p+8
    width=identifier(s,ptr)
    q=ptr+width+2
    if width==0 or lit(s,q,',"type":')==0:
        return 0
    kind=typename(s,q+8)
    end=q+8+(kind>>8)
    t=kind&255
    if t==0 or byte(s,end)!=125:
        return 0
    if order!=65535:
        if entry(s,w,49152,ptr,width,(order<<8)|t)==0:
            return 0
    return (t<<32)|(end+1)

def arguments(s:readbuf,w:mutbuf,off:u64,slot:u64) -> u64:
    count=0
    pos=off
    if byte(s,pos)!=93:
        running=1
        while running==1:
            width=identifier(s,pos)
            if width==0 or count>=64:
                return 0
            if slot!=0 and count<14:
                store_word(w,slot+8*count,pos|(width<<32))
            pos=pos+width+2
            count=count+1
            if byte(s,pos)==44:
                pos=pos+1
            else:
                running=0
    if byte(s,pos)!=93:
        return 0
    return (pos+1)|(count<<32)

def block(s:readbuf,h:mutbuf,w:mutbuf,row:u64,off:u64) -> u64:
    if lit(s,off,'{"id":')==0:
        return 9
    width=identifier(s,off+6)
    pos=off+8+width
    if width==0 or lit(s,pos,',"ops":[')==0:
        return 9
    fill_range(w,49152,32768,0)
    first=load_word(h,8)
    pos=pos+8
    order=0
    if byte(s,pos)!=93:
        running=1
        while running==1:
            if order>=512 or load_word(h,8)-first>=256:
                return 10
            order=order+1
            nextpos=operation(s,h,w,row,pos,first,order)
            if nextpos<64:
                return nextpos
            pos=nextpos
            if byte(s,pos)==44:
                pos=pos+1
            else:
                running=0
    if lit(s,pos,'],"params":[')==0:
        return 11
    pos=pos+12
    count=0
    if byte(s,pos)!=93:
        running=1
        while running==1:
            part=typed(s,w,pos,0)
            if part==0 or count>=128:
                return 12
            pos=part&4294967295
            count=count+1
            if byte(s,pos)==44:
                pos=pos+1
            else:
                running=0
    if lit(s,pos,'],"term":')==0:
        return 13
    term=terminal(s,w,pos+9)
    if term==0:
        return 14
    newpos=term&4294967295
    if byte(s,newpos)!=125:
        return 14
    cost=4+3*count+(term>>32)
    store_word(h,row+16,load_word(h,row+16)+cost)
    if resolve(s,h,w,first)!=1:
        return 15
    return newpos+1

def operation(s:readbuf,h:mutbuf,w:mutbuf,row:u64,off:u64,first:u64,order:u64) -> u64:
    if lit(s,off,'{"args":[')==0:
        return 16
    call=load_word(h,8)
    slot=81920+128*(call-first)
    args=arguments(s,w,off+9,slot)
    pos=args&4294967295
    argc=args>>32
    if args==0 or lit(s,pos,',"attrs":{')==0:
        return 17
    pos=pos+10
    mode=0
    name=0
    if byte(s,pos)!=125:
        if lit(s,pos,'"value":')==1:
            mode=1
            pos=literal(s,pos+8)
            if pos==0:
                return 18
        else:
            if lit(s,pos,'"function":')==1:
                mode=2
                ptr=pos+11
                width=identifier(s,ptr)
                if width==0:
                    return 19
                name=ptr|(width<<32)
                pos=ptr+width+2
            else:
                if lit(s,pos,'"mode":"wrap"')==1:
                    mode=3
                    pos=pos+13
                else:
                    if lit(s,pos,'"mode":"checked"')==0:
                        return 18
                    mode=4
                    pos=pos+16
    if lit(s,pos,'},"op":')==0:
        return 20
    tag=opcode(s,pos+7)
    if tag==0 or ((tag>>8)&15)!=choose(mode==4,3,mode):
        return 21
    pos=pos+7+(tag>>16)
    if lit(s,pos,',"out":[')==0:
        return 22
    pos=pos+8
    typ=0
    if byte(s,pos)!=93:
        part=typed(s,w,pos,order)
        if part==0:
            return 23
        typ=part>>32
        pos=part&4294967295
    if lit(s,pos,']}')==0:
        return 24
    effect=(tag&15)|choose(mode==4,8,0)
    store_word(h,row+56,load_word(h,row+56)|effect)
    cost=5+argc+choose(mode==0,0,1)+choose(typ==0,0,3)
    store_word(h,row+16,load_word(h,row+16)+cost)
    if mode==2:
        if call>=4096 or argc>14 or typ==0 or typ>5:
            return 25
        store_word(h,65536+16*call,name)
        store_word(h,65544+16*call,argc|(typ<<4))
        store_word(w,slot+112,order)
        store_word(h,8,call+1)
    return pos+2

def literal(s:readbuf,off:u64) -> u64:
    if lit(s,off,'true')==1:
        return off+4
    if lit(s,off,'false')==1:
        return off+5
    if byte(s,off)==48:
        return off+1
    i=off
    while i<off+20 and byte(s,i)>=48 and byte(s,i)<=57:
        i=i+1
    return choose(i==off,0,i)

def resolve(s:readbuf,h:mutbuf,w:mutbuf,first:u64) -> u64:
    j=first
    last=load_word(h,8)
    while j<last:
        slot=81920+128*(j-first)
        order=load_word(w,slot+112)
        sig=load_word(h,65544+16*j)
        n=sig&15
        i=0
        while i<n:
            id=load_word(w,slot+i*8)
            role=entry(s,w,49152,id&4294967295,id>>32,0)
            typ=role&255
            if typ==0 or typ>7 or (role>>8)>=order:
                return 0
            sig=sig|(typ<<(8+4*i))
            i=i+1
        store_word(h,65544+16*j,sig)
        j=j+1
    return 1

def jump(s:readbuf,w:mutbuf,off:u64,plain:u64) -> u64:
    if lit(s,off,'{"args":[')==0:
        return 0
    args=arguments(s,w,off+9,0)
    if args==0:
        return 0
    pos=args&4294967295
    if plain!=0:
        if lit(s,pos,',"op":"jump"')==0:
            return 0
        pos=pos+12
    if lit(s,pos,',"target":')==0:
        return 0
    n=identifier(s,pos+10)
    if n==0 or byte(s,pos+n+12)!=125:
        return 0
    return (pos+n+13)|(args&18446744069414584320)

def terminal(s:readbuf,w:mutbuf,off:u64) -> u64:
    if lit(s,off,'{"op":"ret","values":[')==1:
        arg=arguments(s,w,off+22,0)
        pos=arg&4294967295
        if (arg>>32)!=1 or byte(s,pos)!=125:
            return 0
        return (pos+1)|(4<<32)
    if lit(s,off,'{"cond":')==1:
        n=identifier(s,off+8)
        pos=off+10+n
        if n==0 or lit(s,pos,',"else":')==0:
            return 0
        other=jump(s,w,pos+8,0)
        pos=other&4294967295
        if other==0 or lit(s,pos,',"op":"branch","then":')==0:
            return 0
        branch=jump(s,w,pos+22,0)
        pos=branch&4294967295
        if branch==0 or byte(s,pos)!=125:
            return 0
        return (pos+1)|((9+(other>>32)+(branch>>32))<<32)
    edge=jump(s,w,off,1)
    if edge==0:
        return 0
    return (edge&4294967295)|((4+(edge>>32))<<32)

def declaration(s:readbuf,h:mutbuf,w:mutbuf,row:u64,tail:u64,i:u64) -> u64:
    if lit(s,tail,',"effects":[')==0:
        return 26
    pos=tail+12
    mask=0
    count=0
    running=1
    while running==1:
        tag=effectname(s,pos)
        bit=tag&255
        if bit==0 or bit<=mask:
            return 27
        count=count+1
        mask=mask|bit
        pos=pos+(tag>>8)
        if byte(s,pos)==44:
            pos=pos+1
        else:
            running=0
    if mask<8 or (load_word(h,row+56)&mask)!=load_word(h,row+56):
        return 28
    if lit(s,pos,'],"entry":')==0:
        return 29
    ptr=pos+10
    ent=identifier(s,ptr)
    pos=ptr+ent+2
    if ent==0 or lit(s,pos,',"name":')==0:
        return 29
    name=pos+8
    width=identifier(s,name)
    if width==0 or entry(s,w,16384,name,width,i+1)==0:
        return 30
    store_word(w,128+16*i,name)
    store_word(w,136+16*i,width)
    pos=name+width+2
    if lit(s,pos,',"params":[')==0:
        return 31
    par=pos+10
    pos=par+1
    argc=0
    sig=0
    if byte(s,pos)!=93:
        running=1
        while running==1:
            item=typed(s,w,pos,65535)
            if item==0 or argc>=14 or (item>>32)>7:
                return 32
            sig=sig|((item>>32)<<(8+4*argc))
            argc=argc+1
            pos=item&4294967295
            if byte(s,pos)==44:
                pos=pos+1
            else:
                running=0
    limit=pos+1
    if lit(s,pos,'],"returns":[')==0:
        return 33
    ret=typename(s,pos+13)
    ty=ret&255
    pos=pos+13+(ret>>8)
    if ty==0 or ty>5 or lit(s,pos,']}')==0:
        return 34
    end=pos+2
    store_word(h,row+8,end-load_word(h,row))
    store_word(h,row+16,load_word(h,row+16)+8+count+argc*3)
    store_word(h,row+32,load_word(h,8)-load_word(h,row+24))
    store_word(h,row+40,sig|argc|(ty<<4))
    store_word(h,row+48,mask)
    store_word(h,row+72,tail)
    store_word(h,row+80,ptr)
    store_word(h,row+88,ent+2)
    store_word(h,row+96,par)
    store_word(h,row+104,limit-par)
    return end

def finalize(s:readbuf,h:mutbuf,w:mutbuf) -> u32:
    if length(h)!=131072 or length(w)!=131072 or length(s)<192 or load_word(w,0)!=1:
        return 35
    n=load_word(h,0)
    m=load_word(h,8)
    if n<2 or n>320 or m>4096 or load_word(h,24)+64!=length(s):
        return 35
    j=0
    while j<m:
        ref=load_word(h,65536+j*16)
        target=entry(s,w,16384,ref&4294967295,ref>>32,0)
        if target==0 or target>n:
            return 36
        store_word(h,65536+j*16,target-1)
        if load_word(h,65544+j*16)!=load_word(h,168+(target-1)*192):
            return 37
        j=j+1
    i=0
    while i<n:
        start=load_word(h,152+192*i)
        end=start+load_word(h,160+192*i)
        eff=load_word(h,176+192*i)
        k=start
        while k<end:
            callee=load_word(h,65536+16*k)
            other=load_word(h,176+192*callee)
            if (eff&other)!=other:
                return 38
            k=k+1
        i=i+1
    # Insertion sort source indices using full names, not lookup keys.
    i=0
    while i<n:
        j=i
        running=1
        while j>0 and running!=0:
            prev=load_word(w,8192+(j-1)*8)
            if before(s,w,i,prev)==1:
                store_word(w,8192+j*8,prev)
                j=j-1
            else:
                running=0
        store_word(w,8192+j*8,i)
        i=i+1
    i=0
    while i<n:
        name=load_word(w,8192+i*8)
        store_word(h,192+192*name,i)
        i=i+1
    store_word(w,0,2)
    return 0

def before(s:readbuf,w:mutbuf,left:u64,right:u64) -> u64:
    x=load_word(w,128+16*left)
    y=load_word(w,128+16*right)
    n=load_word(w,136+16*left)
    m=load_word(w,136+16*right)
    k=1
    while k<=n and k<=m:
        a=byte(s,x+k)
        b=byte(s,y+k)
        if a!=b:
            return choose(a<b,1,0)
        k=k+1
    return choose(n<m,1,0)
'''

TYPES={"u64":4,"readbuf":6,"usize":5,"bool":1,"u32":3,"mutbuf":7,"u8":2,"buffer":8}
EFFECTS={"read":2,"trap":8,"write":4,"alloc":1}
OPS={"const":256,"call":512,"int.add.wrap":0,"compare.eq":0,"int.cast":768,
     "compare.ne":0,"int.mul.wrap":0,"compare.lt":0,"buffer.load":10,
     "bool.and":0,"select":0,"bool.or":0,"compare.gt":0,"compare.ge":0,
     "int.sub.wrap":0,"buffer.store.u64.le":12,"bit.or":0,"buffer.len":0,
     "buffer.load.u64.le":10,"bit.and":0,"compare.le":0,"buffer.store":12,
     "int.shl.checked":8,"int.shr.checked":8,"loan.end":0,"owner.drop":1,
     "buffer.new":9,"borrow.mut":0,"buffer.copy_range":14,"borrow.read":0,
     "buffer.fill_range":12,"bit.xor":0,"int.div.checked":8,"int.rem.checked":8}


def dispatch(name,table,shift):
    lines=[f"def {name}(s:readbuf,p:u64) -> u64:"]
    for key,symbol in table.items():
        value='"'+key+'"'
        lines.extend([f"    if lit(s,p,{value!r})==1:",f"        return {symbol+(len(value)<<shift)}"])
    return "\n".join(lines+["    return 0",""])


def build():
    from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
    from hepta.hia_agent_assembly import _render_assembly_document
    class Raw(Builder):
        def expr(self,node):
            if isinstance(node,ast.Call) and node.func.id=="size":
                return self.c(len(node.args[0].value))
            if isinstance(node,ast.Call) and node.func.id=="lit":
                src,pos,text=node.args
                buf=self.expr(src)
                at=self.expr(pos)
                octets=text.value.encode("ascii")
                ok=None
                for i in range(0,len(octets),8):
                    word=octets[i:i+8]
                    off=at if i==0 else self.op('int.add.wrap',[at,self.c(i)],'u64')
                    got=self.op('buffer.load.u64.le',[buf,self.cast(off,"usize")],"u64")
                    if len(word)<8:
                        got=self.op('bit.and',[got,self.c((1<<(len(word)*8))-1)],'u64')
                    eq=self.op('compare.eq',[got,self.c(int.from_bytes(word,"little"))],"bool")
                    ok=eq if ok is None else self.op("bool.and",[ok,eq],"bool")
                return self.op("select",[ok,self.c(1),self.c(0)],"u64")
            return super().expr(node)
    logic=BODY+dispatch("typename",TYPES,8)+dispatch("effectname",EFFECTS,8)+dispatch("opcode",OPS,16)
    nodes=ast.parse(logic).body
    names={n.name:n.name for n in nodes}
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes)
    helpers=[]
    for n in nodes:
        b=Raw(n,names,sigs,total)
        b.statements(n.body)
        helpers.append(dict(name=n.name,params=[b.param(x) for x in b.params],
                   returns=[b.returns],effects=["read","write","trap"],entry="b0",blocks=b.blocks))
    doc=dict(schema="hepta.hia.program.v9",module="source_facts",functions=helpers)
    return _render_assembly_document(compact_authoring_cfg(doc)).encode()
