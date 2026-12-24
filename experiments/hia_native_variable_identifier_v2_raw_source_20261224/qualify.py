"""Actual native full-length lexical-scope fold and long renamed source binding; no source target codegen."""
from pathlib import Path
import ctypes,hashlib,json,sys,re,copy,gzip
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
 out=Path(sys.argv[1]).resolve();old=Path(sys.argv[2]).resolve();oldmap=Path(sys.argv[3]).resolve();out.mkdir()
 orig=json.loads((old/'report.json').read_bytes());req(h(old/'report.json')=='17fcb303d8fe55e79d325c606546a59719a8cc66c126a7c690e22797120ab11c' and h(old/'fold.so')==orig['native_linked_sha256'],'exact #1713 prior genuine long scope artifact')
 raw=(H/'variable.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='8a07432fe4f3570e2ec5be0f8ce7740ab0d1932bf10cc19e8bda4b04ce1c5641','exact native scope fold source Core')
 o=out/'variable.o';so=out/'variable.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native HIA scope fold artifact')
 lib=ctypes.CDLL(str(so));counts={}
 def fn(n,size):
  f=getattr(lib,n);f.argtypes=[ctypes.c_uint64]*size;f.restype=ctypes.c_uint64
  def call(*args):counts[n]=counts.get(n,0)+1;return f(*args)
  return call
 ls=fn('lex_start',1);lt=fn('lex_step',3);lf=fn('lex_finish',2);ps=fn('pair_start',1);pt=fn('pair_step',4);pf=fn('pair_finish',2);fs=fn('fold_start',9);fr=fn('fold_request',2);ft=fn('fold_step',3);ff=fn('fold_finish',2);rs=fn('raw_start',1);rt=fn('raw_step',3);rf=fn('raw_finish',2);revent=fn('raw_name_event',3);roles=json.loads((H/'grammar.json').read_bytes())['roles'];rolepath={r['path']:r['id'] for r in roles}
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
  st=rs(24);req(st==1,'actual raw native source start');trace=[];found={}
  for i,b in enumerate(src):
   nxt=rt(24,st,b);ev=revent(25,st,b);req((ev==MASK)==(nxt==0),'actual native role event follows actual raw byte transition')
   trace.append([i,b,st,nxt,ev])
   if not nxt:st=0;break
   req(((st>>47)&8191)==i and ((nxt>>47)&8191)==i+1,'actual native physical source offset')
   if ev:
    id=ev&255;kind=(ev>>8)&255;off=ev>>16;req(1<=id<=20 and kind in (1,2) and off==i,'actual native role event offset and bounded id')
    key='start' if kind==1 else 'end';r=found.setdefault(id,{});req(key not in r,'actual role emitted once');r[key]=off
   st=nxt
  result=rf(24,st);id=len(rawtraces)
  if result:
   req(set(found)==set(range(1,21)) and all(set(x)=={'start','end'} and x['start']<x['end'] and lexical(src[x['start']:x['end']]) for x in found.values()),'complete twenty native role byte slices')
  rawtraces.append({'source_sha256':sha(src),'source_bytes':len(src),'raw_hex':src.hex(),'trace':trace,'actual_terminal_state':st,'actual_finish':result,'actual_partial_or_complete_events':found,'discarded_partial':not bool(result)})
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
 def alpha_ord(c):
  d=json.loads(alpha(c));expected=[]
  for f in d['functions']:
   expected.extend(int(p['name'][1:])+1 for p in f['params'])
   for op in f['blocks'][0]['ops']:
    expected.extend(int(x[1:])+1 for x in op['args']);expected.append(int(op['out'][0]['name'][1:])+1)
   expected.extend(int(x[1:])+1 for x in f['blocks'][0]['term']['values'])
  return expected
 original=(H/'internal-v2.hepta').read_bytes();v1=(H/'internal.hepta').read_bytes()
 names=[b'A'*127+bytes([b]) for b in b'BCDEF']
 rename_sets={
 'original':([b'a',b'b',b'factor',b'scaled',b'value'],[b'a',b'b',b'n',b'first',b'second']),
 'eight':([b'A'*7+bytes([x]) for x in b'BCDEF'],[b'A'*7+bytes([x]) for x in b'BCDEF']),
 'mixed':([b'X'*7+b'A',b'X'*62+b'B',b'X'*126+b'C',b'X'*127+b'D',b'X'*127+b'E'],[b'X'*127+b'D',b'X'*127+b'E',b'X'*7+b'A',b'X'*62+b'B',b'X'*126+b'C']),
 'full128':(names,names)}
 source_rows=[]
 for factor in (17,128):
  origsrc=original.replace(b'17\n',(str(factor)+'\n').encode());projected=assemble_program(v1.replace(b'17}',(str(factor)+'}').encode()))
  for name,(he,ou) in rename_sets.items():
   base=rename(origsrc,he,ou)
   variants={'canonical':base}
   if name=='full128':
    variants.update({'CRLF':base.replace(b'\n',b'\r\n'),'mixed_hws':b''.join(b'\t'+line.replace(b' ',b'  ')+b' \t'+(b'\r\n' if i%2 else b'\n') for i,line in enumerate(base.splitlines())),'exact_4096':b' '*(4096-len(base))+base})
   for variant,src in variants.items():
    found,rawid=rawrun(src);req(found is not None,'actual native variable source grammar complete '+name+' '+variant)
    good,obs=bindings(src,found);req(good,'actual native variable source-derived role bindings')
    # Ordinary map/checked Core are independently inspected only AFTER native spans and binding.
    c,mp=assemble_program_with_map(src);req(alpha(c)==alpha(projected),'independent full alpha Core exact original')
    req((c.sha256==projected.sha256)==(name=='original'),'distinct renamed raw source/Core identity')
    maps={x['path']:x for x in mp['nodes']}
    req(all((x['raw_start'],x['raw_end'])==(maps[x['path']]['byte_start'],maps[x['path']]['byte_end']) for x in obs),'all twenty actual native name events exact independent ordinary raw source map')
    req([x['actual_native_slot'] for x in obs]==alpha_ord(c),'actual native scope fold exact independently ordinary normalized graph')
    stem=f'factor{factor}-{name}-{variant}';(out/(stem+'.hepta')).write_bytes(src);(out/(stem+'.core.json')).write_bytes(c.canonical_bytes);source_rows.append({'case':stem,'factor':factor,'source_sha256':sha(src),'renamed_core_sha256':c.sha256,'projected_core_sha256':projected.sha256,'alpha_core_sha256':sha(alpha(c)),'source_map':mp,'native_raw_id':rawid,'actual_bindings':obs,'no_target_codegen':True})
 # Independent negative raw syntax controls. Longer profile cap differs explicitly from old one.
 maxbase=rename(original,names,names);tests={
  '4097_exact_cap':b' '*(4097-len(maxbase))+maxbase,
  'name129':rename(original,[b'A'*129,b'b',b'factor',b'scaled',b'value'],[b'a',b'b',b'n',b'first',b'second']),
  'initial_digit':original.replace(b'fn helper(a:',b'fn helper(0a:'),
  'hyphen_inside':original.replace(b'fn helper(a:',b'fn helper(a-b:'),
  'empty_name':original.replace(b'fn helper(a:',b'fn helper(:'),
  'nonascii_name':original.replace(b'fn helper(a:',b'fn helper(na\xc3\xafve:'),
  'wrong_callee':original.replace(b'call helper(a,b)',b'call other(a,b)'),
  'wrong_type':original.replace(b'a:u64',b'a:u32',1),
  'bare_CR':original.replace(b'\n',b'\r',1),
  'extra_blank':original.replace(b'\n',b'\n\n',1),
  'missing_last_newline':original[:-1],
  'trailing_byte':original+b' ',
  'decimal_overflow':original.replace(b'17\n',b'2147483648\n'),
  'decimal_leading_zero':original.replace(b'17\n',b'017\n'),
  'comment':original.replace(b'const 17',b'const 17 # comment'),
  'original_v1':v1}
 negative=[]
 for case,src in tests.items():
  found,id=rawrun(src);req(found is None,'actual unsupported raw grammar refuses '+case)
  try:c=assemble_program(src);od={'accepted':True,'core_sha256':c.sha256}
  except ValueError as e:od={'accepted':False,'error':str(e).split('\n')[0]}
  negative.append({'case':case,'raw_id':id,'ordinary':od,'actual_finish':0,'partial_event_discarded':True})
 # Syntactically valid variable source shape, duplicate/unknown/future source symbols refuse actual fold.
 semantic=[]
 for case,src in [('duplicate',original.replace(b'fn helper(a:u64,b:u64)',b'fn helper(a:u64,a:u64)')),('unknown',original.replace(b'call helper(first,n)',b'call helper(ghost,n)')),('future',original.replace(b'call helper(a,b)',b'call helper(second,b)')),('swapped_args',original.replace(b'call helper(a,b)',b'call helper(b,a)'))]:
  found,id=rawrun(src);req(found is not None,'actual finite syntax shape accepts variable lexical name');good,obs=bindings(src,found)
  try:c=assemble_program(src);od={'accepted':True,'core_sha256':c.sha256,'alpha_equal':alpha(c)==alpha(assemble_program(v1))}
  except ValueError as e:od={'accepted':False,'error':str(e).split('\n')[0]}
  if case=='swapped_args':req(good and od['accepted'] and not od['alpha_equal'] and [x['actual_native_slot'] for x in obs]==alpha_ord(c),'changed ordinary valid binding preserved as non-original alpha')
  else:req(not good and not od['accepted'],'actual symbol fold refuses independently ordinary-invalid source')
  semantic.append({'case':case,'raw_id':id,'actual_binding_complete':good,'actual_bindings':obs,'ordinary':od,'no_target_codegen':True})
 # Actual old fixed grammar cap and profile semantics remain exact.
 oq=json.loads((oldmap/'generate.json').read_bytes());req(h(oldmap/'generate.json')=='abae539b17d90f6c49d7ae9be3e4706bad17ea9c2fcb81a3f797a7014f488462' and h(oldmap/'token-parser.so')==oq['token_parser_linked_sha256'],'exact prior #1696 actual fixed parser')
 oldlib=ctypes.CDLL(str(oldmap/'token-parser.so'));oldstart=oldlib.token_start;oldstart.argtypes=[ctypes.c_uint64];oldstart.restype=ctypes.c_uint64;oldstep=oldlib.token_step;oldstep.argtypes=[ctypes.c_uint64]*3;oldstep.restype=ctypes.c_uint64;oldfinish=oldlib.token_finish;oldfinish.argtypes=[ctypes.c_uint64]*3;oldfinish.restype=ctypes.c_uint64
 oldrows=[]
 for name,src in [('fixed_original',original),('fixed_1025',b' '*(1025-len(original))+original),('variable_long',maxbase)]:
  st=oldstart(11);ref=None
  for i,b in enumerate(src):
   st=oldstep(11,st,b)
   if not st:ref=i;break
  outv=oldfinish(11,st,32);req(bool(outv)==(name=='fixed_original') and (name!='fixed_1025' or ref==1024),'actual old fixed grammar/cap unchanged');oldrows.append({'case':name,'actual_refusal_offset':ref,'actual_result':outv})
 invalid=[]
 for kind,args in [('start',(23,)),('step',(24,0,104)),('step',(25,1,104)),('step',(24,1,128)),('step',(24,1,256)),('step',(24,1<<63,104)),('step',(24,(4096<<47)|1,32)),('finish',(24,1)),('finish',(24,61000)),('finish',(24,(4097<<47)|61000)),('event',(24,1,104)),('event',(25,0,104)),('event',(25,1,128))]:
  f={'start':rs,'step':rt,'finish':rf,'event':revent}[kind];v=f(*args);req(v==(MASK if kind=='event' else 0),'actual wrong raw tag/state/byte refused');invalid.append({'kind':kind,'args':args,'actual_result':v})
 controls={'source_rows':source_rows,'negative_raw':negative,'semantic_controls':semantic,'old_fixed_controls':oldrows,'explicit_invalid':invalid}
 trace=wire({'lexical':lextraces,'pairs':pairtraces,'folds':foldtraces,'raw':rawtraces});(out/'all-traces.json.gz').write_bytes(gzip.compress(trace,mtime=0,compresslevel=9));req(gzip.decompress((out/'all-traces.json.gz').read_bytes())==trace,'exact lossless actual raw traces')
 (out/'controls.json').write_bytes(wire(controls));report={'status':'ACTUAL_NATIVE_VARIABLE_IDENTIFIER_RAW_V2_SKELETON_AND_FULL_SCOPE_FOLD','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','native_source_sha256':h(H/'variable.hepta'),'native_core_sha256':core.sha256,'native_object_sha256':h(o),'native_linked_sha256':h(so),'native_grammar_sha256':h(H/'grammar.json'),'prior_long_fold_receipt_sha256':h(old/'report.json'),'actual_native_calls':sum(counts.values()),'native_call_counts':counts,'actual_raw_sources':len(rawtraces),'complete_original_alpha_source_count':len(source_rows),'actual_source_slot_bindings':sum(len(x['actual_bindings']) for x in source_rows),'actual_lexical_streams':len(lextraces),'actual_pair_streams':len(pairtraces),'actual_fold_runs':len(foldtraces),'native_raw_refusals':len(negative),'semantic_controls':len(semantic),'explicit_invalid_controls':len(invalid),'old_fixed_scope_controls':len(oldrows),'controls_sha256':h(out/'controls.json'),'raw_trace_sha256':sha(trace),'raw_trace_gzip_sha256':h(out/'all-traces.json.gz'),'ordinary_validation_required':True,'ordinary_map_oracle_only':True,'state_not_admission_authority':True,'no_hashed_equality':True,'no_target_codegen':True,'general_parser':False,'native_B3':False,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
