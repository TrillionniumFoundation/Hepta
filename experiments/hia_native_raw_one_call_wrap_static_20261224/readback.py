"""Static independent actual VM source-state and exact machine proof readback, no target execution."""
from pathlib import Path
import json,hashlib,z3,gzip,sys
from hepta.hia_agent_assembly import assemble_program
from proof import core_shape,run_static,calc,CALLEE
from bind_static import bind,req
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
g=json.loads((H/'grammar.json').read_bytes());P=bytes.fromhex(g['prefix_hex']);M=bytes.fromhex(g['middle_hex']);S=bytes.fromhex(g['suffix_hex']);OP=[x.encode() for x in g['opcodes']];literals={0:P,2:M,4:S}
# Independently construct explicit dictionary for raw opcode-prefix nodes.
prefixes=[b'']
for op in OP:
 for i in range(1,len(op)+1):
  if op[:i] not in prefixes:prefixes.append(op[:i])
def model(state,ch):
 if state==MASK or state>>29 or ch>127:return MASK
 phase=state&7;idx=(state>>3)&511;desc=(state>>12)&63;count=(state>>18)&2047
 if count>=1024 or phase>4:return MASK
 if phase in literals:
  lit=literals[phase]
  if idx>=len(lit) or ch!=lit[idx]:return MASK
  idx+=1
  if idx==len(lit):phase+=1;idx=0
 else:
  if idx>=len(prefixes):return MASK
  v=prefixes[idx]
  if ch==40 and v in OP:
   op=OP.index(v)+1;desc=op if phase==1 else desc|(op<<3);phase+=1;idx=1
  else:
   nxt=v+bytes([ch])
   if nxt not in prefixes:return MASK
   idx=prefixes.index(nxt)
 return phase|(idx<<3)|(desc<<12)|((count+1)<<18)
def finish(st):
 if st>>29 or st&7!=5 or (st>>3)&511 or not 0<((st>>18)&2047)<=1024:return MASK
 d=(st>>12)&63
 return d if 1<=d&7<=6 and 1<=(d>>3)&7<=6 else MASK
def rawtrace(trace,src):
 state=0;n=0
 for x in trace:
  chunk=bytes.fromhex(x['chunk_hex']);req(x['offset']==n and src[n:n+len(chunk)]==chunk and x['before']==state and x['words']==[int.from_bytes(chunk[i:i+8],'little') for i in range(0,32,8)],'actual exact raw VM chunk bytes/state')
  for b in chunk:
   state=model(state,b)
   if state==MASK:break
  req(x['after']==state,'actual independent raw DFA chunk state');n+=len(chunk)
  if state==MASK:break
 return state,finish(state),n
def conditions(core,obj):
 c,ho,oo=core_shape(core);text,b=bind(obj);regs=[z3.BitVec('r'+str(i),64) for i in range(16)];decoded,state,calls,callee,stack=run_static(text,b['spans'],regs);B=lambda n:z3.BitVecVal(n,64)
 pre=z3.And(regs[4]&B(15)==B(8),z3.UGE(regs[4],B(16)),z3.ULE(regs[4],B((1<<64)-9)))
 want=calc(oo,calc(ho,regs[7],regs[6]),regs[2]);conditions={'domain':pre,'return_all_u64':z3.And(pre,state[0]!=want),'typed_helper_args':z3.And(pre,z3.Or(calls[0]!=regs[7],calls[1]!=regs[6])),'helper_callee':z3.And(pre,z3.Or(*callee)),'public_callee':z3.And(pre,z3.Or(*[state[i]!=regs[i] for i in CALLEE]))}
 return c,b,text,decoded,stack,conditions
checks=raw_rows=objects=orig_unsat=rebuilt_unsat=equiv=domain=0;runs=[]
for o in (H/'output',H/'output-repeat'):
 r=json.loads((o/'report.json').read_bytes());req(h(H/'encoder.hepta')==r['native_language_source_sha256'] and h(H/'grammar.json')==r['grammar_sha256'] and h(o/'encoder-static.o')==r['actual_encoder_direct_static_object_sha256'] and not r['target_execution'] and not r['target_loader_or_mapping'],'actual HIA source/static encoder identity and no execution')
 srcs={x['source']:x for x in r['actual_raw_sources']};req(len(srcs)==36 and len(r['actual_static_objects'])==72,'complete actual independent operation pair roster')
 for name,x in srcs.items():
  raw=(o/(name+'.hepta')).read_bytes();state,desc,consumed=rawtrace(x['raw_feed_trace'],raw);req(consumed==len(raw) and state==x['actual_raw_finish_state'] and desc==x['actual_native_language_descriptor'] and sha(raw)==x['source_sha256'],'actual raw VM state, descriptor identity')
  c,ho,oo=core_shape((o/(name+'.core.json')).read_bytes());req(assemble_program(raw).canonical_bytes==c.canonical_bytes and c.sha256==x['core_sha256']==h(o/(name+'.core.json')) and desc==ho|(oo<<3),'actual independent exact ordinary Core wrapping source');raw_rows+=len(x['raw_feed_trace']);checks+=1
 for label,x in r['actual_static_objects'].items():
  z=srcs[x['source']];raw=(o/(x['source']+'.core.json')).read_bytes();obj=(o/(label+'.o')).read_bytes();c,b,text,decoded,stack,cond=conditions(raw,obj);p=x['proof'];req(c.sha256==p['core_sha256'] and sha(obj)==p['object_sha256'] and b==p['binding'] and wire({str(k):v for k,v in decoded.items()})==wire(p['decoded']) and stack==p['static_stack_model'],'actual independently re-decoded exact static ELF/source/stack machine semantics')
  meta=x['native_language_vm_layout'];req(text.hex()==x['actual_machine_hex'] and b''.join(n.to_bytes(8,'little') for n in x['native_language_vm_words'])[:len(text)]==text and (meta['helper_offset'],meta['outer_offset'],meta['helper_size'],meta['outer_size'])==(b['spans']['helper']['offset'],b['spans']['outer']['offset'],b['spans']['helper']['size'],b['spans']['outer']['size']),'actual HIA authored VM bytes and exact ELF binding')
  for q in p['queries']:
   path=o/(label+'-'+q['name']+'.smt2');req(h(path)==q['query_sha256'],'exact original static proof query');a=z3.Solver();a.set(timeout=5000);a.from_file(str(path));s=z3.Solver();s.set(timeout=5000);s.add(z3.simplify(cond[q['name']]));got=str(a.check());rebuilt=str(s.check());req(got==rebuilt==q['result'],'actual independent preserved and rebuilt static proof')
   eq=z3.Solver();eq.set(timeout=5000);eq.add(z3.Xor(z3.And(*a.assertions()),z3.And(*s.assertions())));req(eq.check()==z3.unsat,'exact original and rebuilt static formula equivalence');equiv+=1
   if got=='sat':domain+=1
   else:orig_unsat+=1;rebuilt_unsat+=1
  objects+=1;checks+=1
 for x in r['ordinary_vm_semantic_only'] if 'ordinary_vm_semantic_only' in r else r['actual_ordinary_source_vm_checks']:
  c,ho,oo=core_shape((o/(x['source']+'.core.json')).read_bytes());a,b,n=x['inputs'];req(calc(oo,calc(ho,a,b),n)&MASK==x['expected']==x['actual'],'independent actual ordinary source VM numeric oracle');checks+=1
 for x in r['raw_refusals']:
  raw=bytes.fromhex(x['raw_hex']);state,desc,n=rawtrace(x['trace'],raw);req(desc==x['actual']==MASK and state==x['terminal'],'actual new raw scope refusal');raw_rows+=len(x['trace']);checks+=1
 req(len(r['explicit_invalid_controls'])==12 and all(x['actual']==MASK for x in r['explicit_invalid_controls']),'actual explicit malformed word/transport refusals');checks+=1
 req(len(r['static_mutants'])==7 and all(x['not_executed'] for x in r['static_mutants']) and sum('actual_static_decoder_refusal' in x for x in r['static_mutants'])==6,'actual independent static mutant refusal inventory')
 q=r['static_mutants'][0]['actual_static_proof']['queries'][0];path=o/('mutant_helper_add_to_sub-'+q['name']+'.smt2');req(h(path)==q['query_sha256'] and q['result']=='sat','actual concrete static semantic mutant proof query')
 a=z3.Solver();a.set(timeout=5000);a.from_file(str(path));req(a.check()==z3.sat,'actual preserved concrete mutant SAT, no execution');checks+=1
 runs.append({'report_sha256':h(o/'report.json'),'actual_vm_calls':sum(r['actual_vm_calls'].values()),'actual_vm_steps':sum(r['actual_vm_steps'].values()),'actual_static_objects':len(r['actual_static_objects'])})
req(runs[0]==runs[1],'exact actual repeated pure VM and static proof reports')
lm=json.loads((H/'lemma/lemma.json').read_bytes());lemma_results={}
for n,x in lm['queries'].items():
 p=H/'lemma'/(n+'.smt2');req(h(p)==x['query_sha256'],'exact original bounded geometry lemma');z=z3.Solver();z.set(timeout=5000);z.from_file(str(p));got=str(z.check());req(got==x['result'],'actual preserved geometry lemma replay');lemma_results[got]=lemma_results.get(got,0)+1;checks+=1
print(json.dumps({'status':'INDEPENDENT_STATIC_ONE_CALL_WRAP_SOURCE_VM_MACHINE_PROOF_REPEAT_PASS','runs':runs,'actual_raw_frame_transitions_checked':raw_rows,'actual_static_objects_checked':objects,'preserved_static_unsat':orig_unsat,'rebuilt_static_unsat':rebuilt_unsat,'query_equivalence_unsat':equiv,'domain_sat':domain,'independent_checks':checks,'geometry_lemmas':lemma_results,'target_execution':False,'target_loader_or_mapping':False,'production':False},sort_keys=True,indent=2))
