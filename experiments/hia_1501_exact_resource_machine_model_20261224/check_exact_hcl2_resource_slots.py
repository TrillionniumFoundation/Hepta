"""Finite exact HCL2 resource slot-ABI model; reuse ordinary exact body decoder.

Only the actual #1519 scalar resource object and linked payloads are admitted.
No general executable verification, arbitrary module, or runtime execution here.
"""
from dataclasses import dataclass
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,struct,sys,time
from check_exact_resource_machine import (Reject,require,sha,Ptr,Span,Ret,UNK,SAVED_RBP,U64,EXPORTS,DESCRIPTOR_PIN,compare,span,truth,decode,inventory,verify,PIN,TEXT_PIN)
HCL2='25fb47fe3234f71ce7285aa8df3b785f162e40fdb214cbb459de42c7381075fd';HCL2_TEXT='0feb2a192ace6eea78601fe36ad5fa5290f8d0ed5a7fd3ca2cc44ff9548e609c'
BODIES=78310
LINKS={EXPORTS[0]:'c51df46dd75a5069b1eb9feb90011651d693e01f8552c92193135548e9f1cee9',EXPORTS[1]:'5be43b4dded965187a8ffdea2684de3159d7143e61edf3b2f289577a206bc010',EXPORTS[2]:'41277d59f8bc48801f22db77807f94b7bcd4d877fc34a7e8eeac1d4bdc8b8903'}
@dataclass(frozen=True)
class Slot:
 role:str;offset:int=0

def hcl2_inventory(b):
 require(b[:16]==b'\x7fELF\x02\x01\x01'+bytes(9) and struct.unpack_from('<HHI',b,16)==(1,62,1) and b[48:52]==b'HCL2','exact HCL2 ELF')
 o=struct.unpack_from('<Q',b,40)[0];sz,num,si=struct.unpack_from('<HHH',b,58);require((sz,num)==(64,7) and 0<si<num,'exact HCL2 section table')
 rows=[struct.unpack_from('<II4QII2Q',b,o+j*sz) for j in range(num)];t,s,st,rel=(rows[j] for j in (1,2,3,6))
 require(t[2]&6==6 and rel[5]==0 and s[9]==24,'zero relocation text')
 text=b[t[4]:t[4]+t[5]];strings=b[st[4]:st[4]+st[5]];sy={}
 for j in range(s[4],s[4]+s[5],24):
  n,info,other,sec,v,size=struct.unpack_from('<IBBHQQ',b,j)
  if info>>4!=1:continue
  require(sec==1 and info&15==2 and other==0 and size==13,'exact closed typed public function')
  name=strings[n:strings.index(b'\0',n)].decode();sy[name]=(v,size)
 module='selected_plan_native_resource_v1';expected={}
 for k in EXPORTS:
  args='p0101' if k==EXPORTS[2] else 'p00';name='.hia_core_loan_v2.m'+format(len(module),'04x')+module+'f'+format(len(k),'04x')+k+args+'r01e00';require(name in sy,'exact typed name');expected[k]=sy[name]
 require(len(sy)==3 and sorted(v[0] for v in expected.values())==[BODIES,BODIES+13,BODIES+26] and len(text)==BODIES+39,'complete three typed wrappers');return text,expected

def decode_slots(text,sy):
 d=decode(text[:BODIES]);starts={0,48,96}
 for name,(p,size) in sy.items():
  raw=text[p:p+size];require(raw[:5]==b'\x55\x48\x89\xe5\xe8' and raw[9:]==b'\xc9\x31\xc0\xc3','exact typed wrapper spelling');target=p+9+int.from_bytes(raw[5:9],'little',signed=True)
  require(target in starts and d[target][1]==('push_rbp',),'typed wrapper exact body boundary')
  d[p]=(p+1,('push_rbp',));d[p+1]=(p+4,('mov','rbp','rsp'));d[p+4]=(p+9,('call',target));d[p+9]=(p+10,('leave',));d[p+10]=(p+12,('zero_status',));d[p+12]=(p+13,('ret',))
 return d

def execute_slot(decoded,entry,arg,visited):
 # One valid non-overlapping 64-bit input slot (only word export uses it),
 # one valid output slot, both independent of the assumed private stack.
 regs={r:UNK for r in ('rax','rcx','rdx','rdi','rsi','rsp','rbp')};regs.update(rsp=Ptr(0),rbp=SAVED_RBP,rdi=Slot('arg'),rsi=Slot('result'))
 mem={0:Ret(None)};flags={'cf':None,'zf':None};pc=entry;steps=0;min_sp=0;calls=[];depth=0;maxdepth=0;expected_returns=[(0,Ret(None))];result=UNK;reads=0;writes=0
 def addr(base,disp=0):
  p=regs[base]
  if isinstance(p,Slot):return Slot(p.role,p.offset+disp)
  require(isinstance(p,Ptr),'nonstack/nonslot address');return p.offset+disp
 def access(a,allow_return=False):
  require(type(a) is int and a%8==0 and -65536<=a and addr('rsp')<=a<=(0 if allow_return else -8),'private stack bound')
 def get(a,probe=False,allow_return=False):
  nonlocal reads
  if isinstance(a,Slot):
   require(not probe and not allow_return and a==Slot('arg') and arg is not UNK,'unadmitted external slot read');reads+=1;return arg
  access(a,allow_return)
  if probe:return mem.get(a,UNK)
  require(a in mem and mem[a] is not UNK,'unexpected uninitialized stack value');return mem[a]
 def put(a,v,is_return=False):
  nonlocal result,writes
  if isinstance(a,Slot):
   require(not is_return and a==Slot('result') and type(v) is int and 0<=v<=U64 and writes==0,'unadmitted external slot write');result=v;writes+=1;return
  access(a);require(not isinstance(v,Ret) or is_return,'return marker copied as data');require(not isinstance(mem.get(a),Ret),'return address overwrite');mem[a]=v
 def push(v,is_return=False):
  nonlocal min_sp
  a=addr('rsp')-8;regs['rsp']=Ptr(a);min_sp=min(a,min_sp);put(a,v,is_return)
 def pop(allow_return=False):
  a=addr('rsp');v=get(a,allow_return=allow_return);mem.pop(a);regs['rsp']=Ptr(a+8);return v
 while True:
  require(pc in decoded and steps<5000,'termination or instruction boundary');visited.add(pc);steps+=1;nxt,op=decoded[pc];kind=op[0];args=op[1:];pc=nxt
  if kind=='push_rbp':push(regs['rbp'])
  elif kind=='mov':regs[args[0]]=regs[args[1]]
  elif kind=='sub_rsp':
   amount=args[0];require(0<amount<=65536 and amount%8==0,'noncanonical stack reserve');nr=addr('rsp')-amount;require(nr>=-65536,'stack limit');regs['rsp']=Ptr(nr);min_sp=min(nr,min_sp);flags={'cf':None,'zf':None}
  elif kind=='probe':regs['rax']=get(addr('rsp'),probe=True)
  elif kind=='imm':regs[args[0]]=args[1]
  elif kind=='store':put(addr(args[0],args[2]),regs[args[1]])
  elif kind=='load':regs[args[0]]=get(addr(args[1],args[2]))
  elif kind=='lea':
   p=addr(args[1],args[2]);require(type(p) is int,'only stack LEA in exact program');regs[args[0]]=Ptr(p)
  elif kind=='cmp':flags['cf'],flags['zf']=compare(regs['rax'],regs['rcx'])
  elif kind=='test':
   lo,hi=span(regs[args[0]]);flags={'cf':False,'zf':True if hi==0 else False if lo>0 else None}
  elif kind=='setcczx':regs['rax']=int(truth(flags[args[0]]))
  elif kind=='cmovne':
   if not truth(flags['zf']):regs['rax']=regs['rcx']
  elif kind=='je':
   if truth(flags['zf']):pc=args[0]
  elif kind=='jmp':pc=args[0]
  elif kind=='call':
   require((8+addr('rsp'))%16==0,'SysV call alignment');push(Ret(nxt),True);expected_returns.append((addr('rsp'),Ret(nxt)));calls.append(args[0]);pc=args[0];depth+=1;maxdepth=max(maxdepth,depth);require(depth<=3,'bounded call depth')
  elif kind=='leave':
   bp=addr('rbp');require(addr('rsp')<=bp<=-8,'leave outside frame');regs['rsp']=Ptr(bp);regs['rbp']=pop()
  elif kind=='zero_status':regs['rax']=0;flags={'cf':False,'zf':True}
  elif kind=='ret':
   location=addr('rsp');rr=pop(True);require(isinstance(rr,Ret) and expected_returns and expected_returns.pop()==(location,rr),'matched return token')
   if rr.address is None:
    require(depth==0 and not expected_returns and regs['rsp']==Ptr(8) and regs['rbp'] is SAVED_RBP,'RSP/RBP preservation');require(regs['rax']==0 and writes==1 and reads==(0 if arg is UNK else 1),'exact status/one result/no input writes');return result,steps,min_sp,calls,maxdepth,reads,writes
   require(depth>0,'call depth');depth-=1;pc=rr.address
  else:raise Reject('unmodeled operation')

def verify_slots(text,sy,words):
 d=decode_slots(text,sy);visited=set();stats=[];routes=Counter()
 for role,value in zip(EXPORTS[:2],(8559,len(words))):
  rr=execute_slot(d,sy[role][0],UNK,visited);require(rr[0]==value,'exact slot length');stats.append(rr)
 for idx,value in enumerate(words):
  rr=execute_slot(d,sy[EXPORTS[2]][0],idx,visited);require(rr[0]==value and len(rr[3])==2,('word/route mismatch',idx));routes[rr[3][1]]+=1;stats.append(rr)
 rr=execute_slot(d,sy[EXPORTS[2]][0],Span(len(words),U64),visited);require(rr[0]==0 and len(rr[3])==1,'complete symbolic invalid interval');stats.append(rr)
 require(visited==set(d),'all instruction macros reached')
 return {'decoded_macro_instructions':len(d),'all_decoded_offsets_reached':True,'valid_singletons':len(words),'invalid_interval':[str(len(words)),str(U64)],'invalid_interval_cardinality':str((1<<64)-len(words)),'invalid_symbolic_path_steps':rr[1],'all_u64_slot_results_exact':True,'all_status_zero':True,'exact_one_result_qword_write_and_no_input_write':True,'modeled_stack_and_slot_only_access':True,'modeled_result_termination_and_RSP_RBP':True,'matched_return_tokens':True,'total_model_steps':sum(z[1] for z in stats),'max_path_steps':max(z[1] for z in stats),'max_private_stack_bytes':-min(z[2] for z in stats),'max_call_depth':max(z[4] for z in stats),'leaf_dispatch_counts':{str(k):v for k,v in sorted(routes.items())}}

def main():
 directory=Path(sys.argv[1]);raw=(directory/'hcl2-resource.o').read_bytes();ordinary=(directory/'original-v8.o').read_bytes();desc=Path(sys.argv[2]).read_bytes()
 require(sha(raw)==HCL2 and sha(ordinary)==PIN and sha(desc)==DESCRIPTOR_PIN,'exact resource artifacts only')
 text,sy=hcl2_inventory(raw);prior,orig_sy=inventory(ordinary);require(sha(text)==HCL2_TEXT and sha(prior)==TEXT_PIN and prior[:BODIES]==text[:BODIES] and min(v[0] for v in orig_sy.values())==BODIES,'actual internal body bytes exactly shared between lane types')
 links={}
 for role,pin in LINKS.items():
  p=(directory/(role+'.payload')).read_bytes();d=struct.unpack('<32Q',p[-256:]);params=(1,) if role==EXPORTS[2] else ()
  require(sha(p)==pin and len(p)==82176 and d[:8]==(3621528846160972104,2,81920,232,256+sy[role][0],13,256,256+len(text)) and d[8:12]==(len(params),16,1,0) and d[12:12+len(params)]==params and not any(d[12+len(params):28]) and d[28]==843858760 and d[30]==256 and p[232:234]==b'\x0f\x0b' and p[256:256+len(text)]==text,'all actual linked bytes and typed entry descriptor')
  links[role]={'payload_sha256':pin,'payload_bytes':len(p),'entry':d[4],'full_text_exact':True,'params':list(params),'result_type':1,'effects':0}
 words=[int.from_bytes(desc[i:i+8].ljust(8,b'\0'),'little') for i in range(0,len(desc),8)];result=verify_slots(text,sy,words)
 controls=[]
 for name,offset,value in [('unsigned-to-equality',0x99,0x94),('invalid-zero-to-one',0xd6,1),('wrong-word',0x6e9,0x7a),('wrong-wrapper-target',BODIES+5,0x12),('wrong-wrapper-status',BODIES+10,0x90),('outside-frame-store',0x83,0x80)]:
  mutant=bytearray(text);mutant[offset]=value
  try:verify_slots(bytes(mutant),sy,words)
  except Reject as ex:controls.append({'case':name,'offset':offset,'old':text[offset],'new':value,'diagnostic':str(ex),'rejected':True})
  else:raise Reject(('unexpected mutated proof pass',name))
 final={'schema':'hepta.hia.experimental.exact-hcl2-resource-slot-machine-model.v1','actual_object_sha256':HCL2,'actual_text_sha256':HCL2_TEXT,'actual_text_bytes':len(text),'ordinary_internal_body_bytes_exact':BODIES,'ordinary_internal_body_sha256':sha(text[:BODIES]),'typed_linked_payloads':links,'descriptor_sha256':DESCRIPTOR_PIN,'result':result,'nonexecuted_mutations':controls,'all_mutations_rejected':True,'scope':'exact closed pure scalar resource on valid distinct argument/result slots, SysV stack align and mapped64KiB, modeled instruction semantics; no general HCL2 linker proof, arbitrary module, installed authority, asynchronous faults, malicious pointers or production claim'}
 Path(sys.argv[3]).write_text(json.dumps(final,sort_keys=True,indent=2)+'\n');print(json.dumps(final,sort_keys=True))
if __name__=='__main__':main()
