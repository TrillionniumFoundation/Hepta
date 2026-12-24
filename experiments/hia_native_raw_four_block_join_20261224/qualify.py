"""Actual bounded raw four-block join source to native descriptor25; target metadata only."""
from pathlib import Path
import ctypes,hashlib,json,sys,re,os,collections,gzip,struct
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program_native import build_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
MASK=(1<<64)-1;LEX=0x4c45580000000000;PAIR=0x4551000000000000;OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'};TEXT={**OP,7:'compare.eq',8:'compare.lt',9:'compare.lt',10:'int.cast'}
def req(x,msg):
 if not x:raise ValueError(msg)
def lexical(x):return bool(re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',x))
def ordinary_desc(c):
 d=c.as_dict();req(d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1,'ordinary one pure function');f=d['functions'][0];req(not f['effects'] and f['returns']==['u64'] and d['exports']==[f['name']] and len(f['blocks'])==4,'ordinary pure four-block join')
 p=[x['name'] for x in f['params']];req(len(p)==4 and all(x['type']=='u64' for x in f['params']),'ordinary four-u64 parameter')
 e,y,n,j=f['blocks'];req(e['id']==f['entry'] and e['params']==f['params'],'ordinary entry shape')
 ops=e['ops'];kind=None
 if len(ops)==1:
  co=ops[0];req(co['op'] in ('compare.eq','compare.lt') and co['attrs']=={} and len(co['args'])==2 and co['out'][0]['type']=='bool','ordinary direct compare');kind=0 if co['op']=='compare.eq' else 1;ca,cb=map(p.index,co['args'])
 else:
  req(len(ops)==3,'ordinary signed compare shape');a,b,co=ops
  for x in (a,b):req(x['op']=='int.cast' and x['attrs']=={'mode':'wrap'} and len(x['args'])==1 and x['out'][0]['type']=='i64','ordinary exact ordered signed cast')
  req(co['op']=='compare.lt' and co['args']==[a['out'][0]['name'],b['out'][0]['name']] and co['attrs']=={} and co['out'][0]['type']=='bool','ordinary signed comparison')
  kind=2;ca=p.index(a['args'][0]);cb=p.index(b['args'][0])
 t=e['term'];req(t['op']=='branch' and t['cond']==co['out'][0]['name'] and t['then']=={'target':y['id'],'args':p} and t['else']=={'target':n['id'],'args':p},'ordinary same positional branch arguments')
 def arm(z):
  ps=[x['name'] for x in z['params']];req(len(ps)==4 and all(x['type']=='u64' for x in z['params']) and z['term']['op']=='jump' and z['term']['target']==j['id'] and len(z['term']['args'])==2,'ordinary local four-param jump')
  carry=ps.index(z['term']['args'][1])
  if not z['ops']:return 0,ps.index(z['term']['args'][0]),0,carry
  req(len(z['ops'])==1,'ordinary single arm op');x=z['ops'][0];req(x['op'] in OP.values() and x['attrs']=={} and x['out'][0]['type']=='u64' and z['term']['args'][0]==x['out'][0]['name'],'ordinary exact arm result binding')
  return next(k for k,v in OP.items() if v==x['op']),ps.index(x['args'][0]),ps.index(x['args'][1]),carry
 top,ta,tb,tc=arm(y);fop,fa,fb,fc=arm(n);req(tc==fc,'ordinary same carry ordinal')
 jp=[x['name'] for x in j['params']];req(len(jp)==2 and all(x['type']=='u64' for x in j['params']) and j['term']['op']=='ret','ordinary typed join return')
 if not j['ops']:req(j['term']['values']==[jp[0]] and tc==0,'ordinary identity return and canonical carry');jop=0
 else:
  req(len(j['ops'])==1,'ordinary single join op');x=j['ops'][0];req(x['op'] in OP.values() and x['attrs']=={} and x['args']==jp and x['out'][0]['type']=='u64' and j['term']['values']==[x['out'][0]['name']],'ordinary typed phi/carry op');jop=next(k for k,v in OP.items() if v==x['op'])
 case=(kind,ca,cb,top,ta,tb,fop,fa,fb,jop,tc);word=kind|(ca<<2)|(cb<<4)|(top<<6)|(ta<<9)|(tb<<11)|(fop<<13)|(fa<<16)|(fb<<18)|(jop<<20)|(tc<<23)
 return word,case
def source_case(case,version,star,ids):
 k,a,b,top,ta,tb,fop,fa,fb,jop,ja=case
 module,fun,entry,yes,no,join,cond,sa,sb,tr,fr,jr=ids[:12];p=ids[12:16];yp=ids[16:20];np=ids[20:24];phi,carry=ids[24:26]
 def params(xs):return b','.join(x+b':u64' for x in xs)
 out=b'hia-asm.v'+str(version).encode()+b' hepta.hia.program.v8 '+module+b'\nexports('+fun+b')\nfn '+fun+b'('+params(p)+b') -> (u64) effects() entry('+entry+b')\nblock '+entry+b'('+(b'*' if star else params(p))+b')\n'
 if k==2:
  out+=b'  '+sa+b':i64 = int.cast('+p[a]+b') {"mode":"wrap"}\n  '+sb+b':i64 = int.cast('+p[b]+b') {"mode":"wrap"}\n';x,y=sa,sb
 else:x,y=p[a],p[b]
 out+=b'  '+cond+b':bool = '+(b'compare.eq' if k==0 else b'compare.lt')+b'('+x+b','+y+b')\n  branch '+cond+b' '+yes+b'('+b','.join(p)+b') '+no+b'('+b','.join(p)+b')\n'
 for block,ps,op,x,y,result in [(yes,yp,top,ta,tb,tr),(no,np,fop,fa,fb,fr)]:
  out+=b'block '+block+b'('+params(ps)+b')\n'
  if op:out+=b'  '+result+b':u64 = '+OP[op].encode()+b'('+ps[x]+b','+ps[y]+b')\n'
  else:result=ps[x]
  out+=b'  jump '+join+b'('+result+b','+ps[ja]+b')\n'
 out+=b'block '+join+b'('+params((phi,carry))+b')\n'
 if jop:out+=b'  '+jr+b':u64 = '+OP[jop].encode()+b'('+phi+b','+carry+b')\n';ret=jr
 else:ret=phi
 return out+b'  ret('+ret+b')\nend\n'
def main():
 out=Path(sys.argv[1]);old=Path(sys.argv[2]);out.mkdir()
 report=json.loads((old/'REPORT.json').read_bytes());fixtures=json.loads((old/'FIXTURES.json').read_bytes())
 req(h(old/'REPORT.json')=='c8b3b63605fc8f94948644db30f4c7d040b134ee3e4a15cfb9ab3170a2a090a4' and h(old/'planner.so')=='ed7c9c4c88ebf8d1437e8397a19e68dda89119596cbb21e5a631ea252f967281' and h(old/'planner.o')=='43d3abd20c1ffbbe1201dba9fb4cff7e0735acba1b9e04fa015471f611862ad9' and len(fixtures)==240,'exact prior actual #1883 join target')
 prior={x['source']:x for x in report['actual_cases']['1']};other={x['source']:x for x in report['actual_cases']['2']}
 raw=(H/'raw_join.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='3c7942df42f6fcfa186b1b1ef8b9db1f3e97b196fa32d6d6641e4d853c2a09de','native raw parser source exact Core')
 o=out/'parser.o';so=out/'parser.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native direct parser object')
 hold=[];counts=collections.Counter()
 def sealed(path,names):
  raw=path.read_bytes();fd,_=_sealed_executable(raw);req(os.pread(fd,len(raw)+1,0)==raw,'exact sealed native bytes');lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);funcs={x:getattr(lib,x) for x in names};ident=verify_loaded_symbols(fd,funcs);hold.append((fd,lib,funcs,ident,raw));return lib
 funcs=[('lex_start',1),('lex_step',3),('lex_finish',2),('pair_start',1),('pair_step',4),('pair_finish',2),('raw_start',1),('raw_step',3),('raw_event',3),('raw_finish',2),('pair_guard',3),('slot4',5),('kind_word',4),('pack_head',4),('pack_arm',5),('pack_tail',4),('pack_desc',5)]
 lib=sealed(so,[k for k,n in funcs]);target=sealed(old/'planner.so',['join_byte'])
 def fn(name,n,L=lib):
  f=getattr(L,name);f.argtypes=[ctypes.c_uint64]*n;f.restype=ctypes.c_uint64
  def q(*args):counts[name]+=1;return f(*args)
  return q
 F={k:fn(k,n) for k,n in funcs};F['join_byte']=fn('join_byte',3,target)
 rawtr=[];lextr=[];pairtr=[];bindingtr=[];sources=[]
 def rawrun(src):
  st=F['raw_start'](51);req(st==1,'actual native raw start');trace=[];ne={};oe={}
  for i,ch in enumerate(src):
   nx=F['raw_step'](51,st,ch);ev=F['raw_event'](52,st,ch);req((nx==0)==(ev==MASK),'actual raw event refuses same transition')
   trace.append([i,ch,st,nx,ev]);st=nx
   if not st:break
   req((st>>24)&65535==i+1,'native actual physical count')
   if ev:
    role=ev&255;kind=(ev>>8)&255;start=(ev>>16)&65535;end=(ev>>32)&65535;op=(ev>>48)&255
    req(0<=start<end==i,'exact native exclusive source span')
    if kind==1:req(role not in ne and not op and lexical(src[start:end]),'native exact raw lexical role');ne[role]=[start,end,ev]
    else:req(kind==2 and role not in oe and op in TEXT and src[start:end]==TEXT[op].encode(),'actual native opcode event exact source bytes');oe[role]=[start,end,op,ev]
  done=F['raw_finish'](51,st);idx=len(rawtr);rawtr.append({'source_sha256':sha(src),'raw_hex':src.hex(),'trace':trace,'actual_terminal':st,'actual_finish':done,'name_events':ne,'opcode_events':oe})
  return done,st,ne,oe,idx
 def lexrun(src):
  st=F['lex_start'](21);trace=[]
  for i,ch in enumerate(src):
   nx=F['lex_step'](21,st,ch);req(nx==(LEX+i+1 if lexical(src[:i+1]) else 0),'actual original unchanged lexical raw state')
   trace.append([i,ch,st,nx]);st=nx
   if not st:break
  g=F['lex_finish'](21,st);req(g==(len(src) if lexical(src) else 0),'actual original lexical finish');idx=len(lextr);lextr.append({'raw_hex':src.hex(),'trace':trace,'result':g});return idx
 def pair(a,b):
  st=F['pair_start'](22);dg=hashlib.sha256();steps=0
  for i in range(max(len(a),len(b))+1):
   aa=a[i] if i<len(a) else 256;bb=b[i] if i<len(b) else 256;nx=F['pair_step'](22,st,aa,bb);x=a[:i+1];y=b[:i+1];want=PAIR|len(x)|(len(y)<<8)|(int(i>=len(a))<<16)|(int(i>=len(b))<<17)|(int(x!=y)<<18) if lexical(x) and lexical(y) else 0
   req(nx==want,'actual exact no-hash raw name equality prefix');dg.update(struct.pack('<IHHQQ',i,aa,bb,st,nx));steps+=1;st=nx
   if not st:break
  res=F['pair_finish'](22,st);req(res==((1 if a==b else 2) if lexical(a) and lexical(b) else 0),'actual exact raw identifier equality');idx=len(pairtr);pairtr.append({'left_hex':a.hex(),'right_hex':b.hex(),'steps':steps,'trace_sha256':dg.hexdigest(),'terminal':st,'result':res});return res,idx
 def bind(src,st,ne,oe):
  trace=[];queries=[];lexids={}
  def token(role):
   a,b,_=ne[role];return src[a:b]
  for role in sorted(ne):lexids[role]=lexrun(token(role))
  def q(n,*args):
   res=F[n](*args);queries.append({'name':n,'args':args,'actual':res});return res
  def equal(a,b,want=1):
   v,i=pair(token(a),token(b));r=q('pair_guard',53,v,want);trace.append({'mode':'guard','roles':[a,b],'pair_ids':[i],'actual':r,'wanted':want});return r==1
  def unique(xs):
   return all(equal(a,b,2) for i,a in enumerate(xs) for b in xs[:i])
  def slot(r,base):
   vv=[];ii=[]
   for a in base:
    v,i=pair(token(a),token(r));vv.append(v);ii.append(i)
   ob=q('slot4',53,*vv);trace.append({'mode':'slot4','role':r,'scope':base,'pair_ids':ii,'actual':ob});return ob
  def fail():return None,trace,queries,lexids
  p=[4,5,6,7];short=bool((st>>40)&2)
  if not equal(2,3) or not equal(8,9) or not unique(p):return fail()
  if not short and not all(equal(i,i+6) for i in p):return fail()
  # Branch and labels must bind to exact positional blocks, no host name matching.
  if not all(equal(a,b) for a,b in [(31,50),(36,70),(58,90),(78,90)]+[(4+i,32+i) for i in range(4)]+[(4+i,37+i) for i in range(4)]) or not unique([9,50,70,90]):return fail()
  k=q('kind_word',53,oe[20][2],oe.get(22,[0,0,0])[2],oe.get(24,[0,0,0])[2])
  if k==MASK:return fail()
  ca=slot(21,p);cb=slot(23 if k==2 else 22,p);cond=24 if k==2 else 20
  if ca>3 or cb>3 or slot(cond,p)!=4 or not equal(cond,30):return fail()
  if k==2:
   if slot(20,p)!=4 or slot(22,p)!=4 or not unique([20,22,24]) or not equal(20,25) or not equal(22,26):return fail()
  head=q('pack_head',53,k,ca,cb)
  fields=[];carries=[]
  for which,base in enumerate((50,70)):
   ps=list(range(base+1,base+5))
   if not unique(ps):return fail()
   carry=slot(base+10,ps)
   if carry>3:return fail()
   carries.append(carry)
   if base+5 in oe:
    op=oe[base+5][2]
    if slot(base+5,ps)!=4 or not equal(base+5,base+9):return fail()
    a=slot(base+6,ps);b=slot(base+7,ps)
   else:op=0;a=slot(base+9,ps);b=0
   if a>3 or b>3:return fail()
   v=q('pack_arm',53,which,op,a,b)
   if v==MASK:return fail()
   fields.append(v)
  if not equal(91,92,2):return fail()
  if 93 in oe:
   op=oe[93][2]
   if not equal(93,91,2) or not equal(93,92,2) or not equal(91,94) or not equal(92,95) or not equal(93,96):return fail()
  else:
   op=0
   if not equal(91,96):return fail()
  tail=q('pack_tail',53,op,*carries)
  if tail==MASK:return fail()
  desc=q('pack_desc',53,head,*fields,tail)
  if desc==MASK:return fail()
  return desc,trace,queries,lexids
 cases=[(n,bytes.fromhex(fixtures[n]['source_hex']),True) for n in sorted(fixtures)]
 sample=next(z['case'] for z in prior.values() if z['case'][0]==2 and z['case'][3] and z['case'][6] and z['case'][9])
 ids=[b'X'*125+f'{i:03}'.encode() for i in range(26)];cases.append(('v2_long_signed_join',source_case(sample,2,True,ids),False))
 ids=[f'v{i}'.encode() for i in range(26)];ids[9]=b'jump';ids[11]=b'ret';cases.append(('v1_keyword_named_results',source_case(sample,1,False,ids),False))
 for name,src,historical in cases:
  done,st,ne,oe,rid=rawrun(src);req(done==1,'actual raw full join grammar '+name);desc,trace,queries,lexids=bind(src,st,ne,oe);req(desc is not None,'actual raw native join full semantic binding '+name)
  # Ordinary Core independent oracle only AFTER native raw descriptor.
  c,mp=assemble_program_with_map(src);want,case=ordinary_desc(c);req(want==desc,'actual source-derived descriptor25 equals independently ordinary Core '+name)
  if historical:req(desc==prior[name]['descriptor']==other[name]['descriptor'] and list(case)==prior[name]['case'] and c.sha256==fixtures[name]['core_sha256'] and sha(src)==fixtures[name]['source_sha256'],'actual exact original join source/descriptor')
  sizes=[F['join_byte'](abi,desc,0) for abi in (1,2)];req(all(14<=x<=26 for x in sizes),'actual unchanged prior metadata only')
  if historical:req(sizes==[len(bytes.fromhex(prior[name]['actual_code_hex'])),len(bytes.fromhex(other[name]['actual_code_hex']))],'actual unchanged prior target length only')
  sources.append({'name':name,'raw_id':rid,'source_sha256':sha(src),'core_sha256':c.sha256,'native_descriptor':desc,'ordinary_case':case,'ordinary_source_map':mp,'actual_bindings':trace,'actual_native_queries':queries,'lex_ids':lexids,'actual_target_length_metadata':sizes,'prior_exact':historical,'no_target_bytes_queried':True})
  (out/(name+'.hepta')).write_bytes(src);(out/(name+'.core.json')).write_bytes(c.canonical_bytes)
 # Grammar and semantic negatives: explicit same canonical grammar outside admitted positional profile.
 oldraw=bytes.fromhex(fixtures[next(n for n,z in prior.items() if z['case'][0]==2 and z['case'][3] and z['case'][6] and z['case'][9])]['source_hex'])
 def ordinary(src):
  try:return {'accepted':True,'core_sha256':assemble_program(src).sha256}
  except ValueError as e:return {'accepted':False,'error':str(e).split('\n')[0]}
 bad={'CRLF':oldraw.replace(b'\n',b'\r\n'),'extra_space':oldraw.replace(b'  sa:',b'   sa:'),'unsupported_cast':oldraw.replace(b'"wrap"',b'"checked"'),'unsupported_cmp':oldraw.replace(b'compare.lt',b'compare.le'),'name129':oldraw.replace(b'a:u64',b'Z'*129+b':u64'),'trailing':oldraw+b' ','v3':oldraw.replace(b'hia-asm.v1',b'hia-asm.v3'),'bare_cr':oldraw.replace(b'\nend\n',b'\rend\n'),'malformed_branch':oldraw.replace(b'  branch ',b'  jumped '),'malformed_jump':oldraw.replace(b'  jump ',b'  ret ')}
 neg=[]
 for name,src in bad.items():
  done,st,ne,oe,rid=rawrun(src);req(done==0,'actual raw grammar refused '+name);neg.append({'name':name,'raw_id':rid,'actual_finish':done,'ordinary':ordinary(src),'no_descriptor':True})
 # Actual semantic controls generated from a concrete signed fully arithmetic canonical case.
 def rep(old,new):
  req(old in oldraw,'actual test substitution '+repr(old));return oldraw.replace(old,new,1)
 # Prefix case selected may use varied source slots; derive replacement locations from actual concrete source.
 lines=oldraw.splitlines(keepends=True);branchline=next(x for x in lines if x.startswith(b'  branch '));jumps=[x for x in lines if x.startswith(b'  jump ')];cmp=next(x for x in lines if b'compare.lt(' in x);jl=next(x for x in lines if x.startswith(b'  jr:'));ret=next(x for x in lines if x.startswith(b'  ret('))
 carry=jumps[1].split(b',')[1].split(b')')[0];othercarry=b'no'+str((int(carry[-1:])+1)%4).encode()
 sem={'branch_args_permuted':rep(branchline,branchline.replace(b'yes(a,b,c,d)',b'yes(b,a,c,d)')),'wrong_branch_target':rep(branchline,branchline.replace(b' yes(',b' ghost(')),'unknown_branch_cond':rep(branchline,branchline.replace(b'branch cond ',b'branch ghost ')),'wrong_signed_cast_order':rep(cmp,cmp.replace(b'(sa,sb)',b'(sb,sa)')),'unknown_cast_operand':rep(cmp,cmp.replace(b'(sa,sb)',b'(sa,ghost)')),'wrong_true_jump':rep(jumps[0],jumps[0].replace(b'jump join(',b'jump other(')),'wrong_false_carry':rep(jumps[1],jumps[1].replace(b','+carry+b')',b','+othercarry+b')')),'wrong_join_order':rep(jl,jl.replace(b'(phi,carry)',b'(carry,phi)')),'wrong_join_return':rep(ret,b'  ret(carry)\n'),'duplicate_param':rep(b'yes1:u64',b'yes0:u64')}
 semneg=[]
 for name,src in sem.items():
  done,st,ne,oe,rid=rawrun(src);req(done==1,'actual native grammar accepts exact field structure '+name);desc,trace,queries,lids=bind(src,st,ne,oe);req(desc is None,'actual native semantic refusal '+name);semneg.append({'name':name,'raw_id':rid,'ordinary':ordinary(src),'actual_bindings':trace,'actual_native_queries':queries,'no_descriptor':True})
 invalid=[]
 for kind,args,w in [('raw_start',(39,),0),('raw_step',(51,1<<63,104),0),('raw_step',(51,1|(16384<<24),104),0),('raw_step',(51,1,128),0),('raw_event',(52,1,128),MASK),('raw_finish',(51,1),0),('slot4',(53,1,1,2,2),5),('slot4',(53,0,2,2,2),5),('slot4',(53,2,2,2,2),4),('pair_guard',(53,3,1),0),('kind_word',(53,10,10,8),MASK),('pack_head',(53,3,0,0),MASK),('pack_arm',(53,0,0,0,1),MASK),('pack_arm',(53,2,1,0,0),MASK),('pack_tail',(53,0,1,1),MASK),('pack_tail',(53,1,1,2),MASK),('pack_desc',(53,1<<6,0,0,0),MASK),('pack_desc',(53,0,1<<25,0,0),MASK)]:
  got=F[kind](*args);req(got==w,'actual malformed native transport '+str((kind,args,got)));invalid.append({'kind':kind,'args':args,'actual':got})
 for fd,lib,funcs,ident,raw in hold:req(verify_loaded_symbols(fd,funcs)==ident and os.pread(fd,len(raw)+1,0)==raw,'actual unchanged sealed parser/target metadata bytes')
 ctrl={'sources':sources,'negative_raw':neg,'semantic_refusals':semneg,'explicit_controls':invalid};trace=wire({'raw':rawtr,'lexical':lextr,'pairs':pairtr})
 (out/'controls.json').write_bytes(wire(ctrl));(out/'traces.json.gz').write_bytes(gzip.compress(trace,mtime=0,compresslevel=9))
 rep={'status':'ACTUAL_NATIVE_RAW_FOUR_BLOCK_JOIN_DESCRIPTOR25','native_core_sha256':core.sha256,'native_source_sha256':h(H/'raw_join.hepta'),'native_object_sha256':h(o),'native_linked_sha256':h(so),'grammar_sha256':h(H/'grammar.json'),'exact_prior_report_sha256':h(old/'REPORT.json'),'exact_prior_planner_sha256':h(old/'planner.so'),'actual_descriptors':len(sources),'actual_historical_matches':sum(x['prior_exact'] for x in sources),'actual_native_calls':dict(counts),'actual_total_native_calls':sum(counts.values()),'actual_raw_inputs':len(rawtr),'actual_lex_streams':len(lextr),'actual_pair_streams':len(pairtr),'actual_pair_transitions':sum(z['steps'] for z in pairtr),'actual_raw_refusals':len(neg),'actual_semantic_refusals':len(semneg),'actual_invalid_controls':len(invalid),'controls_sha256':h(out/'controls.json'),'raw_trace_sha256':sha(trace),'trace_gzip_sha256':h(out/'traces.json.gz'),'ordinary_core_independent_oracle':True,'no_target_bytes_queried':True,'ordinary_default_changed':False,'generic_cfg_parser':False,'production':False}
 (out/'report.json').write_bytes(wire(rep));print(json.dumps(rep,sort_keys=True))
if __name__=='__main__':main()
