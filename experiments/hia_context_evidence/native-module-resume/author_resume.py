"""Only authoring and profile binding. All transition logic runs in verified Core."""
import ast,hashlib
from struct import unpack

LOGIC=r'''
def advance(raw:readbuf,s:readbuf,t:readbuf,prev:readbuf,reply:readbuf,out:mutbuf,h:mutbuf,w:mutbuf,a:mutbuf,b:mutbuf) -> u32:
    if length(t)!=296 or length(prev)!=262400 or length(out)!=262400 or length(w)!=131072:
        return 40
    if length(a)!=4194304 or length(b)!=4194304 or length(s)!=length(raw)+64:
        return 40
    version=load_word(t,0)
    job=load_word(t,8)
    if job==0 or version>50 or load_word(prev,8)!=version:
        return 41
    if same(t,48,t,80)==0:
        return 42
    phase=load_word(prev,16)
    profile=which(t,length(raw))
    if profile==0:
        return 43
    if version==0:
        if phase!=0 or empty_state(t,48)==0 or length(h)!=131072:
            return 44
    else:
        if load_word(prev,0)!=3544415819513284936 or load_word(prev,24)!=job:
            return 45
        if load_word(prev,32)!=profile or load_word(prev,104)!=length(raw) or same(prev,160,t,16)==0:
            return 46
        if phase==0 or phase>=7:
            return 47
        if history(prev,phase,length(h))==0:
            return 48
    service=choose(phase==4,2,choose(phase==6,3,0))
    if service==0:
        if length(reply)!=0 or load_word(t,192)!=0 or load_word(t,184)!=0 or load_word(t,176)!=0:
            return 49
    else:
        if load_word(t,192)!=service or load_word(t,184)!=job or load_word(t,176)!=version:
            return 50
    blit(h,prev,0,256,length(h))
    blit(w,prev,0,131328,131072)
    if phase<=1:
        status=extract(s,h,w)
        if status!=100 and status!=101:
            return 51
        if progression(prev,h,w,status,length(raw))!=1:
            return 52
        return publish(t,out,h,w,profile,choose(status==101,1,2),0,0,status)
    if phase==2:
        if finalize(s,h,w)!=0 or load_word(w,0)!=2:
            return 53
        if stable(prev,h)==0:
            return 54
        return publish(t,out,h,w,profile,3,0,0,0)
    if phase==3:
        if partial(t,112,profile)==0:
            return 55
        size=jobs(raw,h,a)
        if size==0:
            return 56
        return publish(t,out,h,w,profile,4,size,0,0)
    if phase==4:
        if partial(t,112,profile)==0:
            return 55
        code=consume(reply,h)
        if code!=0:
            return code
        return publish(t,out,h,w,profile,5,0,0,0)
    if binding(t,112,profile)==0:
        return 60
    if phase==5:
        if split(h,raw,w,a,b)!=0:
            return 61
        return publish(t,out,h,w,profile,6,load_word(w,56),load_word(w,64),0)
    if phase!=6 or ready(t,144,profile)==0:
        return 62
    if left_page(t,232,profile)==0 or right_page(t,264,profile)==0:
        return 63
    if accept(h,w,reply)!=0:
        return 64
    if issued(t,200,profile)==0:
        return 65
    return publish(t,out,h,w,profile,7,0,0,0)

def same(x:readbuf,p:u64,y:readbuf,q:u64) -> u64:
    i=0
    while i<32:
        if load_word(x,p+i)!=load_word(y,q+i):
            return 0
        i=i+8
    return 1

def history(p:readbuf,phase:u64,hs:u64) -> u64:
    n=load_word(p,40)
    m=load_word(p,48)
    end=load_word(p,56)
    if n==0 or n>320 or m>4096 or end<14 or end>=load_word(p,104):
        return 0
    if hs!=load_word(p,64) or hs!=choose(phase<=2,131072,65536+m*16):
        return 0
    if n!=load_word(p,256) or m!=load_word(p,264) or end!=load_word(p,272) or load_word(p,104)!=load_word(p,280):
        return 0
    if phase<6 and load_word(p,131328)!=choose(phase==1,0,choose(phase==2,1,2)):
        return 0
    if load_word(p,88)!=choose(phase==1,101,choose(phase==2,100,0)):
        return 0
    if load_word(p,96)!=choose(phase==4,2,choose(phase==6,3,1)):
        return 0
    return 1

def stable(p:readbuf,h:readbuf) -> u64:
    if load_word(p,40)!=load_word(h,0) or load_word(p,48)!=load_word(h,8):
        return 0
    if load_word(p,56)!=load_word(h,16) or load_word(p,104)!=load_word(h,24):
        return 0
    return 1

def progression(prev:readbuf,h:readbuf,w:readbuf,code:u64,nbytes:u64) -> u64:
    n=load_word(h,0)
    m=load_word(h,8)
    pos=load_word(h,16)
    i=load_word(prev,40)
    first=choose(i==0,14,load_word(prev,56))
    frontier=first+98304
    slot=load_word(prev,48)
    if n<=i or n>320 or m<slot or m>4096 or pos>=nbytes or load_word(h,24)!=nbytes:
        return 0
    if load_word(w,0)!=choose(code==100,1,0):
        return 0
    cursor=first
    while i<n:
        row=128+192*i
        size=load_word(h,row+8)
        many=load_word(h,row+32)
        if cursor>=frontier or load_word(h,row)!=cursor or load_word(h,row+24)!=slot:
            return 0
        if many>m-slot or size==0 or cursor>=nbytes or size>nbytes-cursor:
            return 0
        cursor=cursor+size+1
        slot=slot+many
        i=i+1
    if slot!=m or pos!=cursor-choose(code==100,1,0):
        return 0
    return choose(code==100 or pos>=frontier,1,0)

def jobs(s:readbuf,h:readbuf,a:mutbuf) -> u64:
    stop=load_word(h,16)
    tail=length(s)-stop
    n=load_word(h,0)
    pos=0
    i=0
    while i<n:
        row=128+i*192
        off=load_word(h,row)
        amount=load_word(h,row+8)
        if off<14 or off>=stop or amount>stop-off:
            return 0
        size=14+amount+tail
        if pos+size+16>length(a):
            return 0
        store_word(a,pos,2*i)
        store_word(a,pos+8,size)
        blit(a,s,pos+16,0,14)
        blit(a,s,pos+30,off,amount)
        blit(a,s,pos+30+amount,stop,tail)
        pos=pos+size+16
        extra=load_word(h,row+88)+load_word(h,row+104)+off+amount-load_word(h,row+72)
        size=14+73+extra+tail
        if pos+size+16>length(a):
            return 0
        store_word(a,pos,2*i+1)
        store_word(a,pos+8,size)
        written=witness(h,s,a,pos+29,row)
        if written+tail!=pos+16+size:
            return 0
        blit(a,s,pos+16,0,14)
        blit(a,s,written,stop,tail)
        pos=pos+size+16
        i=i+1
    return pos

def consume(reply:readbuf,h:mutbuf) -> u64:
    n=load_word(h,0)
    if length(reply)!=80*n:
        return 57
    i=0
    while i<n:
        p=80*i
        if load_word(reply,p)!=2*i or load_word(reply,p+40)!=2*i+1:
            return 58
        row=240+192*i
        blit(h,reply,row,p+8,32)
        blit(h,reply,row+32,p+48,32)
        i=i+1
    return 0

def publish(t:readbuf,out:mutbuf,h:readbuf,w:readbuf,profile:u64,phase:u64,a:u64,b:u64,result:u64) -> u64:
    n=load_word(h,0)
    m=load_word(h,8)
    size=choose(phase<=2,131072,65536+m*16)
    service=choose(phase==4,2,choose(phase==6,3,choose(phase==7,0,1)))
    fill_range(out,0,262400,0)
    store_word(out,0,3544415819513284936)
    store_word(out,8,load_word(t,0)+1)
    store_word(out,16,phase)
    store_word(out,24,load_word(t,8))
    store_word(out,32,profile)
    store_word(out,40,n)
    store_word(out,48,m)
    store_word(out,56,load_word(h,16))
    store_word(out,64,size)
    store_word(out,72,a)
    store_word(out,80,b)
    store_word(out,88,result)
    store_word(out,96,service)
    store_word(out,104,load_word(h,24))
    blit(out,t,128,48,32)
    blit(out,t,160,16,32)
    blit(out,h,256,0,size)
    blit(out,w,131328,0,131072)
    return service
'''


def binding_code(records):
    def words(pin):
        return unpack("<4Q",bytes.fromhex(pin))
    def matches(pin):
        return " and ".join(f"load_word(t,p+{8*i})=={v}" for i,v in enumerate(words(pin)))
    defs=["def empty_state(t:readbuf,p:u64) -> u64:",
          "    return choose("+matches(hashlib.sha256(bytes(262400)).hexdigest())+",1,0)",
          "def which(t:readbuf,n:u64) -> u64:","    p=16"]
    for i,row in enumerate(records,1):
        defs.extend([f"    if n=={row['source_bytes']} and "+matches(row['source'])+":",f"        return {i}"])
    defs.append("    return 0")
    for name,field in [("partial","facts_without_hashes"),("binding","complete_metadata"),
                       ("ready","scratch"),("issued","receipt"),("left_page",0),("right_page",1)]:
        defs.append(f"def {name}(t:readbuf,p:u64,profile:u64) -> u64:")
        for i,row in enumerate(records,1):
            pin=row["pages"][field] if type(field) is int else row[field]
            defs.append(f"    if profile=={i} and "+matches(pin)+":")
            defs.append("        return 1")
        defs.append("    return 0")
    return "\n".join(defs)+"\n"


def source(records,dependencies):
    from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
    from hepta.hia_agent_assembly import _render_assembly_document
    class Operations(Builder):
        def expr(self,node):
            if isinstance(node,ast.Call) and node.func.id=="blit":
                dst,src,d,s,n=(self.expr(x) for x in node.args)
                return self.op("buffer.copy_range",[dst,src,*[self.cast(v,"usize") for v in (d,s,n)]])
            if isinstance(node,ast.Call) and node.func.id in self.signatures:
                name=node.func.id
                types,ret=self.signatures[name]
                vals=[self.expr(x) for x in node.args]
                args=[v if v[1]==typ or (v[1]=="mutbuf" and typ=="readbuf") else self.cast(v,typ)
                      for v,typ in zip(vals,types,strict=True)]
                return self.cast(self.op("call",args,ret,function=name),"u64")
            return super().expr(node)
    nodes=ast.parse(LOGIC+binding_code(records)).body
    sigs={f["name"]:([v["type"] for v in f["params"]],f["returns"][0]) for f in dependencies}
    sigs.update({n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes})
    names={k:k for k in sigs}
    total=total_scalar_functions(nodes)
    helpers=[]
    for n in nodes:
        b=Operations(n,names,sigs,total)
        b.statements(n.body)
        helpers.append(dict(name=n.name,params=[b.param(x) for x in b.params],
                   returns=[b.returns],effects=["read","write","trap"],entry="b0",blocks=b.blocks))
    doc=dict(schema="hepta.hia.program.v9",module="resume_core",functions=helpers)
    import compose
    all_fn=compact_authoring_cfg(dict(doc,functions=helpers+[compose.witness(f) for f in dependencies]))["functions"]
    return _render_assembly_document(dict(doc,functions=all_fn[:len(helpers)])).encode()
