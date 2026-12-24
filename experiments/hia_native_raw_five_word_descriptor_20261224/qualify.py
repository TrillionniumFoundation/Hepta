"""Actual native full-length lexical-scope fold and long renamed source binding; no source target codegen."""
from pathlib import Path
import ctypes,hashlib,json,sys,re,copy,gzip,importlib.util
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program_native import build_program_machine
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
LEX=0x4c45580000000000;PAIR=0x4551000000000000;MARK=0xa800000000000000;MASK=(1<<64)-1
def req(x,m):
 if not x:raise ValueError(m)
def lexical(x):return bool(re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',x))
def alpha(c):
 d=copy.deepcopy(c.as_dict())
 for f in d['functions']:
  req(len(f['blocks'])==1,'finite independent alpha model')
  b=f['blocks'][0];req(f['params']==b['params'],'exact formal/block shorthand')
  slots={}
  for i,p in enumerate(f['params']):
   n=p['name'];slots[n]=f'v{i}';p['name']=slots[n]
  for i,p in enumerate(b['params']):p['name']=f'v{i}'
  for op in b['ops']:
   op['args']=[slots[x] for x in op['args']];req(len(op['out'])==1,'exact one-output primitive alpha')
   p=op['out'][0];n=p['name'];req(n not in slots,'independent unique definition');slots[n]=f'v{len(slots)}';p['name']=slots[n]
  b['term']['values']=[slots[x] for x in b['term']['values']]
 return wire(d)
def rename(raw,he,ou):
 parts=raw.split(b'fn outer',1);out=[]
 for part,names,vals in zip(parts,[['a','b','factor','scaled','value'],['a','b','n','first','second']],[he,ou]):
  m=dict(zip(names,vals));pat=rb'\b(?:'+b'|'.join(x.encode() for x in names)+rb')\b';out.append(re.sub(pat,lambda q:m[q.group().decode()],part))
 return b'fn outer'.join(out)
def main():
 out=Path(sys.argv[1]).resolve();old=Path(sys.argv[2]).resolve();packed=Path(sys.argv[3]).resolve();out.mkdir()
 orig=json.loads((old/'report.json').read_bytes());req(h(old/'report.json')=='ef158fd7f4cc45de6e92c90aa465f04953fee14e610f6dce72cf3c0dbf1f4d33' and h(old/'variable.so')==orig['native_linked_sha256'],'exact #1717 actual prior variable raw grammar artifact')
 raw=(H/'descriptor.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='deb0bb563ef24b3beba835c3a4e2488e28c5ae4cf02db0fc712d4eeb6800b423','exact native scope fold source Core')
 o=out/'descriptor.o';so=out/'descriptor.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native HIA scope fold artifact')
 lib=ctypes.CDLL(str(so));counts={}
 def fn(n,size):
  f=getattr(lib,n);f.argtypes=[ctypes.c_uint64]*size;f.restype=ctypes.c_uint64
  def call(*args):counts[n]=counts.get(n,0)+1;return f(*args)
  return call
 ls=fn('lex_start',1);lt=fn('lex_step',3);lf=fn('lex_finish',2);ps=fn('pair_start',1);pt=fn('pair_step',4);pf=fn('pair_finish',2);fs=fn('fold_start',9);fr=fn('fold_request',2);ft=fn('fold_step',3);ff=fn('fold_finish',2);rs=fn('raw_start',1);rt=fn('raw_step',3);rf=fn('raw_finish',2);revent=fn('raw_name_event',3);roles=json.loads((H/'grammar.json').read_bytes())['roles'];rolepath={r['path']:r['id'] for r in roles};fevent=fn('raw_factor_event',3);hbody=fn('helper_body',11);obody=fn('outer_body',11);dw=fn('descriptor_word',6)
 packq=json.loads((packed/'generate.json').read_bytes());req(h(packed/'generate.json')=='2ae5fac9cd55ccfc912dd411e12f46884014b90ef1fc9e81c404e28d24ac2848' and h(packed/'source-parser.so')==packq['source_parser_linked_sha256'],'exact independent prior #1650 profile oracle');spec=importlib.util.spec_from_file_location('codec',packed.parent/'generate.py');codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec);pl=ctypes.CDLL(str(packed/'source-parser.so'));oracleplan=pl.native_source_plan;oracleplan.argtypes=[ctypes.c_uint64]*6;oracleplan.restype=ctypes.c_uint64
 lextraces=[];pairtraces=[];foldtraces=[];rawtraces=[]
 def lexrun(rawname):
  st=ls(21);req(st==LEX,'actual lexical start');trace=[]
  for i,b in enumerate(rawname):
   n=lt(21,st,b);want=LEX+i+1 if lexical(rawname[:i+1]) else 0;req(n==want,'actual lexical state complete prefix oracle')
   trace.append([i,b,st,n]);st=n
   if not st:break
  v=lf(21,st);req(v==(len(rawname) if lexical(rawname) else 0),'actual native complete lexical length')
  id=len(lextraces);lextraces.append({'raw_hex':rawname.hex(),'trace':trace,'actual_final_state':st,'actual_length':v})
  return st if v else 0,id
 def pairrun(left,right):
  st=ps(22);req(st==PAIR,'actual pair start');trace=[]
  for i in range(max(len(left),len(right))+1):
   a=left[i] if i<len(left) else 256;b=right[i] if i<len(right) else 256
   nxt=pt(22,st,a,b);lp=left[:i+1];rp=right[:i+1];want=PAIR|len(lp)|(len(rp)<<8)|(int(i>=len(left))<<16)|(int(i>=len(right))<<17)|(int(lp!=rp)<<18) if lexical(lp) and lexical(rp) else 0
   req(nxt==want,'exact actual native pair byte-prefix equality oracle');trace.append([i,a,b,st,nxt]);st=nxt
   if not st:break
  val=pf(22,st);want=(1 if left==right else 2) if lexical(left) and lexical(right) else 0;req(val==want,'native actual complete pair equality')
  id=len(pairtraces);pairtraces.append({'left_hex':left.hex(),'right_hex':right.hex(),'actual_terminal_state':st,'actual_result':val,'trace':trace});return st,id
 def foldrun(mode,scope,candidate):
  cs,cid=lexrun(candidate);lexslots=[lexrun(x) for x in scope];states=[x[0] for x in lexslots]
  count=len(scope);req(count<=5,'bounded lexical scope')
  initial=fs(23,mode,count,cs,*((states+[0]*5)[:5]))
  good=lexical(candidate) and all(lexical(x) for x in scope)
  expected=MARK|(count<<48)|(mode<<51)|(len(candidate)<<40)|sum(len(x)<<(8*i) for i,x in enumerate(scope)) if good else 0
  req(initial==expected,'actual native lexical scope framing')
  st=initial;rows=[];pairs=[(i,j) for i in range(count) for j in range(i+1,count)]+[(i,5) for i in range(count)];slots=scope+[b'']*(5-count)+[candidate];matched=0
  for progress in range(len(pairs)):
   if not st:break
   code=fr(23,st);left=(code&15)-1;right=(code>>4)-1;req((left,right)==pairs[progress] and code<=0x65,'actual native next pair request exactly bounded ordered scope')
   p,pid=pairrun(slots[left],slots[right]);val=pairtraces[pid]['actual_result'];nxt=ft(23,st,p)
   if right!=5 and val==1:want=0
   elif right==5 and val==1 and matched:want=0
   else:
    want=st+(1<<52)
    if right==5 and val==1:matched=left+1;want|=matched<<56
   req(nxt==want,'actual native fold state exact pair completion, duplicate, unique slot result')
   rows.append({'code':code,'pair_id':pid,'prior_state':st,'actual_next_state':nxt});st=nxt
  if st:req(fr(23,st)==0 and ft(23,st,0)==0,'native complete fold no extra pair')
  result=ff(23,st)
  valid=good and len(set(scope))==count
  expected_result=(scope.index(candidate)+1 if candidate in scope else 0) if mode else (count+1 if candidate not in scope and count<5 else 0)
  if not valid:expected_result=0
  req(result==expected_result,'actual native complete scope slot result independent exact raw name oracle')
  id=len(foldtraces);foldtraces.append({'mode':mode,'scope_hex':[x.hex() for x in scope],'candidate_hex':candidate.hex(),'candidate_lex_id':cid,'scope_lex_ids':[x[1] for x in lexslots],'actual_initial_state':initial,'actual_steps':rows,'actual_final_state':st,'actual_result':result});return result,id
 def rawrun(src):
  st=rs(24);req(st==1,'actual raw native source start');trace=[];found={};factor={}
  for i,b in enumerate(src):
   nxt=rt(24,st,b);ev=revent(25,st,b);fv=fevent(26,st,b);req((ev==MASK)==(nxt==0)==(fv==MASK),'actual native role/factor events follow actual raw byte transition')
   trace.append([i,b,st,nxt,ev,fv])
   if not nxt:st=0;break
   req(((st>>47)&8191)==i and ((nxt>>47)&8191)==i+1,'actual native physical source offset')
   if ev:
    id=ev&255;kind=(ev>>8)&255;off=ev>>16;req(1<=id<=20 and kind in (1,2) and off==i,'actual native role event offset and bounded id')
    key='start' if kind==1 else 'end';r=found.setdefault(id,{});req(key not in r,'actual role emitted once');r[key]=off
   if fv:
    kind=fv&3;off=(fv>>2)&8191;value=(fv>>16)&((1<<31)-1);req(kind in (1,2) and off==i and fv>>47==0 and not fv&(1<<15),'actual native decimal factor event')
    if kind==1:req('start' not in factor and value==0,'native factor start once');factor['start']=off;factor['begin_word']=fv
    else:req('end' not in factor,'native factor end once');factor['end']=off;factor['actual_value']=value;factor['end_word']=fv
   st=nxt
  result=rf(24,st);id=len(rawtraces)
  if result:
   req(set(factor)=={'start','begin_word','end','actual_value','end_word'} and factor['start']<factor['end'],'native complete factor span and value')
   req(set(found)==set(range(1,21)) and all(set(x)=={'start','end'} and x['start']<x['end'] and lexical(src[x['start']:x['end']]) for x in found.values()),'complete twenty native role byte slices')
  rawtraces.append({'source_sha256':sha(src),'source_bytes':len(src),'raw_hex':src.hex(),'trace':trace,'actual_terminal_state':st,'actual_finish':result,'actual_partial_or_complete_events':found,'actual_factor_event':factor,'discarded_partial':not bool(result)})
  return (found if result else None),id
 # All 20 roles selected only by actual native raw events. Static source-role order is explicit.
 def bindings(src,found):
  allobs=[]
  for fi,(params,ops) in enumerate(((2,[0,2,2]),(3,[2,2]))):
   scope=[];prefix=f'/functions/{fi}';block=prefix+'/blocks/0'
   def one(path,mode):
    role=rolepath[path];span=found[role];name=src[span['start']:span['end']];actual,foldid=foldrun(mode,scope,name)
    allobs.append({'path':path,'native_role_id':role,'raw_start':span['start'],'raw_end':span['end'],'raw_hex':name.hex(),'mode':mode,'actual_native_slot':actual,'fold_id':foldid})
    if mode==0 and actual:scope.append(name)
    return actual
   for pi in range(params):
    if not one(prefix+f'/params/{pi}',0):return False,allobs
   for oi,nargs in enumerate(ops):
    p=block+f'/ops/{oi}'
    for ai in range(nargs):
     if not one(p+f'/args/{ai}',1):return False,allobs
    if not one(p+'/out/0',0):return False,allobs
   if not one(block+'/term/values/0',1):return False,allobs
  return True,allobs
 def native_desc(rawid,obs):
  rr=rawtraces[rawid];req(rr['actual_finish']==1 and len(obs)==20 and all(x['actual_native_slot']>0 for x in obs),'complete actual raw source/native role graph')
  ords=[x['actual_native_slot'] for x in obs];hw=hbody(27,*ords[:10]);ow=obody(27,*ords[10:]);req(hw>0 and ow>0,'actual native exact fixed typed body record packers')
  event=rr['actual_factor_event']['end_word'];st=rr['actual_terminal_state'];words=[dw(27,st,event,hw,ow,i) for i in range(5)];req(all(w!=MASK for w in words),'actual native five-word positional source description')
  req(words[2]==hw and words[3]==ow and words[4]==rr['actual_factor_event']['actual_value'],'native body and factor words exact actual source bridge')
  q=[5,6,1024,MASK];negative=[dw(27,st,event,hw,ow,i) for i in q];req(negative==[MASK]*4,'actual descriptor extra selector refuses')
  return {'actual_words':words,'actual_helper_body':hw,'actual_outer_body':ow,'actual_raw_terminal_state':st,'actual_factor_end_event':event,'invalid_selectors':q,'invalid_selector_results':negative}
 def alpha_ord(c):
  d=json.loads(alpha(c));expected=[]
  for f in d['functions']:
   expected.extend(int(p['name'][1:])+1 for p in f['params'])
   for op in f['blocks'][0]['ops']:
    expected.extend(int(x[1:])+1 for x in op['args']);expected.append(int(op['out'][0]['name'][1:])+1)
   expected.extend(int(x[1:])+1 for x in f['blocks'][0]['term']['values'])
  return expected
 original=(H/'internal-v2.hepta').read_bytes();v1=(H/'internal.hepta').read_bytes();names=[b'A'*127+bytes([b]) for b in b'BCDEF']
 renames={
 'original':([b'a',b'b',b'factor',b'scaled',b'value'],[b'a',b'b',b'n',b'first',b'second']),
 'mixed':([b'X'*7+b'A',b'X'*62+b'B',b'X'*126+b'C',b'X'*127+b'D',b'X'*127+b'E'],[b'X'*127+b'D',b'X'*127+b'E',b'X'*7+b'A',b'X'*62+b'B',b'X'*126+b'C']),
 'full128':(names,names)}
 source_rows=[]
 for factor in (0,1,9,10,17,127,128,2147483647):
  origsrc=original.replace(b'17\n',(str(factor)+'\n').encode());projected=assemble_program(v1.replace(b'17}',(str(factor)+'}').encode()))
  variants=renames if factor in (17,128) else {'original':renames['original']}
  for name,(he,ou) in variants.items():
   src=rename(origsrc,he,ou)
   if name=='full128':src=b' '*(4096-len(src))+src
   found,rawid=rawrun(src);req(found is not None,'actual native raw DFA complete')
   good,obs=bindings(src,found);req(good,'actual native variable source role bindings')
   desc=native_desc(rawid,obs)
   # Independent ordinary checked source/map/serializer are consulted only AFTER native descriptor result.
   c,mp=assemble_program_with_map(src);req(alpha(c)==alpha(projected),'independent full alpha Core exact original')
   req((c.sha256==projected.sha256)==(name=='original'),'distinct original/renamed Core identity')
   maps={x['path']:x for x in mp['nodes']};req(all((x['raw_start'],x['raw_end'])==(maps[x['path']]['byte_start'],maps[x['path']]['byte_end']) for x in obs),'all twenty native raw intervals exact independent ordinary map')
   fe=rawtraces[rawid]['actual_factor_event'];node=maps['/functions/0/blocks/0/ops/0/attrs'];req((fe['start'],fe['end'])==(node['byte_start'],node['byte_end']) and int(src[fe['start']:fe['end']])==fe['actual_value']==factor,'actual native factor span/value exact independent ordinary map and decimal oracle')
   expected=codec.source_words(c);req(tuple(desc['actual_words'])==expected==codec.source_words(projected),'actual five native descriptor words exact independent ordinary positional Core serializer')
   req([x['actual_native_slot'] for x in obs]==alpha_ord(c),'actual native slot graph exact independent ordinary alpha')
   # Existing native source profile oracle metadata only, no target machine byte output.
   meta=oracleplan(*desc['actual_words'],32);req(meta>0,'unchanged prior source profile accepts exact native descriptor metadata')
   stem=f'factor{factor}-{name}';(out/(stem+'.hepta')).write_bytes(src);(out/(stem+'.core.json')).write_bytes(c.canonical_bytes);source_rows.append({'case':stem,'factor':factor,'source_sha256':sha(src),'renamed_core_sha256':c.sha256,'projected_core_sha256':projected.sha256,'alpha_core_sha256':sha(alpha(c)),'source_map':mp,'native_raw_id':rawid,'actual_bindings':obs,'actual_descriptor':desc,'ordinary_descriptor_oracle':expected,'prior_profile_metadata_only':meta,'no_target_codegen':True})
 negative=[]
 for case,src in [('factor_overflow',original.replace(b'17\n',b'2147483648\n')),('factor_empty',original.replace(b'17\n',b'\n')),('factor_leading_zero',original.replace(b'17\n',b'017\n')),('factor_negative',original.replace(b'17\n',b'-1\n')),('factor_hex',original.replace(b'17\n',b'0x11\n')),('factor_split',original.replace(b'17\n',b'1 7\n')),('4097',b' '*(4097-len(original))+original),('wrong_name',original.replace(b'fn helper(a:',b'fn helper(0a:'))]:
  found,id=rawrun(src);req(found is None,'actual unsupported source factor/raw grammar refuses')
  try:c=assemble_program(src);od={'accepted':True,'core_sha256':c.sha256}
  except ValueError as e:od={'accepted':False,'error':str(e).split('\n')[0]}
  negative.append({'case':case,'raw_id':id,'ordinary':od,'actual_finish':0,'partial_event_discarded':True})
 semantic=[]
 for case,src in [('duplicate',original.replace(b'fn helper(a:u64,b:u64)',b'fn helper(a:u64,a:u64)')),('unknown',original.replace(b'call helper(first,n)',b'call helper(ghost,n)')),('future',original.replace(b'call helper(a,b)',b'call helper(second,b)')),('swapped_args',original.replace(b'call helper(a,b)',b'call helper(b,a)')),('return_first',original.replace(b'ret(second)',b'ret(first)'))]:
  found,id=rawrun(src);req(found is not None,'native lexical shape supports valid names');good,obs=bindings(src,found);desc=native_desc(id,obs) if good else None
  try:c=assemble_program(src);od={'accepted':True,'core_sha256':c.sha256,'alpha_equal':alpha(c)==alpha(assemble_program(v1))}
  except ValueError as e:od={'accepted':False,'error':str(e).split('\n')[0]}
  if case in ('swapped_args','return_first'):
   req(good and od['accepted'] and not od['alpha_equal'] and tuple(desc['actual_words'])==codec.source_words(c),'actual changed descriptor exact independent ordinary graph')
   meta=oracleplan(*desc['actual_words'],32);req(meta==0,'unchanged original source profile refuses different positional descriptor')
  else:req(not good and not od['accepted'],'actual native symbol fold refuses ordinary-invalid source');meta=0
  semantic.append({'case':case,'raw_id':id,'actual_binding_complete':good,'actual_bindings':obs,'actual_descriptor':desc,'ordinary':od,'prior_profile_metadata_only':meta,'no_target_codegen':True})
 sample=source_rows[0]['actual_descriptor'];st=sample['actual_raw_terminal_state'];fe=sample['actual_factor_end_event'];hb=sample['actual_helper_body'];ob=sample['actual_outer_body'];be=rawtraces[source_rows[0]['native_raw_id']]['actual_factor_event']['begin_word']
 invalid=[]
 for args in [(26,st,fe,hb,ob,0),(27,0,fe,hb,ob,0),(27,1,fe,hb,ob,0),(27,st,be,hb,ob,0),(27,st,0,hb,ob,0),(27,st,fe|1<<15,hb,ob,0),(27,st,fe|1<<63,hb,ob,0),(27,st,2,hb,ob,0),(27,st,2|(4096<<2),hb,ob,0),(27,st,fe,0,ob,0),(27,st,fe,hb,0,0),(27,st,fe,hb,ob|1<<63,0),(27,st,fe,hb,ob,5)]:
  z=dw(*args);req(z==MASK,'actual malformed descriptor framing/selector refuses');invalid.append({'kind':'descriptor','args':args,'actual_result':z})
 for kind,args in [('helper',(26,1,2,3,1,3,4,4,2,5,5)),('helper',(27,2,1,3,1,3,4,4,2,5,5)),('helper',(27,1,2,3,4,3,4,4,2,5,5)),('helper',(27,1,2,3,1,3,4,5,2,5,5)),('outer',(27,1,2,3,4,2,4,4,3,5,5)),('outer',(27,1,2,3,1,2,4,5,3,5,5))]:
  z=(hbody if kind=='helper' else obody)(*args);req(z==0,'actual invalid positional role ordinal/body refuses');invalid.append({'kind':kind,'args':args,'actual_result':z})
 for args in [(25,1,104),(26,0,104),(26,1,128)]:
  z=fevent(*args);req(z==MASK,'actual wrong factor event input refuses');invalid.append({'kind':'factor_event','args':args,'actual_result':z})
 controls={'source_rows':source_rows,'negative_raw':negative,'semantic_controls':semantic,'explicit_invalid':invalid}
 trace=wire({'lexical':lextraces,'pairs':pairtraces,'folds':foldtraces,'raw':rawtraces});(out/'all-traces.json.gz').write_bytes(gzip.compress(trace,mtime=0,compresslevel=9));req(gzip.decompress((out/'all-traces.json.gz').read_bytes())==trace,'exact lossless actual raw traces')
 (out/'controls.json').write_bytes(wire(controls));report={'status':'ACTUAL_NATIVE_RAW_FACTOR_AND_FIVE_WORD_POSITIONAL_SOURCE_DESCRIPTOR','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','native_source_sha256':h(H/'descriptor.hepta'),'native_core_sha256':core.sha256,'native_object_sha256':h(o),'native_linked_sha256':h(so),'native_grammar_sha256':h(H/'grammar.json'),'prior_raw_receipt_sha256':h(old/'report.json'),'actual_native_calls':sum(counts.values()),'native_call_counts':counts,'actual_raw_sources':len(rawtraces),'complete_original_alpha_source_count':len(source_rows),'actual_source_slot_bindings':sum(len(x['actual_bindings']) for x in source_rows),'actual_native_descriptors':len(source_rows)+sum(bool(x['actual_descriptor']) for x in semantic),'actual_lexical_streams':len(lextraces),'actual_pair_streams':len(pairtraces),'actual_fold_runs':len(foldtraces),'native_raw_refusals':len(negative),'semantic_controls':len(semantic),'explicit_invalid_controls':len(invalid),'controls_sha256':h(out/'controls.json'),'raw_trace_sha256':sha(trace),'raw_trace_gzip_sha256':h(out/'all-traces.json.gz'),'ordinary_validation_required':True,'ordinary_map_and_serializer_oracle_only':True,'state_not_admission_authority':True,'no_hashed_equality':True,'no_target_codegen':True,'general_parser':False,'native_B3':False,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
