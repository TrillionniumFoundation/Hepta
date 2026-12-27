"""Build-time notation only. This module does not interpret the algorithms."""
import ast

LOGIC=r'''
def split(h:readbuf,src:readbuf,w:mutbuf,left:mutbuf,right:mutbuf) -> u32:
    if length(w)!=131072 or length(h)<65536 or length(src)<64 or length(src)>4194304:
        return 1
    n=load_word(h,0)
    m=load_word(h,8)
    stop=load_word(h,16)
    if n<2 or n>320 or m>4096 or length(h)!=65536+m*16 or length(src)!=load_word(h,24):
        return 2
    if stop>=length(src) or byte(src,stop)!=93 or load_word(src,0)!=7598807797348049531:
        return 3
    fill_range(w,0,131072,0)
    code=facts(h,src,w,n,m)
    if code!=0:
        return code
    status=graph(h,w,n)
    if status!=0:
        return status
    cut=pick(h,w,n)
    if cut==0:
        return 14
    first=extent(h,w,n,cut,0)
    second=extent(h,w,n,cut,1)
    store_word(w,56,first)
    store_word(w,64,second)
    if first>length(left) or second>length(right) or first>8388608 or second>8388608:
        return 15
    if emit(h,src,w,left,n,cut,0)!=first:
        return 16
    if emit(h,src,w,right,n,cut,1)!=second:
        return 16
    return 0

def facts(h:readbuf,src:readbuf,w:mutbuf,n:u64,m:u64) -> u64:
    pos=14
    k=0
    i=0
    while i<n:
        p=128+i*192
        row=1024+128*i
        off=load_word(h,p)
        size=load_word(h,p+8)
        cost=load_word(h,p+16)
        first=load_word(h,p+24)
        many=load_word(h,p+32)
        sig=load_word(h,p+40)
        eff=load_word(h,p+48)
        direct=load_word(h,p+56)
        rank=load_word(h,p+64)
        if pos!=off or size<64 or off>length(src) or size>length(src)-off:
            return 4
        if byte(src,off)!=123 or byte(src,off+size-1)!=125 or (i>0 and byte(src,off-1)!=44):
            return 4
        tail=load_word(h,p+72)
        ent=load_word(h,p+80)
        elen=load_word(h,p+88)
        par=load_word(h,p+96)
        plen=load_word(h,p+104)
        if tail<off or tail>=off+size or ent<=tail or ent>=off+size or elen<3 or elen>off+size-ent:
            return 5
        if par<ent+elen or par>=off+size or plen<2 or plen>off+size-par or byte(src,tail)!=44:
            return 5
        if cost==0 or cost>262144 or rank>=n or first!=k or many>m-k:
            return 6
        if load_word(w,1024+rank*128)!=0:
            return 7
        store_word(w,1024+rank*128,i+1)
        if eff<8 or eff>15 or (direct&eff)!=direct:
            return 8
        if signature(sig)==0:
            return 9
        arity=sig&15
        stub=16+(eff&1)+((eff>>1)&1)+((eff>>2)&1)+6*arity
        store_word(w,row+8,i)
        store_word(w,row+16,i)
        store_word(w,row+24,stub)
        store_word(w,row+64,direct)
        pos=off+size+1
        k=k+many
        i=i+1
    if k!=m or pos-1!=load_word(h,16):
        return 6
    i=0
    while i<n:
        p=128+192*i
        k=load_word(h,p+24)
        last=k+load_word(h,p+32)
        eff=load_word(h,p+48)
        while k<last:
            t=load_word(h,65536+16*k)
            if t>=n:
                return 10
            if load_word(h,65544+16*k)!=load_word(h,168+192*t):
                return 11
            required=load_word(h,176+192*t)
            if (required&eff)!=required:
                return 12
            dst=1024+128*t
            if load_word(w,dst+8)>i:
                store_word(w,dst+8,i)
            if load_word(w,dst+16)<i:
                store_word(w,dst+16,i)
            store_word(w,65536+k*16,i)
            store_word(w,65544+k*16,load_word(w,dst+32))
            store_word(w,dst+32,k+1)
            k=k+1
        i=i+1
    return 0

def signature(x:u64) -> u64:
    arity=x&15
    result=(x>>4)&15
    if arity>14 or result==0 or result>5:
        return 0
    t=x>>8
    i=0
    while i<arity:
        if (t&15)==0 or (t&15)>7:
            return 0
        t=t>>4
        i=i+1
    return choose(t==0,1,0)

def graph(h:readbuf,w:mutbuf,n:u64) -> u64:
    # Iterative Kosaraju. First finish order from entry, then reverse DFS.
    sp=1
    count=0
    store_word(w,43008,0)
    store_word(w,1064,1)
    while sp>0:
        i=load_word(w,43000+8*sp)
        row=1024+128*i
        j=load_word(w,row+40)-1
        if j==load_word(h,160+192*i):
            sp=sp-1
            store_word(w,1072+128*count,i)
            count=count+1
        else:
            store_word(w,row+40,j+2)
            target=load_word(h,65536+16*(load_word(h,152+192*i)+j))
            if load_word(w,1064+128*target)==0:
                store_word(w,1064+128*target,1)
                store_word(w,43008+8*sp,target)
                sp=sp+1
    if count!=n:
        return 13
    labels=0
    while count>0:
        count=count-1
        root=load_word(w,1072+128*count)
        if load_word(w,1080+128*root)==0:
            labels=labels+1
            lo=root
            hi=root
            store_word(w,1080+128*root,root+1)
            store_word(w,43008,root)
            sp=1
            while sp>0:
                sp=sp-1
                at=load_word(w,43008+8*sp)
                k=load_word(w,1056+128*at)
                while k!=0:
                    prev=load_word(w,65536+16*(k-1))
                    if load_word(w,1080+128*prev)==0:
                        store_word(w,1080+128*prev,root+1)
                        store_word(w,43008+8*sp,prev)
                        sp=sp+1
                        lo=choose(prev<lo,prev,lo)
                        hi=choose(prev>hi,prev,hi)
                    k=load_word(w,65544+16*(k-1))
            interval(w,lo,hi,24,1)
    store_word(w,40,labels)
    # Reverse topological order of component leaders. Each SCC shares effects.
    cursor=0
    while cursor<n:
        root=load_word(w,1072+128*cursor)
        if load_word(w,1080+128*root)==root+1:
            union=closure(h,w,root)
            store_word(w,1096+128*root,union)
        cursor=cursor+1
    return 0

def closure(h:readbuf,w:mutbuf,root:u64) -> u64:
    # Visit a component once, following the transpose, reusing the stack.
    sp=1
    store_word(w,43008,root)
    store_word(w,1104+128*root,1)
    mask=0
    while sp>0:
        sp=sp-1
        i=load_word(w,43008+sp*8)
        mask=mask|load_word(w,1088+128*i)
        j=load_word(h,152+192*i)
        end=j+load_word(h,160+192*i)
        while j<end:
            t=load_word(h,65536+16*j)
            leader=load_word(w,1080+128*t)-1
            if leader!=root:
                mask=mask|load_word(w,1096+128*leader)
            j=j+1
        back=load_word(w,1056+128*i)
        while back!=0:
            prev=load_word(w,65536+16*(back-1))
            if load_word(w,1080+128*prev)==root+1 and load_word(w,1104+128*prev)==0:
                store_word(w,1104+128*prev,1)
                store_word(w,43008+8*sp,prev)
                sp=sp+1
            back=load_word(w,65544+16*(back-1))
    return mask

def interval(w:mutbuf,lo:u64,hi:u64,field:u64,v:u64) -> u64:
    if lo<hi:
        a=49152+(lo+1)*40+field
        b=49152+(hi+1)*40+field
        store_word(w,a,load_word(w,a)+v)
        store_word(w,b,load_word(w,b)-v)
    return 0

def pick(h:readbuf,w:mutbuf,n:u64) -> u64:
    total=0
    i=0
    while i<n:
        row=1024+128*i
        low=load_word(w,row+8)
        high=load_word(w,row+16)
        cost=load_word(w,row+24)
        interval(w,low,i,0,cost)
        interval(w,i,high,8,cost)
        interval(w,low,high,16,1)
        total=total+load_word(h,144+192*i)
        i=i+1
    best=0
    imports=321
    peak=262145
    valid=0
    inside=0
    ix=1
    left=4
    right=4+total
    extra=0
    blocked=0
    while ix<n:
        r=49152+40*ix
        nodes=load_word(h,144+192*(ix-1))
        left=left+nodes+load_word(w,r)
        right=right-nodes+load_word(w,r+8)
        extra=extra+load_word(w,r+16)
        blocked=blocked+load_word(w,r+24)
        store_word(w,r,left)
        store_word(w,r+8,right)
        store_word(w,r+16,extra)
        store_word(w,r+24,blocked)
        height=choose(left>right,left,right)
        if blocked>0:
            inside=inside+1
        if ix<=192 and n-ix<=192 and blocked==0 and height<=262144:
            valid=valid+1
            if extra<imports or (extra==imports and height<peak):
                best=ix
                peak=height
                imports=extra
                store_word(w,8,left)
                store_word(w,16,right)
        ix=ix+1
    store_word(w,0,best)
    store_word(w,24,imports)
    store_word(w,32,valid)
    store_word(w,48,inside)
    return best

def included(w:mutbuf,i:u64,cut:u64,page:u64) -> u64:
    if page==0:
        return choose(i>=cut and load_word(w,1032+128*i)<cut,1,0)
    return choose(i<cut and load_word(w,1040+128*i)>=cut,1,0)

def extent(h:readbuf,w:mutbuf,n:u64,cut:u64,page:u64) -> u64:
    first=choose(page==0,0,cut)
    last=choose(page==0,cut,n)-1
    end=load_word(h,128+192*last)+load_word(h,136+192*last)
    size=14+end-load_word(h,128+192*first)+load_word(h,24)-load_word(h,16)
    i=0
    while i<n:
        if included(w,i,cut,page)!=0:
            p=128+192*i
            tail=load_word(h,p)+load_word(h,p+8)-load_word(h,p+72)
            size=size+74+load_word(h,p+88)+load_word(h,p+104)+tail
        i=i+1
    return size

def emit(h:readbuf,src:readbuf,w:mutbuf,result:mutbuf,n:u64,cut:u64,page:u64) -> u64:
    first=choose(page==0,0,cut)
    last=choose(page==0,cut,n)-1
    begin=load_word(h,128+192*first)
    end=load_word(h,128+192*last)+load_word(h,136+192*last)
    blit(result,src,0,0,14)
    blit(result,src,14,begin,end-begin)
    pos=14+end-begin
    rank=0
    while rank<n:
        i=load_word(w,1024+128*rank)-1
        if included(w,i,cut,page)!=0:
            pos=witness(h,src,result,pos,128+192*i)
        rank=rank+1
    suffix=load_word(h,16)
    blit(result,src,pos,suffix,length(src)-suffix)
    return pos+length(src)-suffix

def witness(h:readbuf,src:readbuf,result:mutbuf,start:u64,p:u64) -> u64:
    store(result,start,44)
    pos=start+1
    # Canonical {"blocks":[{"id": + source entry.
    store_word(result,pos,8316850467080643195)
    store_word(result,pos+8,2478221291779996194)
    store(result,pos+16,58)
    entrysize=load_word(h,p+88)
    blit(result,src,pos+17,load_word(h,p+80),entrysize)
    pos=pos+17+entrysize
    store_word(result,pos,6573604485303575084)
    store_word(result,pos+8,7881706585693760605)
    store_word(result,pos+16,3809907)
    paramsize=load_word(h,p+104)
    blit(result,src,pos+19,load_word(h,p+96),paramsize)
    pos=pos+19+paramsize
    store_word(result,pos,4189030941503791660)
    store_word(result,pos+8,4189022085447885435)
    store_word(result,pos+16,2462380970988500258)
    store_word(result,pos+24,7021802459377070191)
    store_word(result,pos+32,401537311344)
    tail=load_word(h,p+72)
    size=load_word(h,p)+load_word(h,p+8)-tail
    blit(result,src,pos+37,tail,size)
    return pos+37+size

def accept(h:readbuf,w:mutbuf,pages:readbuf) -> u32:
    # Called only with a successful split's private scratch and immutable facts.
    if length(pages)<16 or length(w)!=131072 or length(h)<65536:
        return 20
    n=load_word(h,0)
    cut=load_word(w,0)
    if n<2 or n>320 or cut==0 or cut>=n:
        return 20
    pos=16
    side=0
    while side<2:
        limit=load_word(pages,side*8)
        row=0
        first=choose(side==0,0,cut)
        stop=choose(side==0,cut,n)
        i=first
        while i<stop:
            if row>=limit or pos+64>length(pages):
                return 21
            code=match(h,pages,pos,i,0)
            if code!=0:
                return code
            i=i+1
            row=row+1
            pos=pos+64
        rank=0
        while rank<n:
            idx=load_word(w,1024+128*rank)
            if idx==0 or idx>n:
                return 20
            j=idx-1
            if included(w,j,cut,side)!=0:
                if row>=limit or pos+64>length(pages):
                    return 22
                code2=match(h,pages,pos,j,1)
                if code2!=0:
                    return code2
                row=row+1
                pos=pos+64
            rank=rank+1
        if row!=limit:
            return 23
        side=side+1
    return choose(pos==length(pages),0,24)

def match(h:readbuf,pages:readbuf,pos:u64,target:u64,imported:u64) -> u64:
    r=128+192*target
    if load_word(pages,pos)!=target or load_word(pages,pos+8)!=imported:
        return 25
    if load_word(pages,pos+16)!=load_word(h,r+40):
        return 26
    if load_word(pages,pos+24)!=load_word(h,r+48):
        return 27
    k=0
    while k<32:
        if load_word(pages,pos+32+k)!=load_word(h,r+112+32*imported+k):
            return 28
        k=k+8
    return 0
'''

def build():
    from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
    from hepta.hia_agent_assembly import _render_assembly_document
    class Assembler(Builder):
        def expr(self,node):
            if isinstance(node,ast.Call) and node.func.id=="blit":
                dst,src,d,s,n=(self.expr(x) for x in node.args)
                return self.op("buffer.copy_range",[dst,src,*[self.cast(v,"usize") for v in (d,s,n)]])
            return super().expr(node)
    nodes=ast.parse(LOGIC).body
    names={n.name:n.name for n in nodes}
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes)
    helpers=[]
    for n in nodes:
        b=Assembler(n,names,sigs,total)
        b.statements(n.body)
        helpers.append(dict(name=n.name,params=[b.param(x) for x in b.params],
                   returns=[b.returns],effects=["read","write","trap"],entry="b0",blocks=b.blocks))
    doc=dict(schema="hepta.hia.program.v9",module="core_partition",functions=helpers)
    return _render_assembly_document(compact_authoring_cfg(doc)).encode()
