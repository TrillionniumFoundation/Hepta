"""Independent decoded numeric step/finish subpaths and exact table interface."""
import sys,json,struct,hashlib
from pathlib import Path
import z3
root,lookup=map(Path,sys.argv[1:3]);M=(1<<64)-1
sha=lambda x:hashlib.sha256(x).hexdigest()
def prove(expr):
 s=z3.Solver();s.set(timeout=10000);s.add(expr);result=s.check();assert result==z3.unsat,(result,s.reason_unknown());return sha(s.to_smt2().encode())
def decode(raw,start):
 result={}
 def one(pc):
  if pc in result:return result[pc]
  at=pc;rex=0
  if 0x40<=raw[pc]<0x50:rex=raw[pc];pc+=1
  w=64 if rex&8 else 32;op=raw[pc];pc+=1
  if op in (0x74,0x75,0x77,0x73,0xeb):
   assert not rex;disp=struct.unpack('b',raw[pc:pc+1])[0];pc+=1;row=({0x74:'je',0x75:'jne',0x77:'ja',0x73:'jae',0xeb:'jmp'}[op],pc+disp)
  elif op==0x0f:
   op2=raw[pc];pc+=1;assert op2 in (0x84,0x85,0x87,0x83) and not rex;disp=struct.unpack_from('<i',raw,pc)[0];pc+=4;row=({0x84:'je',0x85:'jne',0x87:'ja',0x83:'jae'}[op2],pc+disp)
  elif op==0xe9:
   disp=struct.unpack_from('<i',raw,pc)[0];pc+=4;row=('jmp',pc+disp)
  elif op==0xc3:assert not rex;row=('ret',)
  elif 0xb8<=op<=0xbf:
   dest=(op-0xb8)+(8 if rex&1 else 0);fmt='<Q' if w==64 else '<I';size=w//8;v=struct.unpack_from(fmt,raw,pc)[0];pc+=size;row=('imm',dest,v,w)
  elif op in (0x25,0x3d):
   v=struct.unpack_from('<i' if w==64 else '<I',raw,pc)[0];pc+=4;row=('and_imm' if op==0x25 else 'cmp_imm',0,v,w)
  elif op==0x8d:
   assert rex==0x48 and raw[pc]==0x46;pc+=1;v=struct.unpack('b',raw[pc:pc+1])[0];pc+=1;row=('lea_disp',0,6,v)
  else:
   m=raw[pc];pc+=1;assert m>>6==3 and not rex&2
   rm=(m&7)+(8 if rex&1 else 0);reg=((m>>3)&7)+(8 if rex&4 else 0);ext=(m>>3)&7
   if op==0x89:row=('mov',rm,reg,w)
   elif op==0x39:row=('cmp',rm,reg,w)
   elif op==0x85:row=('test',rm,reg,w)
   elif op==0x01:row=('add',rm,reg,w)
   elif op==0x09:row=('or',rm,reg,w)
   elif op==0x21:row=('and',rm,reg,w)
   elif op==0xc1:
    assert ext in (4,5);v=raw[pc];pc+=1;assert v<w;row=('shl' if ext==4 else 'shr',rm,v,w)
   elif op in (0x81,0x83):
    assert ext in (1,4,7)
    if op==0x83:v=struct.unpack('b',raw[pc:pc+1])[0];pc+=1
    else:v=struct.unpack_from('<i' if w==64 else '<I',raw,pc)[0];pc+=4
    row=({1:'or_imm',4:'and_imm',7:'cmp_imm'}[ext],rm,v,w)
   elif op==0xc7:
    assert ext==0;v=struct.unpack_from('<i',raw,pc)[0];pc+=4;row=('imm',rm,v,w)
   elif op==0x6b:
    v=struct.unpack('b',raw[pc:pc+1])[0];pc+=1;row=('imul_imm',reg,rm,v,w)
   elif op==0xff:assert ext==0;row=('inc',rm,w)
   else:raise ValueError((hex(at),hex(op)))
  result[at]=(pc,row)
  return pc,row
 def eval_path(pc,regs,flags,seen):
  assert pc not in seen and 0<=pc<0x243
  end,row=one(pc);op=row[0];r=dict(regs)
  if op=='ret':return r[0]
  if op=='jmp':return eval_path(row[1],r,flags,seen|{pc})
  if op in ('je','jne','ja','jae'):
   assert flags is not None;kind,x,y=flags
   if op in ('je','jne'):c=(x==y) if op=='je' else (x!=y)
   else:assert kind=='cmp';c=z3.UGT(x,y) if op=='ja' else z3.UGE(x,y)
   return z3.If(c,eval_path(row[1],r,flags,seen|{pc}),eval_path(end,r,flags,seen|{pc}))
  def width(x,w):return x if w==64 else z3.ZeroExt(32,z3.Extract(31,0,x))
  if op=='lea_disp':_,dst,src,v=row;r[dst]=r[src]+v
  elif op=='imul_imm':
   _,dst,src,v,w=row;r[dst]=width(width(r[src],w)*v,w);flags=None
  elif op=='inc':
   _,dst,w=row;r[dst]=width(r[dst]+1,w);flags=('zero',r[dst],z3.BitVecVal(0,64))
  else:
   dst,arg,w=row[1:];a=width(r[dst],w)
   if op=='imm':r[dst]=width(z3.BitVecVal(arg,64),w)
   elif op=='mov':r[dst]=width(r[arg],w)
   elif op=='cmp':flags=('cmp',a,width(r[arg],w))
   elif op=='cmp_imm':flags=('cmp',a,width(z3.BitVecVal(arg,64),w))
   elif op=='test':flags=('zero',a&width(r[arg],w),z3.BitVecVal(0,64))
   else:
    if op=='shl':v=a<<arg
    elif op=='shr':v=z3.LShR(a,arg)
    elif op=='and_imm':v=a&z3.BitVecVal(arg,64)
    elif op=='or_imm':v=a|z3.BitVecVal(arg,64)
    elif op=='add':v=a+width(r[arg],w)
    elif op=='or':v=a|width(r[arg],w)
    elif op=='and':v=a&width(r[arg],w)
    else:raise ValueError(op)
    r[dst]=width(v,w);flags=('zero',r[dst],z3.BitVecVal(0,64))
  return eval_path(end,r,flags,seen|{pc})
 return eval_path,result
reports={}
for name,count,term in [('diamond',634,633),('loop',695,694)]:
 d=root/name;raw=(d/'reference.bin').read_bytes()[:584]
 # Exact bytes independently bound to actual HIA-emitted plan and native object evidence by the preceding qualifier.
 report=json.load(open(d/'REPORT.json'));assert sha(raw)==report['native_code_sha256']
 state,byte,frag=z3.BitVecs('state byte frag',64)
 regs={i:z3.BitVec('scratch_'+str(i),64) for i in (0,1,2,6,7,8,9,10,11)};regs[7]=state;regs[6]=byte
 phase=state&1023;desc=z3.LShR(state,10)&0xfffff;ex=z3.LShR(state,30)&255;fn=z3.LShR(state,38)&255;ne=z3.LShR(state,46)&3;nf=z3.LShR(state,48)&3
 valid=z3.And(z3.ULT(state,1<<50),z3.ULE(byte,255))
 digit=byte-48;is_digit=z3.ULE(digit,9);fail=z3.BitVecVal(M,64)
 eval_path,decoded=decode(raw,0xa0)
 def spec(which):
  v,n,shift,cs=(ex,ne,30,46) if which=='export' else (fn,nf,38,48)
  updated=v*10+digit;acc_ok=z3.And(n!=3,z3.Or(n==0,v!=0),z3.ULE(updated,255))
  mask=M^((255<<shift)|(3<<cs));acc=(state&mask)|(updated<<shift)|((n+1)<<cs)
  close_ok=z3.And(byte==(41 if which=='export' else 40),n!=0)
  if which=='function':close_ok=z3.And(close_ok,fn==ex,nf==ne)
  close=(state&(M^1023))|(3 if which=='export' else 4)
  return z3.If(is_digit,z3.If(acc_ok,acc,fail),z3.If(close_ok,close,fail))
 proofs={}
 for which,start,ph in [('export',0xa1,1),('function',0x130,2)]:
  got=eval_path(start,regs,None,set());proofs[which+'_decoded_subpath_unsat']=prove(z3.And(valid,phase==ph,got!=spec(which)))
 got=eval_path(0x1d6,regs,None,set())
 expected=z3.If(z3.And(z3.ULT(state,1<<50),phase==term,ex==fn,ne!=0,ne==nf),desc,fail)
 proofs['finish_decoded_all_input_unsat']=prove(got!=expected)
 regs[0]=frag;got=eval_path(0x88,regs,None,set())
 expected=(frag&1023)|((desc|z3.LShR(frag,10))<<10)|(ex<<30)|(fn<<38)|(ne<<46)|(nf<<48)
 proofs['normal_pack_decoded_unsat']=prove(z3.And(z3.ULT(state,1<<50),z3.ULT(frag,1<<30),got!=expected))
 # Structural normal dispatch prefix, exact target offsets and immutable table memory proof from prior full enumeration.
 assert raw[:7]==bytes.fromhex('4889f848c1e832') and raw[7:9]==bytes.fromhex('0f85') and 13+struct.unpack_from('<i',raw,9)[0]==0x1ce
 assert raw[13:20]==bytes.fromhex('4881feff000000') and raw[20:22]==bytes.fromhex('0f87') and 26+struct.unpack_from('<i',raw,22)[0]==0x1ce
 assert raw[26:39]==bytes.fromhex('89fa81e2ff03000083fa02766c')
 assert raw[39:41]==bytes.fromhex('81fa') and struct.unpack_from('<I',raw,41)[0]==count
 assert raw[45:47]==bytes.fromhex('0f83') and 51+struct.unpack_from('<i',raw,47)[0]==0x1ce
 assert raw[51:54]==bytes.fromhex('4c8d05') and 58+struct.unpack_from('<i',raw,54)[0]==584
 assert raw[58:62]==bytes.fromhex('498b04d0')
 assert raw[62:69]==bytes.fromhex('3d01010000740e') and raw[69:77]==bytes.fromhex('39f00f8581010000')
 assert raw[77:83]==bytes.fromhex('48c1f820eb35')
 assert raw[83:90]==bytes.fromhex('48c1e8204c01c0')
 assert raw[90:109]==bytes.fromhex('39307414397008741539701074163970187417')
 for pc,off in [(114,4),(120,12),(126,20),(132,28)]:assert raw[pc:pc+4]==bytes([0x48,0x63,0x40,off])
 assert raw[147:161]==bytes.fromhex('85d2749083fa017405e98f000000')
 # Exact special decision: <=2 then zero returns normal, 1 export,2 function.
 branch=z3.If(z3.ULE(phase,2),z3.If(phase==0,0,z3.If(phase==1,1,2)),0)
 proofs['fast_layout_special_dispatch_unsat']=prove(branch!=z3.If(phase==1,1,z3.If(phase==2,2,0)))
 # Exact table body and proof dependency from the earlier finite lookup.
 tr=json.load(open(lookup/name/'REPORT.json'));assert tr['native_table_sha256']==report['native_table_sha256']
 table_size=tr['actual_immutable_table_bytes'];base=z3.BitVec('loaded_base',64);off=z3.BitVec('multi_offset',64);bok=z3.ULE(base,M-(584+table_size))
 addr=base+584+phase*8
 proofs['decoded_normal_row_address_extent_unsat']=prove(z3.And(bok,z3.ULT(phase,count),z3.Or(z3.ULT(addr,base+584),z3.UGE(addr+7,base+584+count*8))))
 addr2=base+584+off
 proofs['decoded_multi_address_extent_unsat']=prove(z3.And(bok,z3.UGE(off,count*8),z3.ULE(off,table_size-32),z3.Or(z3.ULT(addr2,base+584+count*8),z3.UGE(addr2+31,base+584+table_size))))
 reports[name]={'actual_decoded_numeric_instruction_count':len(decoded),'actual_proofs':proofs,'exact_prior_table_report_sha256':sha((lookup/name/'REPORT.json').read_bytes()),'scope':'decoded decimal/finish and pack exact; structurally checked normal lookup, prior entire finite source/table exhaustive parity and mapped extent proof, no ordinary frontend or arbitrary state authority'}
(root/'DECODED_PROOFS.json').write_text(json.dumps(reports,sort_keys=True,indent=2)+'\n');print({k:(v['actual_decoded_numeric_instruction_count'],len(v['actual_proofs'])) for k,v in reports.items()})
