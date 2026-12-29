"""Independent bounded exact linked x64 wrapper/body decoder and all-u64 SMT model.
This finite diagnostic is not producer admission or a general executable verifier.
"""
import hashlib,json,struct,sys
from pathlib import Path
import z3
from hepta.hia_agent_assembly import assemble_program
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(x,m):
 if not x:raise ValueError(m)
def sections(raw):
 shoff=struct.unpack_from('<Q',raw,40)[0];size,num,si=struct.unpack_from('<HHH',raw,58);need(size==64 and 0<si<num,'ELF sections');ls=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+x*size) for x in range(num)];s=ls[si];names=raw[s[4]:s[4]+s[5]]
 return {names[r[0]:names.index(b'\0',r[0])].decode():r for r in ls}
def text_payload(raw,s):return raw[s[4]:s[4]+s[5]]
def symbols(raw,ss,st):
 names=text_payload(raw,st);rows=text_payload(raw,ss);result=[]
 for i in range(0,len(rows),24):
  n,info,other,idx,v,z=struct.unpack_from('<IBBHQQ',rows,i);result.append((names[n:names.index(b'\0',n)].decode(),v,idx,z,info))
 return result
def bind(obj,so):
 o=sections(obj);l=sections(so);ot=o['.text'];lt=l['.text'];text=text_payload(obj,ot);linked=text_payload(so,lt);need(len(text)==len(linked),'complete text extent')
 sy= symbols(obj,o['.symtab'],o['.strtab']);dy=symbols(so,l['.dynsym'],l['.dynstr']);public=[z for z in dy if z[0]];need([(r[0],r[4]) for r in public]==[('edge_swap',18),('abort',18)] or sorted(r[0] for r in public)==['abort','edge_swap'],'exact public wrapper and external abort')
 plt=l['.plt'];rp=l['.rela.plt'];need(plt[5]==32 and rp[5]==24,'sole abort PLT');off,info,add=struct.unpack_from('<QQq',so,rp[4]);need(info&0xffffffff==7 and dy[info>>32][0]=='abort' and add==0,'sole dynamic import');slot=text_payload(so,plt)[16:32];need(slot[:2]==b'\xff\x25' and plt[3]+22+struct.unpack_from('<i',slot,2)[0]==off,'exact abort GOT')
 rs=text_payload(obj,o['.rela.text']);need(len(rs)==48,'exact two native rel32');expected=bytearray(text);binding=[]
 for i in range(0,len(rs),24):
  a,inf,add=struct.unpack_from('<QQq',rs,i);name,v,si,z,info=sy[inf>>32];need(inf&0xffffffff==4 and add==-4 and text[a-1]==0xe8 and text[a:a+4]==bytes(4),'exact call relocation')
  target=plt[3]+16 if si==0 and name=='abort' else lt[3]+v if si and name=='__hia_native_fn_0' else None;need(target is not None,'known actual direct call')
  d=target+add-(lt[3]+a);expected[a:a+4]=struct.pack('<i',d);binding.append({'offset':a,'symbol':name,'disp32':d})
 need(bytes(expected)==linked and sorted(z['symbol'] for z in binding)==['__hia_native_fn_0','abort'],'complete exact relocated machine text')
 entry=next(z[1] for z in public if z[0]=='edge_swap')-lt[3];body=next(z[1] for z in sy if z[0]=='__hia_native_fn_0');return linked,entry,body,plt[3]+16-lt[3],binding
def decode(raw):
 out={};pc=0
 def take(n):
  nonlocal pc
  need(pc+n<=len(raw),'truncated exact instruction');r=raw[pc:pc+n];pc+=n;return r
 def b():return take(1)[0]
 def imm(n,signed=False):return int.from_bytes(take(n),'little',signed=signed)
 def operand(r,mod):
  mode=mod>>6;lo=mod&7;reg=((mod>>3)&7)+8*((r>>2)&1);base=lo+8*(r&1);need(not (r&2),'no index extension')
  if mode==3:return reg,('reg',base)
  need(mode==2,'only ordinary accepted disp32 memory')
  if lo==4:
   sib=b();need(sib==0x24 and base==4,'exact rsp no-index SIB')
  return reg,('mem',base,imm(4,True))
 def src(reg):return ('reg',reg)
 while pc<len(raw):
  start=pc;x=b();op=None;args=()
  if x==0x55:op='push_rbp'
  elif x==0xc9:op='leave'
  elif x==0xc3:op='ret'
  elif x in (0xe8,0xe9):op='call' if x==0xe8 else 'jmp';d=imm(4,True);args=(pc+d,)
  elif x==0xb8:op='mov_eax_imm32';args=(imm(4),)
  elif x==0x0f:need(b()==0x0b,'sole no-REX ud2');op='ud2'
  elif x==0x40:need(take(3)==b'\x0f\x95\xc0','sole exact setne al');op='setne_al'
  else:
   need(0x48<=x<=0x4f,'closed REX.W finite subset');y=b()
   if y in (0x81,0x83):
    need(x==0x48 and b()==0xec,'sub rsp only');op='sub_rsp';args=(imm(4 if y==0x81 else 1,True),)
   elif y in (0x89,0x8b,0x8d,0x21,0x39,0x85,0x01):
    r,m=operand(x,b());op={0x89:'mov',0x8b:'mov',0x8d:'lea',0x21:'and',0x39:'cmp',0x85:'test',0x01:'add'}[y]
    args=(src(r),m) if y in (0x8b,0x8d) else (m,src(r))
    if op not in ('mov','lea'):need(m[0]=='reg','reviewed register-only ALU')
    if op=='lea':need(m[0]=='mem','lea pointer frame')
   elif y==0x0f:
    z=b();need(z in (0x45,0xaf),'only cmovne/imul');r,m=operand(x,b());need(m[0]=='reg','register-only cmovne/imul');op='cmovne' if z==0x45 else 'imul';args=(src(r),m)
   else:raise ValueError('unmodeled machine byte '+hex(y))
  need(op is not None and pc>start,'exact decoded instruction');out[start]=(pc,op,args,raw[start:pc].hex())
 need(pc==len(raw),'all bytes decoded');return out
def model(text,entry,body,abort,ctx):
 code=decode(text);need(entry in code and body in code,'exact function starts')
 bv=lambda v:z3.BitVecVal(v,64,ctx=ctx);initial=[z3.BitVec('r'+str(i),64,ctx=ctx) for i in range(16)];reg=initial.copy();reg[4]=0;mem={0:('ret',None)};zf=None;pc=entry;trace=[];writes=[];reads=[];returns=[];low=0;initialized_probes=set()
 def val(o):
  if o[0]=='reg':return reg[o[1]]
  addr=address(o);reads.append(addr)
  if addr not in mem:
   # Only page-touch exact qword at current stack pointer may read unspecified private memory.
   need(addr==reg[4],'uninitialized non-probe memory')
   mem[addr]=z3.BitVec('probe'+str(-addr),64,ctx=ctx);initialized_probes.add(addr)
  return mem[addr]
 def address(o):
  need(o[0]=='mem' and type(reg[o[1]]) is int,'concrete stack-relative pointer only')
  a=reg[o[1]]+o[2];need(a%8==0 and reg[4]<=a and a<=0,'aligned active frame memory only');return a
 def write(a,v):
  need(type(a) is int and a%8==0 and reg[4]<=a<0,'active stack only; caller return untouched')
  need(not (isinstance(mem.get(a),tuple) and mem[a][0]=='ret'),'cannot overwrite return slot')
  mem[a]=v;writes.append(a)
 def setv(o,v):
  if o[0]=='reg':reg[o[1]]=v
  else:write(address(o),v)
 def arithmetic(x,y):
  need(z3.is_bv(x) and z3.is_bv(y),'only scalar ALU values');return x,y
 while True:
  need(pc in code and len(trace)<256 and pc not in trace,'exact acyclic reachable instruction path');trace.append(pc)
  nxt,op,args,_=code[pc]
  if op=='push_rbp':
   reg[4]-=8;write(reg[4],reg[5])
  elif op=='sub_rsp':
   need(args[0]>0 and args[0]%16==0,'bounded aligned frame allocation');reg[4]-=args[0];zf=None
  elif op=='mov':setv(args[0],val(args[1]))
  elif op=='mov_eax_imm32':reg[0]=bv(args[0])
  elif op=='lea':setv(args[0],address(args[1]))
  elif op in ('and','add','imul','cmp','test'):
   x,y=arithmetic(val(args[0]),val(args[1]))
   if op=='cmp':zf=x==y
   elif op=='test':zf=(x&y)==bv(0)
   elif op=='and':setv(args[0],x&y);zf=(x&y)==bv(0)
   elif op=='add':setv(args[0],x+y);zf=(x+y)==bv(0)
   else:setv(args[0],x*y);zf=None
  elif op=='setne_al':
   need(zf is not None and z3.is_bv(reg[0]),'known flags');reg[0]=z3.Concat(z3.Extract(63,8,reg[0]),z3.If(zf,z3.BitVecVal(0,8,ctx=ctx),z3.BitVecVal(1,8,ctx=ctx)))
  elif op=='cmovne':
   need(zf is not None,'known flags');x,y=arithmetic(val(args[0]),val(args[1]));setv(args[0],z3.If(zf,x,y))
  elif op=='jmp':need(args[0]==nxt,'exact immediate ordinary entry jump');nxt=args[0]
  elif op=='call':
   need(args[0]==body and args[0]!=abort and (8+reg[4])%16==0,'only actual aligned local body call')
   reg[4]-=8;write(reg[4],('ret',nxt));returns.append(nxt);nxt=args[0]
  elif op=='leave':
   need(type(reg[5]) is int,'actual frame pointer');reg[4]=reg[5];reg[5]=val(('mem',4,0));reg[4]+=8
  elif op=='ret':
   r=val(('mem',4,0));need(isinstance(r,tuple) and r[0]=='ret','exact original return slot');reg[4]+=8
   if r[1] is None:need(not returns and reg[4]==8,'final ABI stack restored');break
   need(returns.pop()==r[1],'exact wrapper return');nxt=r[1]
  else:raise ValueError('dead abort or unsupported reachable')
  low=min(low,reg[4]);pc=nxt
 need(len(returns)==0 and reg[4]==8 and len([p for p in trace if code[p][1]=='call'])==1,'one internal call no external abort')
 expected=z3.If((initial[2]&bv(1))!=bv(0),initial[6]*bv(1000)+initial[7],initial[7]*bv(1000)+initial[6])
 return code,trace,reg,initial,expected,{'lowest_stack_offset':low,'final_rsp_offset':reg[4],'read_offsets':reads,'write_offsets':writes,'arbitrary_private_probe_offsets':sorted(initialized_probes),'external_call_reachable':False}
def prove(label,text,entry,body,abort,binding,out):
 ctx=z3.Context();code,trace,reg,initial,expected,stack=model(text,entry,body,abort,ctx)
 results=[]
 bv=lambda v:z3.BitVecVal(v,64,ctx=ctx)
 even=(initial[2]&bv(1))==bv(0);odd=(initial[2]&bv(1))==bv(1)
 for name,q,want in [('parity_domain_cover',z3.Not(z3.Or(even,odd)),'unsat'),('full_u64_even',z3.And(even,reg[0]!=expected),'unsat'),('full_u64_odd',z3.And(odd,reg[0]!=expected),'unsat'),('callee_saved',z3.Or(*(reg[i]!=initial[i] for i in (3,5,12,13,14,15))),'unsat')]:
  s=z3.Solver(ctx=ctx);s.set(timeout=5000);s.add(z3.simplify(q));txt=s.to_smt2();actual=str(s.check());need(actual==want,(label,name,actual));(out/(label+'-'+name+'.smt2')).write_text(txt);results.append({'name':name,'actual':actual,'expected':want,'smt_sha256':sha(txt.encode())})
 # Mutate actual factor MOV32 immediate (still in allowed grammar) and prove concrete counterexample.
 offsets=[a for a,(n,op,args,_) in code.items() if op=='mov_eax_imm32' and args==(1000,)];need(len(offsets)==1,'exact unique factor immediate')
 bad=bytearray(text);struct.pack_into('<I',bad,offsets[0]+1,999)
 bc=z3.Context();_,_,regs,init,want,_=model(bytes(bad),entry,body,abort,bc);bv=lambda x:z3.BitVecVal(x,64,ctx=bc)
 s=z3.Solver(ctx=bc);s.set(timeout=5000);s.add(init[7]==bv(1),init[6]==bv(2),init[2]==bv(1),regs[0]!=want);txt=s.to_smt2();actual=str(s.check());need(actual=='sat','factor mutation counterexample');(out/(label+'-mutated-factor.smt2')).write_text(txt)
 results.append({'name':'mutated_factor_explicit_witness','actual':actual,'expected':'sat','smt_sha256':sha(txt.encode()),'changed_byte_offset':offsets[0]+1,'mutant_text_sha256':sha(bytes(bad))})
 return {'linked_text_sha256':sha(text),'decoded_all_instruction_count':len(code),'reachable_instruction_count':len(trace),'reachable_offsets':trace,'unreachable_offsets':sorted(set(code)-set(trace)),'original_link_relocations':binding,'stack_model':stack,'obligations':results,'scope':'finite exact linked wrapper/body, mapped writable ABI stack and correct return; no external call; arbitrary input/callee scalar state; no whole ISA/ABI/OS guarantee'}
def main():
 root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir();q=json.loads((root/'qualification.json').read_bytes());raw=Path(sys.argv[3]).read_bytes();c=assemble_program(raw);need(c.sha256==q['exact_core_sha256'] and sha(raw)==q['exact_source_sha256'],'exact source identity')
 result={}
 for label in ('v5_cmov','v5_caller','v5_wide'):
  obj=(root/(label+'.o')).read_bytes();so=(root/(label+'.so')).read_bytes();z=q['ordinary_plan_objects'][label];need(sha(obj)==z['object_sha256'] and sha(so)==z['linked_sha256'],'exact original actual planned objects')
  t,entry,body,abort,binding=bind(obj,so);result[label]=prove(label,t,entry,body,abort,binding,out);result[label].update(object_sha256=sha(obj),linked_sha256=sha(so),whole_machine_refinement_proved=False,source_core_sha256=c.sha256)
 (out/'report.json').write_bytes(wire({'status':'FINITE_EXACT_LINKED_PARITY_WRAPPER_BODY_SMT_PASS','source_core_sha256':c.sha256,'model_not_authority':True,'scope':'three ordinary Direct v5 CMOV finite exact objects; specialized leaf profiles still refuse','rows':result}))
 print(json.dumps({k:{'ops':v['decoded_all_instruction_count'],'reachable':v['reachable_instruction_count'],'obligations':v['obligations'],'lowest_stack':v['stack_model']['lowest_stack_offset']} for k,v in result.items()},sort_keys=True))
if __name__=='__main__':main()
