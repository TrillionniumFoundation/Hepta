"""Independent complete-prefix and exact scope request/result/source identity readback."""
from pathlib import Path
import hashlib,json,gzip,re,sys,importlib.util
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from qualify import alpha
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
LEX=0x4c45580000000000;PAIR=0x4551000000000000;MARK=0xa800000000000000
def req(x,m):
 if not x:raise ValueError(m)
def lexical(x):return bool(re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',x))
old=Path(sys.argv[1]).read_text();binder=Path(sys.argv[2]).read_text();packed=Path(sys.argv[3]).resolve();new=(H/'descriptor.hepta').read_text();pref=new.split('fn bound_record(',1)[0];req(pref==old.replace('native_variable_identifier_v2','native_raw_positional_descriptor').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,fold_start,fold_request,fold_step,fold_finish,raw_start,raw_step,raw_finish,raw_name_event)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,fold_start,fold_request,fold_step,fold_finish,raw_start,raw_step,raw_finish,raw_name_event,raw_factor_event,helper_body,outer_body,descriptor_word)'),'exact prior #1717 full raw DFA/name event/lexical scope fold bodies unchanged')
req(new[new.index('fn bound_record('):new.index('fn raw_factor_event(')]==binder[binder.index('fn bound_record('):],'exact prior #1704 bound record/body HIA source bodies reused')
spec=importlib.util.spec_from_file_location('codec',packed.parent/'generate.py');codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec)
g=json.loads((H/'grammar.json').read_bytes());tab={r['id']:r for r in g['rows']};rolepath={r['path']:r['id'] for r in g['roles']};req(len(rolepath)==20 and g['base_map_table_sha256']=='9dc7e86707b0bb751a602d9d8abdd9cf0cd9636c229192852b57a1b8f6a2e104' and g['raw_cap']==4096,'exact original structural source role table and explicit separate cap')
table=[(int(a),int(b)) for a,b in re.findall(r'  p\d+:u64 = const\(\) \{"value":(\d+)\}\n  b\d+:u64 = const\(\) \{"value":(\d+)\}',new[new.index('fn raw_lookup('):new.index('fn raw_offset(')])];req(table==[(r['id'],r['next']+(r['expected']<<16)+(r['mode']<<24)) for r in g['rows'] if r['mode']!=8],'actual authored variable raw grammar table exact source')
MASK=(1<<64)-1
def ascii_name(b,first):return 65<=b<=90 or 97<=b<=122 or b==95 or (not first and 48<=b<=57)
def expected_step(st,b):
 pos=st&65535;val=(st>>16)&((1<<31)-1);count=st>>47
 if st==0 or st>>60 or count>=4096 or b>127:return 0
 def pack(p,v=0):return p|(v<<16)|((count+1)<<47)
 def eol(r):
  if b in (9,32):return pack(r['id'])
  if b==10:return pack(r['next'])
  if b==13:return pack(r['id']+1)
  return 0
 if 60000<=pos<=60010:
  n=pos-60000
  if n==0 and val==0 and b in (9,32):return pack(pos)
  if 48<=b<=57:
   nextval=val*10+b-48
   return pack(pos+1,nextval) if n<10 and ((n==0 and val==0) or (n>0 and val!=0)) and nextval<=2147483647 else 0
  return eol(tab[tab[60000]['next']]) if n>0 and (val!=0 or n==1) else 0
 row=tab.get(pos)
 if not row:return 0
 mode=row['mode']
 if mode in (6,7):
  if val>128:return 0
  if val==0 and mode==7 and b in (9,32):return pack(pos)
  if ascii_name(b,val==0):return pack(pos,val+1) if val<128 else 0
  return pack(row['next']) if val>0 and b==row['expected'] else 0
 if val!=0:return 0
 if mode==1:return pack(row['next']) if b==row['expected'] else 0
 if mode==2:return pack(row['next']) if b in (9,32) else 0
 if mode==3:return pack(pos) if b in (9,32) else pack(row['next']) if b==row['expected'] else 0
 if mode==4:return eol(row)
 if mode==5:return pack(row['next']) if b==10 else 0
 return 0
def expected_event(st,b,nxt):
 if not nxt:return MASK
 pos=st&65535;val=(st>>16)&((1<<31)-1);off=st>>47
 if not 50000<=pos<=50019:return 0
 lex=ascii_name(b,val==0)
 if val==0 and lex:kind=1
 elif val>0 and not lex:kind=2
 else:return 0
 return (pos-49999)|(kind<<8)|(off<<16)
def expected_factor(st,b,nxt):
 if not nxt:return MASK
 pos=st&65535;val=(st>>16)&((1<<31)-1);off=st>>47
 if not 60000<=pos<=60010:return 0
 if pos==60000 and 48<=b<=57:return 1|(off<<2)
 if pos>60000 and not 48<=b<=57:return 2|(off<<2)|(val<<16)
 return 0
def body_oracle(ord):
 def rec(op,dest,a=0,b=0):return op|((dest-1 if dest else 15)<<4)|((a-1 if a else 15)<<8)|((b-1 if b else 15)<<12)
 a,b,f,m0,m1,s,a0,a1,v,r=ord[:10];h=[rec(1,f),rec(2,s,m0,m1),rec(3,v,a0,a1),rec(4,0,r)]
 a,b,n,c00,c01,first,c10,c11,second,ret=ord[10:];o=[rec(5,first,c00,c01),rec(5,second,c10,c11),rec(4,0,ret)]
 return sum(w<<(16*i) for i,w in enumerate(h)),sum(w<<(16*i) for i,w in enumerate(o))
def descriptor_check(receipt,obs,rawreceipt,actual_core):
 fe=rawreceipt['actual_factor_event'];ords=[x['actual_native_slot'] for x in obs];hb,ob=body_oracle(ords);words=[3544385890922025800,48038394460116904,hb,ob,fe['actual_value']]
 req(len(ords)==20 and receipt['actual_helper_body']==hb and receipt['actual_outer_body']==ob and receipt['actual_raw_terminal_state']==rawreceipt['actual_terminal_state'] and receipt['actual_factor_end_event']==fe['end_word'] and receipt['actual_words']==words and receipt['invalid_selector_results']==[MASK]*4,'actual native source-bound typed record/body/five descriptor words exact independent integer packing')
 req(tuple(words)==codec.source_words(actual_core),'independent ordinary checked Core serializer exactly matches actual native descriptor')
checks=4;rows=0;results=[]
for o in (H/'output',H/'output-repeat'):
 q=json.loads((o/'report.json').read_bytes());ctrl=json.loads((o/'controls.json').read_bytes());r=gzip.decompress((o/'all-traces.json.gz').read_bytes());tr=json.loads(r)
 req(q['native_source_sha256']==h(H/'descriptor.hepta') and q['native_object_sha256']==h(o/'descriptor.o') and q['native_linked_sha256']==h(o/'descriptor.so') and q['controls_sha256']==h(o/'controls.json') and q['raw_trace_sha256']==sha(r) and q['raw_trace_gzip_sha256']==h(o/'all-traces.json.gz'),'exact actual native source/object/link/controls/raw trace');checks+=6
 req(len(tr['lexical'])==1206 and len(tr['pairs'])==2053 and len(tr['folds'])==313 and len(tr['raw'])==25,'exact actual native raw/lexical/equality/fold roster');checks+=1
 for x in tr['raw']:
  raw=bytes.fromhex(x['raw_hex']);trace=x['trace'];req(sha(raw)==x['source_sha256'] and len(raw)==x['source_bytes'] and bytes(t[1] for t in trace)==raw[:len(trace)] and (not trace or trace[0][2]==1) and all(a[3]==b[2] for a,b in zip(trace,trace[1:])),'exact native raw source bytes / state continuity');checks+=1
  found={};factor={}
  for i,b,st,nxt,ev,fv in trace:
   req(nxt==expected_step(st,b) and ev==expected_event(st,b,nxt) and fv==expected_factor(st,b,nxt),'independent raw grammar, name/factor native event oracle');rows+=1
   if ev not in (0,MASK):
    id=ev&255;kind=(ev>>8)&255;off=ev>>16;d=found.setdefault(id,{});key='start' if kind==1 else 'end';req(key not in d and off==i,'actual role event start/end physical offset');d[key]=off
   if fv not in (0,MASK):
    kind=fv&3;off=(fv>>2)&8191;value=(fv>>16)&((1<<31)-1)
    if kind==1:factor.update(start=off,begin_word=fv)
    else:factor.update(end=off,actual_value=value,end_word=fv)
  req(factor==x['actual_factor_event'],'native raw factor event exact observed span/value')
  st=trace[-1][3] if trace else 1;ok=(st&65535)==61000 and ((st>>16)&((1<<31)-1))==0 and 0<st>>47<=4096
  req(st==x['actual_terminal_state'] and bool(x['actual_finish'])==ok and x['discarded_partial']!=ok and {str(k):v for k,v in found.items()}==x['actual_partial_or_complete_events'],'actual raw terminal scope and full/partial events')
  if ok:req(set(found)==set(range(1,21)) and all(set(v)=={'start','end'} for v in found.values()) and set(factor)=={'start','begin_word','end','actual_value','end_word'} and int(raw[factor['start']:factor['end']])==factor['actual_value'],'exact 20 complete raw role spans and native decimal value')
  checks+=1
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
  req(sha(raw)==x['source_sha256'] and c.sha256==x['renamed_core_sha256']==h(o/(x['case']+'.core.json')) and projected.sha256==x['projected_core_sha256'] and ((c.sha256==projected.sha256)==x['case'].endswith('-original')) and alpha(c)==alpha(projected) and sha(alpha(c))==x['alpha_core_sha256'] and mp==x['source_map'],'ordinary exact distinct source/Core identity and independent alpha equivalence');checks+=1
  rawreceipt=tr['raw'][x['native_raw_id']];req(rawreceipt['actual_finish']==1 and bytes.fromhex(rawreceipt['raw_hex'])==raw,'actual prior native raw source trace before ordinary oracle');observed=[];oraclemap={n['path']:n for n in mp['nodes']}
  for b in x['actual_bindings']:
   native=tr['folds'][b['fold_id']];loc=rawreceipt['actual_partial_or_complete_events'][str(rolepath[b['path']])];req((b['raw_start'],b['raw_end'])==(loc['start'],loc['end'])==(oraclemap[b['path']]['byte_start'],oraclemap[b['path']]['byte_end']),'actual independent native source slice exact ordinary map');checks+=1;req(raw[b['raw_start']:b['raw_end']]==bytes.fromhex(b['raw_hex'])==bytes.fromhex(native['candidate_hex']) and native['mode']==b['mode'] and native['actual_result']==b['actual_native_slot'],'actual raw source slice native lexical fold result');observed.append(b['actual_native_slot']);checks+=1
  d=json.loads(alpha(c));expected=[]
  for f in d['functions']:
   expected.extend(int(p['name'][1:])+1 for p in f['params'])
   for op in f['blocks'][0]['ops']:
    expected.extend(int(v[1:])+1 for v in op['args']);expected.append(int(op['out'][0]['name'][1:])+1)
   expected.extend(int(v[1:])+1 for v in f['blocks'][0]['term']['values'])
  req(observed==expected,'actual whole source native binding ordinals exact independent alpha-normalized Core');checks+=1
  descriptor_check(x['actual_descriptor'],x['actual_bindings'],rawreceipt,c);req(x['ordinary_descriptor_oracle']==x['actual_descriptor']['actual_words'] and x['prior_profile_metadata_only']>0,'actual original profile metadata oracle positive and independent Core words');checks+=1
 req(len(ctrl['negative_raw'])==8 and all(tr['raw'][x['raw_id']]['actual_finish']==0 and x['partial_event_discarded'] for x in ctrl['negative_raw']) and len(ctrl['semantic_controls'])==5 and len(ctrl['explicit_invalid'])==22 and all(x['actual_result']==(MASK if x['kind'] in ('descriptor','factor_event') else 0) for x in ctrl['explicit_invalid']),'actual factor/raw/descriptor/role malformed and semantic controls')
 for x in ctrl['semantic_controls']:
  rr=tr['raw'][x['raw_id']];req(rr['actual_finish']==1,'actual variable source syntactic control')
  if x['actual_descriptor'] is not None:
   c=assemble_program(bytes.fromhex(rr['raw_hex']));descriptor_check(x['actual_descriptor'],x['actual_bindings'],rr,c);req(x['prior_profile_metadata_only']==0 and x['ordinary']['accepted'] and not x['ordinary']['alpha_equal'],'actual changed ordinary graph descriptor independently exact, original profile refused')
  else:req(not x['actual_binding_complete'] and not x['ordinary']['accepted'],'actual duplicate/unknown/future refused no descriptor')
  checks+=1
 checks+=1
 results.append({'report_sha256':h(o/'report.json'),'raw_trace_sha256':sha(r),'controls_sha256':h(o/'controls.json'),'actual_native_calls':q['actual_native_calls'],'actual_fold_runs':q['actual_fold_runs'],'actual_source_slot_bindings':q['actual_source_slot_bindings'],'actual_raw_sources':q['actual_raw_sources'],'actual_native_descriptors':q['actual_native_descriptors']})
req(results[0]==results[1],'two exact independently persisted native reports and raw traces')
chunks=H/'trace-chunks';m=json.loads((chunks/'manifest.json').read_bytes());restored={}
for x in m['chunks']:
 f=chunks/x['path'];plain=gzip.decompress(f.read_bytes());r=json.loads(plain);lst=restored.setdefault(x['key'],[]);req(h(f)==x['gzip_sha256'] and sha(plain)==x['raw_sha256'] and len(plain)==x['raw_bytes'] and len(lst)==x['first'] and len(r)==x['end']-x['first'],'exact chunk bytes/range identity');lst.extend(r);checks+=1
whole=json.dumps(restored,sort_keys=False,separators=(',',':')).encode();req(sha(whole)==m['original_raw_sha256'] and len(whole)==m['original_raw_bytes'] and whole==gzip.decompress((H/'output/all-traces.json.gz').read_bytes()),'lossless whole native trace byte reconstruction');checks+=1
print(json.dumps({'status':'INDEPENDENT_LONG_SYMBOL_NATIVE_SCOPE_FOLD_REPEAT_READBACK_PASS','identity_checks':checks,'actual_raw_native_step_rows_checked':rows,'runs':results,'ordinary_validation_required':True,'state_not_admission_authority':True,'no_target_codegen':True,'production':False},indent=2,sort_keys=True))
