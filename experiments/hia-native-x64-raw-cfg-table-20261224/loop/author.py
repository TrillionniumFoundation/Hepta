"""Author a finite canonical raw source DFA, native descriptor selection at run time."""
from pathlib import Path
import ast,sys,json,hashlib
CORE,D=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
trans={};counter=1
def new():
 global counter
 z=counter;counter+=1;return z
def edge(a,b,dest,action=0):
 key=(a,b);value=(dest,action)
 if key in trans:assert trans[key]==value,(key,trans[key],value)
 trans[key]=value
def lit(a,s,end=None,action=0):
 if isinstance(s,str):s=s.encode()
 for i,b in enumerate(s):
  final=i==len(s)-1;act=action if final else 0
  key=(a,b)
  if key in trans:
   n,old=trans[key];assert old==act and (not final or end is None or n==end)
  else:
   n=end if final and end is not None else new();edge(a,b,n,act)
  a=n
 return a
def choose(a,chars,shift,end=None):
 end=new() if end is None else end
 for i,b in enumerate(chars.encode()):edge(a,b,end,i<<shift)
 return end
start=0;exdigits=new();fndigits=new();after_ex=new();after_fn=new()
lit(start,'hia-asm.v1 hepta.hia.program.v8 bounded_pure_loop\nexports(loop_',exdigits)
lit(after_ex,'\nfn loop_',fndigits)
entry=lit(after_fn,'a:u64,b:u64,c:u64) -> (u64) effects() entry(entry)\nblock entry(a:u64,b:u64,c:u64)\n  mask:u64 = const() {"value":')
after_mask=new()
for e in range(6):lit(entry,str((1<<e)-1)+'}\n',after_mask,e)
arm=lit(after_mask,'  count:u64 = bit.and(a,mask)\n  zero:u64 = const() {"value":0}\n  done:bool = compare.eq(count,zero)\n  branch done exit(b) loop(count,b,c)\nblock loop(lc:u64,lv:u64,arg:u64)\n  nextv:u64 = ')
ops=['int.add.wrap','int.sub.wrap','int.mul.wrap','bit.and','bit.or','bit.xor'];after_op=new()
for i,op in enumerate(ops,1):lit(arm,op+'(lv,arg)\n',after_op,i<<3)
terminal=lit(after_op,'  one:u64 = const() {"value":1}\n  nextc:u64 = int.sub.wrap(lc,one)\n  zero2:u64 = const() {"value":0}\n  done2:bool = compare.eq(nextc,zero2)\n  branch done2 exit(nextv) loop(nextc,nextv,arg)\nblock exit(r:u64)\n  ret(r)\nend\n')
assert counter<1024
# state bits: node 10, descriptor20, export number8, function number8, two 2-bit digit counts.
# table returns next node | descriptor fragment <<10 (fragment <=20bits).
groups=[];src=''
for first in range(0,counter,24):
 fn=f'dfa_{first//24}';groups.append((fn,first))
 src+=f'def {fn}(phase:u64,byte:u64)->u64:\n    key=phase*256+byte\n    offset=(key>>8)-{first}\n    bb=key&255\n    if offset>=24:\n        return 18446744073709551615\n'
 for sub in range(0,24,4):
  lo=hi=expected=valid=0;multi=[]
  for i in range(4):
   pos=first+sub+i
   edges=[(k[1],v) for k,v in sorted(trans.items()) if k[0]==pos]
   if len(edges)==1:
    b,(dest,action)=edges[0];expected|=b<<(i*8);valid|=1<<i
    t=dest|(action<<10);assert t<1<<32
    if i<2:lo|=t<<(32*i)
    else:hi|=t<<(32*(i-2))
   else:
    for b,(dest,action) in edges:multi.append((pos*256+b,dest|(action<<10)))
  src+=f'    if offset<{sub+4}:\n        idx=offset&3\n        expected=({expected}>>(idx*8))&255\n        valid=({valid}>>idx)&1\n        valueword=choose(idx<2,{lo},{hi})\n        value=(valueword>>((idx&1)*32))&4294967295\n        result=choose(valid==1,choose(bb==expected,value,18446744073709551615),18446744073709551615)\n'
  for key,v in multi:src+=f'        result=choose(key=={key},{v},result)\n'
  src+='        return result\n'
 src+='    return 18446744073709551615\n\n'
src+='def transition(phase:u64,byte:u64)->u64:\n'
for fn,first in groups:src+=f'    if phase<{first+24}:\n        return {fn}(phase,byte)\n'
src+='    return 18446744073709551615\n\n'
src+=f'''def raw_step(state:u64,byte:u64)->u64:
    if state==18446744073709551615 or state>>50!=0 or byte>255:
        return 18446744073709551615
    phase=state&1023
    desc=(state>>10)&1048575
    ex=(state>>30)&255
    fn=(state>>38)&255
    ne=(state>>46)&3
    nf=(state>>48)&3
    if phase=={exdigits}:
        if byte>=48 and byte<=57:
            if ne==3 or (ne!=0 and ex==0) or ex*10+byte-48>255:
                return 18446744073709551615
            ex=ex*10+byte-48
            ne=ne+1
        else:
            if byte!=41 or ne==0:
                return 18446744073709551615
            phase={after_ex}
    else:
        if phase=={fndigits}:
            if byte>=48 and byte<=57:
                if nf==3 or (nf!=0 and fn==0) or fn*10+byte-48>255:
                    return 18446744073709551615
                fn=fn*10+byte-48
                nf=nf+1
            else:
                if byte!=40 or nf==0 or fn!=ex or nf!=ne:
                    return 18446744073709551615
                phase={after_fn}
        else:
            v=transition(phase,byte)
            if v==18446744073709551615:
                return v
            phase=v&1023
            desc=desc|(v>>10)
    return phase|(desc<<10)|(ex<<30)|(fn<<38)|(ne<<46)|(nf<<48)

def raw_finish(state:u64)->u64:
    if state>>50!=0 or (state&1023)!={terminal}:
        return 18446744073709551615
    ex=(state>>30)&255
    fn=(state>>38)&255
    ne=(state>>46)&3
    nf=(state>>48)&3
    if ne==0 or ne!=nf or ex!=fn:
        return 18446744073709551615
    return (state>>10)&1048575
'''
nodes=ast.parse(src).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_raw_bounded_loop_frontend','exports':['raw_step','raw_finish'],'functions':functions}
(D/'raw_loop.hepta').write_text(render_assembly(doc));p=assemble_program((D/'raw_loop.hepta').read_bytes());(D/'parser.o').write_bytes(emit_program_machine(p).object_bytes)
(D/'GRAMMAR.json').write_text(json.dumps({'schema':'hepta.detached.raw-bounded-loop-canonical.v1','states':counter,'transitions':len(trans),'terminal':terminal,'state_fields':{'phase':[0,10],'descriptor':[10,20],'export_num':[30,8],'function_num':[38,8],'export_digits':[46,2],'function_digits':[48,2]},'raw_names':'loop_ decimal 0..255 canonical only','source_scope':'fixed canonical three-block bounded cyclic shape, masks 0,1,3,7,15,31 and six supported recurrence opcodes','core_sha256':p.sha256},sort_keys=True,indent=2)+'\n')
print(p.sha256,counter,len(trans))
