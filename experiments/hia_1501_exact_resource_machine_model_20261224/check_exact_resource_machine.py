"""Restricted proof of one exact, pure scalar x64 resource object.

Not a general x86 decoder, validator or security sandbox; rejects all opcodes
outside the observed finite spelling set. The abstract non-singleton index
is never concretized. Unsupported or ambiguous branches fail closed.
"""
from dataclasses import dataclass
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,struct,sys,time
U64=(1<<64)-1
PIN='0c8b3ee420d492f277c1a13f462a0355d1f5b76fd21b43350cc8c0e5c3f1bf03'
TEXT_PIN='539387c4bb7de5845ec3b8dca3fd312416244f1f1721d4fcf57e6d4dbbfca123'
DESCRIPTOR_PIN='985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8'
EXPORTS=('source_plan_byte_length','source_plan_word_count','source_plan_word')
class Reject(RuntimeError):pass
def require(q,m):
 if not q:raise Reject(m)
def sha(x):return sha256(x).hexdigest()
@dataclass(frozen=True)
class Ptr:
 offset:int
@dataclass(frozen=True)
class Span:
 lo:int;hi:int
@dataclass(frozen=True)
class Ret:
 address:int|None
UNK=object();SAVED_RBP=object()
def span(x):
 if type(x) is int:
  require(0<=x<=U64,'not u64');return x,x
 if isinstance(x,Span):return x.lo,x.hi
 raise Reject('non-scalar flag input')
def compare(a,b):
 al,ah=span(a);bl,bh=span(b)
 # unsigned subtraction CF and equality ZF, each independently three-valued.
 return (True if ah<bl else False if al>=bh else None,
         True if al==ah==bl==bh else False if ah<bl or bh<al else None)
def truth(x):
 require(type(x) is bool,'abstract conditional is ambiguous');return x

def inventory(raw):
 require(raw[:16]==b'\x7fELF\x02\x01\x01'+bytes(9) and struct.unpack_from('<HHI',raw,16)==(1,62,1),'exact ordinary ET_REL')
 off=struct.unpack_from('<Q',raw,40)[0];sz,num,si=struct.unpack_from('<HHH',raw,58)
 require(sz==64 and 0<si<num<=128 and off+sz*num<=len(raw),'section table')
 rows=[struct.unpack_from('<II4QII2Q',raw,off+i*sz) for i in range(num)]
 st=rows[si];names=raw[st[4]:st[4]+st[5]]
 sections={names[z[0]:names.index(b'\0',z[0])].decode():(i,z) for i,z in enumerate(rows)}
 require(len(sections)==len(rows) and not any(x[1] in (4,9) and x[5] for x in rows),'no relocations')
 i,t=sections['.text'];_,s=sections['.symtab'];ns=rows[s[6]];strings=raw[ns[4]:ns[4]+ns[5]]
 text=raw[t[4]:t[4]+t[5]];require(t[2]&6==6 and len(text)==t[5] and s[9]==24,'text/symbol table')
 syms={}
 for j in range(s[4],s[4]+s[5],24):
  name,info,other,sec,value,size=struct.unpack_from('<IBBHQQ',raw,j)
  if not name:continue
  label=strings[name:strings.index(b'\0',name)].decode()
  if info>>4==1:
   require(sec==i and info&15==2 and size>0 and 0<=value<value+size<=len(text),'no external or nonfunction globals')
   syms[label]=(value,size)
 require(set(syms)==set(EXPORTS),'exact export inventory');return text,syms

def decode(text):
 # Linear exact decoder; no use of compiler or objdump disassembly.
 result={};p=0
 def i32(at):return int.from_bytes(text[at:at+4],'little',signed=True)
 def u64(at):return int.from_bytes(text[at:at+8],'little')
 exact={b'\x55':('push_rbp',),b'\x48\x89\xe5':('mov','rbp','rsp'),b'\x48\x89\xf8':('mov','rax','rdi'),b'\x48\x8b\x04\x24':('probe',),b'\x48\x39\xc8':('cmp',),b'\x48\x85\xc0':('test','rax'),b'\x48\x85\xd2':('test','rdx'),b'\x48\x0f\x45\xc1':('cmovne',),b'\xc9':('leave',),b'\xc3':('ret',)}
 # Exact adjacent setcc+movzx macro; no control-flow target may enter its interior.
 exact[b'\x0f\x92\xc0\x0f\xb6\xc0']=('setcczx','cf')
 exact[b'\x0f\x94\xc0\x0f\xb6\xc0']=('setcczx','zf')
 mem={b'\x48\x89\x85':('store','rbp','rax'),b'\x48\x89\xb5':('store','rbp','rsi'),b'\x48\x89\x82':('store','rdx','rax'),b'\x48\x8b\x85':('load','rax','rbp'),b'\x48\x8b\x95':('load','rdx','rbp'),b'\x48\x8b\x87':('load','rax','rdi'),b'\x48\x8d\xbd':('lea','rdi','rbp'),b'\x48\x8d\xb5':('lea','rsi','rbp')}
 while p<len(text):
  found=None
  for enc,op in exact.items():
   if text.startswith(enc,p):found=(p+len(enc),op);break
  if found is None:
   prefix=text[p:p+3]
   if prefix in mem:found=(p+7,(*mem[prefix],i32(p+3)))
   elif prefix==b'\x48\x81\xec':found=(p+7,('sub_rsp',i32(p+3)))
   elif text[p:p+2] in (b'\x48\xb8',b'\x48\xb9'):found=(p+10,('imm','rax' if text[p+1]==0xb8 else 'rcx',u64(p+2)))
   elif text.startswith(b'\x0f\x84',p):found=(p+6,('je',p+6+i32(p+2)))
   elif text[p] in (0xe8,0xe9):found=(p+5,('call' if text[p]==0xe8 else 'jmp',p+5+i32(p+1)))
  require(found is not None and found[0]<=len(text),('unsupported exact instruction',hex(p)))
  result[p]=found;p=found[0]
 for pc,(end,op) in result.items():
  if op[0] in ('call','jmp','je'):
   require(op[1] in result,'target is not an exact instruction boundary')
   if op[0]=='call':require(result[op[1]][1]==('push_rbp',),'call target not frame entry')
 require(p==len(text),'complete decoder');return result

def execute(decoded,entry,arg,visited):
 # Entry [rsp] contains caller return marker. Absolute base unspecified;
 # relative offsets assume SysV entry rsp %16 == 8 and >=64KiB valid own stack.
 regs={r:UNK for r in ('rax','rcx','rdx','rdi','rsi','rsp','rbp')}
 regs.update(rsp=Ptr(0),rbp=SAVED_RBP,rdi=arg);mem={0:Ret(None)};flags={'cf':None,'zf':None};pc=entry;steps=0;min_sp=0;calls=[];depth=0;maxdepth=0;expected_returns=[(0,Ret(None))]
 def addr(base,disp=0):
  p=regs[base];require(isinstance(p,Ptr),'nonstack memory/address expression');return p.offset+disp
 def access(a,allow_return=False):
  require(type(a) is int and a%8==0 and -65536<=a and addr('rsp')<=a<=(0 if allow_return else -8),'stack access outside assumed private stack')
 def get(a,probe=False,allow_return=False):
  access(a,allow_return)
  if probe:return mem.get(a,UNK)
  require(a in mem and mem[a] is not UNK,'unexpected uninitialized stack value');return mem[a]
 def put(a,v,is_return=False):
  access(a);require(not isinstance(v,Ret) or is_return,'return marker copied as data')
  require(not isinstance(mem.get(a),Ret),'return address overwrite');mem[a]=v
 def push(v,is_return=False):
  nonlocal min_sp
  a=addr('rsp')-8;regs['rsp']=Ptr(a);min_sp=min(a,min_sp);put(a,v,is_return)
 def pop(allow_return=False):
  a=addr('rsp');v=get(a,allow_return=allow_return);mem.pop(a);regs['rsp']=Ptr(a+8);return v
 while True:
  require(pc in decoded and steps<5000,'termination or instruction boundary');visited.add(pc);steps+=1
  nxt,op=decoded[pc];kind=op[0];args=op[1:];pc=nxt
  if kind=='push_rbp':push(regs['rbp'])
  elif kind=='mov':regs[args[0]]=regs[args[1]]
  elif kind=='sub_rsp':
   amount=args[0];require(0<amount<=65536 and amount%8==0,'noncanonical stack reserve')
   nr=addr('rsp')-amount;require(nr>=-65536,'stack limit');regs['rsp']=Ptr(nr);min_sp=min(nr,min_sp);flags={'cf':None,'zf':None}
  elif kind=='probe':regs['rax']=get(addr('rsp'),probe=True)
  elif kind=='imm':regs[args[0]]=args[1]
  elif kind=='store':put(addr(args[0],args[2]),regs[args[1]])
  elif kind=='load':regs[args[0]]=get(addr(args[1],args[2]))
  elif kind=='lea':regs[args[0]]=Ptr(addr(args[1],args[2]))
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
   require((8+addr('rsp'))%16==0,'SysV call alignment');push(Ret(nxt),True);expected_returns.append((addr('rsp'),Ret(nxt)));calls.append(args[0]);pc=args[0];depth+=1;maxdepth=max(maxdepth,depth)
   require(depth<=3,'exact bounded call depth')
  elif kind=='leave':
   bp=addr('rbp');require(addr('rsp')<=bp<=-8,'leave outside private frame');regs['rsp']=Ptr(bp);regs['rbp']=pop()
  elif kind=='ret':
   location=addr('rsp');ret=pop(True);require(isinstance(ret,Ret) and expected_returns and expected_returns.pop()==(location,ret),'actual matched call/return token')
   if ret.address is None:
    require(depth==0 and not expected_returns and regs['rsp']==Ptr(8) and regs['rbp'] is SAVED_RBP,'caller stack/RBP preserved');require(type(regs['rax']) is int and 0<=regs['rax']<=U64,'return must be concrete full u64');return regs['rax'],steps,min_sp,calls,maxdepth
   require(depth>0,'call depth mismatch');depth-=1;pc=ret.address
  else:raise Reject('unmodeled operation')

def verify(text,syms,expected):
 dec=decode(text);vis=set();stats=[];routes=Counter()
 for role,val in zip(EXPORTS[:2],[8559,len(expected)]):
  got,steps,sp,calls,depth=execute(dec,syms[role][0],UNK,vis);require(got==val,('length mismatch',role,got));stats.append((steps,sp,depth))
 for idx,val in enumerate(expected):
  got,steps,sp,calls,depth=execute(dec,syms[EXPORTS[2]][0],idx,vis);require(got==val,('valid word mismatch',idx,got,val));require(len(calls)==2,'exact routing calls');routes[calls[1]]+=1;stats.append((steps,sp,depth))
 # One symbolic range, all 2^64-1070 invalid indices; no sampling.
 got,steps,sp,calls,depth=execute(dec,syms[EXPORTS[2]][0],Span(len(expected),U64),vis)
 require(got==0 and len(calls)==1,'complete invalid interval must return zero without leaf call');stats.append((steps,sp,depth))
 require(vis==set(dec),('unreached exact machine instruction',len(dec)-len(vis)))
 return {'decoded_macro_instructions':len(dec),'all_decoded_offsets_reached':True,'executed_model_steps':sum(x[0] for x in stats),'max_path_steps':max(x[0] for x in stats),'max_private_stack_bytes':-min(x[1] for x in stats),'max_call_depth':max(x[2] for x in stats),'valid_singletons':len(expected),'invalid_interval':[str(len(expected)),str(U64)],'invalid_interval_cardinality':str((1<<64)-len(expected)),'invalid_symbolic_path_steps':steps,'invalid_symbolic_path_calls':len(calls),'actual_leaf_dispatch_counts':{str(k):v for k,v in sorted(routes.items())},'modeled_result_all_u64_index_inputs':True,'modeled_stack_RSP_RBP_preserved':True,'modeled_stack_only_memory':True,'modeled_matched_call_return_tokens':True,'modeled_lengths_exact':True}

def main():
 raw=Path(sys.argv[1]).read_bytes();resource=Path(sys.argv[2]).read_bytes()
 require(sha(raw)==PIN and sha(resource)==DESCRIPTOR_PIN and len(resource)==8559,'exact observed bytes only')
 text,syms=inventory(raw);require(sha(text)==TEXT_PIN,'exact live RX text pin')
 expect=[int.from_bytes(resource[i:i+8].ljust(8,b'\0'),'little') for i in range(0,len(resource),8)]
 started=time.monotonic_ns();result=verify(text,syms,expect)
 print(json.dumps({'result':result,'elapsed_ns':time.monotonic_ns()-started},sort_keys=True),flush=True)
 # Mutations are nonexecuted temporary byte values, never admitted proof objects.
 mutation=[]
 for name,offset,new in [('unsigned-to-equality',0x99,0x94),('invalid-zero-to-one',0xd6,1),('unknown-opcode',0,0x90),('jump-into-instruction',0xaa,0x22),('wrong-word',0x6e9,0x7a),('out-of-frame-stack-store',0x83,0x80)]:
  m=bytearray(text);m[offset]=new
  try:verify(bytes(m),syms,expect)
  except Reject as e:mutation.append({'case':name,'offset':offset,'old':text[offset],'new':new,'rejected':True,'diagnostic':str(e)})
  else:raise Reject(('mutant unexpectedly verified',name))
 final={'schema':'hepta.hia.experimental.exact-resource-machine-model.v1','source':'actual unchanged external #1501 v8 resource, native B3 emitted object and independently validated identical loaded text in #1517/#1519','object_sha256':PIN,'text_sha256':TEXT_PIN,'text_bytes':len(text),'descriptor_sha256':DESCRIPTOR_PIN,'descriptor_bytes':len(resource),'exports':{k:{'entry':v[0],'size':v[1]} for k,v in syms.items()},'result':result,'nonexecuted_mutation_controls':mutation,'all_mutations_rejected':True,'scope':'closed finite exact x64 spells; independent all u64 result/termination model, stack-only modeled memory and RBP/RSP; assumes ISA semantics, 64KiB mapped valid stack, SysV alignment, no async exceptions or adversarial hardware; no general machine safety, other programs, installed authority or production claim'}
 Path(sys.argv[3]).write_text(json.dumps(final,sort_keys=True,indent=2)+'\n');print(json.dumps(final,sort_keys=True))
if __name__=='__main__':main()
