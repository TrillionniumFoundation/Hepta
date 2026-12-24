"""Actual native lexical symbols, scope binding and typed records; independent ordinary alpha equivalence."""
from pathlib import Path
import ctypes,hashlib,json,re,sys,random,copy,importlib.util
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program_native import build_program_machine
from bind import bind,sha,req
H=Path(__file__).resolve().parent;wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();h=lambda p:sha(p.read_bytes());MASK=(1<<64)-1;MARK=1<<63
NAME=re.compile(rb'[A-Za-z_][A-Za-z_0-9]{0,6}')
def expected_symbol(raw):
 if not NAME.fullmatch(raw):return 0
 value=0
 for x in raw:value=value*128+x
 return MARK|(len(raw)<<56)|value
def ordinary_probe(raw):
 text=b'hia-asm.v2 hepta.hia.program.v8 symbol_probe\nexports(probe)\nfn probe('+raw+b':u64) -> (u64) effects() entry(entry)\nblock entry(*)\nret('+raw+b')\nend\n'
 try:c=assemble_program(text);return {'accepted':True,'core_sha256':c.sha256}
 except ValueError as e:return {'accepted':False,'error':str(e).split('\n')[0]}
def alpha(c):
 d=copy.deepcopy(c.as_dict())
 for f in d['functions']:
  req(len(f['blocks'])==1,'finite one-block alpha model')
  b=f['blocks'][0];req(f['params']==b['params'],'entry shorthand exact formal/block parameter identity')
  slots={}
  for i,p in enumerate(f['params']):
   name=p['name'];slots[name]=f'v{i}';p['name']=slots[name]
  # Function/entry parameter dicts are independent copies in ordinary checked Core.
  for i,p in enumerate(b['params']):p['name']=f'v{i}'
  for op in b['ops']:
   op['args']=[slots[x] for x in op['args']]
   req(len(op['out'])==1,'exact one-output primitive alpha')
   p=op['out'][0];name=p['name'];req(name not in slots,'independent unique definition')
   slots[name]=f'v{len(slots)}';p['name']=slots[name]
  b['term']['values']=[slots[x] for x in b['term']['values']]
 return wire(d)
def rename(raw,helper,outer):
 orig=[['a','b','factor','scaled','value'],['a','b','n','first','second']];parts=raw.split(b'fn outer',1);out=[]
 for part,names,values in zip(parts,orig,(helper,outer)):
  m=dict(zip(names,values));pat=rb'\b(?:'+b'|'.join(x.encode() for x in names)+rb')\b';out.append(re.sub(pat,lambda q:m[q.group().decode()].encode(),part))
 return b'fn outer'.join(out)
def main():
 out=Path(sys.argv[1]).resolve();prior=Path(sys.argv[2]).resolve();packed=Path(sys.argv[3]).resolve();numeric=Path(sys.argv[4]).resolve();out.mkdir()
 old=json.loads((prior/'generate.json').read_bytes());req(h(prior/'generate.json')=='bfd3ecc98a1c91f47c693eab3b80779292effc8a4ad5bacc6bc0b0733127222a','exact old actual original machine objects')
 pack=json.loads((packed/'generate.json').read_bytes());req(h(packed/'generate.json')=='2ae5fac9cd55ccfc912dd411e12f46884014b90ef1fc9e81c404e28d24ac2848','exact old packed native source parser receipt')
 spec=importlib.util.spec_from_file_location('source_codec',packed.parent/'generate.py');codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec)
 num=json.loads((numeric/'generate.json').read_bytes());req(h(numeric/'generate.json')=='eac7523e9dfd6e9b041dfe7e71d6f8397af5f970baf9c8f076573232663475bf' and h(numeric/'numeric-lexer.so')==num['numeric_lexer_linked_sha256'],'exact prior native decimal byte lexer')
 spec2=importlib.util.spec_from_file_location('numeric_codec',numeric.parent/'generate.py');nc=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(nc);nlib=ctypes.CDLL(str(numeric/'numeric-lexer.so'))
 raw=(H/'symbol_binder.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='a71e560ff1e3b758a67500a055c0938408c37203509d0e03252b96f7f0cab268','exact native packed symbol binder Core')
 o=out/'symbols.o';so=out/'symbols.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native symbol binder object')
 lib=ctypes.CDLL(str(so));counts={};decimal_counts={'start':0,'step':0,'finish':0}
 def fn(name,n,owner=lib):
  f=getattr(owner,name);f.argtypes=[ctypes.c_uint64]*n;f.restype=ctypes.c_uint64
  def call(*args):counts[name]=counts.get(name,0)+1;return f(*args)
  return call
 start=fn('symbol_start',1);step=fn('symbol_step',3);finish=fn('symbol_finish',2);action=fn('bind_action',9);record=fn('bound_record',5);body=fn('bound_body',6);native=fn('native_source_plan',6)
 def nfn(name,n):
  f=getattr(nlib,name);f.argtypes=[ctypes.c_uint64]*n;f.restype=ctypes.c_uint64;return f
 ns,nt,nf=nfn('literal_start',2),nfn('literal_step',5),nfn('literal_finish',4)
 def lex(rawname):
  st=start(17);req(st==MARK,'actual start');trace=[]
  for i,ch in enumerate(rawname):
   nxt=step(17,st,ch);trace.append([i,ch,st,nxt])
   if not nxt:return 0,trace
   st=nxt
  result=finish(17,st);return result,trace
 lexical=[];samples=sorted(set([bytes([b]) for b in range(256)]+[b'A'+bytes([b]) for b in range(256)]+[b'',b'Abc_123',b'Abc_1234',b'A'*128,b'A'*129,b'_123456',b'000',b'na\xc3\xafve',b'first',b'second',b'factor',b'scaled',b'value',b'a',b'b',b'n']))
 for name in samples:
  result,trace=lex(name);oracle=expected_symbol(name);req(result==oracle,'actual native packed lexical exact independent oracle');od=ordinary_probe(name)
  if oracle:req(od['accepted'],'ordinary exact supported lexical name')
  lexical.append({'name_hex':name.hex(),'actual_symbol':result,'trace':trace,'ordinary':od})
 invalid=[]
 for tag in (0,16,18,MASK):
  req(start(tag)==0,'wrong start tag');invalid.append({'call':'start','args':[tag],'actual':0})
 for st in [0,MARK|1,MARK|(1<<56),MARK|(1<<56)|48,MARK|(1<<56)|65|(1<<49),MARK|(1<<60),MARK|(2<<56)|65,MARK|(7<<56)|65,MASK]:
  for kind,args in [('step',(17,st,65)),('finish',(17,st))]:
   z=(step if kind=='step' else finish)(*args);req(z==0,'malformed packed state rejected');invalid.append({'call':kind,'args':args,'actual':z})
 for args in [(18,MARK,65),(17,MARK,128),(17,MARK,256),(17,MARK,MASK)]:
  z=step(*args);req(z==0,'invalid byte/tag');invalid.append({'call':'step','args':args,'actual':z})
 for args in [(18,expected_symbol(b'a')),(17,MARK)]:
  z=finish(*args);req(z==0,'wrong finish tag/empty');invalid.append({'call':'finish','args':args,'actual':z})
 # All scope candidates derived by actual lexer, including valid names in distinct scopes.
 names=[lex(x)[0] for x in (b'a',b'B2',b'_C',b'def',b'e123456',b'other',b'future')];scope=[]
 def bind_call(mode,table,cand,tag=18,count=None):return action(tag,mode,len(table) if count is None else count,*((table+[0]*5)[:5]),cand)
 for count in range(6):
  table=names[:count]
  for ix,cand in enumerate(names):
   z=bind_call(1,table,cand);want=ix+1 if ix<count else 0;req(z==want,'actual native prefix scope lookup');scope.append({'mode':1,'scope':table,'candidate':cand,'actual':z,'expected':want})
   z=bind_call(0,table,cand);want=count+1 if ix>=count and count<5 else 0;req(z==want,'actual native define/duplicate/cap refusal');scope.append({'mode':0,'scope':table,'candidate':cand,'actual':z,'expected':want})
 for args in [(17,1,1,names[0],0,0,0,0,names[0]),(18,2,1,names[0],0,0,0,0,names[0]),(18,1,6,*names[:5],names[0]),(18,1,2,names[0],names[0],0,0,0,names[0]),(18,1,1,names[0],names[1],0,0,0,names[0]),(18,1,2,names[0],0,0,0,0,names[0]),(18,1,1,MARK,0,0,0,0,names[0]),(18,0,1,names[0],0,0,0,0,MARK),(18,1,1,names[0],0,0,0,0,0)]:
  z=action(*args);req(z==0,'invalid/duplicate forged scope refusal');invalid.append({'call':'bind','args':args,'actual':z})
 for args in [(18,1,1,0,0),(19,0,1,0,0),(19,1,0,0,0),(19,1,1,1,0),(19,2,1,0,1),(19,3,6,1,2),(19,4,1,1,0),(19,4,0,1,1),(19,5,1,1,6)]:
  z=record(*args);req(z==0,'bad typed record refuses');invalid.append({'call':'record','args':args,'actual':z})
 for args in [(19,3,1,1,1,0),(20,2,1,1,0,0),(20,3,1,1,1,1),(20,4,1,1,1,0),(20,3,65537,1,1,0),(20,3,1,0,1,0)]:
  z=body(*args);req(z==0,'bad body record transport refuses');invalid.append({'call':'body','args':args,'actual':z})
 # Actual source binding through independently observed ordinary raw source spans.
 # The host supplies raw name bytes and known source-level opcode kinds, never name lookup results or machine plans.
 def source_binding(src,c,mp):
  maps={n['path']:n for n in mp['nodes']};d=c.as_dict();calls=[];bodies=[];factors=[]
  def lex_path(path):
   node=maps[path];name=src[node['byte_start']:node['byte_end']];sym,tr=lex(name);req(sym==expected_symbol(name),'actual source lex matches independent packed symbol oracle');calls.append({'kind':'lex','path':path,'start':node['byte_start'],'end':node['byte_end'],'raw_hex':name.hex(),'actual_symbol':sym,'trace':tr});return sym
  for fi,f in enumerate(d['functions']):
   table=[];records=[];prefix=f'/functions/{fi}';block=prefix+'/blocks/0'
   def one(path,mode):
    sym=lex_path(path)
    if not sym:return 0
    z=bind_call(mode,table,sym);calls.append({'kind':'define' if mode==0 else 'resolve','path':path,'scope':table.copy(),'actual_symbol':sym,'actual_slot':z})
    if mode==0 and z: req(z==len(table)+1,'actual native sequential definition ordinal');table.append(sym)
    return z
   for pi,_ in enumerate(f['params']):
    if not one(prefix+f'/params/{pi}',0):return None,calls
   b=f['blocks'][0]
   for oi,op in enumerate(b['ops']):
    p=block+f'/ops/{oi}';args=[one(p+f'/args/{i}',1) for i,_ in enumerate(op['args'])]
    if any(a==0 for a in args):return None,calls
    dest=one(p+'/out/0',0)
    if not dest:return None,calls
    code={'const':1,'int.mul.wrap':2,'int.add.wrap':3,'call':5}[op['op']]
    if code==5:req(op['attrs']['function']=='helper','fixed original callee')
    if code==1:
     node=maps[p+'/attrs'];literal=src[node['byte_start']:node['byte_end']];nfout=nc.parse(64,literal,ns,nt,nf,decimal_counts);req(nfout['accepted'],'actual prior native decimal lexer on exact raw factor bytes');factors.append(nfout['acc']);calls.append({'kind':'native_decimal','path':p+'/attrs','raw_hex':literal.hex(),'result':nfout})
    z=record(19,code,dest,*((args+[0,0])[:2]));req(z>0,'actual typed body record');records.append(z);calls.append({'kind':'record','source_op':code,'actual_dest':dest,'actual_args':args,'actual_record_plus_one':z})
   v=one(block+'/term/values/0',1)
   if not v:return None,calls
   z=record(19,4,0,v,0);req(z>0,'actual typed ret record');records.append(z);calls.append({'kind':'record','source_op':4,'actual_dest':0,'actual_args':[v],'actual_record_plus_one':z})
   word=body(20,len(records),*((records+[0]*4)[:4]));req(word>0,'actual native typed body word');bodies.append(word);calls.append({'kind':'body','actual_record_words':records,'actual_body_word':word})
  desc0=codec.source_words(c);req(len(factors)==1,'exact one native numeric literal')
  desc=(desc0[0],desc0[1],*bodies,factors[0]);req(desc==desc0,'independent ordinary positional Core exact actual native binding and record/body words')
  return desc,calls
 variants={
 'original':(['a','b','factor','scaled','value'],['a','b','n','first','second']),
 'short':(['x','y','k','s','v'],['x','y','z','p','q']),
 'mixed':(['_a','B2','Fct0','S_3','val_4'],['_a','B2','N_2','F_1','S_2']),
 'seven':(['Abc_123','Bbb_222','Fct_003','Scl_444','Val_555'],['Abc_123','Bbb_222','Nnn_333','Frs_444','Sec_555'])}
 original=(H/'internal-v2.hepta').read_bytes();v1=(H/'internal.hepta').read_bytes();objects={};sources=[]
 for f in (17,128):
  canon=v1.replace(b'17}',(str(f)+'}').encode());projected=assemble_program(canon)
  for name,(he,ou) in variants.items():
   src=rename(original.replace(b'17\n',(str(f)+'\n').encode()),he,ou);c,mp=assemble_program_with_map(src);req(alpha(c)==alpha(projected),'independent complete alpha-normalized Core exact original semantics');req((c.sha256==projected.sha256)==(name=='original'),'renamed distinct exact Core identity')
   desc,tr=source_binding(src,c,mp);req(desc is not None and desc==codec.source_words(projected),'actual native symbol binder exact original projected typed body')
   tracefile=f'factor{f}-{name}.binding.json';(out/tracefile).write_bytes(wire({'actual_trace':tr,'raw_source_map':mp,'alpha_core_sha256':sha(alpha(c)),'renamed_core_sha256':c.sha256,'projected_core_sha256':projected.sha256,'actual_native_description':desc}))
   sources.append({'name':name,'factor':f,'raw_source_sha256':sha(src),'actual_renamed_core_sha256':c.sha256,'projected_core_sha256':projected.sha256,'trace_file':tracefile,'trace_sha256':h(out/tracefile)})
   for order in (0,1):
    for strategy in (0,1):
     ws,meta,text,obj,bi=codec.actual(native,desc,order,strategy);base_name=('tail-' if strategy else 'call-')+f'factor{f}-'+('backward' if order else 'forward');label=name+'-'+base_name;z=old['source_objects'][base_name];req(ws==z['native_words'] and meta==z['native_metadata'] and obj==(prior/(base_name+'.o')).read_bytes() and projected.sha256==z['core_sha256'],'actual native binder→typed record→machine output exact original projected subject')
     for ext,data in (('.hepta',src),('.renamed.core.json',c.canonical_bytes),('.core.json',projected.canonical_bytes),('.projected.hepta',canon),('.o',obj),('.text',text)):(out/(label+ext)).write_bytes(data)
     objects[label]={'prior_subject':base_name,'factor':f,'variant':name,'source_sha256':sha(src),'renamed_core_sha256':c.sha256,'core_sha256':projected.sha256,'projected_source_sha256':sha(canon),'source_words':desc,'native_metadata':meta,'native_words':ws,'text_sha256':sha(text),'object_sha256':sha(obj),'actual_binding_trace':tracefile,'actual_binding_trace_sha256':h(out/tracefile),'binding':bi}
 # Ordinary valid but semantically changed actual sources; native role sequence detects unsupported positional graph.
 changed=[]
 for case,src in [('swapped_args',original.replace(b'call helper(a,b)',b'call helper(b,a)')),('return_first',original.replace(b'ret(second)',b'ret(first)')),('name_too_long',rename(original,['longname','b','factor','scaled','value'],['a','b','n','first','second']))]:
  c,mp=assemble_program_with_map(src);desc,tr=source_binding(src,c,mp)
  z=0 if desc is None else native(*desc,32);req(z==0,'actual changed role or lexical source refuses');changed.append({'case':case,'source_sha256':sha(src),'core_sha256':c.sha256,'actual_desc':desc,'actual_trace':tr,'actual_finish':z,'no_target_output':True})
 # Duplicate/unknown sources independently refused by ordinary admission; use their actual raw repeated/unknown lexical name on native binder.
 ordinary_bad=[]
 for label,src,table,name in [('duplicate_formal',original.replace(b'a:u64,b:u64',b'a:u64,a:u64',1),[b'a'],b'a'),('unknown_use',original.replace(b'call helper(first,n)',b'call helper(ghost,n)'),[b'a',b'b',b'n',b'first'],b'ghost'),('future_use',original.replace(b'call helper(a,b)',b'call helper(second,b)'),[b'a',b'b',b'n'],b'second')]:
  try:assemble_program(src)
  except ValueError as e:err=str(e).split('\n')[0]
  else:raise ValueError('ordinary invalid source unexpectedly accepted')
  tbl=[lex(x)[0] for x in table];sym=lex(name)[0];z=bind_call(0 if label=='duplicate_formal' else 1,tbl,sym);req(z==0,'actual native duplicate/unknown/future symbol refusal');ordinary_bad.append({'case':label,'source_sha256':sha(src),'ordinary_error':err,'actual_scope':tbl,'actual_symbol':sym,'actual_result':z})
 req(len(objects)==32 and len(sources)==8,'exact renamed source machine roster')
 (out/'symbol-controls.json').write_bytes(wire({'lexical':lexical,'native_invalid':invalid,'scope_controls':scope,'source_renames':sources,'ordinary_valid_incompatible':changed,'ordinary_invalid_native_control':ordinary_bad}))
 (out/'generate.json').write_bytes(wire({'status':'ACTUAL_NATIVE_SYMBOL_BINDING_TO_EXACT_POSITIONAL_MACHINE_PLAN','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','native_source_sha256':h(H/'symbol_binder.hepta'),'native_core_sha256':core.sha256,'native_object_sha256':h(o),'native_linked_sha256':h(so),'native_query_counts':counts,'actual_native_calls':sum(counts.values()),'prior_decimal_calls':sum(decimal_counts.values()),'prior_decimal_query_counts':decimal_counts,'lexical_cases':len(lexical),'lexical_refusals':sum(not x['actual_symbol'] for x in lexical),'scope_controls':len(scope),'explicit_invalid_controls':len(invalid),'ordinary_valid_incompatible_count':len(changed),'ordinary_invalid_native_count':len(ordinary_bad),'actual_source_variants':len(sources),'actual_source_layout_objects':len(objects),'controls_sha256':h(out/'symbol-controls.json'),'source_objects':objects,'ordinary_validation_required':True,'bounded_alpha_projection':True,'general_source_parser':False,'native_B3':False,'production':False}))
 print('native calls',sum(counts.values()),'prior decimal',sum(decimal_counts.values()),'lexical',len(lexical),'refused',sum(not x['actual_symbol'] for x in lexical),'scope',len(scope),'invalid',len(invalid),'actual sources',len(sources),'objects',len(objects),h(out/'generate.json'))
if __name__=='__main__':main()
