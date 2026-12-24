"""Independent complete-prefix and exact scope request/result/source identity readback."""
from pathlib import Path
import hashlib,json,gzip,re,sys
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from qualify import alpha
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
LEX=0x4c45580000000000;PAIR=0x4551000000000000;MARK=0xa800000000000000
def req(x,m):
 if not x:raise ValueError(m)
def lexical(x):return bool(re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',x))
old=Path(sys.argv[1]).read_text();new=(H/'long_scope.hepta').read_text();req(new.split('fn fold_count(',1)[0]==old.replace('native_ascii_identifier_stream','native_ascii_long_scope_fold').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,fold_start,fold_request,fold_step,fold_finish)'),'exact prior #1707 complete stream lexical/equality bodies unchanged')
checks=1;rows=0;results=[]
for o in (H/'output',H/'output-repeat'):
 q=json.loads((o/'report.json').read_bytes());ctrl=json.loads((o/'controls.json').read_bytes());r=gzip.decompress((o/'all-traces.json.gz').read_bytes());tr=json.loads(r)
 req(q['native_source_sha256']==h(H/'long_scope.hepta') and q['native_object_sha256']==h(o/'fold.o') and q['native_linked_sha256']==h(o/'fold.so') and q['controls_sha256']==h(o/'controls.json') and q['raw_trace_sha256']==sha(r) and q['raw_trace_gzip_sha256']==h(o/'all-traces.json.gz'),'exact actual native source/object/link/controls/raw trace');checks+=6
 req(len(tr['lexical'])==757 and len(tr['pairs'])==1244 and len(tr['folds'])==206,'exact native lexical/equality/fold roster');checks+=1
 for x in tr['lexical']:
  raw=bytes.fromhex(x['raw_hex']);trace=x['trace'];req(bytes(t[1] for t in trace)==raw[:len(trace)] and (not trace or trace[0][2]==LEX) and all(a[3]==b[2] for a,b in zip(trace,trace[1:])),'actual native raw lexical state continuity');checks+=1
  for i,ch,st,nxt in trace:req(nxt==(LEX+i+1 if lexical(raw[:i+1]) else 0),'exact independent raw prefix lexical state');rows+=1
  req(x['actual_length']==(len(raw) if lexical(raw) else 0),'exact native complete lexical length');checks+=1
 for x in tr['pairs']:
  left=bytes.fromhex(x['left_hex']);right=bytes.fromhex(x['right_hex']);trace=x['trace'];req(trace[0][3]==PAIR and all(a[4]==b[3] for a,b in zip(trace,trace[1:])),'actual native no-hash pair state continuity');checks+=1
  for i,a,b,st,nxt in trace:
   req(a==(left[i] if i<len(left) else 256) and b==(right[i] if i<len(right) else 256),'actual raw comparison bytes')
   lp=left[:i+1];rp=right[:i+1];want=PAIR|len(lp)|(len(rp)<<8)|(int(i>=len(left))<<16)|(int(i>=len(right))<<17)|(int(lp!=rp)<<18) if lexical(lp) and lexical(rp) else 0
   req(nxt==want,'independent complete prefix equality state');rows+=1
  want=(1 if left==right else 2) if lexical(left) and lexical(right) else 0;req(x['actual_result']==want and x['actual_terminal_state']==trace[-1][4],'actual exact full pair result');checks+=1
 for x in tr['folds']:
  scope=[bytes.fromhex(v) for v in x['scope_hex']];cand=bytes.fromhex(x['candidate_hex']);n=len(scope);mode=x['mode']
  req(bytes.fromhex(tr['lexical'][x['candidate_lex_id']]['raw_hex'])==cand and [bytes.fromhex(tr['lexical'][i]['raw_hex']) for i in x['scope_lex_ids']]==scope,'exact actual raw names to lexical state inputs');checks+=1
  st=MARK|(n<<48)|(mode<<51)|(len(cand)<<40)|sum(len(v)<<(8*i) for i,v in enumerate(scope)) if lexical(cand) and all(lexical(v) for v in scope) else 0;req(st==x['actual_initial_state'],'actual scope fold lexical length framing');checks+=1
  pairs=[(i,j) for i in range(n) for j in range(i+1,n)]+[(i,5) for i in range(n)];slots=scope+[b'']*(5-n)+[cand];match=0
  for progress,z in enumerate(x['actual_steps']):
   i,j=pairs[progress];req(z['code']==(i+1)|((j+1)<<4) and z['prior_state']==st,'actual native exact pair request order')
   p=tr['pairs'][z['pair_id']];req(bytes.fromhex(p['left_hex'])==slots[i] and bytes.fromhex(p['right_hex'])==slots[j],'actual complete raw pair input bound to requested scope/candidate')
   if j!=5 and slots[i]==slots[j]:want=0
   elif j==5 and slots[i]==slots[j] and match:want=0
   else:
    want=st+(1<<52)
    if j==5 and slots[i]==slots[j]:match=i+1;want|=match<<56
   req(z['actual_next_state']==want,'actual native fold progress/duplicate/match exact independent raw equality');st=want;checks+=1
  result=0
  if lexical(cand) and all(lexical(v) for v in scope) and len(set(scope))==n:
   result=(scope.index(cand)+1 if cand in scope else 0) if mode else (n+1 if cand not in scope and n<5 else 0)
  req(x['actual_final_state']==st and x['actual_result']==result and (not st or len(x['actual_steps'])==len(pairs)),'actual native complete visible slot lookup/define exact raw oracle');checks+=1
 for x in ctrl['source_rows']:
  raw=(o/(x['case']+'.hepta')).read_bytes();c,mp=assemble_program_with_map(raw);projected=assemble_program((H/'internal.hepta').read_bytes().replace(b'17}',(str(x['factor'])+'}').encode()))
  req(sha(raw)==x['source_sha256'] and c.sha256==x['renamed_core_sha256']==h(o/(x['case']+'.core.json')) and projected.sha256==x['projected_core_sha256'] and c.sha256!=projected.sha256 and alpha(c)==alpha(projected) and sha(alpha(c))==x['alpha_core_sha256'] and mp==x['source_map'],'ordinary exact distinct source/Core identity and independent alpha equivalence');checks+=1
  observed=[]
  for b in x['actual_bindings']:
   native=tr['folds'][b['fold_id']];req(raw[b['raw_start']:b['raw_end']]==bytes.fromhex(b['raw_hex'])==bytes.fromhex(native['candidate_hex']) and native['mode']==b['mode'] and native['actual_result']==b['actual_native_slot'],'actual raw source slice native lexical fold result');observed.append(b['actual_native_slot']);checks+=1
  d=json.loads(alpha(c));expected=[]
  for f in d['functions']:
   expected.extend(int(p['name'][1:])+1 for p in f['params'])
   for op in f['blocks'][0]['ops']:
    expected.extend(int(v[1:])+1 for v in op['args']);expected.append(int(op['out'][0]['name'][1:])+1)
   expected.extend(int(v[1:])+1 for v in f['blocks'][0]['term']['values'])
  req(observed==expected,'actual whole source native binding ordinals exact independent alpha-normalized Core');checks+=1
 req(len(ctrl['invalid_controls'])==18 and all(x['actual_result']==0 for x in ctrl['invalid_controls']) and len(ctrl['scope_controls'])==72 and len(ctrl['duplicate_and_boundary'])==14,'actual malformed scope/incomplete/mismatched pair and boundary roster');checks+=1
 results.append({'report_sha256':h(o/'report.json'),'raw_trace_sha256':sha(r),'controls_sha256':h(o/'controls.json'),'actual_native_calls':q['actual_native_calls'],'actual_fold_runs':q['actual_fold_runs'],'actual_source_slot_bindings':q['actual_source_slot_bindings']})
req(results[0]==results[1],'two exact independently persisted native reports and raw traces')
print(json.dumps({'status':'INDEPENDENT_LONG_SYMBOL_NATIVE_SCOPE_FOLD_REPEAT_READBACK_PASS','identity_checks':checks,'actual_raw_native_step_rows_checked':rows,'runs':results,'ordinary_validation_required':True,'state_not_admission_authority':True,'no_target_codegen':True,'production':False},indent=2,sort_keys=True))
