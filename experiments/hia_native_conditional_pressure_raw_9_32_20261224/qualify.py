"""Actual distinct 9–32 raw conditional source to native typed row28 stream; #1841 metadata-only handoff."""
from pathlib import Path
import ctypes,hashlib,json,sys,re,random,gzip,os,struct
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program_native import build_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
MASK=(1<<64)-1;LEX=0x4c45580000000000;PAIR=0x4551000000000000;LOOK=0x4c84000000000000;OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
OP_TEXT={**OP,7:'compare.lt',8:'compare.lt',9:'int.cast',10:'select'}
def req(x,m):
 if not x:raise ValueError(m)
def lexical(x):return bool(re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',x))
def ordinary_descriptor(c):
 d=c.as_dict();req(d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1,'exact ordinary pure schema/function');f=d['functions'][0];req(not f['effects'] and f['returns']==['u64'] and len(f['params'])==4 and all(p['type']=='u64' for p in f['params']) and len(f['blocks'])==1 and d['exports']==[f['name']],'ordinary pure four-u64 ABI')
 b=f['blocks'][0];req(b['params']==f['params'] and b['id']==f['entry'] and b['term']['op']=='ret','exact ordinary one-entry block');names=[p['name'] for p in f['params']];rows=[];ops=b['ops'];i=0
 def rowcheck(z,op,outtype,argc,attrs={}):req(z['op']==op and z['attrs']==attrs and len(z['args'])==argc and len(z['out'])==1 and z['out'][0]['type']==outtype,'exact ordinary typed operation')
 while i<len(ops):
  z=ops[i];name=z['op']
  if name in OP.values():
   code=next(k for k,v in OP.items() if v==name);rowcheck(z,name,'u64',2);a,bv=[names.index(v) for v in z['args']];rows.append((code,a,bv,0,0));names.append(z['out'][0]['name']);i+=1;continue
  if name=='int.cast':
   req(i+3<len(ops),'signed compare complete sequence');ca,cb,co,se=ops[i:i+4];rowcheck(ca,'int.cast','i64',1,{'mode':'wrap'});rowcheck(cb,'int.cast','i64',1,{'mode':'wrap'});rowcheck(co,'compare.lt','bool',2);rowcheck(se,'select','u64',3)
   req(co['args']==[ca['out'][0]['name'],cb['out'][0]['name']] and se['args'][0]==co['out'][0]['name'],'exact signed cast/cmp/select adjacency and identity');a=names.index(ca['args'][0]);bv=names.index(cb['args'][0]);code=8;i+=4
  else:
   req(i+1<len(ops),'unsigned compare complete sequence');co,se=ops[i:i+2];rowcheck(co,'compare.lt','bool',2);rowcheck(se,'select','u64',3);req(se['args'][0]==co['out'][0]['name'],'exact unsigned compare/select binding');a,bv=[names.index(v) for v in co['args']];code=7;i+=2
  cv,dv=[names.index(v) for v in se['args'][1:]];rows.append((code,a,bv,cv,dv));names.append(se['out'][0]['name'])
 ret=names.index(b['term']['values'][0]);req(9<=len(rows)<=32,'ordinary finite extended semantic row count');desc=[len(rows)|(ret<<6)]+[op|(a<<4)|(b<<10)|(c<<16)|(d<<22) for op,a,b,c,d in rows]
 return desc,rows,ret

def source_case(version,short,names,meta,rows,ret,temps):
 module,fun,block=meta;p=names[:4]
 hdr=(f'hia-asm.v{version} hepta.hia.program.v8 '.encode()+module+b'\nexports('+fun+b')\nfn '+fun+b'('+b','.join(x+b':u64' for x in p)+b') -> (u64) effects() entry('+block+b')\nblock '+block+b'('+(b'*' if short else b','.join(x+b':u64' for x in p))+b')\n')
 body=b''
 for j,(op,a,b,c,d) in enumerate(rows):
  dst=names[j+4]
  if op<=6:body+=b'  '+dst+b':u64 = '+OP[op].encode()+b'('+names[a]+b','+names[b]+b')\n';continue
  sa,sb,cond=temps[j];left,right=names[a],names[b]
  if op==8:
   body+=b'  '+sa+b':i64 = int.cast('+left+b') {"mode":"wrap"}\n  '+sb+b':i64 = int.cast('+right+b') {"mode":"wrap"}\n';left,right=sa,sb
  body+=b'  '+cond+b':bool = compare.lt('+left+b','+right+b')\n  '+dst+b':u64 = select('+cond+b','+names[c]+b','+names[d]+b')\n'
 return hdr+body+b'  ret('+names[ret]+b')\nend\n'
def main():
 out=Path(sys.argv[1]).resolve();pressure=Path(sys.argv[2]).resolve();prior=Path(sys.argv[3]).resolve();out.mkdir()
 pins=[(pressure,'report.json','218cc2724e64e5d10e3aeca99f97114087d9e8308195082aa8d56c721dc139d6'),(pressure,'planner.so','5d262b8feb2f2761e520b29ec6b23cf79c641d66f52de3a4bbbcc3d7437bd1cc'),(pressure.parent,'pressure.hepta','5fe3e5dd004a677fba29fa121c551e85d55ce080014666ae6f4dc49d41e6fe35'),(prior,'report.json','d230a8a81def901caa52028f386228fb677fe3473542dc14e6ef0817c38339c9'),(prior,'front.so','9702c6370dc9f1fc01048a7d515ce898703403fd5f971571dccf2aeaee0d7249'),(prior.parent,'front.hepta','36a574ba30af18a8feab5b76db3f4160eb34c8a3f5cc78f0126b006a9a40b1c2')]
 req(all(h(p/f)==v for p,f,v in pins),'exact original #1841 pressure planner and #1818 raw width identities')
 historical=json.loads((pressure/'report.json').read_bytes());req(len(historical['actual_sources'])==55,'exact original 55 pressure fixtures')
 raw=(H/'front.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='2ffa6bbd14aa95bf2f27e67937458761f2655dd223b1188529c9dc7f2d404fa7','native raw source parser Core')
 o=out/'front.o';so=out/'front.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native frontend direct object')
 live=[];counts={}
 def sealed(path,names):
  raw=path.read_bytes();fd,_=_sealed_executable(raw);req(os.pread(fd,len(raw)+1,0)==raw,'exact sealed native planner bytes');lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);symbols={name:getattr(lib,name) for name in names};verify_loaded_symbols(fd,symbols);live.append((fd,lib,symbols,raw));return lib
 lib=sealed(so,['lex_start','lex_step','lex_finish','pair_start','pair_step','pair_finish','raw_start','raw_step','raw_event','raw_finish','lookup_start','lookup_request','lookup_step','lookup_finish','value_entry','cast_entry','compare_entry','arith_row','select_row','stream_header'])
 def fn(n,size,L=lib,prefix=""):
  f=getattr(L,n);f.argtypes=[ctypes.c_uint64]*size;f.restype=ctypes.c_uint64
  def call(*args):counts[prefix+n]=counts.get(prefix+n,0)+1;return f(*args)
  return call
 ls=fn('lex_start',1);lt=fn('lex_step',3);lf=fn('lex_finish',2);ps=fn('pair_start',1);pt=fn('pair_step',4);pf=fn('pair_finish',2);rs=fn('raw_start',1);rt=fn('raw_step',3);revent=fn('raw_event',3);rf=fn('raw_finish',2);bs=fn('lookup_start',4);br=fn('lookup_request',2);bt=fn('lookup_step',4);bf=fn('lookup_finish',2);ve=fn('value_entry',2);ce=fn('cast_entry',4);cmp=fn('compare_entry',5);arith=fn('arith_row',5);sel=fn('select_row',5);dw=fn('stream_header',3)
 plib=sealed(pressure/'planner.so',['frontier','initial','step','finish']);pfro=fn('frontier',4,plib,'pressure_');pinit=fn('initial',1,plib,'pressure_');pstep=fn('step',5,plib,'pressure_');pfin=fn('finish',5,plib,'pressure_')
 oldlib=sealed(prior/'front.so',['raw_start','raw_step','raw_finish','lookup_start']);ors=fn('raw_start',1,oldlib,'prior_');ort=fn('raw_step',3,oldlib,'prior_');orf=fn('raw_finish',2,oldlib,'prior_');obs=fn('lookup_start',4,oldlib,'prior_')
 rawtr=[];lextr=[];pairtr=[];bindtr=[]
 def rawrun(src):
  st=rs(43);req(st==1,'actual native start');trace=[];names={};ops={}
  for i,b in enumerate(src):
   ns=rt(43,st,b);ev=revent(44,st,b);req((ev==MASK)==(ns==0),'actual native event transition refusal')
   trace.append([i,b,st,ns,ev]);st=ns
   if not st:break
   req(((st>>24)&65535)==i+1,'native actual raw physical count')
   if ev:
    role=ev&1023;kind=(ev>>10)&3;start=(ev>>16)&65535;end=(ev>>32)&65535;op=(ev>>48)&255
    req(0<=start<end==i,'actual native token event exclusive span')
    if kind==1:req(role not in names and op==0 and lexical(src[start:end]),'actual native name token exact valid extent');names[role]={'start':start,'end':end,'word':ev}
    elif kind==2:req(role not in ops and 1<=op<=10 and src[start:end]==OP_TEXT[op].encode(),'actual native opcode event exact source token');ops[role]={'start':start,'end':end,'opcode':op,'word':ev}
    else:raise ValueError('unknown actual native token event')
  n=rf(43,st);rid=len(rawtr);rawtr.append({'raw_hex':src.hex(),'source_sha256':sha(src),'trace':trace,'actual_terminal':st,'actual_rows':n,'name_events':names,'opcode_events':ops,'partial_discarded':not bool(n)})
  if n:
   short=bool(st&(1<<47));head=set(range(1,10))|({10,11,12,13} if not short else set())|{600};req(head<=set(names),'complete native header and return names')
  return (names,ops,n,st,rid)
 def lexraw(name):
  st=ls(21);trace=[]
  for i,ch in enumerate(name):
   ns=lt(21,st,ch);req(ns==(LEX+i+1 if lexical(name[:i+1]) else 0),'actual native lexical exact raw slices');trace.append([i,ch,st,ns]);st=ns
   if not st:break
  v=lf(21,st);req(v==(len(name) if lexical(name) else 0),'actual native complete lexical length');id=len(lextr);lextr.append({'raw_hex':name.hex(),'trace':trace,'actual_state':st,'actual_result':v});return st if v else 0,id
 def pair(left,right):
  st=ps(22);digest=hashlib.sha256();steps=0
  for i in range(max(len(left),len(right))+1):
   a=left[i] if i<len(left) else 256;b=right[i] if i<len(right) else 256
   ns=pt(22,st,a,b);lp=left[:i+1];rp=right[:i+1];want=PAIR|len(lp)|(len(rp)<<8)|(int(i>=len(left))<<16)|(int(i>=len(right))<<17)|(int(lp!=rp)<<18) if lexical(lp) and lexical(rp) else 0
   req(ns==want,'actual native pair prefix equality exact independent oracle');digest.update(struct.pack('<IHHQQ',i,a,b,st,ns));steps+=1;st=ns
   if not st:break
  v=pf(22,st);want=(1 if left==right else 2) if lexical(left) and lexical(right) else 0;req(v==want,'actual native exact pair equality');id=len(pairtr);pairtr.append({'left_hex':left.hex(),'right_hex':right.hex(),'trace_steps':steps,'trace_sha256':digest.hexdigest(),'actual_state':st,'actual_result':v});return st,id
 def lookup(scope,cand,mode):
  cs,cid=lexraw(cand);st=bs(45,mode,len(scope),cs);initial=st;trace=[];match=0
  for i,(name,lstate,lid) in enumerate(scope):
   if not st:break
   reqslot=br(45,st);req(reqslot==i+1,'actual native sequential requested visible slot')
   p,pid=pair(name,cand);ns=bt(45,st,lstate,p);val=pairtr[pid]['actual_result']
   if val==1 and match:want=0
   else:
    want=st+65536
    if val==1:match=i+1;want|=match<<24
   req(ns==want,'actual native sequential scope equality fold');trace.append({'request':reqslot,'slot_lex_id':lid,'pair_id':pid,'before':st,'after':ns});st=ns
  if st:req(br(45,st)==0 and bt(45,st,0,0)==0,'native complete lookup refuses extra comparison')
  result=bf(45,st);names=[x[0] for x in scope];want=(names.index(cand)+1 if cand in names else 0) if mode else (len(names)+1 if cand not in names and len(names)<132 else 0);req(result==want,'actual native lookup/define exact visible raw identity oracle')
  id=len(bindtr);bindtr.append({'candidate_lex_id':cid,'scope_lex_ids':[x[2] for x in scope],'mode':mode,'initial':initial,'trace':trace,'final':st,'result':result});return result,cs,cid,id
 def binding(src,names,ops,n,st):
  def token(role):
   z=names[role];return src[z['start']:z['end']]
  header=[]
  for a,b in [(2,3),(8,9)]+([] if st&(1<<47) else list(zip(range(4,8),range(10,14)))):
   ss,pid=pair(token(a),token(b));ok=pairtr[pid]['actual_result']==1;header.append({'left_role':a,'right_role':b,'pair_id':pid,'actual_equal':ok})
   if not ok:return None,header,[],[]
  scope=[];typed=[];obs=[];types=[];rows=[]
  def q(name,f,*args):
   r=f(*args);types.append({'query':name,'args':args,'actual_result':r});return r
  def define(role,entry):
   if not entry:return False
   rn=token(role);v,ls,lid,bid=lookup(scope,rn,0);obs.append({'role':role,'mode':0,'actual_slot':v,'lookup_id':bid,'typed_entry':entry,'hex':rn.hex()})
   if not v:return False
   req(v==len(scope)+1,'actual sequential physical lexical definition');scope.append((rn,ls,lid));typed.append(entry);return True
  def use(role):
   rn=token(role);v,_,_,bid=lookup(scope,rn,1);entry=typed[v-1] if v else 0;obs.append({'role':role,'mode':1,'actual_slot':v,'lookup_id':bid,'typed_entry':entry,'hex':rn.hex()});return entry
  def fail():return None,header,obs,types
  for i in range(4):
   if not define(4+i,q('value_entry',ve,46,i)):return fail()
  expected_names=set(range(1,10))|({10,11,12,13} if not st&(1<<47) else set())|{600};expected_ops=set()
  for i in range(n):
   r=32+16*i;code=ops[r]['opcode'];expected_ops.add(r)
   if code<=6:
    expected_names.update((r,r+1,r+2));lhs,rhs=use(r+1),use(r+2)
    word=q('arith_row',arith,46,i,code,lhs,rhs);dst=r
   elif code==7:
    expected_names.update(range(r,r+7));expected_ops.add(r+1);req(ops[r+1]['opcode']==10,'actual unsigned native select event')
    lhs,rhs=use(r+1),use(r+2);cond=q('compare_entry',cmp,46,i,code,lhs,rhs)
    if not define(r,cond):return fail()
    cond,yes,no=use(r+4),use(r+5),use(r+6);word=q('select_row',sel,46,i,cond,yes,no);dst=r+3
   elif code==9:
    expected_names.update((r,r+1,r+3,r+4,r+7,r+8,r+9,r+10,r+11,r+12,r+13));expected_ops.update((r+1,r+2,r+3));req([ops[r+k]['opcode'] for k in (1,2,3)]==[9,8,10],'actual signed native cast/cmp/select events')
    aa=q('cast_entry',ce,46,i,0,use(r+1))
    if not define(r,aa):return fail()
    bb=q('cast_entry',ce,46,i,1,use(r+4))
    if not define(r+3,bb):return fail()
    cond=q('compare_entry',cmp,46,i,ops[r+2]['opcode'],use(r+8),use(r+9))
    if not define(r+7,cond):return fail()
    word=q('select_row',sel,46,i,use(r+11),use(r+12),use(r+13));dst=r+10
   else:return fail()
   if not word or not define(dst,q('value_entry',ve,46,i+4)):return fail()
   rows.append(word)
  ret=use(600);desc=q('stream_header',dw,46,n,ret)
  if not desc:return fail()
  req(set(names)==expected_names and set(ops)==expected_ops,'actual complete native role/op roster')
  return {'actual_header':desc,'native_rows':rows,'typed_return':ret,'actual_row_count':n},header,obs,types
 def ordinaryout(src):
  try:c=assemble_program(src);return {'accepted':True,'core_sha256':c.sha256}
  except ValueError as e:return {'accepted':False,'error':str(e).split('\n')[0]}
 def old_width(src):
  st=ors(39);req(st==1,'exact old 4–8 row raw start')
  for ch in src:
   st=ort(39,st,ch)
   if not st:break
  return orf(39,st),st
 def planner(desc,orows,oret,name,historical_name):
  header=desc['actual_header'];n=header&63;ret=header>>6;rows=desc['native_rows'];req(n==len(rows) and ret==oret,'native stream header actual count/return')
  live=1<<ret;needed={ret};after={};trace=[]
  for slot in range(n,0,-1):
   row=rows[slot-1];after[slot]=live;old=live;v=slot+3
   if v in needed:
    needed.remove(v);op,a,b,c,d=orows[slot-1];needed.update((a,b));needed.update((c,d) if op>=7 else ())
   live=pfro(n,slot,row,live);req(live==sum(1<<k for k in needed),'actual unchanged #1841 native frontier from native raw rows')
   trace.append({'slot':slot,'row':row,'after':old,'before':live})
  if historical_name:req(trace==historical['actual_sources'][name]['actual_backward_trace'],'exact same native frontier actual trace as historical #1841')
  choices=[]
  def fields(m):return [(m>>(6*i))&63 for i in range(9)]
  for budget in (7,9):
   m=pinit(budget);req(fields(m)==[63,3,2,1,0,63,63,63,63],'actual unchanged native initial state');steps=[];refusal=None
   for slot in range(1,n+1):
    ctrl=n|(slot<<6)|(budget<<12);row=rows[slot-1];mask=after[slot];sz=pstep(ctrl,row,m,mask,0);nm=pstep(ctrl,row,m,mask,256);strat=pstep(ctrl,row,m,mask,257);oldmap=fields(m)
    if sz==MASK:
     req(nm==strat==MASK and (mask>>(slot+3))&1,'actual native pressure metadata refusal all selectors')
     op,a,b,c,d=orows[slot-1];legal=[]
     for j,v in enumerate(oldmap[:budget]):
      if v!=63 and (mask>>v)&1:continue
      if op<=6 and v==b and op==2 and a!=b:continue
      legal.append(j)
     req(budget in (7,9) and not legal,'actual restricted native register metadata pressure refusal; no machine bytes')
     refusal={'slot':slot,'row':row,'before_map':oldmap,'after_live':mask,'actual_refusal':MASK,'independent_legal_destinations':legal,'no_target_bytes_queried':True};break
    req(nm!=MASK and 0<=sz<=10 and 0<=strat<=6 and (strat==0)==(sz==0),'actual unchanged native metadata accepted');newmap=fields(nm)
    req(all(v==63 for v in newmap[budget:]) and len([v for v in newmap if v!=63])==len(set(v for v in newmap if v!=63)) and all(v in newmap for v in range(slot+4) if (mask>>v)&1),'actual native live ordinal map in explicit budget')
    steps.append({'slot':slot,'row':row,'after_live':mask,'before_map':oldmap,'after_map':newmap,'native_strategy':strat,'native_length_metadata':sz});m=nm
   tail=None
   if refusal is None:tail=pfin(n,ret,budget,m,0);req(tail in (1,4),'actual original native return metadata')
   if historical_name:
    key=f'{name}-budget{budget}'
    if refusal:
     old=next(x for x in historical['actual_pressure_refusals'] if x['source']==name and x['budget']==budget);req(all(refusal[k]==old[k] for k in ('slot','row','before_map','after_live','actual_refusal','independent_legal_destinations')),'same original actual historical pressure metadata refusal')
    else:
     old=historical['actual_profile_objects'][key];oldsteps=old['actual_native_plan_trace'];req(len(oldsteps)==len(steps) and all(all(a[k]==b[k] for k in ('slot','row','after_live','before_map','after_map','native_strategy')) and a['native_length_metadata']==len(bytes.fromhex(b['machine_hex'])) for a,b in zip(steps,oldsteps)) and tail==len(bytes.fromhex(old['tail_hex'])),'same historical actual native metadata without querying machine text')
   choices.append({'budget':budget,'actual_steps':steps,'actual_refusal':refusal,'return_metadata':tail,'historical_exact_metadata_match':bool(historical_name),'no_target_bytes_queried':True})
  return trace,choices
 sources=[]
 cases=[(name,(pressure/(name+'.hepta')).read_bytes(),True) for name in sorted(historical['actual_sources'])]
 # New maximum all-signed 32 rows, 132 distinct physical names with exact 128-byte lexical cap.
 rows=[(8,0,1,2,3)]+[(8,i+3,i%4,(i+1)%4,(i+2)%4) for i in range(1,32)]
 allnames=[b'X'*125+f'{i:03}'.encode() for i in range(132)]
 names=allnames[:36];temps=[tuple(allnames[36+3*i:39+3*i]) for i in range(32)];meta=[b'M'*128,b'F'*128,b'B'*128]
 src=source_case(2,True,names,meta,rows,35,temps)
 req(32767<len(src)<=60000,'genuine long raw count above old 15-bit field')
 cases.append(('v2_all_signed_long32',src,False))
 names=[f'v{i}'.encode() for i in range(13)];names[4]=b'ret';temps=[tuple(f't_{i}_{j}'.encode() for j in range(3)) for i in range(9)]
 rows=[(8,0,1,2,3),(7,4,1,2,3),(1,5,1,0,0),(8,6,2,1,3),(3,7,1,0,0),(7,8,2,0,3),(6,9,1,0,0),(2,10,1,0,0),(4,11,2,0,0)]
 cases.append(('v2_explicit_ret_name9',source_case(2,False,names,[b'mod_v2',b'renamed_f',b'block_v2'],rows,12,temps),False))
 for name,src,hist in cases:
  ne,oe,n,st,rid=rawrun(src);req(9<=n<=32,'actual complete native extended raw conditional source '+name);desc,header,bind,types=binding(src,ne,oe,n,st);req(desc is not None,'actual native complete extended typed source binding '+name)
  # Ordinary verified source/Core oracle only AFTER native source-derived row stream.
  c,mp=assemble_program_with_map(src);expected,orows,oret=ordinary_descriptor(c);req([desc['actual_header']]+desc['native_rows']==expected,'actual raw native stream header/28-bit rows exact independent ordinary typed Core '+name)
  if hist:
   old=historical['actual_sources'][name];req(sha(src)==old['source_sha256'] and c.sha256==old['core_sha256'] and c.canonical_bytes==(pressure/(name+'.core.json')).read_bytes() and desc['native_rows']==old['native_rows'] and wire(orows)==wire(old['ordinary_ops']) and oret==old['ordinary_return'],'actual source exactly matches historical #1841 native pack/core receipt')
  d=c.as_dict();f=d['functions'][0];req(src[ne[2]['start']:ne[2]['end']].decode()==d['exports'][0] and src[ne[3]['start']:ne[3]['end']].decode()==f['name'] and src[ne[8]['start']:ne[8]['end']].decode()==f['entry'] and src[ne[9]['start']:ne[9]['end']].decode()==f['blocks'][0]['id'],'actual native exact ordinary header name events')
  m={x['path']:x for x in mp['nodes']};pre='/functions/0';blk=pre+'/blocks/0';short=bool(st&(1<<47));paths=['/module']+[pre+f'/params/{j}' for j in range(4)]+([] if short else [blk+f'/params/{j}' for j in range(4)])
  for j,oprow in enumerate(f['blocks'][0]['ops']):paths += [blk+f'/ops/{j}/out/0']+[blk+f'/ops/{j}/args/{k}' for k in range(len(oprow['args']))]
  paths+=[blk+'/term/values/0'];ordinary_spans=sorted((m[path]['byte_start'],m[path]['byte_end']) for path in paths)
  native_spans=sorted((x['start'],x['end']) for role,x in ne.items() if role not in (2,3,8,9));req(native_spans==ordinary_spans,'actual complete extended native name spans exact ordinary map')
  oldn,oldst=old_width(src);req(oldn==0,'exact unchanged old #1818 native profile refuses new extended width')
  backward,choices=planner(desc,orows,oret,name,hist)
  (out/(name+'.hepta')).write_bytes(src);(out/(name+'.core.json')).write_bytes(c.canonical_bytes);sources.append({'name':name,'raw_id':rid,'source_sha256':sha(src),'core_sha256':c.sha256,'ordinary_source_map':mp,'native_descriptor':desc,'actual_header_equality':header,'actual_bindings':bind,'actual_typed_queries':types,'ordinary_descriptor_oracle':expected,'prior_native_4_8row_result':oldn,'prior_native_terminal':oldst,'historical_1841_exact':hist,'actual_native_planner_backward':backward,'actual_native_planner_metadata_choices':choices,'no_target_codegen':True})
 # Old 4–8 actual acceptance and new final refusal; old1–3 sealed actual separately.
 oldc=json.loads((prior/'controls.json').read_bytes());req(h(prior/'controls.json')==json.loads((prior/'report.json').read_bytes())['controls_sha256'],'exact old source controls identity')
 legacy=[]
 for width in range(4,9):
  z=next(z for z in oldc['sources'] if z['native_descriptor']['actual_row_count']==width)
  src=(prior/(z['name']+'.hepta')).read_bytes();ne,oe,n,st,rid=rawrun(src);oldn,oldst=old_width(src);req(n==0 and oldn==width,'actual unchanged old 4–8 grammar accepts, new 9–32 final refuses');legacy.append({'name':z['name'],'raw_id':rid,'actual_old_finish':oldn,'actual_new_finish':n,'no_descriptor':True})
 old1=Path(sys.argv[4]).resolve();req(h(old1/'front.so')=='fb1a8bd288d52a4939bd91d766ee70a4d4920eaca2fec96b7513ca61bb7da142','exact old1–3 sealed executable')
 old1lib=sealed(old1/'front.so',['raw_start','raw_step','raw_finish']);o1s=fn('raw_start',1,old1lib,'older_');o1t=fn('raw_step',3,old1lib,'older_');o1f=fn('raw_finish',2,old1lib,'older_')
 for name in ('n1-op7','n2-op8','n3-op8'):
  src=(old1/(name+'.hepta')).read_bytes();ne,oe,n,st,rid=rawrun(src);os1=o1s(36)
  for ch in src:
   os1=o1t(36,os1,ch)
   if not os1:break
  oldn=o1f(36,os1);req(n==0 and oldn==int(name[1]),'actual unchanged old1–3 finish accepts; new refuses')
  legacy.append({'name':name,'raw_id':rid,'actual_old_finish':oldn,'actual_new_finish':n,'no_descriptor':True})
 names=[b'a',b'b',b'c',b'd',b'z',b'x',b'y',b'w']+[f'v{i}'.encode() for i in range(5)];meta=[b'm',b'f',b'e'];temps=[(f'sa{i}'.encode(),f'sb{i}'.encode(),f'cond{i}'.encode()) for i in range(9)]
 r=[(7,0,1,2,3),(1,4,1,0,0),(3,5,2,0,0),(6,6,3,0,0)]+[(1,i+3,1,0,0) for i in range(4,9)]
 unsigned=source_case(2,True,names,meta,r,12,temps);r[0]=(8,0,1,2,3);signed=source_case(2,True,names,meta,r,12,temps)
 excessive=source_case(2,True,[f'v{i}'.encode() for i in range(37)],meta,[(1,0,1,0,0)]*33,36,[(b'sa',b'sb',b'cond')]*33)
 bad={'eq':unsigned.replace(b'compare.lt',b'compare.eq'),'other_cmp':unsigned.replace(b'compare.lt',b'compare.le'),'wrong_cast_mode':signed.replace(b'"wrap"',b'"checked"'),'wrong_cast_type':signed.replace(b'sa0:i64',b'sa0:u64'),'wrong_cmp_type':unsigned.replace(b'cond0:bool',b'cond0:u64'),'unsupported_spelling':unsigned.replace(b'  cond0',b'   cond0'),'CRLF':unsigned.replace(b'\n',b'\r\n'),'trailing':unsigned+b' ','wrong_version':unsigned.replace(b'v2',b'v3',1),'v1_star':unsigned.replace(b'v2',b'v1',1),'name129':unsigned.replace(b'a:u64',b'A'*129+b':u64'),'missing_select':unsigned.replace(b'  z:u64 = select(cond0,c,d)\n',b''),'33_rows':excessive}
 neg=[]
 for name,src in bad.items():
  ne,oe,n,st,rid=rawrun(src);req(n==0,'actual unsupported extended grammar refuses '+name);neg.append({'case':name,'raw_id':rid,'ordinary':ordinaryout(src),'actual_native_finish':n,'no_descriptor':True})
 semantic=[]
 sem=[('wrong_export',unsigned.replace(b'exports(f)',b'exports(g)')),('duplicate_param',unsigned.replace(b'b:u64',b'a:u64')),('unknown_cmp',unsigned.replace(b'compare.lt(a,b)',b'compare.lt(ghost,b)')),('future_cmp',unsigned.replace(b'compare.lt(a,b)',b'compare.lt(z,b)')),('wrong_cond_type',unsigned.replace(b'select(cond0,c,d)',b'select(a,c,d)')),('wrong_selected_type',unsigned.replace(b'select(cond0,c,d)',b'select(cond0,cond0,d)')),('cast_used_as_unsigned',signed.replace(b'select(cond0,c,d)',b'select(cond0,sa0,d)')),('wrong_cmp_cast_order',signed.replace(b'compare.lt(sa0,sb0)',b'compare.lt(sb0,sa0)')),('same_cast_twice',signed.replace(b'compare.lt(sa0,sb0)',b'compare.lt(sa0,sa0)')),('unsigned_in_signed_cmp',signed.replace(b'compare.lt(sa0,sb0)',b'compare.lt(a,b)')),('duplicate_cast',signed.replace(b'sb0:i64',b'sa0:i64')),('unknown_return',signed.replace(b'ret(v4)',b'ret(ghost)')),('bool_return',signed.replace(b'ret(v4)',b'ret(cond0)'))]
 for name,src in sem:
  ne,oe,n,st,rid=rawrun(src);req(n==9,'native raw semantic-control grammar '+name);desc,head,b,types=binding(src,ne,oe,n,st);req(desc is None,'native actual typed sequence refusal '+name);semantic.append({'case':name,'raw_id':rid,'ordinary':ordinaryout(src),'actual_header':head,'actual_bindings':b,'actual_typed_queries':types,'no_descriptor':True})
 # Exact old 36 scope untouched; counts 132 and forged progress/match/length.
 scope_bound=[];actual_lstate,_=lexraw(b'Z'*128);req(actual_lstate==LEX|128,'exact actual maximum lexical state')
 for count in (34,35,36,37,63,64,127,128,131,132,133,255):
  new=bs(45,1,count,actual_lstate);old=obs(41,1,count,actual_lstate)
  req(new==(LOOK|128|(count<<8)|(1<<32) if count<=132 else 0) and bool(old)==(count<=36),'actual old/new explicit lexical scope boundary')
  scope_bound.append({'count':count,'actual_new':new,'actual_old':old,'actual_lexical_length':128})
 invalid=[]
 malformed=[('raw_start',(39,)),('raw_step',(43,1<<63,104)),('raw_step',(43,(60000<<24)|1,104)),('raw_step',(43,1,128)),('raw_event',(44,1,128)),('raw_finish',(43,1)),('raw_finish',(43,61000|(60001<<24)|(9<<40))),('raw_finish',(43,61000|(1<<24)|(33<<40))),('lookup_request',(45,LOOK|129|(1<<8))),('lookup_request',(45,LOOK|255|(1<<8))),('lookup_finish',(45,LOOK|129)),('lookup_finish',(45,LOOK|255)),('lookup_finish',(45,LOOK|128|(132<<8)|(132<<16))),('lookup_request',(45,LOOK|1|(133<<8))),('lookup_request',(45,LOOK|1|(1<<8)|(2<<16))),('lookup_request',(45,LOOK|1|(2<<8)|(1<<16)|(2<<24))),('lookup_start',(41,1,36,actual_lstate)),('value_entry',(46,36)),('value_entry',(42,1)),('cast_entry',(46,32,0,1)),('cast_entry',(46,0,2,1)),('cast_entry',(46,0,0,3)),('cast_entry',(46,0,0,33)),('compare_entry',(46,0,7,2,9)),('compare_entry',(46,0,8,2,2)),('compare_entry',(46,0,8,16386,2)),('compare_entry',(46,1,8,2,16386)),('compare_entry',(46,0,6,1,9)),('arith_row',(46,0,7,1,9)),('arith_row',(46,0,1,1,3)),('arith_row',(46,31,1,289,1)),('select_row',(46,0,1,1,9)),('select_row',(46,1,3,1,9)),('select_row',(46,0,3,2,9)),('stream_header',(46,8,1)),('stream_header',(46,33,1)),('stream_header',(46,9,105)),('stream_header',(46,32,289)),('stream_header',(42,9,1))]
 for kind,args in malformed:
  f={'raw_start':rs,'raw_step':rt,'raw_event':revent,'raw_finish':rf,'lookup_request':br,'lookup_finish':bf,'lookup_start':bs,'value_entry':ve,'cast_entry':ce,'compare_entry':cmp,'arith_row':arith,'select_row':sel,'stream_header':dw}[kind];v=f(*args);req(v==(MASK if kind=='raw_event' else 0),'actual malformed extended raw/typed transport refuses '+str((kind,args,v)));invalid.append({'kind':kind,'args':args,'actual_result':v})
 for fd,_,symbols,raw in live:verify_loaded_symbols(fd,symbols);req(os.pread(fd,len(raw)+1,0)==raw,'same all three sealed native artifact bytes/mappings after queries')
 ctrl={'sources':sources,'prior_width_controls':legacy,'scope_boundary_controls':scope_bound,'negative_raw':neg,'semantic_controls':semantic,'explicit_invalid':invalid};trace=wire({'raw':rawtr,'lexical':lextr,'pairs':pairtr,'bindings':bindtr});(out/'all-traces.json.gz').write_bytes(gzip.compress(trace,mtime=0,compresslevel=9));(out/'controls.json').write_bytes(wire(ctrl))
 report={'status':'ACTUAL_NATIVE_RAW_CONDITIONAL_PRESSURE_9_32_TYPED_ROW28_STREAM','native_core_sha256':core.sha256,'native_source_sha256':h(H/'front.hepta'),'native_object_sha256':h(o),'native_linked_sha256':h(so),'grammar_sha256':h(H/'grammar.json'),'exact_prior_identities':[{'file':f,'sha256':v} for p,f,v in pins],'native_calls':counts,'actual_native_calls':sum(counts.values()),'actual_raw_sources':len(rawtr),'actual_ordinary_matching_descriptors':len(sources),'actual_native_lexical_streams':len(lextr),'actual_native_pair_streams':len(pairtr),'actual_native_scope_lookups':len(bindtr),'max_scope_actual':max(len(x['scope_lex_ids']) for x in bindtr),'actual_historical_descriptor_matches':sum(x['historical_1841_exact'] for x in sources),'actual_metadata_only_pressure_refusals':sum(x['actual_refusal'] is not None for z in sources for x in z['actual_native_planner_metadata_choices']),'native_raw_refusals':len(neg),'semantic_refusals':len(semantic),'explicit_invalid_controls':len(invalid),'old_width_controls':len(legacy),'scope_boundary_controls':len(scope_bound),'controls_sha256':h(out/'controls.json'),'raw_trace_sha256':sha(trace),'raw_trace_gzip_sha256':h(out/'all-traces.json.gz'),'ordinary_map_and_serializer_oracle_only':True,'ordinary_validation_required':True,'state_not_admission_authority':True,'four_sealed_native_artifacts_checked':True,'no_target_codegen':True,'general_parser':False,'native_B3':False,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
