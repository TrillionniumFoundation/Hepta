"""Independent persisted actual packed symbol/role and alpha-projected proof/ABI readback."""
from pathlib import Path
import json,hashlib,sys,gzip,struct
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from generate import expected_symbol,alpha
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda f:sha(f.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def req(x,m):
 if not x:raise ValueError(m)
prior=Path(sys.argv[1]).resolve();packed=Path(sys.argv[2]).resolve();old=(packed.parent/'source_desc.hepta').read_text();new=(H/'symbol_binder.hepta').read_text();req(new.split('fn symbol_valid(',1)[0]==old.replace('x64_native_packed_source_description','x64_native_symbol_binder').replace('exports(native_source_plan)','exports(native_source_plan,symbol_start,symbol_step,symbol_finish,bind_action,bound_record,bound_body)'),'exact unchanged original packed parser/machine planner source bodies')
req(all(h(H/x)==h(prior.parent/x) for x in ('verify_call.py','verify_tail.py','bind.py')),'exact unchanged original external proof/ELF bind')
def lextrace(raw,trace,value):
 req(bytes(x[1] for x in trace)==raw[:len(trace)] and all(x[0]==i for i,x in enumerate(trace)) and (not trace or trace[0][2]==1<<63) and all(x[3]==y[2] for x,y in zip(trace,trace[1:])),'actual native lexical byte continuity')
 req(value==expected_symbol(raw) and (not value or trace[-1][3]==value),'actual native lexical packing independent integer oracle')
checks=2;results=[]
for o in (H/'output',H/'output-repeat'):
 q=json.loads((o/'generate.json').read_bytes());p=json.loads((o/'qualification.json').read_bytes());ct=json.loads((o/'symbol-controls.json').read_bytes());abi=json.loads((o/'actual-abi.json').read_bytes())
 req(q['native_source_sha256']==h(H/'symbol_binder.hepta') and q['native_object_sha256']==h(o/'symbols.o') and q['native_linked_sha256']==h(o/'symbols.so') and q['controls_sha256']==h(o/'symbol-controls.json') and p['generate_sha256']==h(o/'generate.json') and p['actual_abi_record_sha256']==h(o/'actual-abi.json'),'actual native lexical symbol machine/raw receipt identities');checks+=6
 req(len(ct['lexical'])==525 and sum(not x['actual_symbol'] for x in ct['lexical'])==402,'exact lexical roster');checks+=1
 for x in ct['lexical']:lextrace(bytes.fromhex(x['name_hex']),x['trace'],x['actual_symbol']);checks+=1
 for x in ct['scope_controls']:
  table=x['scope'];cand=x['candidate'];expected=(table.index(cand)+1 if cand in table else 0) if x['mode']==1 else (len(table)+1 if cand not in table and len(table)<5 else 0);req(expected==x['actual']==x['expected'],'actual native definition/visibility/resolve controls');checks+=1
 req(len(ct['native_invalid'])==52 and all(x['actual']==0 for x in ct['native_invalid']) and all(x['actual_finish']==0 for x in ct['ordinary_valid_incompatible']) and all(x['actual_result']==0 for x in ct['ordinary_invalid_native_control']),'actual invalid/semantic refusal roster');checks+=1
 for s in ct['source_renames']:
  name=s['name']+'-call-factor'+str(s['factor'])+'-forward';raw=(o/(name+'.hepta')).read_bytes();a,mp=assemble_program_with_map(raw);canon=(o/(name+'.projected.hepta')).read_bytes();b=assemble_program(canon);tr=json.loads((o/s['trace_file']).read_bytes())
  req(h(o/s['trace_file'])==s['trace_sha256'] and sha(raw)==s['raw_source_sha256'] and a.sha256==s['actual_renamed_core_sha256'] and b.sha256==s['projected_core_sha256'] and alpha(a)==alpha(b) and sha(alpha(a))==tr['alpha_core_sha256'] and mp==tr['raw_source_map'],'actual raw name identity and independent exact alpha semantics source map');checks+=1
  words=[];records=[]
  for z in tr['actual_trace']:
   k=z['kind']
   if k=='lex':lextrace(raw[z['start']:z['end']],z['trace'],z['actual_symbol']);checks+=1
   elif k in ('define','resolve'):
    tbl=z['scope'];cand=z['actual_symbol'];want=len(tbl)+1 if k=='define' and cand not in tbl and len(tbl)<5 else (tbl.index(cand)+1 if k=='resolve' and cand in tbl else 0);req(want==z['actual_slot'] and want>0,'actual native role ordinal from exact scope independently checked');checks+=1
   elif k=='record':
    fields=[z['source_op'],z['actual_dest']-1 if z['actual_dest'] else 15]+[(x-1 if x else 15) for x in (z['actual_args']+[0,0])[:2]];r=sum(x<<(4*i) for i,x in enumerate(fields))+1;req(r==z['actual_record_plus_one'],'actual native typed record exact source-field packing');records.append(r);checks+=1
   elif k=='body':
    req(records==z['actual_record_words'] and sum((x-1)<<(16*i) for i,x in enumerate(records))==z['actual_body_word'],'actual native body exact typed records order');words.append(z['actual_body_word']);records=[];checks+=1
   elif k=='native_decimal':req(z['result']['accepted'] and int(bytes.fromhex(z['raw_hex']))==z['result']['acc']==s['factor'],'actual prior decimal factor independently exact');checks+=1
  req(words==tr['actual_native_description'][2:4] and tr['actual_native_description'][4]==s['factor'],'actual complete native positional body')
  checks+=1
 for name,z in q['source_objects'].items():
  s=z['prior_subject'];r=p['actual_native_objects'][name];req((o/(name+'.o')).read_bytes()==(prior/(s+'.o')).read_bytes() and (o/(name+'.core.json')).read_bytes()==(prior/(s+'.core.json')).read_bytes() and h(o/(name+'.so'))==r['linked_artifact']['linked_sha256'],'actual exact projected Core/machine objects and native link');checks+=3
  req(h(o/(name+'.hepta'))==z['source_sha256'] and h(o/(name+'.renamed.core.json'))==z['renamed_core_sha256'] and h(o/(name+'.projected.hepta'))==z['projected_source_sha256'] and h(o/(name+'.text'))==z['text_sha256'] and h(o/(name+'.o'))==z['object_sha256'],'exact distinct raw/projected source/Core and machine identities');checks+=5
  req(r['actual_loaded_before']==r['actual_loaded_after']==z['text_sha256'] and sha(wire(abi[name]))==r['actual_abi_rows_sha256'] and len(abi[name])==r['actual_abi_calls'],'actual complete native map and ABI rows');checks+=2
  for v in r['proof']['queries']:req(h(o/(name+'-'+v['name']+'.smt2'))==v['sha256']==h(prior/(s+'-'+v['name']+'.smt2')),'fresh exact unchanged independent machine proof query');checks+=1
 results.append({'generate_sha256':h(o/'generate.json'),'qualification_sha256':h(o/'qualification.json'),'native_calls':q['actual_native_calls'],'prior_decimal_calls':q['prior_decimal_calls'],'lexical_cases':q['lexical_cases'],'scope_controls':q['scope_controls'],'invalid_controls':q['explicit_invalid_controls'],'source_variants':q['actual_source_variants'],'source_objects':q['actual_source_layout_objects'],'proof_queries':p['fresh_independent_proof_queries'],'actual_abi_calls':p['actual_full_abi_calls']})
req(results[0]==results[1],'exact repeat receipts');m=json.loads((H/'control-compressed/manifest.json').read_bytes());gz=H/'control-compressed/symbol-controls.json.gz';raw=gzip.decompress(gz.read_bytes());req(h(gz)==m['gzip_sha256'] and sha(raw)==m['raw_sha256'] and raw==(H/'output/symbol-controls.json').read_bytes(),'exact reversible raw controls');checks+=1
print(json.dumps({'status':'INDEPENDENT_NATIVE_PACKED_SYMBOL_ALPHA_REPEAT_READBACK_PASS','identity_checks':checks,'runs':results,'ordinary_validation_required':True,'state_not_admission_authority':True,'general_source_parser':False,'native_B3':False,'production':False},sort_keys=True,indent=2))
