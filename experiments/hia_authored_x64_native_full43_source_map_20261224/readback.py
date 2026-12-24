"""Independent persisted native token grammar/byte boundaries, original proof and actual ABI custody."""
import hashlib,json,re,sys,gzip
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program_with_map,canonicalize_assembly
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode();COUNTMASK=(1<<11)-1
def req(x,m):
 if not x:raise ValueError(m)
prior=Path(sys.argv[1]).resolve();packed=Path(sys.argv[2]).resolve();oldrenderer=Path(sys.argv[3]).resolve();old=oldrenderer.read_text();new=(H/'token_text.hepta').read_text();pref=new.split('fn full_map_event(',1)[0];req(pref==old.replace('x64_native_v2_provenance_events','x64_native_v2_fullmap').replace('exports(token_start,token_step,token_finish,canonical_byte,source_event,canonical_span)','exports(token_start,token_step,token_finish,canonical_byte,source_event,canonical_span,full_map_event,full_map_span)'),'exact prior #1693 selected source mapper entire grammar renderer decimal machine planner unchanged')
req(h(H/'verify_call.py')==h(prior.parent/'verify_call.py') and h(H/'verify_tail.py')==h(prior.parent/'verify_tail.py') and h(H/'bind.py')==h(prior.parent/'bind.py'),'unchanged external supplied-machine checkers and binder')
def provenance(raw,canonical,prov,migration):
 words=prov['actual_event_words'];req(len(words)==len(raw),'actual one native provenance word per source byte');found={}
 for i,w in enumerate(words):
  if not w:continue
  id=w&255;kind=(w>>8)&3;st=(w>>10)&2047;en=(w>>21)&2047;req(w>>32==0 and 1<=id<=5 and 1<=kind<=3,'bounded exact event wire')
  r=found.setdefault(id,{})
  if kind&1:req(st==i and 'start' not in r,'native raw begin actual byte');r['start']=st
  else:req(st==0,'unused begin field zero')
  if kind&2:req(en==(i if id==3 else i+1) and 'end' not in r,'native raw end exact exclusive byte');r['end']=en
  else:req(en==0,'unused end field zero')
 req({str(k):v for k,v in found.items()}==prov['raw_events'] and set(found)=={1,2,3,4,5},'actual complete raw native event spans')
 expected=[m.span(1) for m in re.finditer(rb'block[ \t]+entry\((\*)\)',raw)]+[re.search(rb'const[ \t]+([0-9]+)',raw).span(1)]+[m.span(1) for m in re.finditer(rb'call[ \t]+(helper)\(',raw)]
 req([(found[i]['start'],found[i]['end']) for i in range(1,6)]==expected,'independent lexical source span oracle')
 for x in prov['canonical_spans']:
  k=x['selector'];word=x['actual_native_word'];a=word&65535;b=(word>>16)&65535;src=(x['raw_start'],x['raw_end']);req(word>>32==0 and (a,b)==(x['canonical_start'],x['canonical_end']) and src==expected[x['source_event_id']-1] and 0<=a<b<=len(canonical),'actual canonical span packed word')
  if k<8:
   v=next(n for n in migration['normalization_provenance']['nodes'] if n['path']==x['path']);req((v['source']['byte_start'],v['source']['byte_end'])==src and (v['canonical']['byte_start'],v['canonical']['byte_end'])==(a,b),'native selected source/canonical exact full ordinary map correspondence')
  else:req(raw[src[0]:src[1]]==canonical[a:b],'native canonical lexical selected span bytes')
 req(len(prov['canonical_spans'])==11 and prov['invalid_span_results']==[0]*4,'exact selected eleven spans and four refusals')

def fullmap(raw,canonical,receipt,migration,roster):
 events=receipt['actual_raw_event_words'];req(len(events)==len(raw),'one actual full begin/end word pair per source byte')
 found=[{},{}];mask43=(1<<43)-1
 for i,pair in enumerate(events):
  req(len(pair)==2,'actual two native query words')
  for q,w in enumerate(pair):
   if not w:continue
   mask=w&mask43;off=w>>43;req(w>>54==0 and 0<mask<=mask43 and off==(i if q==0 or mask==1280 else i+1),'actual native full event mask and physical extent')
   for id in range(43):
    if mask&(1<<id):req(id not in found[q],'actual unique native boundary per exact path');found[q][id]=off
 req(set(found[0])==set(found[1])==set(range(43)),'native full source map all 43 start and end path ids')
 nodes=migration['normalization_provenance']['nodes'];req(len(nodes)==43 and migration['normalization_provenance']['complete'] and not migration['normalization_provenance']['mapping_grants_admission'],'independent full ordinary map complete')
 req(len(receipt['actual_full_path_spans'])==43 and receipt['path_count']==43 and receipt['ordinary_full_map_complete'] and not receipt['grants_admission'] and receipt['invalid_span_results']==[0]*4,'actual native full path roster and invalid selectors')
 for k,(m,n,r) in enumerate(zip(receipt['actual_full_path_spans'],nodes,roster)):
  w=m['actual_native_span_word'];a=(found[0][k],found[1][k]);b=(w&65535,(w>>16)&65535)
  req(w>>32==0 and 0<=a[0]<a[1]<=len(raw) and 0<=b[0]<b[1]<=len(canonical),'exact actual native full path intervals')
  req(m['id']==r['id']==k and m['path']==r['path']==n['path'] and m['kind']==r['kind']==n['kind'],'all exact required structural path keys and kinds')
  req(a==(m['raw_start'],m['raw_end'])==(n['source']['byte_start'],n['source']['byte_end']) and b==(m['canonical_start'],m['canonical_end'])==(n['canonical']['byte_start'],n['canonical']['byte_end']),'actual whole finite native map independently exact ordinary path spans')

g=json.loads((H/'grammar.json').read_bytes());rows=g['state_rows'];lookup={r['id']:r for r in rows};table=[(int(a),int(b)) for a,b in re.findall(r'  p\d+:u64 = const\(\) \{"value":(\d+)\}\n  b\d+:u64 = const\(\) \{"value":(\d+)\}',pref.split('fn source_offset(',1)[0])];req(table==[(r['id'],r['next']+(r['expected']<<16)+(r['mode']<<24)) for r in rows if r['mode']!=6],'native HIA lookup table exact grammar receipt');req(sum(v['mode']==3 for v in rows)+1==g['token_count']==42 and sum(v['mode']==4 for v in rows)==15 and all(lookup[r['id']+1]['mode']==5 and lookup[r['id']+1]['next']==r['next'] for r in rows if r['mode']==4),'finite token/EOL/CRLF source state layout')
priorout=oldrenderer.parent/'output';priorq=json.loads((priorout/'generate.json').read_bytes());req(h(priorout/'generate.json')=='589ae1859948c8dcb7c77c8d0b33fc1cd3262c8fe9498a1f8edefb0edf7d0347','exact prior #1693 actual selected provenance receipt');table43=json.loads((H/'fullmap-table.json').read_bytes());base=priorout/'factor17-canonical.projection.json';req(h(base)==table43['base_projection_sha256']=='de0b9160f8b910398b4419f010236e9cbebdbdddf3650d76a630b25957f87e0a','exact checked original baseline map')
basenodes=json.loads(base.read_bytes())['migration']['normalization_provenance']['nodes'];roster=table43['paths'];req(len(roster)==43 and all(x['id']==i and x['path']==y['path'] and x['kind']==y['kind'] and (x['source_start'],x['source_end'])==(y['source']['byte_start'],y['source']['byte_end']) and (x['canonical_start'],x['canonical_end'])==(y['canonical']['byte_start'],y['canonical']['byte_end']) for i,(x,y) in enumerate(zip(roster,basenodes))),'actual authored full table maps all exact prior ordinary baseline paths')
checks=9;results=[];original=(H/'internal-v2.hepta').read_bytes();at=original.index(b'17\n');
for o in (H/'output',H/'output-repeat'):
 q=json.loads((o/'generate.json').read_bytes());p=json.loads((o/'qualification.json').read_bytes());ctrl=json.loads((o/'token-controls.json').read_bytes());abi=json.loads((o/'actual-abi.json').read_bytes());req(h(H/'token_text.hepta')==q['token_parser_source_sha256'] and h(H/'grammar.json')==q['grammar_sha256'] and h(o/'token-parser.o')==q['token_parser_object_sha256'] and h(o/'token-parser.so')==q['token_parser_linked_sha256'] and h(o/'token-controls.json')==q['token_controls_sha256'] and h(o/'generate.json')==p['generate_sha256'] and h(o/'actual-abi.json')==p['actual_abi_record_sha256'] and h(o/'observer.so')==p['observer_linked_sha256'],'actual parser/grammar/source/proof/raw ABI identity');checks+=8
 req(q['source_objects']==priorq['source_objects'] and all(f.read_bytes()==(priorout/f.name).read_bytes() for f in o.glob('factor*.trace.json')),'exact #1693 actual prior source state traces and emitted machine receipt');checks+=1
 trace=ctrl['actual_sample_trace'];req(bytes(v[1] for v in trace)==original and trace[0][2]==1 and all(x[3]==y[2] for x,y in zip(trace,trace[1:])),'actual original contiguous native byte relay');checks+=1
 fixed=[v for v in ctrl['fixed_and_state_negative'] if v['kind']=='fixed_token_byte_bit_mutation'];positions={i for i,b in enumerate(original) if b not in (9,10,13,32) and i not in (at,at+1)};req(len(fixed)==2896 and {(v['byte_offset'],v['bit']) for v in fixed}=={(i,b) for i in positions for b in range(8)} and all(v['reachable_state']==trace[v['byte_offset']][2] and v['mutated']==original[v['byte_offset']]^(1<<v['bit']) and v['actual_final']==0 for v in fixed),'all actual fixed token byte bit controls using reachable states refuse');checks+=1
 req(sum(v['suffix_steps_after_mutation']>0 for v in fixed)==2 and len(ctrl['complete_unsupported_sources'])==34 and all(v['actual_finish']==0 for v in ctrl['complete_unsupported_sources']),'actual full mutated suffix and unsupported source refusals');checks+=1
 cap=next(v for v in ctrl['complete_unsupported_sources'] if v['case']=='beyond_1024_byte_cap');req(cap['source_bytes']==1025 and cap['first_refused_byte']==1024 and cap['ordinary_core_admission']['accepted'],'explicit native input byte cap despite ordinary admission');checks+=1
 req(len(ctrl['actual_positive_sources'])==14,'all actual independently ordinary accepted whitespace variants');
 for v in ctrl['actual_positive_sources']:
  name=f'factor{v["factor"]}-{v["variant"]}.trace.json';f=o/name;tr=json.loads(f.read_bytes());t=tr['trace'];raw=bytes(x[1] for x in t);req(h(f)==v['actual_trace_sha256'] and sha(raw)==v['source_sha256'] and len(raw)==v['source_bytes'] and t[0][2]==1 and all(a[3]==b[2] for a,b in zip(t,t[1:])) and t[-1][3]==v['native_final_state'],'actual whitespace source raw bytes and state continuity');checks+=1
  req(all(((x[2]>>47)&COUNTMASK)==i and ((x[3]>>47)&COUNTMASK)==i+1 for i,x in enumerate(t)),'actual native raw byte offset increments');checks+=1
  ts=[m.start() for m in re.finditer(rb'[^ \t\r\n]+',raw)];ls=[m.end()-1 for m in re.finditer(rb'\r\n|\n',raw)];req([x['raw_offset'] for x in tr['token_starts']]==ts and [x['raw_offset'] for x in tr['line_ends']]==ls and len(ts)==42 and len(ls)==15,'independent actual token and logical newline offset comparison');checks+=1
  f=o/v['ordinary_projection_file'];pr=json.loads(f.read_bytes());req(h(f)==v['ordinary_projection_sha256'] and pr['raw_source_sha256']==sha(raw) and pr['source_map']['source_sha256']==sha(raw) and pr['migration']['canonical_core_bytes_equal'] and not pr['migration']['implicit_core_version_upgrade'],'exact ordinary v2-v1 provenance');checks+=1
  cv=(o/(f'factor{v["factor"]}-{v["variant"]}.v1.hepta')).read_bytes();req(sha(cv)==pr['canonical_sha256'] and cv==pr['migration']['source'].encode() and len(pr['expanded_spans'])==8,'exact v1 projection and original five entry + three attribute spans');checks+=1
  st,en=pr['native_factor_byte_start'],pr['native_factor_byte_end'];req(raw[st:en]==str(v['factor']).encode() and all(0<=n['byte_start']<n['byte_end']<=len(raw) for n in pr['expanded_spans']),'native factor byte offsets and expanded ordinary exact extents');checks+=1
  nr=pr['native_renderer'];src,mp=assemble_program_with_map(raw);outcore,outmap=assemble_program_with_map(cv);req(nr['native_length']==len(cv)==nr['native_byte_queries'] and nr['native_bytes_sha256']==sha(cv) and nr['invalid_results']==[0]*4 and nr['canonical_source_map']==outmap and nr['raw_source_map_sha256']==sha(wire(mp)) and src.canonical_bytes==outcore.canonical_bytes,'actual native byte renderer exact ordinary v2 and rendered v1 source maps');checks+=1
  provenance(raw,cv,pr['native_provenance'],nr['migration']);checks+=1
  oldproj=json.loads((priorout/v['ordinary_projection_file']).read_bytes());req(nr==oldproj['native_renderer'] and pr['native_provenance']==oldproj['native_provenance'] and cv==(priorout/(f'factor{v["factor"]}-{v["variant"]}.v1.hepta')).read_bytes(),'actual #1693 prior selected native provenance and renderer bytes/maps exact');checks+=1
  fullmap(raw,cv,pr['native_full_map'],nr['migration'],roster);checks+=1
 req(len(ctrl['renderer_boundary'])==63 and len(ctrl['renderer_negative'])==8 and all(x['actual_result']==0 for x in ctrl['renderer_negative']) and all(x['actual_render_length']==0 for x in ctrl['complete_unsupported_sources']),'actual independent renderer boundary/state/full unsupported roster');checks+=1
 req(len(ctrl['event_negative'])==7 and len(ctrl['span_negative'])==8 and all(x['actual_result']==(1<<64)-1 for x in ctrl['event_negative']) and all(x['actual_result']==0 for x in ctrl['span_negative']) and all(x['actual_canonical_span']==0 and x['partial_events_discarded'] for x in ctrl['complete_unsupported_sources']),'actual native invalid/unsupported provenance refused, partial events discarded');checks+=1
 req(len(ctrl['full_event_negative'])==9 and len(ctrl['full_span_negative'])==8 and all(x['actual_result']==(1<<64)-1 for x in ctrl['full_event_negative']) and all(x['actual_result']==0 for x in ctrl['full_span_negative']) and all(x['actual_full_canonical_span']==0 and x['partial_events_discarded'] for x in ctrl['complete_unsupported_sources']),'actual full native invalid and unsupported final map refusal');checks+=1
 for b in ctrl['renderer_boundary']:
  raw=original.replace(b'17\n',(str(b['factor'])+'\n').encode());v1=bytes.fromhex(b['actual_rendered_v1_hex']);rec=b['native_receipt'];m=canonicalize_assembly(raw,include_provenance=True);c,mp=assemble_program_with_map(v1);req(sha(raw)==b['raw_source_sha256'] and len(raw)==b['raw_source_bytes'] and m['source'].encode()==v1 and m==rec['migration'] and rec['canonical_source_map']==mp and rec['native_bytes_sha256']==sha(v1) and rec['native_length']==len(v1) and rec['invalid_results']==[0]*4 and b['target_not_executed'],'actual 63 boundary whole native canonical bytes exact independent ordinary migration');checks+=1
  provenance(raw,v1,b['native_provenance'],m);checks+=1
  fullmap(raw,v1,b['native_full_map'],m,roster);checks+=1
 for name,z in q['source_objects'].items():
  subject=z['prior_subject'];r=p['actual_native_objects'][name];req((o/(name+'.o')).read_bytes()==(prior/(subject+'.o')).read_bytes() and (o/(name+'.core.json')).read_bytes()==(prior/(subject+'.core.json')).read_bytes() and h(o/(name+'.so'))==r['linked_artifact']['linked_sha256'],'exact prior canonical source machine and fresh linked output');checks+=3
  for ext,k in [('.hepta','source_sha256'),('.core.json','core_sha256'),('.text','text_sha256'),('.o','object_sha256')]:req(h(o/(name+ext))==z[k],'actual variant/source machine bytes');checks+=1
  req(h(o/z['actual_trace_file'])==z['actual_trace_sha256'] and bytes(v[1] for v in json.loads((o/z['actual_trace_file']).read_bytes())['trace'])==(o/(name+'.hepta')).read_bytes(),'actual exact source byte relay trace bound to each emitted object');checks+=1
  req(r['actual_loaded_before']==r['actual_loaded_after']==z['text_sha256'] and sha(wire(abi[name]))==r['actual_abi_rows_sha256'] and len(abi[name])==r['actual_abi_calls'],'actual mapped machine and fresh full ABI rows');checks+=2
  for v in r['proof']['queries']:req(h(o/(name+'-'+v['name']+'.smt2'))==v['sha256']==h(prior/(subject+'-'+v['name']+'.smt2')),'fresh actual unchanged independent external solver query exact');checks+=1
 results.append({'generate_sha256':h(o/'generate.json'),'qualification_sha256':h(o/'qualification.json'),'actual_native_calls':q['actual_native_calls'],'native_event_queries':q['actual_native_event_queries'],'native_full_map_event_queries':q['actual_full_map_event_queries'],'native_full_map_span_queries':q['actual_full_map_span_queries'],'native_span_queries':q['actual_native_span_queries'],'native_renderer_queries':q['actual_native_renderer_queries'],'renderer_boundary_cases':q['renderer_boundary_cases'],'renderer_explicit_state_refusals':q['renderer_explicit_state_refusals'],'native_fixed_and_state_refusals':q['native_fixed_and_state_refusals'],'complete_unsupported_source_refusals':q['complete_unsupported_source_refusals'],'ordinary_accepted_text_variants':q['ordinary_accepted_text_variants'],'actual_source_layout_objects':q['actual_source_layout_objects'],'fresh_independent_proof_queries':p['fresh_independent_proof_queries'],'actual_full_abi_calls':p['actual_full_abi_calls']})
req(results[0]==results[1],'all repeated complete native token grammar/objects/proof/ABI byte exact');chunks=H/'control-compressed';m=json.loads((chunks/'manifest.json').read_bytes());p=chunks/'token-controls.json.gz';raw=gzip.decompress(p.read_bytes());req(h(p)==m['gzip_sha256'] and p.stat().st_size==m['gzip_bytes'] and sha(raw)==m['raw_sha256'] and len(raw)==m['raw_bytes'] and raw==(H/'output/token-controls.json').read_bytes(),'exact lossless raw v2 controls');checks+=1
print(json.dumps({'status':'INDEPENDENT_NATIVE_TOKEN_ASCII_REPEAT_READBACK_PASS','identity_checks':checks,'actual_runs':results,'old_packed_parser_and_external_proof_unchanged':True,'ordinary_source_validation_mandatory':True,'relay_state_not_admission_authority':True,'general_text_parser':False,'native_B3':False,'production':False},indent=2,sort_keys=True))
