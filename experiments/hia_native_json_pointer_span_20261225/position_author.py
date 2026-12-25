"""Standalone native JSON pointer/span and source coordinate transport developer author."""
from pathlib import Path
from hashlib import sha256
import ast,json
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.build_hia_json_preflight import admit_cold_build
from tools.qualify_hia_selfhost import compile_stage
SOURCE=r'''
def select(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<32:
        return 4294967295
    role=get(s,0)
    if role==1:
        return pointer(s,o,w)
    if role==2:
        return coordinates(s,o)
    return 4294967295

def get(s:readbuf,at:u64) -> u64:
    result=0
    i=0
    while i<8:
        result=result+(byte(s,at+i)<<(i*8))
        i=i+1
    return result

def put(o:mutbuf,at:u64,value:u64) -> u64:
    i=0
    while i<8:
        store(o,at+i,(value>>(i*8))&255)
        i=i+1
    return 0

def utf8(s:readbuf,i:u64,end:u64,surrogate:u64) -> u64:
    c=byte(s,i)
    if c<128:
        return 1
    width=0
    low=128
    high=191
    if c>=194 and c<=223:
        width=2
    if c>=224 and c<=239:
        width=3
        if c==224:
            low=160
        if c==237 and surrogate==0:
            high=159
    if c>=240 and c<=244:
        width=4
        if c==240:
            low=144
        if c==244:
            high=143
    if width==0 or end-i<width:
        return 0
    b=byte(s,i+1)
    if b<low or b>high:
        return 0
    j=2
    while j<width:
        b=byte(s,i+j)
        if b<128 or b>191:
            return 0
        j=j+1
    return width

# Exact existing validation: remove each ~0 first, then each ~1, then
# reject any residual ~.  Not a stronger RFC rule; ~ ~ 0 1 is accepted.
def escape_ok(s:readbuf,w:mutbuf,i:u64,end:u64) -> u64:
    n=0
    while i<end:
        c=byte(s,i)
        remove=0
        if c==126 and i+1<end:
            if byte(s,i+1)==48:
                remove=1
        if remove==1:
            i=i+2
        else:
            store(w,n,c)
            n=n+1
            i=i+1
    j=0
    while j<n:
        c=byte(w,j)
        if c==126:
            if j+1>=n:
                return 0
            if byte(w,j+1)!=49:
                return 0
            j=j+2
        else:
            j=j+1
    return 1

# Exact existing decode: replace ~1 with slash, then ~0 with tilde.
# Intermediate and final decoded byte ranges are disjoint.
def decode_part(s:readbuf,w:mutbuf,i:u64,end:u64) -> u64:
    n=0
    while i<end:
        c=byte(s,i)
        matched=0
        if c==126 and i+1<end:
            if byte(s,i+1)==49:
                matched=1
        if matched==1:
            store(w,n,47)
            i=i+2
        else:
            store(w,n,c)
            i=i+1
        n=n+1
    j=0
    k=0
    while j<n:
        c=byte(w,j)
        matched=0
        if c==126 and j+1<n:
            if byte(w,j+1)==48:
                matched=1
        if matched==1:
            store(w,16384+k,126)
            j=j+2
        else:
            store(w,16384+k,c)
            j=j+1
        k=k+1
    return k

def pointer_policy(s:readbuf,w:mutbuf,start:u64,end:u64) -> u64:
    if start==end:
        return 0
    if byte(s,start)!=47:
        return 4294967280
    i=start
    points=0
    parts=0
    while i<end:
        width=utf8(s,i,end,1)
        if width==0:
            return 4294967295
        points=points+1
        if points>4096:
            return 4294967280
        if byte(s,i)==47:
            parts=parts+1
        i=i+width
    if parts>64:
        return 4294967281
    i=start+1
    while i<=end:
        j=i
        found=0
        while j<end and found==0:
            if byte(s,j)==47:
                found=1
            else:
                j=j+1
        if escape_ok(s,w,i,j)==0:
            return 4294967282
        if j==end:
            return 0
        i=j+1
    return 4294967295

def array_index(w:mutbuf,n:u64) -> u64:
    if n==0 or n>7:
        return 18446744073709551615
    if n>1 and byte(w,16384)==48:
        return 18446744073709551615
    i=0
    value=0
    while i<n:
        c=byte(w,16384+i)
        if c<48 or c>57:
            return 18446744073709551615
        value=value*10+c-48
        i=i+1
    return value

def key_equal(s:readbuf,w:mutbuf,key:u64,size:u64,n:u64) -> u64:
    if size!=n:
        return 0
    i=0
    while i<n:
        if byte(s,32+key+i)!=byte(w,16384+i):
            return 0
        i=i+1
    return 1

def next_node(s:readbuf,w:mutbuf,node:u64,count:u64,base:u64,end:u64,n:u64) -> u64:
    row=96+node*88
    kind=get(s,row)
    if kind!=5 and kind!=6:
        return 4294967283
    child=get(s,row+24)
    children=get(s,row+32)
    if children>count:
        return 4294967295
    target=0
    if kind==5:
        target=array_index(w,n)
        if target>=children:
            return 4294967283
    i=0
    while i<children:
        if child<=node or child>=count:
            return 4294967295
        cr=96+child*88
        if get(s,cr+8)!=node:
            return 4294967295
        if kind==5:
            if i==target:
                return child
        else:
            key=get(s,cr+40)
            size=get(s,cr+48)
            if key<base or key>end or size>end-key:
                return 4294967295
            if key_equal(s,w,key,size,n)==1:
                return child
        sibling=get(s,cr+16)
        if sibling!=18446744073709551615 and sibling<=child:
            return 4294967295
        child=sibling
        i=i+1
    if child!=18446744073709551615:
        return 4294967295
    return 4294967283

def pointer(s:readbuf,o:mutbuf,w:mutbuf) -> u64:
    arena=get(s,8)
    size=get(s,16)
    keys=get(s,24)
    if keys>1 or arena<64 or arena>31457344:
        return 4294967295
    if size>16384:
        return 4294967280
    if length(s)!=32+arena+size:
        return 4294967295
    if length(w)<32768:
        return 4294967293
    count=get(s,40)
    base=get(s,48)
    end=get(s,56)
    wire=get(s,72)
    if get(s,32)!=5208772604367785521 or count==0 or count>262144 or base!=64+count*88:
        return 4294967295
    if base>end or end!=arena or get(s,64)!=arena or wire>8388608 or get(s,80)!=2 or get(s,88)!=88:
        return 4294967295
    if get(s,104)!=18446744073709551615 or get(s,112)!=18446744073709551615:
        return 4294967295
    start=32+arena
    stop=start+size
    policy=pointer_policy(s,w,start,stop)
    if policy!=0:
        return policy
    node=0
    if start!=stop:
        i=start+1
        while i<=stop:
            j=i
            found=0
            while j<stop and found==0:
                if byte(s,j)==47:
                    found=1
                else:
                    j=j+1
            n=decode_part(s,w,i,j)
            node=next_node(s,w,node,count,base,end,n)
            if node>=4294967280:
                return node
            i=j+1
    row=96+node*88
    if get(s,row)>6:
        return 4294967295
    begin=get(s,row+56)
    finish=get(s,row+64)
    if keys==1:
        begin=get(s,row+72)
        finish=get(s,row+80)
        if begin==0 and finish==0:
            return 4294967284
    if begin>=finish or finish>wire:
        return 4294967295
    if length(o)<24:
        return 4294967294
    put(o,0,node)
    put(o,8,begin)
    put(o,16,finish)
    return 24

# Sorted unique host endpoint indices are a bounded mechanical frame; native
# computes all coordinates and validates UTF-8 segment boundaries itself.
def coord_scan(s:readbuf,o:mutbuf,wire:u64,count:u64,writing:u64) -> u64:
    i=32
    line=1
    col=1
    cr=0
    index=0
    last=0
    while index<count:
        point=get(s,32+wire+index*8)
        if point>wire or (index!=0 and point<=last):
            return 4294967295
        stop=32+point
        while i<stop:
            width=utf8(s,i,stop,0)
            if width==0:
                return 4294967285
            c=byte(s,i)
            if c==13:
                line=line+1
                col=1
                cr=1
            else:
                if c==10:
                    line=line+1-cr
                    col=1
                    cr=0
                else:
                    col=col+1
                    cr=0
            i=i+width
        if writing==1:
            put(o,index*16,line)
            put(o,index*16+8,col)
        last=point
        index=index+1
    return count*16

def coordinates(s:readbuf,o:mutbuf) -> u64:
    wire=get(s,8)
    count=get(s,16)
    if wire>8388608 or count>524288 or get(s,24)!=0 or length(s)!=32+wire+count*8:
        return 4294967295
    measured=coord_scan(s,o,wire,count,0)
    if measured>=4294967280:
        return measured
    if measured>length(o):
        return 4294967294
    actual=coord_scan(s,o,wire,count,1)
    if actual!=measured:
        return 4294967293
    return actual
'''
def document():
    nodes=ast.parse(SOURCE).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        builder=Builder(node,names,signatures,total);builder.statements(node.body)
        functions.append({'name':names[node.name],'params':[builder.param(p) for p in builder.params], 'returns':[builder.returns],'effects':['read','write','trap'],'entry':'b0','blocks':builder.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'json_pointer_span_transport','functions':functions})
def sha(x):return sha256(x).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
def main():
    out=Path('/tmp/hia-native-json-pointer-2017/build');out.mkdir()
    cold=Path('/tmp/hia24d-current/2017-cold.json'); b3=Path('/tmp/hia24d-current/2017-cold.cold/qualification.evidence/B3.image.bin')
    raw=cold.read_bytes();compiler=b3.read_bytes()
    req(sha(raw)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f' and sha(compiler)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact #2017')
    m=admit_cold_build(compiler,raw);req(len(m)==5418,'exact admitted source closure')
    source=render_assembly(document()).encode();req(sha(source) not in m.values(),'new developer source')
    (out/'json-pointer-span.hepta').write_bytes(source)
    images=[]
    for label in ('first','second'):
        image,receipt=compile_stage(out,label,b3,source);images.append(image.read_bytes())
    req(images[0]==images[1] and len(images[0])<=1<<20,'same native output')
    manifest={'schema':'hepta.hia.json-pointer-span-development.v1','source_sha256':sha(source),'image_path':'first.image.bin','image_sha256':sha(images[0]),'compiler_sha256':sha(compiler)}
    (out/'manifest.json').write_text(json.dumps(manifest,sort_keys=True)+'\n')
    req(b3.read_bytes()==compiler and cold.read_bytes()==raw and admit_cold_build(compiler,raw)==m,'source custody')
    report={'manifest':manifest,'cold_sha256':sha(raw),'cold_source_members':len(m),'development_new_source_admitted':False,'actual_native_repeat_equal':True,'source_bytes':len(source),'actual_admit_cold_build':True}
    (out/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(report)
if __name__=='__main__':main()
