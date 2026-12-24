"""Bounded neutral-record serialization developer author. No native policy or defaults."""
from pathlib import Path
from hashlib import sha256
import ast,json,os
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.build_hia_json_preflight import admit_cold_build
from tools.qualify_hia_selfhost import compile_stage
SOURCE=r'''
def graph_json(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 1368:
        return 4294967293
    if length(s) == 0:
        return 4294967295
    if length(s) > 8388608:
        return 4294967294
    measured = scan(s, o, w, 0)
    if measured >= 4294967293:
        return measured
    if measured > length(o):
        return 4294967294
    result = scan(s, o, w, 1)
    if result != measured:
        return 4294967293
    return result

def emit(o:mutbuf, at:u64, v:u64, writing:u64) -> u64:
    if writing == 1:
        store(o, at, v)
    return at + 1

def read4(s:readbuf, i:u64) -> u64:
    return byte(s, i) + (byte(s,i+1)<<8) + (byte(s,i+2)<<16) + (byte(s,i+3)<<24)

def hexbyte(n:u64) -> u64:
    return choose(n < 10, n + 48, n + 87)

def continuation(c:u64) -> u64:
    return choose(c >= 128 and c <= 191, 1, 0)

def qstring(s:readbuf,o:mutbuf,i:u64,n:u64,at:u64,writing:u64) -> u64:
    at = emit(o,at,34,writing)
    end = i + n
    while i < end:
        c = byte(s,i)
        if c < 128:
            if c == 34 or c == 92:
                at = emit(o,at,92,writing)
                at = emit(o,at,c,writing)
            else:
                if c < 32:
                    at = emit(o,at,92,writing)
                    short = choose(c==8,98,choose(c==9,116,choose(c==10,110,choose(c==12,102,choose(c==13,114,0)))))
                    if short != 0:
                        at = emit(o,at,short,writing)
                    else:
                        at = emit(o,at,117,writing)
                        at = emit(o,at,48,writing)
                        at = emit(o,at,48,writing)
                        at = emit(o,at,hexbyte(c>>4),writing)
                        at = emit(o,at,hexbyte(c&15),writing)
                else:
                    at = emit(o,at,c,writing)
            i = i+1
        else:
            width = 0
            low = 128
            high = 191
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
                return 4294967295
            b=byte(s,i+1)
            if b<low or b>high:
                return 4294967295
            j=2
            while j<width:
                if continuation(byte(s,i+j))==0:
                    return 4294967295
                j=j+1
            j=0
            while j<width:
                at=emit(o,at,byte(s,i+j),writing)
                j=j+1
            i=i+width
        if at>8388608:
            return 4294967294
    return emit(o,at,34,writing)

def decimal(s:readbuf,o:mutbuf,w:mutbuf,i:u64,n:u64,sign:u64,at:u64,writing:u64) -> u64:
    if sign>1 or n>512:
        return 4294967295
    if n==0:
        if sign!=0:
            return 4294967295
        return emit(o,at,48,writing)
    if byte(s,i)==0:
        return 4294967295
    store(w,132,0)
    digits=1
    end=i+n
    while i<end:
        c=byte(s,i)
        bit=8
        while bit>0:
            bit=bit-1
            carry=(c>>bit)&1
            j=0
            while j<digits:
                v=byte(w,132+j)*2+carry
                carry=choose(v>=10,1,0)
                store(w,132+j,v-carry*10)
                j=j+1
            if carry!=0:
                if digits>=1235:
                    return 4294967293
                store(w,132+digits,carry)
                digits=digits+1
        i=i+1
    if sign==1:
        at=emit(o,at,45,writing)
    while digits>0:
        digits=digits-1
        at=emit(o,at,byte(w,132+digits)+48,writing)
    return at

def literal(o:mutbuf,at:u64,t:u64,writing:u64) -> u64:
    if t==1:
        at=emit(o,at,110,writing)
        at=emit(o,at,117,writing)
        at=emit(o,at,108,writing)
        return emit(o,at,108,writing)
    if t==2:
        at=emit(o,at,102,writing)
        at=emit(o,at,97,writing)
        at=emit(o,at,108,writing)
        at=emit(o,at,115,writing)
        return emit(o,at,101,writing)
    at=emit(o,at,116,writing)
    at=emit(o,at,114,writing)
    at=emit(o,at,117,writing)
    return emit(o,at,101,writing)

def scan(s:readbuf,o:mutbuf,w:mutbuf,writing:u64) -> u64:
    i=0
    at=0
    depth=0
    nodes=0
    store(w,0,0)
    while i<length(s):
        t=byte(s,i)
        i=i+1
        state=byte(w,depth)
        if t==9 or t==10:
            if depth==0:
                return 4294967295
            if t==9 and state!=2 and state!=3:
                return 4294967295
            if t==10 and state!=4 and state!=5:
                return 4294967295
            depth=depth-1
            at=emit(o,at,choose(t==9,93,125),writing)
        else:
            if t==8:
                if state!=4 and state!=5:
                    return 4294967295
                if state==5:
                    at=emit(o,at,44,writing)
                if length(s)-i<4:
                    return 4294967295
                n=read4(s,i)
                i=i+4
                if n>length(s)-i:
                    return 4294967295
                at=qstring(s,o,i,n,at,writing)
                if at>=4294967293:
                    return at
                i=i+n
                store(w,depth,6)
            else:
                if depth>128 or nodes>=1048576:
                    return 4294967294
                nodes=nodes+1
                if state==0:
                    store(w,depth,1)
                else:
                    if state==2 or state==3:
                        if state==3:
                            at=emit(o,at,44,writing)
                        store(w,depth,3)
                    else:
                        if state==6:
                            at=emit(o,at,58,writing)
                            store(w,depth,5)
                        else:
                            return 4294967295
                if t>=1 and t<=3:
                    at=literal(o,at,t,writing)
                else:
                    if t==4:
                        if length(s)-i<5:
                            return 4294967295
                        sign=byte(s,i)
                        n=read4(s,i+1)
                        i=i+5
                        if n>length(s)-i:
                            return 4294967295
                        at=decimal(s,o,w,i,n,sign,at,writing)
                        if at>=4294967293:
                            return at
                        i=i+n
                    else:
                        if t==5:
                            if length(s)-i<4:
                                return 4294967295
                            n=read4(s,i)
                            i=i+4
                            if n>length(s)-i:
                                return 4294967295
                            at=qstring(s,o,i,n,at,writing)
                            if at>=4294967293:
                                return at
                            i=i+n
                        else:
                            if t==6 or t==7:
                                depth=depth+1
                                store(w,depth,choose(t==6,2,4))
                                at=emit(o,at,choose(t==6,91,123),writing)
                            else:
                                return 4294967295
        if at>8388608:
            return 4294967294
    if depth!=0 or byte(w,0)!=1:
        return 4294967295
    return at
'''

def document():
    nodes=ast.parse(SOURCE).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        builder=Builder(node,names,signatures,total);builder.statements(node.body)
        functions.append({'name':names[node.name],'params':[builder.param(p) for p in builder.params], 'returns':[builder.returns],'effects':['read','write','trap'],'entry':'b0','blocks':builder.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'json_graph_records','functions':functions})
def sha(x):return sha256(x).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
def main():
    out=Path('/tmp/hia-native-graph-1999/build');out.mkdir()
    cold=Path('/tmp/hia24d-current/1999-cold.json'); b3=Path('/tmp/hia24d-current/1999-cold.cold/qualification.evidence/B3.image.bin')
    raw=cold.read_bytes(); compiler=b3.read_bytes()
    req(sha(raw)=='48ab65ab654ec657431b6b583a2bb47bf7c38f059930461d1f2a62d441431eb7' and sha(compiler)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact #1999')
    m=admit_cold_build(compiler,raw);req(len(m)==5384,'exact source closure')
    source=render_assembly(document()).encode(); req(sha(source) not in m.values(),'development source only')
    (out/'json-graph-records.hepta').write_bytes(source)
    images=[]
    for label in ('first','second'):
        image,receipt=compile_stage(out,label,b3,source);images.append(image.read_bytes())
    req(images[0]==images[1] and len(images[0])<=1<<20,'same native output')
    manifest={'schema':'hepta.hia.json-graph-records-development.v1','source_sha256':sha(source),'image_path':'first.image.bin','image_sha256':sha(images[0]),'compiler_sha256':sha(compiler)}
    (out/'manifest.json').write_text(json.dumps(manifest,sort_keys=True)+'\n')
    req(b3.read_bytes()==compiler and cold.read_bytes()==raw and admit_cold_build(compiler,raw)==m,'source custody')
    report={'manifest':manifest,'cold_sha256':sha(raw),'cold_source_members':len(m),'development_new_source_admitted':False,'actual_native_repeat_equal':True,'source_bytes':len(source),'actual_admit_cold_build':True}
    (out/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(report)
if __name__=='__main__':main()
