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
 out=Path(sys.argv[1]).resolve();old=Path(sys.argv[2]).resolve();out.mkdir()
 orig=json.loads((old/'report.json').read_bytes());req(h(old/'report.json')=='bedfbe44b3a7abe1bdd93d094b1548dd7d268dbf5be2c8fb8fefb79955d90e74' and h(old/'stream.so')==orig['native_linked_sha256'],'exact #1707 prior genuine lexical/pair native artifact')
 raw=(H/'long_scope.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='75e4f46b5f8c5ff56637586ec94988352774a80564f44c6a230e702008d690ec','exact native scope fold source Core')
 o=out/'fold.o';so=out/'fold.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native HIA scope fold artifact')
 lib=ctypes.CDLL(str(so));counts={}
 def fn(n,size):
  f=getattr(lib,n);f.argtypes=[ctypes.c_uint64]*size;f.restype=ctypes.c_uint64
  def call(*args):counts[n]=counts.get(n,0)+1;return f(*args)
  return call
 ls=fn('lex_start',1);lt=fn('lex_step',3);lf=fn('lex_finish',2);ps=fn('pair_start',1);pt=fn('pair_step',4);pf=fn('pair_finish',2);fs=fn('fold_start',9);fr=fn('fold_request',2);ft=fn('fold_step',3);ff=fn('fold_finish',2)
 lextraces=[];pairtraces=[];foldtraces=[]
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
 # Every bounded scope count and candidate slot tested with long names sharing first127 bytes.
 names=[b'A'*127+bytes([b]) for b in b'BCDEF'];other=b'A'*127+b'Z';scopecontrols=[]
 for n in range(6):
  scope=names[:n]
  for cand in names+[other]:
   for mode in (0,1):
    result,id=foldrun(mode,scope,cand);scopecontrols.append({'count':n,'mode':mode,'candidate_hex':cand.hex(),'actual_result':result,'fold_id':id})
 duplicate=[]
 for mode in (0,1):
  for scope,cand in [([names[0],names[0]],other),([names[0],names[1],names[0]],names[2]),([names[0],names[1]],names[0]),([names[0],names[1]],other),([b'A'*129],other),([],b'A'*129),([],b'')]:
   result,id=foldrun(mode,scope,cand);duplicate.append({'fold_id':id,'actual_result':result,'mode':mode,'scope_hex':[x.hex() for x in scope],'candidate_hex':cand.hex()})
 # Raw long name source fixtures: actual ordinary validation and exact alpha independent original.
 original=(H/'internal-v2.hepta').read_bytes();v1=(H/'internal.hepta').read_bytes()
 rename_sets={
 'eight':([b'A'*7+b'B',b'A'*7+b'C',b'A'*7+b'D',b'A'*7+b'E',b'A'*7+b'F'],[b'A'*7+b'B',b'A'*7+b'C',b'A'*7+b'D',b'A'*7+b'E',b'A'*7+b'F']),
 'mixed':([b'X'*7+b'A',b'X'*62+b'B',b'X'*126+b'C',b'X'*127+b'D',b'X'*127+b'E'],[b'X'*127+b'D',b'X'*127+b'E',b'X'*7+b'A',b'X'*62+b'B',b'X'*126+b'C']),
 'full128':(names,names)}
 source_rows=[]
 for factor in (17,128):
  origsrc=original.replace(b'17\n',(str(factor)+'\n').encode());projected=assemble_program(v1.replace(b'17}',(str(factor)+'}').encode()))
  for name,(he,ou) in rename_sets.items():
   src=rename(origsrc,he,ou);c,mp=assemble_program_with_map(src);req(c.sha256!=projected.sha256 and alpha(c)==alpha(projected),'independent complete long renamed ordinary Core alpha exact original; identities distinct')
   maps={x['path']:x for x in mp['nodes']};d=c.as_dict();obs=[]
   for fi,f in enumerate(d['functions']):
    scope=[];prefix=f'/functions/{fi}';block=prefix+'/blocks/0'
    def one(path,mode):
     loc=maps[path];rawname=src[loc['byte_start']:loc['byte_end']];actual,foldid=foldrun(mode,scope,rawname);req(actual>0,'actual native role slot resolution/definition')
     if mode==0:scope.append(rawname)
     obs.append({'path':path,'raw_start':loc['byte_start'],'raw_end':loc['byte_end'],'raw_hex':rawname.hex(),'mode':mode,'actual_native_slot':actual,'fold_id':foldid});return actual
    for pi,_ in enumerate(f['params']):one(prefix+f'/params/{pi}',0)
    for oi,op in enumerate(f['blocks'][0]['ops']):
     p=block+f'/ops/{oi}'
     for ai,_ in enumerate(op['args']):one(p+f'/args/{ai}',1)
     one(p+'/out/0',0)
    one(block+'/term/values/0',1)
   # Independent ordinary normalized Core role coordinates must equal actual native slot sequence.
   normalized=json.loads(alpha(c));expected=[]
   for f in normalized['functions']:
    expected.extend(int(p['name'][1:])+1 for p in f['params'])
    for op in f['blocks'][0]['ops']:
     expected.extend(int(x[1:])+1 for x in op['args']);expected.append(int(op['out'][0]['name'][1:])+1)
    expected.extend(int(x[1:])+1 for x in f['blocks'][0]['term']['values'])
   req([x['actual_native_slot'] for x in obs]==expected,'whole long-source actual native slots exact independent ordinary alpha coordinates')
   stem=f'factor{factor}-{name}';(out/(stem+'.hepta')).write_bytes(src);(out/(stem+'.core.json')).write_bytes(c.canonical_bytes);source_rows.append({'case':stem,'factor':factor,'source_sha256':sha(src),'renamed_core_sha256':c.sha256,'projected_core_sha256':projected.sha256,'alpha_core_sha256':sha(alpha(c)),'source_map':mp,'actual_bindings':obs,'no_target_codegen':True})
 # Actual malformed fold controls and length/pair framing mismatch.
 a,aid=lexrun(names[0]);b,bid=lexrun(names[1]);c,cid=lexrun(other);st=fs(23,1,2,c,a,b,0,0,0);pair,pid=pairrun(names[0],names[1]);short,shortid=pairrun(b'A',b'B');incomplete=pt(22,ps(22),65,65)
 tests=[('start',(22,1,2,c,a,b,0,0,0)),('start',(23,2,2,c,a,b,0,0,0)),('start',(23,1,6,c,a,b,0,0,0)),('start',(23,1,2,c,a,0,0,0,0)),('start',(23,1,1,c,a,b,0,0,0)),('start',(23,1,0,LEX,0,0,0,0,0)),('request',(22,st)),('request',(23,0)),('request',(23,st|1<<63^MARK)),('finish',(23,st)),('finish',(22,st)),('step',(22,st,pair)),('step',(23,st,0)),('step',(23,st,incomplete)),('step',(23,st,short)),('step',(23,0,pair)),('request',(23,(st|(5<<56)))),('finish',(23,(st|(15<<52))))]
 # A deliberately malformed state with reserved marker changed.
 tests[8]=('request',(23,st^1<<63))
 fns={'start':fs,'request':fr,'finish':ff,'step':ft};invalid=[]
 for kind,args in tests:
  z=fns[kind](*args);req(z==0,'actual malformed fold state/pair mismatch refused '+kind);invalid.append({'function':kind,'args':args,'actual_result':z})
 controls={'scope_controls':scopecontrols,'duplicate_and_boundary':duplicate,'source_rows':source_rows,'invalid_controls':invalid}
 trace=wire({'lexical':lextraces,'pairs':pairtraces,'folds':foldtraces});(out/'all-traces.json.gz').write_bytes(gzip.compress(trace,mtime=0,compresslevel=9));req(gzip.decompress((out/'all-traces.json.gz').read_bytes())==trace,'exact lossless trace')
 (out/'controls.json').write_bytes(wire(controls));report={'status':'ACTUAL_HIA_FULL_LENGTH_LEXICAL_SCOPE_FOLD_NO_TARGET_CODEGEN','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','native_source_sha256':h(H/'long_scope.hepta'),'native_core_sha256':core.sha256,'native_object_sha256':h(o),'native_linked_sha256':h(so),'prior_stream_receipt_sha256':h(old/'report.json'),'actual_native_calls':sum(counts.values()),'native_call_counts':counts,'actual_lexical_streams':len(lextraces),'actual_pair_streams':len(pairtraces),'actual_fold_runs':len(foldtraces),'scope_controls':len(scopecontrols),'scope_refusals':sum(not v['actual_result'] for v in scopecontrols),'duplicate_and_boundary_controls':len(duplicate),'duplicate_and_boundary_refusals':sum(not v['actual_result'] for v in duplicate),'long_renamed_source_count':len(source_rows),'actual_source_slot_bindings':sum(len(x['actual_bindings']) for x in source_rows),'explicit_invalid_controls':len(invalid),'controls_sha256':h(out/'controls.json'),'raw_trace_sha256':sha(trace),'raw_trace_gzip_sha256':h(out/'all-traces.json.gz'),'ordinary_validation_required':True,'state_not_admission_authority':True,'no_hashed_equality':True,'no_target_codegen':True,'generic_binder':False,'native_B3':False,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
