"""Explicit finite one-call wrapping arithmetic raw/source-to-byte HIA author."""
from pathlib import Path
import ast,sys,json
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
P=b'hia-asm.v1 hepta.hia.program.v8 wrap_call_once\nexports(outer)\nfn helper(a:u64,b:u64) -> (u64) effects() entry(entry)\nblock entry(a:u64,b:u64)\n  r:u64 = '
M=b'(a,b)\n  ret(r)\nend\nfn outer(a:u64,b:u64,n:u64) -> (u64) effects() entry(entry)\nblock entry(a:u64,b:u64,n:u64)\n  first:u64 = call(a,b) {"function":"helper"}\n  result:u64 = '
S=b'(first,n)\n  ret(result)\nend\n'
OPS=[b'int.add.wrap',b'int.sub.wrap',b'int.mul.wrap',b'bit.and',b'bit.or',b'bit.xor']
literals={0:P,2:M,4:S}
# HIA fixed bytes as scalar words, trie for only the six explicit opcodes.
lines=['def fixed_count(phase:u64)->u64:']
for k,v in literals.items():lines += [f'    if phase=={k}:',f'        return {len(v)}']
lines+=['    return 0','\ndef fixed_word(phase:u64,idx:u64)->u64:']
for k,v in literals.items():
 for i in range(0,len(v),8):lines += [f'    if phase=={k} and idx=={i//8}:',f'        return {int.from_bytes(v[i:i+8],"little")}']
lines+=['    return 0']
nodes={b'':0};edges={}
for op,s in enumerate(OPS,1):
 for i,b in enumerate(s):
  a=s[:i];z=s[:i+1]
  if z not in nodes:nodes[z]=len(nodes)
  edges[(nodes[a],b)]=nodes[z]
 edges[(nodes[s],40)]=512|op
lines+=['\ndef opstep(node:u64,byte:u64)->u64:']
for (a,b),v in sorted(edges.items()):lines += [f'    if node=={a} and byte=={b}:',f'        return {v}']
lines+=['    return 18446744073709551615']
src='\n'.join(lines)+'''
def raw_start(tag:u64)->u64:
    if tag==61:
        return 0
    return 18446744073709551615

def raw_byte(state:u64,ch:u64)->u64:
    if state==18446744073709551615 or state>>29!=0 or ch>127:
        return 18446744073709551615
    phase=state&7
    idx=(state>>3)&511
    desc=(state>>12)&63
    count=(state>>18)&2047
    if count>=1024 or phase>4:
        return 18446744073709551615
    if phase==0 or phase==2 or phase==4:
        n=fixed_count(phase)
        if idx>=n:
            return 18446744073709551615
        expect=(fixed_word(phase,idx>>3)>>(8*(idx&7)))&255
        if ch!=expect:
            return 18446744073709551615
        idx=idx+1
        if idx==n:
            phase=phase+1
            idx=0
    else:
        next=opstep(idx,ch)
        if next==18446744073709551615:
            return next
        if next<=511:
            idx=next
        else:
            op=next&7
            if phase==1:
                desc=op
            else:
                desc=desc|(op<<3)
            phase=phase+1
            idx=1
    return phase|(idx<<3)|(desc<<12)|((count+1)<<18)

def select_word(i:u64,a:u64,b:u64,c:u64,d:u64)->u64:
    if i<8:
        return a
    if i<16:
        return b
    if i<24:
        return c
    return d

def raw_feed(tag:u64,state:u64,n:u64,a:u64,b:u64,c:u64,d:u64)->u64:
    if tag!=61 or n==0 or n>32:
        return 18446744073709551615
    i=0
    while i<32:
        ch=(select_word(i,a,b,c,d)>>(8*(i&7)))&255
        if i<n:
            state=raw_byte(state,ch)
            if state==18446744073709551615:
                return state
        else:
            if ch!=0:
                return 18446744073709551615
        i=i+1
    return state

def desc_ok(d:u64)->u64:
    a=d&7
    b=(d>>3)&7
    if d>>6!=0 or a==0 or a>6 or b==0 or b>6:
        return 0
    return 1

def raw_finish(tag:u64,state:u64)->u64:
    if tag!=61 or state>>29!=0 or (state&7)!=5 or ((state>>3)&511)!=0 or ((state>>18)&2047)==0 or ((state>>18)&2047)>1024:
        return 18446744073709551615
    desc=(state>>12)&63
    if desc_ok(desc)==0:
        return 18446744073709551615
    return desc

def arith_size(op:u64)->u64:
    if op==3:
        return 4
    return 3

def arith_byte(op:u64,reg:u64,i:u64)->u64:
    if i==0:
        return 72
    if op==3:
        if i==1:
            return 15
        if i==2:
            return 175
        return 192|reg
    if i==2:
        return 192|(reg<<3)
    if op==1:
        return 1
    if op==2:
        return 41
    if op==4:
        return 33
    if op==5:
        return 9
    return 49

def hsize(op:u64)->u64:
    return arith_size(op)+4

def osize(op:u64)->u64:
    return arith_size(op)+11

def hoff(h:u64,o:u64,layout:u64)->u64:
    if layout==0:
        return osize(o)
    return 0

def ooff(h:u64,o:u64,layout:u64)->u64:
    if layout==0:
        return 0
    return hsize(h)

def helper_byte(op:u64,i:u64)->u64:
    if i==0:
        return 72
    if i==1:
        return 137
    if i==2:
        return 248
    if i==hsize(op)-1:
        return 195
    return arith_byte(op,6,i-3)

def outer_byte(h:u64,o:u64,layout:u64,i:u64)->u64:
    if i==0:
        return 83
    if i==1:
        return 72
    if i==2:
        return 137
    if i==3:
        return 211
    if i==4:
        return 232
    if i<=8:
        disp=hoff(h,o,layout)-(ooff(h,o,layout)+9)
        return (disp>>(8*(i-5)))&255
    if i<9+arith_size(o):
        return arith_byte(o,3,i-9)
    if i==9+arith_size(o):
        return 91
    return 195

def text_byte(h:u64,o:u64,layout:u64,i:u64)->u64:
    if layout==0:
        if i<osize(o):
            return outer_byte(h,o,layout,i)
        return helper_byte(h,i-osize(o))
    if i<hsize(h):
        return helper_byte(h,i)
    return outer_byte(h,o,layout,i-hsize(h))

def emit_word(tag:u64,desc:u64,layout:u64,q:u64)->u64:
    if tag!=62 or layout>1 or desc_ok(desc)==0:
        return 18446744073709551615
    h=desc&7
    o=(desc>>3)&7
    total=hsize(h)+osize(o)
    if q==0:
        return total
    if q==4:
        return hoff(h,o,layout)
    if q==5:
        return ooff(h,o,layout)
    if q==6:
        return hsize(h)
    if q==7:
        return osize(o)
    if q>3:
        return 18446744073709551615
    pos=(q-1)*8
    if pos>=total:
        return 18446744073709551615
    result=0
    i=0
    while i<8 and pos+i<total:
        result=result|(text_byte(h,o,layout,pos+i)<<(8*i))
        i=i+1
    return result
'''
astnodes=ast.parse(src).body;names={n.name:n.name for n in astnodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in astnodes};total=total_scalar_functions(astnodes);functions=[]
for n in astnodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'explicit_one_call_wrapping_static','exports':['raw_start','raw_feed','raw_finish','emit_word'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());(OUT.parent/'grammar.json').write_text(json.dumps({'schema':'hepta.experimental.raw-one-call-wrap.v1','prefix_hex':P.hex(),'middle_hex':M.hex(),'suffix_hex':S.hex(),'opcodes':[x.decode() for x in OPS],'raw_tag':61,'encoder_tag':62,'max_raw_bytes':1024,'chunk_words':4,'chunk_max_bytes':32,'scope':'explicit canonical v1 fixed names single helper binary wrap operation + one typed internal call + outer binary wrap result/n; no branch, recursion, alternate old skeleton or target admission'},sort_keys=True,indent=2)+'\n')
print(p.sha256,len(OUT.read_bytes()))
