"""Actual ordinary VM executes pure HIA raw parser+encoder only; target static proofs only."""
from pathlib import Path
import hashlib,json,sys,collections,gzip,itertools
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import execute_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import write_elf_object
from bind_static import bind,req,sha
from proof import core_shape,proof,calc
H=Path(__file__).resolve().parent;wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();h=lambda p:sha(p.read_bytes());MASK=(1<<64)-1
def main():
 out=Path(sys.argv[1]);out.mkdir()
 grammar=json.loads((H/'grammar.json').read_bytes());P=bytes.fromhex(grammar['prefix_hex']);M=bytes.fromhex(grammar['middle_hex']);S=bytes.fromhex(grammar['suffix_hex']);OP=[x.encode() for x in grammar['opcodes']]
 raw=(H/'encoder.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='72f5880ecabfdc8d60de2c67d814b651e620b674fda316520908327f7143a434','exact HIA authored source encoder Core')
 # Actual ordinary Direct static native encoder object only; it is never linked, loaded, or executed.
 obj=emit_program_machine(core).object_bytes;(out/'encoder-static.o').write_bytes(obj)
 counts=collections.Counter();steps=collections.Counter();maxes={}
 def vm(name,args):
  r=execute_program(core,name,list(args));req(r['status']=='returned','actual existing ordinary VM returned pure HIA source function')
  k=r.get('steps',0)
  counts[name]+=1;steps[name]+=k;maxes[name]=max(maxes.get(name,0),k)
  return r['result']
 def parse(src):
  state=vm('raw_start',[61]);trace=[]
  for i in range(0,len(src),32):
   b=src[i:i+32];w=[int.from_bytes(b[j:j+8],'little') for j in range(0,32,8)];prev=state;state=vm('raw_feed',[61,state,len(b),*w]);trace.append({'offset':i,'chunk_hex':b.hex(),'words':w,'before':prev,'after':state})
   if state==MASK:break
  desc=vm('raw_finish',[61,state]);return desc,trace,state
 sources=[];objects={};ordinary_vm=[]
 # All 36 operation pairs rather than original factor/two-call family.
 for h_op,o_op in itertools.product(range(1,7),repeat=2):
  src=P+OP[h_op-1]+M+OP[o_op-1]+S;name=f'op{h_op}-{o_op}'
  desc,trace,state=parse(src);req(desc==h_op|(o_op<<3),'actual HIA raw descriptor derived from bytes')
  # ordinary source Core is only independent oracle after actual pure HIA source parse.
  c=assemble_program(src);_,ho,oo=core_shape(c.canonical_bytes);req((ho,oo)==(h_op,o_op) and desc==ho|(oo<<3),'actual raw descriptor independently ordinary Core')
  (out/(name+'.hepta')).write_bytes(src);(out/(name+'.core.json')).write_bytes(c.canonical_bytes)
  # Ordinary VM provides an independent finite source sanity check, not native target execution.
  for v in [(0,1,2),(1,2,3),(MASK,2,1),(1<<63,MASK,3)]:
   r=execute_program(c,'outer',list(v));want=calc(oo,calc(ho,v[0],v[1]),v[2])&MASK
   req(r['status']=='returned' and r['result']==want,'actual ordinary source VM semantic sanity');ordinary_vm.append({'source':name,'inputs':v,'actual':r['result'],'expected':want})
  sources.append({'source':name,'source_sha256':sha(src),'core_sha256':c.sha256,'actual_native_language_descriptor':desc,'raw_feed_trace':trace,'actual_raw_finish_state':state,'ordinary_vm_semantic_only':True})
  for layout in (0,1):
   n=vm('emit_word',[62,desc,layout,0]);meta={k:vm('emit_word',[62,desc,layout,q]) for k,q in [('helper_offset',4),('outer_offset',5),('helper_size',6),('outer_size',7)]}
   words=[vm('emit_word',[62,desc,layout,q]) for q in (1,2,3)];req(21<=n<=23 and words[-1]>>(8*(n-16))==0,'actual packed byte extent and zero padding')
   text=b''.join(v.to_bytes(8,'little') for v in words)[:n];req(vm('emit_word',[62,desc,layout,8])==MASK,'actual explicit VM word end refusal')
   syms=[{'name':k,'offset':meta[k+'_offset'],'size':meta[k+'_size'],'global':k=='outer'} for k in ('helper','outer')]
   elf=write_elf_object(text,syms,[],text_alignment=16);label=name+'-layout'+str(layout);(out/(label+'.o')).write_bytes(elf)
   x=proof(c.canonical_bytes,elf,out,label);req(x['machine_hex']==text.hex(),'actual authored VM machine words exact independently bound ELF')
   objects[label]={'source':name,'descriptor':desc,'layout':layout,'native_language_vm_words':words,'native_language_vm_layout':meta,'actual_machine_hex':text.hex(),'proof':x}
 # Distinct profile grammar negatives only, not old rejected arg/return sources.
 src=P+OP[0]+M+OP[1]+S
 neg=[]
 for name,bad in [('unsupported_op',src.replace(b'int.add.wrap',b'int.div.wrap')),('unterminated',src[:-1]),('CRLF',src.replace(b'\n',b'\r\n')),('extra_space',src.replace(b'  r:u64',b'   r:u64')),('extra_suffix',src+b' '),('unknown_module',src.replace(b'wrap_call_once',b'wrong_module')),('wrong_version',src.replace(b'hia-asm.v1',b'hia-asm.v3')),('wrong_opcode_suffix',src.replace(b'int.sub.wrap',b'int.sub.checked')),('empty',b'')]:
  d,trace,st=parse(bad);req(d==MASK,'actual explicit raw wrapping grammar refused '+name);neg.append({'name':name,'raw_hex':bad.hex(),'trace':trace,'terminal':st,'actual':d,'not_target_codegen':True})
 invalid=[]
 for k,a in [('raw_start',[60]),('raw_feed',[61,0,0,0,0,0,0]),('raw_feed',[61,0,33,0,0,0,0]),('raw_feed',[61,0,1,0x6868,0,0,0]),('raw_feed',[61,1<<29,1,104,0,0,0]),('raw_finish',[61,0]),('emit_word',[62,0,0,0]),('emit_word',[62,7,0,0]),('emit_word',[62,1|(7<<3),0,0]),('emit_word',[62,1|(1<<3)|(1<<6),0,0]),('emit_word',[62,9,2,0]),('emit_word',[63,9,0,0])]:
  got=vm(k,a);req(got==MASK,'actual new explicit malformed native transport');invalid.append({'name':k,'args':a,'actual':got})
 # Static-only negative machine controls in new one-call graph, never target execute/mapping.
 label='op1-1-layout0';x=objects[label];obj=(out/(label+'.o')).read_bytes();raw=(out/'op1-1.core.json').read_bytes();text,b=bind(obj);off=b['text_offset'];hp=b['spans']['helper']['offset'];pc=x['proof']['static_stack_model']['call_displacement']['pc'];nextpc=pc+5
 m=bytearray(obj);m[off+hp+4]=41 # helper ADD -> SUB, independent concrete SAT.
 mutants=[{'name':'helper_add_to_sub','actual_static_proof':proof(raw,bytes(m),out,'mutant_helper_add_to_sub',True),'not_executed':True}]
 for case,mut in [('call_mid_helper',lambda b:b.__setitem__(slice(off+pc+1,off+pc+5),(hp+1-nextpc).to_bytes(4,'little',signed=True))),('call_recursive',lambda b:b.__setitem__(slice(off+pc+1,off+pc+5),(0-nextpc).to_bytes(4,'little',signed=True))),('call_outside',lambda b:b.__setitem__(slice(off+pc+1,off+pc+5),(len(text)+1-nextpc).to_bytes(4,'little',signed=True))),('pop_instead_of_push',lambda b:b.__setitem__(off,91)),('premature_ret',lambda b:b.__setitem__(off+1,195)),('memory_modrm',lambda b:b.__setitem__(off+hp+2,0x38))]:
  m=bytearray(obj);mut(m)
  try:proof(raw,bytes(m),out,'mutant_'+case)
  except ValueError as e:mutants.append({'name':case,'actual_static_decoder_refusal':str(e),'not_executed':True})
  else:raise ValueError('malformed target unexpectedly admitted '+case)
 report={'status':'ACTUAL_HIA_ORDINARY_VM_RAW_ONE_CALL_WRAP_STATIC_PROOF','native_language_source_sha256':sha((H/'encoder.hepta').read_bytes()),'native_language_core_sha256':core.sha256,'actual_encoder_direct_static_object_sha256':sha(obj if False else (out/'encoder-static.o').read_bytes()),'grammar_sha256':h(H/'grammar.json'),'actual_vm_calls':dict(counts),'actual_vm_steps':dict(steps),'actual_vm_max_steps':maxes,'actual_raw_sources':sources,'actual_static_objects':objects,'actual_static_proof_queries':sum(len(x['proof']['queries']) for x in objects.values()),'actual_ordinary_source_vm_checks':ordinary_vm,'raw_refusals':neg,'explicit_invalid_controls':invalid,'static_mutants':mutants,'target_execution':False,'target_loader_or_mapping':False,'prior_two_call_profiles_changed':False,'no_host_machine_instruction_selection':True,'ordinary_default_changed':False,'production':False,'native_B3':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps({k:v for k,v in report.items() if k not in ('actual_raw_sources','actual_static_objects','actual_ordinary_source_vm_checks','raw_refusals','explicit_invalid_controls','static_mutants')},sort_keys=True))
if __name__=='__main__':main()
