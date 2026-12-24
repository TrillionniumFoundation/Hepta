"""Actual native canonical raw v1/v2 one-function wide-DAG source→two descriptor words."""
from pathlib import Path
import ctypes,hashlib,json,sys,re,random,gzip
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program_native import build_program_machine
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
MASK=(1<<64)-1;LEX=0x4c45580000000000;PAIR=0x4551000000000000;LOOK=0x4c4b000000000000;OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
def req(x,m):
 if not x:raise ValueError(m)
def lexical(x):return bool(re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',x))
def ordinary_descriptor(c):
 d=c.as_dict();req(d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1,'exact pure ordinary schema/function count');f=d['functions'][0];req(not f['effects'] and f['returns']==['u64'] and len(f['params'])==2 and len(f['blocks'])==1 and d['exports']==[f['name']],'ordinary pure two-param one public function')
 b=f['blocks'][0];req(b['params']==f['params'] and b['id']==f['entry'] and b['term']['op']=='ret','ordinary exact single entry block')
 names=[p['name'] for p in f['params']];ops=[]
 for row in b['ops']:
  req(row['op'] in OP.values() and not row['attrs'] and len(row['args'])==2 and len(row['out'])==1 and row['out'][0]['type']=='u64','ordinary bounded operation')
  op=next(k for k,v in OP.items() if v==row['op']);a,cslot=[names.index(x) for x in row['args']];ops.append((op,a,cslot));names.append(row['out'][0]['name'])
 ret=names.index(b['term']['values'][0]);n=len(ops);req(1<=n<=8,'ordinary finite width')
 words=[n|(ret<<4)|sum((op|(a<<3)|(b<<7))<<(8+11*i) for i,(op,a,b) in enumerate(ops[:5])),sum((op|(a<<3)|(b<<7))<<(11*i) for i,(op,a,b) in enumerate(ops[5:]))]
 return words,ops,ret
def source_case(version,shorthand,meta,names,ops,ret):
 module,fun,block=meta;params=names[:2];header=(f'hia-asm.v{version} hepta.hia.program.v8 '.encode()+module+b'\nexports('+fun+b')\nfn '+fun+b'('+params[0]+b':u64,'+params[1]+b':u64) -> (u64) effects() entry('+block+b')\nblock '+block+b'('+(b'*' if shorthand else params[0]+b':u64,'+params[1]+b':u64')+b')\n')
 body=b''.join(b'  '+names[i+2]+b':u64 = '+OP[o].encode()+b'('+names[a]+b','+names[b]+b')\n' for i,(o,a,b) in enumerate(ops))
 return header+body+b'  ret('+names[ret]+b')\nend\n'
def main():
 out=Path(sys.argv[1]).resolve();profile=Path(sys.argv[2]).resolve();out.mkdir()
 req(h(profile/'actual.json')=='dbfa7234d28885f2966170927d6aa9cca8b8913e28e8b026a361ab98d4ac9ba7' and h(profile/'planner.so')=='115158aee6e7756bedc870a19f98034808d83bea585b04b75326a8008cd5096d' and h(profile/'wide_dag.hepta')=='e7c7edf6a7b9bdb33df07d1abf412e15e3aac79c8c91094c0ea7a5e28cc6e632','exact #1705 native wide-DAG planner artifact')
 raw=(H/'front.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='c45d5857c77f2d4cff6c28f73b22286fa5eb71a195bf87f37de8ea70dcc9361b','native raw source parser Core')
 o=out/'front.o';so=out/'front.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native frontend direct object')
 lib=ctypes.CDLL(str(so));counts={}
 def fn(n,size,L=lib):
  f=getattr(L,n);f.argtypes=[ctypes.c_uint64]*size;f.restype=ctypes.c_uint64
  def call(*args):counts[n]=counts.get(n,0)+1;return f(*args)
  return call
 ls=fn('lex_start',1);lt=fn('lex_step',3);lf=fn('lex_finish',2);ps=fn('pair_start',1);pt=fn('pair_step',4);pf=fn('pair_finish',2);rs=fn('raw_start',1);rt=fn('raw_step',3);revent=fn('raw_event',3);rf=fn('raw_finish',2);bs=fn('lookup_start',4);br=fn('lookup_request',2);bt=fn('lookup_step',4);bf=fn('lookup_finish',2);rw=fn('row_word',5);dw=fn('descriptor_word',12)
 old=ctypes.CDLL(str(profile/'planner.so'));plan=fn('plan_byte',3,old)
 rawtr=[];lextr=[];pairtr=[];bindtr=[]
 def rawrun(src):
  st=rs(28);req(st==1,'actual native start');trace=[];names={};ops={}
  for i,b in enumerate(src):
   ns=rt(28,st,b);ev=revent(29,st,b);req((ev==MASK)==(ns==0),'actual native event transition refusal')
   trace.append([i,b,st,ns,ev]);st=ns
   if not st:break
   req(((st>>24)&16383)==i+1,'native actual raw physical count')
   if ev:
    role=ev&255;kind=(ev>>8)&255;start=(ev>>16)&65535;end=(ev>>32)&65535;op=(ev>>48)&255
    req(0<=start<end==i,'actual native token event exclusive span')
    if kind==1:req(role not in names and op==0 and lexical(src[start:end]),'actual native name token exact valid extent');names[role]={'start':start,'end':end,'word':ev}
    elif kind==2:req(role not in ops and 1<=op<=6 and src[start:end]==OP[op].encode(),'actual native opcode event exact source token');ops[role]={'start':start,'end':end,'opcode':op,'word':ev}
    else:raise ValueError('unknown actual native token event')
  n=rf(28,st);rid=len(rawtr);rawtr.append({'raw_hex':src.hex(),'source_sha256':sha(src),'trace':trace,'actual_terminal':st,'actual_rows':n,'name_events':names,'opcode_events':ops,'partial_discarded':not bool(n)})
  if n:
   shorthand=bool(st&(1<<43));expected=set(range(1,8))|({8,9} if not shorthand else set())|set(range(10,10+3*n))|{34};req(set(names)==expected and set(ops)==set(range(1,n+1)),'complete native header/name/op/return role roster')
  return (names,ops,n,st,rid)
 def lexraw(name):
  st=ls(21);trace=[]
  for i,ch in enumerate(name):
   ns=lt(21,st,ch);req(ns==(LEX+i+1 if lexical(name[:i+1]) else 0),'actual native lexical exact raw slices');trace.append([i,ch,st,ns]);st=ns
   if not st:break
  v=lf(21,st);req(v==(len(name) if lexical(name) else 0),'actual native complete lexical length');id=len(lextr);lextr.append({'raw_hex':name.hex(),'trace':trace,'actual_state':st,'actual_result':v});return st if v else 0,id
 def pair(left,right):
  st=ps(22);trace=[]
  for i in range(max(len(left),len(right))+1):
   a=left[i] if i<len(left) else 256;b=right[i] if i<len(right) else 256
   ns=pt(22,st,a,b);lp=left[:i+1];rp=right[:i+1];want=PAIR|len(lp)|(len(rp)<<8)|(int(i>=len(left))<<16)|(int(i>=len(right))<<17)|(int(lp!=rp)<<18) if lexical(lp) and lexical(rp) else 0
   req(ns==want,'actual native pair prefix equality exact independent oracle');trace.append([i,a,b,st,ns]);st=ns
   if not st:break
  v=pf(22,st);want=(1 if left==right else 2) if lexical(left) and lexical(right) else 0;req(v==want,'actual native exact pair equality');id=len(pairtr);pairtr.append({'left_hex':left.hex(),'right_hex':right.hex(),'trace':trace,'actual_state':st,'actual_result':v});return st,id
 def lookup(scope,cand,mode):
  cs,cid=lexraw(cand);st=bs(30,mode,len(scope),cs);initial=st;trace=[];match=0
  for i,(name,lstate,lid) in enumerate(scope):
   if not st:break
   reqslot=br(30,st);req(reqslot==i+1,'actual native sequential requested visible slot')
   p,pid=pair(name,cand);ns=bt(30,st,lstate,p);val=pairtr[pid]['actual_result']
   if val==1 and match:want=0
   else:
    want=st+4096
    if val==1:match=i+1;want|=match<<16
   req(ns==want,'actual native sequential scope equality fold');trace.append({'request':reqslot,'slot_lex_id':lid,'pair_id':pid,'before':st,'after':ns});st=ns
  if st:req(br(30,st)==0 and bt(30,st,0,0)==0,'native complete lookup refuses extra comparison')
  result=bf(30,st);names=[x[0] for x in scope];want=(names.index(cand)+1 if cand in names else 0) if mode else (len(names)+1 if cand not in names and len(names)<10 else 0);req(result==want,'actual native lookup/define exact visible raw identity oracle')
  id=len(bindtr);bindtr.append({'candidate_lex_id':cid,'scope_lex_ids':[x[2] for x in scope],'mode':mode,'initial':initial,'trace':trace,'final':st,'result':result});return result,cs,cid,id
 def binding(src,names,ops,n,st):
  def token(id):
   z=names[id];return src[z['start']:z['end']]
  # Header equality is actual native pair-stream equality. No host equality supplies native result.
  header=[]
  for a,b in [(2,3),(6,7)]+([] if st&(1<<43) else [(4,8),(5,9)]):
   ss,pid=pair(token(a),token(b));ok=pairtr[pid]['actual_result']==1;header.append({'left_role':a,'right_role':b,'pair_id':pid,'actual_equal':ok})
   if not ok:return None,header,[]
  scope=[];obs=[];rows=[]
  def one(role,mode):
   raw=token(role);v,ls,lid,bid=lookup(scope,raw,mode);obs.append({'role':role,'mode':mode,'actual_slot':v,'lookup_id':bid,'raw_hex':raw.hex()})
   if mode==0 and v:scope.append((raw,ls,lid))
   return v
  for role in (4,5):
   if not one(role,0):return None,header,obs
  for i in range(n):
   lhs=one(11+3*i,1);rhs=one(12+3*i,1)
   if not lhs or not rhs:return None,header,obs
   dst=one(10+3*i,0)
   if not dst:return None,header,obs
   req(dst==i+3,'actual native sequential SSA output slot')
   row=rw(31,i,ops[i+1]['opcode'],lhs,rhs);req(row>0,'actual native 11-bit role row pack');rows.append(row)
  ret=one(34,1)
  if not ret:return None,header,obs
  words=[dw(31,n,ret,*((rows+[0]*8)[:8]),i) for i in (0,1)];req(all(x!=MASK for x in words),'actual native two-word source descriptor')
  req(dw(31,n,ret,*((rows+[0]*8)[:8]),2)==MASK,'actual invalid source descriptor selector refuses')
  return {'actual_words':words,'native_rows_plus_one':rows,'actual_return_slot':ret,'actual_row_count':n},header,obs
 rng=random.Random(2026122419);sources=[]
 for n in range(1,9):
  for op in range(1,7):
   # Distinct graph shape and returns early/final, all opcode/width combinations.
   rows=[(op,0,1)]+[(rng.randrange(1,7),rng.randrange(i+2),rng.randrange(i+2)) for i in range(1,n)];ret=(n+1 if op%3==0 else 0 if op%3==1 else rng.randrange(n+2))
   ver=1 if op%2 else 2;short=ver==2 and op%4==0
   # 128-char collisions in all slots for selected 8 cases, arbitrary module/function/block names.
   if op==6:
    names=[b'X'*127+bytes([65+i]) for i in range(n+2)];meta=[b'M'*128,b'F'*128,b'B'*128]
   elif op==5:names=[('var_'+str(i)).encode() for i in range(n+2)];meta=[b'mod_7',b'compute7',b'entry_2']
   elif op==4:names=[b'_' + bytes([65+i]) for i in range(n+2)];meta=[b'_M',b'_F',b'_B']
   else:names=[('v'+str(i)).encode() for i in range(n+2)];meta=[b'm',b'f',b'e']
   src=source_case(ver,short,meta,names,rows,ret);ne,oe,cnt,st,rid=rawrun(src);req(cnt==n,'actual raw wide source row count')
   desc,header,obs=binding(src,ne,oe,cnt,st);req(desc is not None,'actual complete native source binding')
   # Independent ordinary admission and serializer only AFTER native descriptor.
   c,mp=assemble_program_with_map(src);expected,ordinary_ops,ordinary_ret=ordinary_descriptor(c);req(desc['actual_words']==expected and ordinary_ops==rows and ordinary_ret==ret,'actual native two-word descriptor exact ordinary Core graph')
   m={x['path']:x for x in mp['nodes']};prefix='/functions/0';block=prefix+'/blocks/0';mapping={1:'/module',4:prefix+'/params/0',5:prefix+'/params/1',34:block+'/term/values/0'}
   if not short:mapping.update({8:block+'/params/0',9:block+'/params/1'})
   for i in range(n):mapping.update({10+3*i:block+f'/ops/{i}/out/0',11+3*i:block+f'/ops/{i}/args/0',12+3*i:block+f'/ops/{i}/args/1'})
   req(all((ne[k]['start'],ne[k]['end'])==(m[path]['byte_start'],m[path]['byte_end']) for k,path in mapping.items()),'actual native name intervals exact ordinary source map')
   d=c.as_dict();f=d['functions'][0];req(src[ne[2]['start']:ne[2]['end']].decode()==d['exports'][0] and src[ne[3]['start']:ne[3]['end']].decode()==f['name'] and src[ne[6]['start']:ne[6]['end']].decode()==f['entry'] and src[ne[7]['start']:ne[7]['end']].decode()==f['blocks'][0]['id'],'actual header name tokens exact ordinary Core')
   length=plan(*desc['actual_words'],0);req(1<=length<0xffffffff,'unchanged native #1705 metadata acceptance only')
   label=f'n{n}-op{op}';(out/(label+'.hepta')).write_bytes(src);(out/(label+'.core.json')).write_bytes(c.canonical_bytes);sources.append({'name':label,'raw_id':rid,'source_sha256':sha(src),'core_sha256':c.sha256,'ordinary_source_map':mp,'native_descriptor':desc,'actual_header_equality':header,'actual_bindings':obs,'ordinary_descriptor_oracle':expected,'original_profile_metadata_only':length,'no_target_codegen':True})
 # Ordinary-valid exact grammar subset exclusions and actual lexical/scope semantic controls.
 base=source_case(2,True,[b'm',b'f',b'e'],[b'a',b'b',b'v0'],[(1,0,1)],2)
 bad={
 'wrong_version':base.replace(b'hia-asm.v2',b'hia-asm.v3'),'v1_star':base.replace(b'hia-asm.v2',b'hia-asm.v1'),'CRLF':base.replace(b'\n',b'\r\n'),'extra_space':base.replace(b'  v0',b'   v0'),'comment':base.replace(b'ret(v0)',b'ret(v0) # comment'),'wrong_type':base.replace(b'a:u64',b'a:u32'),'unknown_op':base.replace(b'int.add.wrap',b'int.div.wrap'),'initial_digit':base.replace(b'a:u64',b'1a:u64'),'name129':base.replace(b'a:u64',b'A'*129+b':u64'),'zero_ops':base.replace(b'  v0:u64 = int.add.wrap(a,b)\n',b''),'nine_ops':source_case(2,True,[b'm',b'f',b'e'],[b'a',b'b']+[f'v{i}'.encode() for i in range(9)],[(1,0,1)]*9,10),'trailing':base+b' ','missing_EOL':base[:-1]}
 neg=[]
 for name,src in bad.items():
  ne,oe,n,st,rid=rawrun(src);req(n==0,'actual unsupported syntax refuses '+name)
  try:c=assemble_program(src);od={'accepted':True,'core_sha256':c.sha256}
  except ValueError as e:od={'accepted':False,'error':str(e).split('\n')[0]}
  neg.append({'case':name,'raw_id':rid,'ordinary':od,'actual_native_finish':n,'no_descriptor':True})
 semantic=[]
 for name,src in [('export_mismatch',base.replace(b'exports(f)',b'exports(g)')),('entry_mismatch',base.replace(b'block e(',b'block g(')),('duplicate_param',base.replace(b'b:u64',b'a:u64')),('duplicate_dest',base.replace(b'v0:u64',b'a:u64')),('unknown',base.replace(b'add.wrap(a,b)',b'add.wrap(ghost,b)')),('future',base.replace(b'add.wrap(a,b)',b'add.wrap(v0,b)')),('unknown_return',base.replace(b'ret(v0)',b'ret(ghost)')),('explicit_param_mismatch',source_case(1,False,[b'm',b'f',b'e'],[b'a',b'b',b'v0'],[(1,0,1)],2).replace(b'block e(a:u64,b:u64)',b'block e(a:u64,c:u64)'))]:
  ne,oe,n,st,rid=rawrun(src);req(n==1,'native lexical skeleton shape accepts semantic control');desc,head,obs=binding(src,ne,oe,n,st);req(desc is None,'actual native header equality/scope rejects semantic invalid source')
  try:c=assemble_program(src);od={'accepted':True,'core_sha256':c.sha256}
  except ValueError as e:od={'accepted':False,'error':str(e).split('\n')[0]}
  semantic.append({'case':name,'raw_id':rid,'ordinary':od,'actual_header':head,'actual_bindings':obs,'no_descriptor':True})
 # Actual malformed transport controls. Count cap is separately explicit; old profile not extended.
 invalid=[]
 for kind,args in [('start',(29,)),('step',(28,0,104)),('step',(28,1<<63,104)),('step',(28,(8192<<24)|1,104)),('step',(28,1,128)),('finish',(28,1)),('event',(28,1,104)),('event',(29,1,128)),('row',(31,8,1,1,2)),('row',(31,0,0,1,2)),('row',(31,0,7,1,2)),('row',(31,0,1,3,1)),('row',(31,0,1,1,0)),('descriptor',(31,0,1,1,0,0,0,0,0,0,0,0)),('descriptor',(31,1,4,1,0,0,0,0,0,0,0,0)),('descriptor',(31,1,1,1,1,0,0,0,0,0,0,0)),('descriptor',(31,1,1,2049,0,0,0,0,0,0,0,0))]:
  f={'start':rs,'step':rt,'finish':rf,'event':revent,'row':rw,'descriptor':dw}[kind];v=f(*args);req(v==(MASK if kind in ('event','descriptor') else 0),'actual invalid raw/record/descriptor transport refuses');invalid.append({'kind':kind,'args':args,'actual_result':v})
 ctrl={'sources':sources,'negative_raw':neg,'semantic_controls':semantic,'explicit_invalid':invalid};trace=wire({'raw':rawtr,'lexical':lextr,'pairs':pairtr,'bindings':bindtr});(out/'all-traces.json.gz').write_bytes(gzip.compress(trace,mtime=0,compresslevel=9));(out/'controls.json').write_bytes(wire(ctrl))
 report={'status':'ACTUAL_NATIVE_BOUNDED_RAW_V1_V2_WIDE_DAG_TO_TWO_WORD_DESCRIPTOR','native_core_sha256':core.sha256,'native_source_sha256':h(H/'front.hepta'),'native_object_sha256':h(o),'native_linked_sha256':h(so),'grammar_sha256':h(H/'grammar.json'),'previous_native_wide_profile_receipt_sha256':h(profile/'actual.json'),'native_calls':counts,'actual_native_calls':sum(counts.values()),'actual_raw_sources':len(rawtr),'actual_ordinary_matching_descriptors':len(sources),'actual_native_lexical_streams':len(lextr),'actual_native_pair_streams':len(pairtr),'actual_native_scope_lookups':len(bindtr),'native_raw_refusals':len(neg),'semantic_refusals':len(semantic),'explicit_invalid_controls':len(invalid),'controls_sha256':h(out/'controls.json'),'raw_trace_sha256':sha(trace),'raw_trace_gzip_sha256':h(out/'all-traces.json.gz'),'ordinary_map_and_serializer_oracle_only':True,'ordinary_validation_required':True,'state_not_admission_authority':True,'no_target_codegen':True,'general_parser':False,'native_B3':False,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
