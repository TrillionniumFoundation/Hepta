"""Build-time HIA authoring only. Never executes the DSL or processes a donor."""
import ast

SOURCE=r'''
def plan(h:readbuf,a:readbuf,b:readbuf,w:mutbuf,o:mutbuf,t:mutbuf) -> u32:
    if length(h)!=196608 or load_word(h,0)!=3544429978475120968:
        return 2
    first=load_word(h,8)
    second=load_word(h,16)
    wrappers=load_word(h,24)
    if first==0 or first>192 or second==0 or second>192 or wrappers==0 or wrappers>64:
        return 3
    if load_word(h,32)!=5 or load_word(h,40)!=4192 or first+second+wrappers+5>384:
        return 3
    if length(w)!=32768:
        return 3
    private=first+second
    total=private+wrappers
    bad=scan(h,a,w,0,128,0,first,private,total)
    if bad!=0:
        return bad
    other=scan(h,b,w,1,16384,first,second,private,total)
    if other!=0:
        return other
    status=layout(h,w,o,t,private,total)
    if status!=0:
        return status
    return place(h,a,b,w,o,t,total)

def scan(h:readbuf,d:readbuf,w:mutbuf,page:u64,base:u64,initial:u64,count:u64,private:u64,total:u64) -> u64:
    extent=length(d)
    if extent<512 or extent>4194304:
        return 4
    defs=load_word(h,base)
    syms=load_word(h,base+8)
    rels=load_word(h,base+16)
    direct=load_word(h,base+24)
    if defs<count or defs>384 or direct<count or direct>defs or syms<defs+2 or syms>400 or rels>4096:
        return 4
    if load_word(d,0)!=282584257676671 or load_word(d,16)!=4299030529 or load_word(d,56)!=1407404952518656:
        return 5
    sh=load_word(d,40)
    if sh!=extent-448:
        return 5
    code=load_word(d,sh+96)
    if load_word(d,sh+88)!=64 or code==0 or code>sh-64:
        return 5
    ra=(64+code+7)&18446744073709551608
    sym=ra+rels*24
    if load_word(d,sh+152)!=ra or load_word(d,sh+160)!=rels*24 or load_word(d,sh+184)!=24:
        return 6
    if load_word(d,sh+216)!=sym or load_word(d,sh+224)!=syms*24 or load_word(d,sh+248)!=24:
        return 6
    if sym+syms*24>sh or load_word(d,sh+64)!=4294967297 or load_word(d,sh+128)!=17179869191 or load_word(d,sh+192)!=8589934610:
        return 6
    fill_range(w,28672,3200,0)
    i=0
    cursor=0
    r=0
    while i<defs:
        p=base+4096+i*24
        idx=load_word(h,p)
        role=load_word(h,p+8)
        nc=load_word(h,p+16)
        if idx<2 or idx>=2+defs or nc==0 or nc>rels-r:
            return 7
        if load_word(w,28672+idx*8)!=0:
            return 8
        store_word(w,28672+idx*8,1)
        target=load_word(h,base+64+8*idx)
        expected=choose(i<direct,66050,65554)
        s=sym+24*idx
        info=load_word(d,s)>>32
        start=load_word(d,s+8)
        width=load_word(d,s+16)
        if info!=expected or start!=cursor or width==0 or width>code-cursor:
            return 9
        if i<count:
            if role!=0 or target!=initial+i:
                return 10
        if i>=count and i<direct:
            if role!=2 or target>=private or (target>=initial and target<initial+count) or nc!=1:
                return 10
        if i>=direct:
            if (role!=1 and role!=3) or target<private or target>=total or nc!=1:
                return 10
        if role>=2:
            ignored=skip(h,d,base,syms,ra+r*24,65536+65536*page+16*r,start,width,role,total)
            if ignored!=0:
                return ignored
        if role<2:
            slot=128+target*64
            if load_word(w,slot)!=0:
                return 11
            store_word(w,slot,page+1)
            store_word(w,slot+8,start)
            store_word(w,slot+16,width)
            store_word(w,slot+24,ra+r*24)
            store_word(w,slot+32,nc)
            store_word(w,slot+56,65536+65536*page+16*r)
        cursor=cursor+width
        r=r+nc
        i=i+1
    if cursor!=code or r!=rels:
        return 12
    # The imported symbols must denote exactly authorized external IDs.
    while i+2<syms:
        external=load_word(h,base+64+8*(i+2))
        if external<total or external>=total+5 or (load_word(d,sym+24*(i+2))>>32)!=16:
            return 13
        i=i+1
    return 0

def skip(h:readbuf,d:readbuf,base:u64,syms:u64,p:u64,q:u64,start:u64,n:u64,role:u64,total:u64) -> u64:
    off=load_word(d,p)
    info=load_word(d,p+8)
    idx=info>>32
    if off<=start or off+4<off or off+4>start+n or idx<2 or idx>=syms:
        return 28
    if (info&4294967295)!=4 or load_word(d,p+16)!=18446744073709551612 or load_word(h,q)!=off:
        return 28
    target=load_word(h,q+8)
    if load_word(h,base+64+idx*8)!=target or (role==2 and target!=total) or (role==3 and target>=total):
        return 28
    if byte(d,63+off)!=232 or byte(d,64+off)!=0 or byte(d,65+off)!=0 or byte(d,66+off)!=0 or byte(d,67+off)!=0:
        return 28
    return 0

def layout(h:readbuf,w:mutbuf,o:mutbuf,t:mutbuf,private:u64,total:u64) -> u64:
    n=0
    r=0
    i=0
    while i<total:
        slot=128+64*i
        if load_word(w,slot)==0:
            return 14
        store_word(w,slot+40,n)
        n=n+load_word(w,slot+16)
        r=r+load_word(w,slot+32)
        i=i+1
    if n!=length(t) or r>8192:
        return 15
    ra=(64+n+7)&18446744073709551608
    sym=ra+24*r
    strings=sym+(total+7)*24
    if strings>=length(o):
        return 16
    store_word(w,0,ra)
    store_word(w,8,r)
    store_word(o,sym+24,65539<<32)
    offset=1
    i=0
    local=2
    public=2+private
    ext=2+total
    while i<total+5:
        p=32768+80*i
        id=load_word(h,p)
        width=load_word(h,p+8)
        address=load_word(h,p+16)
        if id>=total+5 or width==0 or width>55:
            return 17
        if i!=0 and earlier(h,p-56,load_word(h,p-72),p+24,width)!=1:
            return 17
        slot=128+64*id
        if load_word(w,slot+48)!=0:
            return 18
        ordinal=ext
        flags=16
        if id<private:
            ordinal=local
            flags=66050
            local=local+1
        if id>=private and id<total:
            ordinal=public
            flags=65554
            public=public+1
        if id>=total:
            ext=ext+1
            if address<4112 or address>=4192 or (address&15)!=0:
                return 19
            if load_word(w,25600+address-4096)!=0:
                return 19
            store_word(w,25600+address-4096,1)
            store_word(w,slot+40,address)
        if id<total and address!=0:
            return 19
        if strings+offset+width>=length(o):
            return 16
        blit(o,h,strings+offset,p+24,width)
        store_word(w,slot+48,ordinal)
        dest=sym+24*ordinal
        store_word(o,dest,offset|(flags<<32))
        if id<total:
            store_word(o,dest+8,load_word(w,slot+40))
            store_word(o,dest+16,load_word(w,slot+16))
        offset=offset+width+1
        i=i+1
    if local!=2+private or public!=2+total or ext!=2+total+5:
        return 18
    hdr=(strings+offset+60+7)&18446744073709551608
    if hdr+448!=length(o):
        return 16
    return header(o,hdr,n,ra,sym,strings,offset,private)

def earlier(h:readbuf,p:u64,n:u64,q:u64,m:u64) -> u64:
    i=0
    while i<n and i<m:
        a=byte(h,p+i)
        b=byte(h,q+i)
        if a!=b:
            return choose(a<b,1,0)
        i=i+1
    return choose(n<m,1,0)

def header(o:mutbuf,sh:u64,n:u64,ra:u64,sym:u64,strings:u64,extent:u64,private:u64) -> u64:
    store_word(o,0,282584257676671)
    store_word(o,16,4299030529)
    store_word(o,40,sh)
    store_word(o,48,274877906944)
    store_word(o,56,1407404952518656)
    names=strings+extent
    store_word(o,names,3314777386191695360)
    store_word(o,names+8,8675467999750940018)
    store_word(o,names+16,7022358087368310900)
    store_word(o,names+24,7022363563451613282)
    store_word(o,names+32,8247343710068408418)
    store_word(o,names+40,8390045774668521844)
    store_word(o,names+48,8391100375130123877)
    store_word(o,names+56,7037793)
    section(o,sh+64,4294967297,6,64,n,0,16,0)
    section(o,sh+128,17179869191,0,ra,sym-ra,4294967299,8,24)
    section(o,sh+192,8589934610,0,sym,strings-sym,4|((private+2)<<32),8,24)
    section(o,sh+256,12884901914,0,strings,extent,0,1,0)
    section(o,sh+320,12884901922,0,names,60,0,1,0)
    section(o,sh+384,4294967340,0,names+60,0,0,1,0)
    return 0

def section(o:mutbuf,p:u64,kind:u64,flags:u64,at:u64,n:u64,links:u64,alignment:u64,entry:u64) -> u64:
    store_word(o,p,kind)
    store_word(o,p+8,flags)
    store_word(o,p+24,at)
    store_word(o,p+32,n)
    store_word(o,p+40,links)
    store_word(o,p+48,alignment)
    store_word(o,p+56,entry)
    return 0

def place(h:readbuf,a:readbuf,b:readbuf,w:mutbuf,o:mutbuf,t:mutbuf,total:u64) -> u64:
    i=0
    at=load_word(w,0)
    while i<total:
        slot=128+i*64
        page=load_word(w,slot)
        code=0
        if page==1:
            code=relocate(h,a,w,o,t,128,total,slot,at)
        if page==2:
            code=relocate(h,b,w,o,t,16384,total,slot,at)
        if code!=0:
            return code
        at=at+24*load_word(w,slot+32)
        i=i+1
    if at!=load_word(w,0)+24*load_word(w,8):
        return 20
    return 0

def relocate(h:readbuf,d:readbuf,w:mutbuf,o:mutbuf,t:mutbuf,base:u64,total:u64,slot:u64,at:u64) -> u64:
    start=load_word(w,slot+8)
    width=load_word(w,slot+16)
    source=load_word(w,slot+24)
    count=load_word(w,slot+32)
    final=load_word(w,slot+40)
    authorized=load_word(w,slot+56)
    symbols=load_word(h,base+8)
    # Exact immutable copies. Only the independent linked mirror is patched.
    blit(o,d,64+final,64+start,width)
    blit(t,d,final,64+start,width)
    previous=start
    i=0
    while i<count:
        p=source+24*i
        off=load_word(d,p)
        info=load_word(d,p+8)
        addend=load_word(d,p+16)
        target=info>>32
        if off<=previous or off+4<off or off+4>start+width:
            return 21
        if target<2 or target>=symbols or (info&4294967295)!=4 or addend!=18446744073709551612:
            return 22
        if byte(d,63+off)!=232 or byte(d,64+off)!=0 or byte(d,65+off)!=0 or byte(d,66+off)!=0 or byte(d,67+off)!=0:
            return 23
        id=load_word(h,base+64+target*8)
        if id>=total+5 or load_word(h,authorized+i*16)!=off or load_word(h,authorized+i*16+8)!=id:
            return 24
        dest=128+64*id
        new=final+off-start
        sym=load_word(w,dest+48)
        if sym<2 or sym>=total+7:
            return 25
        store_word(o,at+24*i,new)
        store_word(o,at+24*i+8,(sym<<32)|4)
        store_word(o,at+24*i+16,18446744073709551612)
        address=load_word(w,dest+40)+choose(id<total,4192,0)
        distance=address-(4192+new+4)
        if distance>2147483647 and distance<18446744071562067968:
            return 26
        store(t,new,distance)
        store(t,new+1,distance>>8)
        store(t,new+2,distance>>16)
        store(t,new+3,distance>>24)
        previous=off+4
        i=i+1
    return 0
'''


def program():
    from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
    from hepta.hia_agent_assembly import _render_assembly_document
    class Memory(Builder):
        def expr(self,node):
            if isinstance(node,ast.Call) and node.func.id=="blit":
                dst,src,d,s,n=(self.expr(x) for x in node.args)
                return self.op("buffer.copy_range",[dst,src,*[self.cast(v,"usize") for v in (d,s,n)]])
            return super().expr(node)
    nodes=ast.parse(SOURCE).body
    names={n.name:n.name for n in nodes}
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes)
    helpers=[]
    for n in nodes:
        b=Memory(n,names,sigs,total)
        b.statements(n.body)
        helpers.append(dict(name=n.name,params=[b.param(x) for x in b.params],
                   returns=[b.returns],effects=["read","write","trap"],entry="b0",blocks=b.blocks))
    doc=dict(schema="hepta.hia.program.v9",module="call_fixup_private",functions=helpers)
    return _render_assembly_document(compact_authoring_cfg(doc)).encode()
