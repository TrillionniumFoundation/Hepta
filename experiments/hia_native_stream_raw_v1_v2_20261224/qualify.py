"""Actual native canonical raw v1/v2 one-function 32-operation stream source→native row/header words."""
from pathlib import Path
import ctypes,hashlib,json,sys,re,random,gzip,os
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program_native import build_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
MASK=(1<<64)-1;LEX=0x4c45580000000000;PAIR=0x4551000000000000;LOOK=0x4c34000000000000;OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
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
 ret=names.index(b['term']['values'][0]);n=len(ops);req(1<=n<=32,'ordinary finite width')
 words=[n|(ret<<6)]+[op|(a<<3)|(b<<9) for op,a,b in ops]
 return words,ops,ret
def source_case(version,shorthand,meta,names,ops,ret):
 module,fun,block=meta;params=names[:2];header=(f'hia-asm.v{version} hepta.hia.program.v8 '.encode()+module+b'\nexports('+fun+b')\nfn '+fun+b'('+params[0]+b':u64,'+params[1]+b':u64) -> (u64) effects() entry('+block+b')\nblock '+block+b'('+(b'*' if shorthand else params[0]+b':u64,'+params[1]+b':u64')+b')\n')
 body=b''.join(b'  '+names[i+2]+b':u64 = '+OP[o].encode()+b'('+names[a]+b','+names[b]+b')\n' for i,(o,a,b) in enumerate(ops))
 return header+body+b'  ret('+names[ret]+b')\nend\n'
def main():
 out=Path(sys.argv[1]).resolve();stack=Path(sys.argv[2]).resolve();reg=Path(sys.argv[3]).resolve();prior=Path(sys.argv[4]).resolve();out.mkdir()
 pins=[(stack,'actual.json','a496d34f5864cc00ebd4b7fdf8d28c3e6840bf7456141e79119e63e2aea92f1e'),(stack,'planner.so','f337b77b56696cde1f36ab4121fce458eba63c72b29688ac7387c63b4c886c91'),(stack,'stream_dag.hepta','52c8d56395715b496e75611c5feb5890620adf043b5f2d4f3a9131ea38d16ef4'),(reg,'actual.json','172bc52bf1f2e657ea2505fcadc29c1744c87eca4e03befef7811eac29746265'),(reg,'planner.so','03e531703ce33595e7c657f7a0131fd72ebba9d62bbc8ab7a508df09a70fc77d'),(reg,'stream_register.hepta','0832325f95ac941dd7dc4682d76863b1444f5b335c134c95c94bfb0fd45096af')]
 pins += [(prior,'report.json','b55e3d9b0bbcca818203bdddb4a4b85c97cd80bf13751b7f1baf65d941624f48'),(prior,'front.so','3172d2f3c9202a471fa5a1f113cacc525a81e1b5fd3414d6a5b682ebb74f3d54')]
 req(all(h(p/f)==v for p,f,v in pins),'exact two independent unchanged #1712/#1715 original stream plans')
 raw=(H/'front.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='761a34d26c4c872fb69dc7e477360df3a45d1569375c341f6ba79f8381f04dc3','native raw source parser Core')
 o=out/'front.o';so=out/'front.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native frontend direct object')
 live=[];counts={}
 def sealed(path,names):
  raw=path.read_bytes();fd,_=_sealed_executable(raw);req(os.pread(fd,len(raw)+1,0)==raw,'exact sealed native planner bytes');lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);symbols={name:getattr(lib,name) for name in names};verify_loaded_symbols(fd,symbols);live.append((fd,lib,symbols,raw));return lib
 lib=sealed(so,['lex_start','lex_step','lex_finish','pair_start','pair_step','pair_finish','raw_start','raw_step','raw_event','raw_finish','lookup_start','lookup_request','lookup_step','lookup_finish','row_word','stream_header'])
 def fn(n,size,L=lib,prefix=""):
  f=getattr(L,n);f.argtypes=[ctypes.c_uint64]*size;f.restype=ctypes.c_uint64
  def call(*args):counts[prefix+n]=counts.get(prefix+n,0)+1;return f(*args)
  return call
 ls=fn('lex_start',1);lt=fn('lex_step',3);lf=fn('lex_finish',2);ps=fn('pair_start',1);pt=fn('pair_step',4);pf=fn('pair_finish',2);rs=fn('raw_start',1);rt=fn('raw_step',3);revent=fn('raw_event',3);rf=fn('raw_finish',2);bs=fn('lookup_start',4);br=fn('lookup_request',2);bt=fn('lookup_step',4);bf=fn('lookup_finish',2);rw=fn('row_word',5);dw=fn('stream_header',3)
 old=sealed(prior/'front.so',['raw_step','raw_finish']);oldraw=fn('raw_step',3,old,'prior_');oldfinish=fn('raw_finish',2,old,'prior_')
 slib=sealed(stack/'planner.so',['back_step']);rlib=sealed(reg/'planner.so',['frontier']);back=fn('back_step',5,slib);frontier=fn('frontier',4,rlib)
 rawtr=[];lextr=[];pairtr=[];bindtr=[]
 def rawrun(src):
  st=rs(32);req(st==1,'actual native start');trace=[];names={};ops={}
  for i,b in enumerate(src):
   ns=rt(32,st,b);ev=revent(33,st,b);req((ev==MASK)==(ns==0),'actual native event transition refusal')
   trace.append([i,b,st,ns,ev]);st=ns
   if not st:break
   req(((st>>24)&32767)==i+1,'native actual raw physical count')
   if ev:
    role=ev&255;kind=(ev>>8)&255;start=(ev>>16)&65535;end=(ev>>32)&65535;op=(ev>>48)&255
    req(0<=start<end==i,'actual native token event exclusive span')
    if kind==1:req(role not in names and op==0 and lexical(src[start:end]),'actual native name token exact valid extent');names[role]={'start':start,'end':end,'word':ev}
    elif kind==2:req(role not in ops and 1<=op<=6 and src[start:end]==OP[op].encode(),'actual native opcode event exact source token');ops[role]={'start':start,'end':end,'opcode':op,'word':ev}
    else:raise ValueError('unknown actual native token event')
  n=rf(32,st);rid=len(rawtr);rawtr.append({'raw_hex':src.hex(),'source_sha256':sha(src),'trace':trace,'actual_terminal':st,'actual_rows':n,'name_events':names,'opcode_events':ops,'partial_discarded':not bool(n)})
  if n:
   shorthand=bool(st&(1<<46));expected=set(range(1,8))|({8,9} if not shorthand else set())|set(range(10,10+3*n))|{106};req(set(names)==expected and set(ops)==set(range(1,n+1)),'complete native header/name/op/return role roster')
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
  cs,cid=lexraw(cand);st=bs(34,mode,len(scope),cs);initial=st;trace=[];match=0
  for i,(name,lstate,lid) in enumerate(scope):
   if not st:break
   reqslot=br(34,st);req(reqslot==i+1,'actual native sequential requested visible slot')
   p,pid=pair(name,cand);ns=bt(34,st,lstate,p);val=pairtr[pid]['actual_result']
   if val==1 and match:want=0
   else:
    want=st+16384
    if val==1:match=i+1;want|=match<<20
   req(ns==want,'actual native sequential scope equality fold');trace.append({'request':reqslot,'slot_lex_id':lid,'pair_id':pid,'before':st,'after':ns});st=ns
  if st:req(br(34,st)==0 and bt(34,st,0,0)==0,'native complete lookup refuses extra comparison')
  result=bf(34,st);names=[x[0] for x in scope];want=(names.index(cand)+1 if cand in names else 0) if mode else (len(names)+1 if cand not in names and len(names)<34 else 0);req(result==want,'actual native lookup/define exact visible raw identity oracle')
  id=len(bindtr);bindtr.append({'candidate_lex_id':cid,'scope_lex_ids':[x[2] for x in scope],'mode':mode,'initial':initial,'trace':trace,'final':st,'result':result});return result,cs,cid,id
 def binding(src,names,ops,n,st):
  def token(id):
   z=names[id];return src[z['start']:z['end']]
  # Header equality is actual native pair-stream equality. No host equality supplies native result.
  header=[]
  for a,b in [(2,3),(6,7)]+([] if st&(1<<46) else [(4,8),(5,9)]):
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
   row=rw(35,i,ops[i+1]['opcode'],lhs,rhs);req(row>0,'actual native 15-bit role row pack');rows.append(row)
  ret=one(106,1)
  if not ret:return None,header,obs
  headerword=dw(35,n,ret);req(headerword>0,'actual native stream header')
  return {'actual_words':[headerword]+rows,'native_rows':rows,'native_header':headerword,'actual_return_slot':ret,'actual_row_count':n},header,obs
 rng=random.Random(2026122419);sources=[]
 # Every row count exactly, all opcodes, longest identifiers at n=32 with late distinctions.
 fixtures=[]
 for n in range(1,33):
  first=1+(n-1)%6
  rows=[(first,0,1)]+[(1+(j+first)%6,j+1,j%2) for j in range(1,n)]
  fixtures.append((f'n{n}',n,first,rows,n+1,False))
 for op in range(1,7):
  n=32;rows=[(op,0,1)]+[(op,rng.randrange(i+2),rng.randrange(i+2)) for i in range(1,n)]
  fixtures.append((f'wide-op{op}',n,op,rows,0 if op%3==1 else n+1 if op%3==0 else 17,op==6))
 for pressure in (9,12,16):
  rows=[(1+i%6,0,1) for i in range(pressure)];cur=2
  for i in range(1,pressure):rows.append((1+i%6,cur,2+i));cur=len(rows)+1
  fixtures.append((f'pressure{pressure}',len(rows),2,rows,cur,False))
 for label,n,op,rows,ret,longname in fixtures:
   ver=1 if op%2 else 2;short=ver==2 and op%4==0
   if longname:
    names=[b'X'*126+f'{i:02d}'.encode() for i in range(n+2)];meta=[b'M'*128,b'F'*128,b'B'*128]
   elif op==5:names=[('var_'+str(i)).encode() for i in range(n+2)];meta=[b'mod_7',b'compute7',b'entry_2']
   elif op==4:names=[b'_' + str(i).encode() for i in range(n+2)];meta=[b'_M',b'_F',b'_B']
   else:names=[('v'+str(i)).encode() for i in range(n+2)];meta=[b'm',b'f',b'e']
   src=source_case(ver,short,meta,names,rows,ret);ne,oe,cnt,st,rid=rawrun(src);req(cnt==n,'actual raw wide source row count')
   desc,header,obs=binding(src,ne,oe,cnt,st);req(desc is not None,'actual complete native source binding')
   # Independent ordinary admission and serializer only AFTER native descriptor.
   c,mp=assemble_program_with_map(src);expected,ordinary_ops,ordinary_ret=ordinary_descriptor(c);req(desc['actual_words']==expected and ordinary_ops==rows and ordinary_ret==ret,'actual native native stream rows/header exact ordinary Core graph')
   m={x['path']:x for x in mp['nodes']};prefix='/functions/0';block=prefix+'/blocks/0';mapping={1:'/module',4:prefix+'/params/0',5:prefix+'/params/1',106:block+'/term/values/0'}
   if not short:mapping.update({8:block+'/params/0',9:block+'/params/1'})
   for i in range(n):mapping.update({10+3*i:block+f'/ops/{i}/out/0',11+3*i:block+f'/ops/{i}/args/0',12+3*i:block+f'/ops/{i}/args/1'})
   req(all((ne[k]['start'],ne[k]['end'])==(m[path]['byte_start'],m[path]['byte_end']) for k,path in mapping.items()),'actual native name intervals exact ordinary source map')
   d=c.as_dict();f=d['functions'][0];req(src[ne[2]['start']:ne[2]['end']].decode()==d['exports'][0] and src[ne[3]['start']:ne[3]['end']].decode()==f['name'] and src[ne[6]['start']:ne[6]['end']].decode()==f['entry'] and src[ne[7]['start']:ne[7]['end']].decode()==f['blocks'][0]['id'],'actual header name tokens exact ordinary Core')
   # The original two planners consume actual ordered native rows, not the oracle encoding.
   native=desc['native_rows'];ret0=desc['native_header']>>6;count=desc['native_header']&63
   sm=rm=1<<ret0;slive={ret0};rlive={ret0};transfer=[]
   for slot in range(count,0,-1):
    a,b=sm,rm;sm=back(count,ret0,slot,native[slot-1],sm);rm=frontier(count,slot,native[slot-1],rm)
    dst=slot+1
    if dst in slive:slive.update(ordinary_ops[slot-1][1:])
    if dst in rlive:rlive.remove(dst);rlive.update(ordinary_ops[slot-1][1:])
    req(sm==sum(1<<i for i in slive) and rm==sum(1<<i for i in rlive),'unchanged actual stack/register planner backward stage independent oracle')
    transfer.append([slot,native[slot-1],a,sm,b,rm])
   oldstate=1
   for ch in src:
    oldstate=oldraw(28,oldstate,ch)
    if not oldstate:break
   oldresult=oldfinish(28,oldstate);req(oldresult==n if n<=8 else oldresult==0,'original #1744 independent raw width preserved')
   (out/(label+'.hepta')).write_bytes(src);(out/(label+'.core.json')).write_bytes(c.canonical_bytes);sources.append({'name':label,'raw_id':rid,'source_sha256':sha(src),'core_sha256':c.sha256,'ordinary_source_map':mp,'native_descriptor':desc,'actual_header_equality':header,'actual_bindings':obs,'ordinary_descriptor_oracle':expected,'original_8_row_actual_result':oldresult,'actual_stack_register_backwards':transfer,'no_target_codegen':True})
 # Ordinary-valid exact grammar subset exclusions and actual lexical/scope semantic controls.
 base=source_case(2,True,[b'm',b'f',b'e'],[b'a',b'b',b'v0'],[(1,0,1)],2)
 bad={
 'wrong_version':base.replace(b'hia-asm.v2',b'hia-asm.v3'),'v1_star':base.replace(b'hia-asm.v2',b'hia-asm.v1'),'CRLF':base.replace(b'\n',b'\r\n'),'extra_space':base.replace(b'  v0',b'   v0'),'comment':base.replace(b'ret(v0)',b'ret(v0) # comment'),'wrong_type':base.replace(b'a:u64',b'a:u32'),'unknown_op':base.replace(b'int.add.wrap',b'int.div.wrap'),'initial_digit':base.replace(b'a:u64',b'1a:u64'),'name129':base.replace(b'a:u64',b'A'*129+b':u64'),'zero_ops':base.replace(b'  v0:u64 = int.add.wrap(a,b)\n',b''),'33_ops':source_case(2,True,[b'm',b'f',b'e'],[b'a',b'b']+[f'v{i}'.encode() for i in range(33)],[(1,0,1)]*33,34),'trailing':base+b' ','missing_EOL':base[:-1]}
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
 for kind,args in [('start',(28,)),('step',(32,0,104)),('step',(32,1<<63,104)),('step',(32,(16384<<24)|1,104)),('step',(32,1,128)),('finish',(32,1)),('event',(32,1,104)),('event',(33,1,128)),('row',(35,32,1,1,2)),('row',(35,0,0,1,2)),('row',(35,0,7,1,2)),('row',(35,0,1,3,1)),('row',(35,31,1,34,1)),('row',(35,0,1,1,0)),('header',(35,0,1)),('header',(35,33,1)),('header',(35,32,35)),('header',(35,32,0)),('header',(31,32,34)),('lookup_start',(34,0,35,LEX|1)),('lookup_start',(34,2,34,LEX|1)),('lookup_request',(34,LOOK|1|(35<<8))),('lookup_request',(34,LOOK|129|(1<<8))),('lookup_request',(34,LOOK|255|(1<<8))),('lookup_finish',(34,LOOK|129)),('lookup_finish',(34,LOOK|255)),('lookup_finish',(34,LOOK|1|(34<<8)|(33<<14)|(1<<26))),('lookup_finish',(34,LOOK|1|(34<<8)|(34<<14))),('lookup_finish',(34,LOOK|1|(34<<8)|(34<<14)|(35<<20)|(1<<26)))]:
  f={'start':rs,'step':rt,'finish':rf,'event':revent,'row':rw,'header':dw,'lookup_start':bs,'lookup_request':br,'lookup_finish':bf}[kind];v=f(*args);req(v==(MASK if kind=='event' else 0),'actual invalid raw/stream transport refuses '+str(args));invalid.append({'kind':kind,'args':args,'actual_result':v})
 for fd,_,symbols,raw in live:verify_loaded_symbols(fd,symbols);req(os.pread(fd,len(raw)+1,0)==raw,'same native code and mapping after actual source/plan queries')
 badprior=Path(sys.argv[5]).resolve();req(h(badprior/'front.so')=='f54f259d7eaabe42c40251309995f5f34a6e53a5c36a7cab02bf903e500c9f90' and h(badprior/'report.json')=='a7cd027672b1ea8060faf6b010db71c8ca4c5057a7adacf544924849b901cb7b','exact old 1761 negative control')
 oldlookup=sealed(badprior/'front.so',['lookup_request','lookup_finish']);oldreq=fn('lookup_request',2,oldlookup,'unfixed_');oldfin=fn('lookup_finish',2,oldlookup,'unfixed_');regress=[]
 for cap in (128,129,255):
  st=LOOK|cap|(1<<8);sf=LOOK|cap;before=[oldreq(34,st),oldfin(34,sf)];after=[br(34,st),bf(34,sf)];req(before==[1,1] and after==([1,1] if cap==128 else [0,0]),'exact old/corrected isolated forged length boundary')
  regress.append({'caller_relayed_length':cap,'request_state':st,'finish_state':sf,'actual_old':before,'actual_corrected':after,'not_admission_authority':True})
 for fd,_,symbols,raw in live:verify_loaded_symbols(fd,symbols);req(os.pread(fd,len(raw)+1,0)==raw,'same sealed negative control artifact after actual calls')
 ctrl={'forged_lookup_length_regression':regress,'sources' :sources,'negative_raw':neg,'semantic_controls':semantic,'explicit_invalid':invalid};trace=wire({'raw':rawtr,'lexical':lextr,'pairs':pairtr,'bindings':bindtr});(out/'all-traces.json.gz').write_bytes(gzip.compress(trace,mtime=0,compresslevel=9));(out/'controls.json').write_bytes(wire(ctrl))
 report={'status':'ACTUAL_NATIVE_BOUNDED_RAW_V1_V2_STREAM_DAG_32_NATIVE_HEADER_ROWS','native_core_sha256':core.sha256,'native_source_sha256':h(H/'front.hepta'),'native_object_sha256':h(o),'native_linked_sha256':h(so),'grammar_sha256':h(H/'grammar.json'),'exact_prior_stream_planner_identities':[{ 'file':f,'sha256':v} for p,f,v in pins],'native_calls':counts,'actual_native_calls':sum(counts.values()),'actual_raw_sources':len(rawtr),'actual_ordinary_matching_descriptors':len(sources),'actual_native_lexical_streams':len(lextr),'actual_native_pair_streams':len(pairtr),'actual_native_scope_lookups':len(bindtr),'native_raw_refusals':len(neg),'semantic_refusals':len(semantic),'explicit_invalid_controls':len(invalid),'controls_sha256':h(out/'controls.json'),'raw_trace_sha256':sha(trace),'raw_trace_gzip_sha256':h(out/'all-traces.json.gz'),'five_sealed_exact_native_artifacts_pre_post_checked':True,'fixed_lookup_length_ceiling':128,'ordinary_map_and_serializer_oracle_only':True,'ordinary_validation_required':True,'state_not_admission_authority':True,'no_target_codegen':True,'general_parser':False,'native_B3':False,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
