"""New source-only re-preparation: bounded original position arena transport."""
from pathlib import Path
from hashlib import sha256
import ast,json,os
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.build_hia_json_preflight import admit_cold_build
from tools.qualify_hia_selfhost import compile_stage
SOURCE=r'''
def transport(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<96:
        return 4294967295
    role=get(s,0)
    arena=get(s,8)
    wire=get(s,16)
    if get(s,24)!=0 or arena<64 or arena>31457344 or wire>8388608:
        return 4294967295
    if role==1:
        if length(s)!=32+arena:
            return 4294967295
    else:
        if role!=2 or length(s)!=32+arena+wire:
            return 4294967295
    count=get(s,40)
    base=get(s,48)
    end=get(s,56)
    if get(s,32)!=5208772604367785521 or count==0 or count>262144 or base!=64+count*88:
        return 4294967295
    if base>end or end!=arena or get(s,64)!=arena or get(s,72)!=wire or get(s,80)!=2 or get(s,88)!=88:
        return 4294967295
    if role==1:
        return relocate(s,o,count,base,end,wire)
    return validate(s,o,w,count,arena,wire)

def get(s:readbuf,at:u64) -> u64:
    result=0
    i=0
    while i<8:
        result=result+(byte(s,at+i)<<(i*8))
        i=i+1
    return result

def work_get(w:mutbuf,at:u64) -> u64:
    result=0
    i=0
    while i<8:
        result=result+(byte(w,at+i)<<(i*8))
        i=i+1
    return result

def put(o:mutbuf,at:u64,value:u64) -> u64:
    i=0
    while i<8:
        store(o,at+i,(value>>(i*8))&255)
        i=i+1
    return 0

def relocate(s:readbuf,o:mutbuf,count:u64,base:u64,end:u64,wire:u64) -> u64:
    i=0
    shift=count*32
    while i<count:
        row=96+i*88
        kind=get(s,row)
        start=get(s,row+24)
        n=get(s,row+32)
        key=get(s,row+40)
        size=get(s,row+48)
        if kind==4:
            if start<base or start>end or n>end-start:
                return 4294967295
        if key!=0:
            if key<base or key>end or size>end-key:
                return 4294967295
        i=i+1
    out_size=end-shift
    if length(o)<out_size:
        return 4294967294
    put(o,0,5208772604367785521)
    put(o,8,count)
    put(o,16,base-shift)
    put(o,24,out_size)
    put(o,32,out_size)
    put(o,40,wire)
    put(o,48,1)
    put(o,56,0)
    i=0
    while i<count:
        row=96+i*88
        target=64+i*56
        j=0
        while j<56:
            store(o,target+j,byte(s,row+j))
            j=j+1
        if get(s,row)==4:
            put(o,target+24,get(s,row+24)-shift)
        key=get(s,row+40)
        if key!=0:
            put(o,target+40,key-shift)
        i=i+1
    i=base
    while i<end:
        store(o,i-shift,byte(s,32+i))
        i=i+1
    return out_size

def utf8(s:readbuf,i:u64,end:u64) -> u64:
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
        if c==237:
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

def literal_ok(s:readbuf,start:u64,finish:u64,kind:u64) -> u64:
    n=finish-start
    if kind==0:
        if n!=4:
            return 0
        return choose(byte(s,start)==110 and byte(s,start+1)==117 and byte(s,start+2)==108 and byte(s,start+3)==108,1,0)
    if kind==1:
        if n!=5:
            return 0
        return choose(byte(s,start)==102 and byte(s,start+1)==97 and byte(s,start+2)==108 and byte(s,start+3)==115 and byte(s,start+4)==101,1,0)
    if n!=4:
        return 0
    return choose(byte(s,start)==116 and byte(s,start+1)==114 and byte(s,start+2)==117 and byte(s,start+3)==101,1,0)

# Original complete legacy tree/value validation is retained externally before
# this role. Safe raw checks here bound all reads; no admission authority.
def validate(s:readbuf,o:mutbuf,w:mutbuf,count:u64,arena:u64,wire:u64) -> u64:
    if length(w)<count*8:
        return 4294967293
    first=32+arena
    end=first+wire
    i=first
    while i<end:
        width=utf8(s,i,end)
        if width==0:
            return 4294967281
        i=i+width
    i=0
    while i<count:
        put(w,i*8,0)
        i=i+1
    i=0
    while i<count:
        row=96+i*88
        kind=get(s,row)
        parent=get(s,row+8)
        begin=get(s,row+56)
        finish=get(s,row+64)
        key_begin=get(s,row+72)
        key_end=get(s,row+80)
        if kind>6 or begin>=finish or finish>wire:
            return 4294967295
        if kind<3:
            if literal_ok(s,first+begin,first+finish,kind)==0:
                return 4294967295
        if kind==3:
            start=get(s,row+24)
            n=get(s,row+32)
            if start>wire or n>wire-start or begin!=start or finish!=start+n:
                return 4294967295
        if kind==4:
            if byte(s,first+begin)!=34 or byte(s,first+finish-1)!=34:
                return 4294967295
        if kind==5:
            if byte(s,first+begin)!=91 or byte(s,first+finish-1)!=93:
                return 4294967295
        if kind==6:
            if byte(s,first+begin)!=123 or byte(s,first+finish-1)!=125:
                return 4294967295
        if i==0:
            if key_begin!=0 or key_end!=0:
                return 4294967295
            if parent!=18446744073709551615:
                return 4294967295
        else:
            if parent>=i:
                return 4294967295
            pr=96+parent*88
            pkind=get(s,pr)
            pbegin=get(s,pr+56)
            pfinish=get(s,pr+64)
            if pbegin>=begin or finish>=pfinish:
                return 4294967295
            boundary=begin
            if pkind==6:
                if pbegin>=key_begin or key_begin>=key_end or key_end>begin:
                    return 4294967295
                if byte(s,first+key_begin)!=34 or byte(s,first+key_end-1)!=34:
                    return 4294967295
                boundary=key_begin
            else:
                if pkind!=5 or key_begin!=0 or key_end!=0:
                    return 4294967295
            previous=work_get(w,parent*8)
            if boundary<previous:
                return 4294967295
            put(w,parent*8,finish)
        i=i+1
    if length(o)<8:
        return 4294967294
    put(o,0,count)
    return 8
'''
def document():
    nodes=ast.parse(SOURCE).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        builder=Builder(node,names,signatures,total);builder.statements(node.body)
        functions.append({'name':names[node.name],'params':[builder.param(p) for p in builder.params], 'returns':[builder.returns],'effects':['read','write','trap'],'entry':'b0','blocks':builder.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'json_position_arena_transport','functions':functions})
def sha(x):return sha256(x).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
def main():
    root=Path(os.environ['HIA_ARENA_PROOF_ROOT']);out=root/'build';out.mkdir()
    cold=Path(os.environ['HIA_ARENA_COLD_RECEIPT']);b3=Path(os.environ['HIA_ARENA_B3'])
    raw=cold.read_bytes();compiler=b3.read_bytes()
    req(sha(raw)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f' and sha(compiler)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact #2017')
    m=admit_cold_build(compiler,raw);req(len(m)==5418,'exact admitted source closure')
    source=render_assembly(document()).encode();req(sha(source) not in m.values(),'new developer source')
    (out/'json-position-arena.hepta').write_bytes(source)
    images=[]
    for label in ('first','second'):
        image,receipt=compile_stage(out,label,b3,source);images.append(image.read_bytes())
    req(images[0]==images[1] and len(images[0])<=1<<20,'same native output')
    manifest={'schema':'hepta.hia.json-position-arena-transport-development.v1','source_sha256':sha(source),'image_path':'first.image.bin','image_sha256':sha(images[0]),'compiler_sha256':sha(compiler)}
    (out/'manifest.json').write_text(json.dumps(manifest,sort_keys=True)+'\n')
    req(b3.read_bytes()==compiler and cold.read_bytes()==raw and admit_cold_build(compiler,raw)==m,'source custody')
    report={'manifest':manifest,'cold_sha256':sha(raw),'cold_source_members':len(m),'development_new_source_admitted':False,'actual_native_repeat_equal':True,'source_bytes':len(source),'actual_admit_cold_build':True}
    (out/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(report)
if __name__=='__main__':main()
