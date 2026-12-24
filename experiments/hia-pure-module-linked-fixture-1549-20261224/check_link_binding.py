"""Independent finite source equivalence and actual direct object's relative call binding.
No external symbol execution/authority or general ELF or machine refinement."""
import argparse,gzip,hashlib,json,struct,sys
from pathlib import Path
def req(x,m):
 if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
class ELF:
 def __init__(self,b,kind):
  req(b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(kind,62),'exact ELF64 x64 object/shared');self.b=b
  at=struct.unpack_from('<Q',b,40)[0];size,n,names=struct.unpack_from('<HHH',b,58);req(size==64 and 0<names<n and at+n*size<=len(b),'section extent')
  self.sec=[struct.unpack_from('<II4QII2Q',b,at+64*i) for i in range(n)];strs=self.data(self.sec[names]);self.by={self.string(strs,s[0]):s for s in self.sec};t=self.by['.text'];req(t[2]&4 and not t[2]&1,'RX text')
  self.syms=self.symbol_table('.symtab');self.defs={n:(v,sz,s) for n,i,s,v,sz in self.syms if s and i&15==2 and sz}
  if kind==3:
   po=struct.unpack_from('<Q',b,32)[0];pe,pn=struct.unpack_from('<HH',b,54);req(pe==56 and po+pe*pn<=len(b),'program headers');ph=[struct.unpack_from('<II6Q',b,po+pe*i) for i in range(pn)];req(not any(t==1 and fl&3==3 for t,fl,*_ in ph) and any(t==0x6474e551 and not fl&1 for t,fl,*_ in ph),'no RWX or executable stack')
 def data(self,s):
  req(s[4]+s[5]<=len(self.b),'section byte extent');return self.b[s[4]:s[4]+s[5]]
 @staticmethod
 def string(b,n):
  req(0<=n<len(b),'name offset');end=b.find(b'\0',n);req(end>=n,'name terminator');return b[n:end].decode()
 def symbol_table(self,name):
  s=self.by[name];req(s[9]==24 and s[5]%24==0,'symtab extent');names=self.data(self.sec[s[6]]);return [(self.string(names,n),i,ss,v,sz) for n,i,o,ss,v,sz in struct.iter_unpack('<IBBHQQ',self.data(s))]
def bind(obj,shared):
 o=ELF(obj,1);s=ELF(shared,3);text=o.data(o.by['.text']);actual=s.data(s.by['.text']);base=s.by['.text'][3];req(len(text)==len(actual) and set(o.defs)==set(s.defs)=={'work','__hia_native_fn_0','__hia_native_fn_1'},'exact function inventory/text size')
 req(all(s.defs[name][0]-base==v and s.defs[name][1]==sz for name,(v,sz,_) in o.defs.items()),'exact all function extents')
 rels=list(struct.iter_unpack('<QQq',o.data(o.by['.rela.text'])));req(len(rels)==4,'four exact relative call sites');inv=bytearray(actual);internal=[];stubs=[];mut=[];seen=set()
 for off,info,add in rels:
  req(info&0xffffffff==4 and add==-4 and 0<off<len(text)-3 and off not in seen and text[off-1:off+4]==b'\xe8\0\0\0\0' and actual[off-1]==0xe8,'exact PLT32 call placeholder');seen.add(off)
  name=o.syms[info>>32][0];dest=base+off+4+struct.unpack_from('<i',actual,off)[0];inv[off:off+4]=text[off:off+4]
  callers=[x for x,(a,n,_) in o.defs.items() if a<=off-1<a+n];req(len(callers)==1,'call resides in exact function span')
  if name in o.defs:
   req(dest==s.defs[name][0],'resolved actual internal CALL target mismatch');internal.append({'caller':callers[0],'callee':name,'object_displacement_offset':off,'linked_target':dest})
  else:
   req(name=='abort' and s.by['.plt'][3]<=dest<s.by['.plt'][3]+s.by['.plt'][5],'expected defensive non-user abort PLT stub');stubs.append({'caller':callers[0],'symbol':name,'linked_plt_address':dest,'observed_external_call_executed':False})
 req(bytes(inv)==text and {(x['caller'],x['callee']) for x in internal}=={('work','__hia_native_fn_0'),('__hia_native_fn_0','__hia_native_fn_1')} and len(stubs)==2,'exact raw/linked inverse bytes and two internal call chain')
 plt=list(struct.iter_unpack('<QQq',s.data(s.by['.rela.plt'])));dyn=s.symbol_table('.dynsym');req(len(plt)==1 and plt[0][1]&0xffffffff==7 and dyn[plt[0][1]>>32][0]=='abort','only unresolved external defensive PLT symbol')
 return {'stock_object_sha256':sha(obj),'stock_shared_sha256':sha(shared),'object_text_sha256':sha(text),'linked_text_sha256':sha(actual),'internal_calls':internal,'defensive_abort_PLT_stubs':stubs,'all_nonrelocation_text_bytes_equal':True,'module_user_source_contains_no_external_call':True,'full_machine_refinement_proved':False},s.by['.text'][4]
def main():
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--z3-package',type=Path,required=True);a=p.parse_args();sys.path.insert(0,str(a.z3_package.resolve()));import z3 as z
 req(z.get_version_string()=='4.15.4','pinned solver');d=a.output;raw=gzip.decompress((d/'PUBLIC_REPORT.json.gz').read_bytes());r=json.loads(raw);core=(d/'linked-core.json').read_bytes();obj=(d/'modules.o').read_bytes();shared=(d/'modules.so').read_bytes()
 req(r['status']=='ACTUAL_ORIGINAL_STOCK_PURE_TWO_MODULE_IMPORT_LINK_MACHINE_PASS' and r['linked_core']['sha256']==sha(core) and r['builds']['object']['binding']['artifact_sha256']==sha(obj) and r['builds']['shared']['binding']['artifact_sha256']==sha(shared),'exact actual prior terminal artifact pins')
 x=json.loads(core);fns={f['name']:f for f in x['functions']};req(set(fns)=={'work','f1'} and x['exports']==['work'],'exact linked Core inventory')
 def evalfn(name,argument,active):
  req(name not in active and name in fns,'acyclic exact Core function');f=fns[name];req(len(f['params'])==1 and f['params'][0]['type']=='u32' and f['returns']==['u32'] and not f['effects'] and len(f['blocks'])==1,'pure exact primitive function');b=f['blocks'][0];req(f['params']==b['params'] and b['term']['op']=='ret','block signature');v={f['params'][0]['name']:argument}
  for op in b['ops']:
   req(len(op['out'])==1 and op['out'][0]['type']=='u32','one pure u32 result');a=[v[k] for k in op['args']]
   if op['op']=='const':req(not a and op['attrs']=={'value':7},'exact constant seven');w=z.BitVecVal(7,32)
   elif op['op']=='int.add.wrap':req(len(a)==2 and op['attrs']=={},'exact wrapping add');w=a[0]+a[1]
   elif op['op']=='call':req(len(a)==1 and op['attrs']=={'function':'f1'},'exact graph imported provider target');w=evalfn('f1',a[0],active|{name})
   else:raise ValueError('unexpected pure Core op')
   v[op['out'][0]['name']]=w
  return v[b['term']['values'][0]]
 v=z.BitVec('input',32);s=z.Solver();s.add(evalfn('work',v,set())!=v+7);req(s.check()==z.unsat,'all input linked Core arithmetic equivalence')
 binding,off=bind(obj,shared);mutants=[]
 for call in binding['internal_calls']:
  changed=bytearray(shared);changed[off+call['object_displacement_offset']]^=1
  try:bind(obj,bytes(changed))
  except ValueError as exc:mutants.append({'changed_call':call,'refusal':str(exc),'executed':False})
  else:raise ValueError('mutated call target admitted')
 out={'status':'ORIGINAL_PURE_LINKED_CORE_AND_MACHINE_CALL_BINDING_PASS','actual_terminal_sha256':sha(raw),'linked_core_sha256':sha(core),'all_input_linked_u32_Core_equivalence_to_x_plus_7_counterexample':'unsat','binding':binding,'independent_changed_call_controls':mutants,'scope':'exact already observed artifact source semantics and two internal call relocations only; no external execution or generic machine proof'}
 print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main()
