"""Actual bounded raw conditional source to native typed descriptor; original planner metadata only."""
from pathlib import Path
import ctypes,hashlib,json,sys,re,random,gzip,os
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program_native import build_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
MASK=(1<<64)-1;LEX=0x4c45580000000000;PAIR=0x4551000000000000;LOOK=0x4c34000000000000;OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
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
 ret=names.index(b['term']['values'][0]);req(1<=len(rows)<=3,'ordinary finite semantic row count');desc=len(rows)|(ret<<2)|sum((op|(a<<4)|(b<<7)|(c<<10)|(d<<13))<<(5+16*j) for j,(op,a,b,c,d) in enumerate(rows))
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
 out=Path(sys.argv[1]).resolve();base=Path(sys.argv[2]).resolve();opt=Path(sys.argv[3]).resolve();out.mkdir()
 pins=[(base,'actual.json','1d4581a455ef33737c797db7a99eff27cc3701a7540b4f07b88ec86fb66c7070'),(base,'planner.so','daf983ae88f68a31ffd742c0862ef43b5a44a8791aee68d5c1ca1e9c04263003'),(base,'conditional_dag.hepta','5f9077e4f948005b14b057e33836f73938562cdf684936959bb8e595ca5aa583'),(opt,'actual.json','6def338cb5afe61c8cb452a27b136174721b5df4c38aa6058a653505d135f9a7'),(opt,'planner.so','d2ae9232d98ad3725d8431b83cc457d41433b68471c969de5b80566f6fd5e4b0'),(opt,'conditional_dependency.hepta','4be697006a6a9b5fd3667f1dd71ff490b89ce86d539f99827c0ce83c2ab0ad95')]
 req(all(h(p/f)==v for p,f,v in pins),'exact original two conditional machine planner identities')
 raw=(H/'front.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='16160e661eda229df146e0120d6e710625ac18cecaf46d050fb822b9f0e8b193','native raw source parser Core')
 o=out/'front.o';so=out/'front.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native frontend direct object')
 live=[];counts={}
 def sealed(path,names):
  raw=path.read_bytes();fd,_=_sealed_executable(raw);req(os.pread(fd,len(raw)+1,0)==raw,'exact sealed native planner bytes');lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);symbols={name:getattr(lib,name) for name in names};verify_loaded_symbols(fd,symbols);live.append((fd,lib,symbols,raw));return lib
 lib=sealed(so,['lex_start','lex_step','lex_finish','pair_start','pair_step','pair_finish','raw_start','raw_step','raw_event','raw_finish','lookup_start','lookup_request','lookup_step','lookup_finish','value_entry','cast_entry','compare_entry','arith_row','select_row','descriptor_word'])
 def fn(n,size,L=lib,prefix=""):
  f=getattr(L,n);f.argtypes=[ctypes.c_uint64]*size;f.restype=ctypes.c_uint64
  def call(*args):counts[prefix+n]=counts.get(prefix+n,0)+1;return f(*args)
  return call
 ls=fn('lex_start',1);lt=fn('lex_step',3);lf=fn('lex_finish',2);ps=fn('pair_start',1);pt=fn('pair_step',4);pf=fn('pair_finish',2);rs=fn('raw_start',1);rt=fn('raw_step',3);revent=fn('raw_event',3);rf=fn('raw_finish',2);bs=fn('lookup_start',4);br=fn('lookup_request',2);bt=fn('lookup_step',4);bf=fn('lookup_finish',2);ve=fn('value_entry',2);ce=fn('cast_entry',4);cmp=fn('compare_entry',5);arith=fn('arith_row',5);sel=fn('select_row',5);dw=fn('descriptor_word',6)
 blib=sealed(base/'planner.so',['plan_byte']);olib=sealed(opt/'planner.so',['plan_byte']);bp=fn('plan_byte',2,blib,'baseline_');op=fn('plan_byte',2,olib,'optimized_')
 rawtr=[];lextr=[];pairtr=[];bindtr=[]
 def rawrun(src):
  st=rs(36);req(st==1,'actual native start');trace=[];names={};ops={}
  for i,b in enumerate(src):
   ns=rt(36,st,b);ev=revent(37,st,b);req((ev==MASK)==(ns==0),'actual native event transition refusal')
   trace.append([i,b,st,ns,ev]);st=ns
   if not st:break
   req(((st>>24)&32767)==i+1,'native actual raw physical count')
   if ev:
    role=ev&255;kind=(ev>>8)&255;start=(ev>>16)&65535;end=(ev>>32)&65535;op=(ev>>48)&255
    req(0<=start<end==i,'actual native token event exclusive span')
    if kind==1:req(role not in names and op==0 and lexical(src[start:end]),'actual native name token exact valid extent');names[role]={'start':start,'end':end,'word':ev}
    elif kind==2:req(role not in ops and 1<=op<=10 and src[start:end]==OP_TEXT[op].encode(),'actual native opcode event exact source token');ops[role]={'start':start,'end':end,'opcode':op,'word':ev}
    else:raise ValueError('unknown actual native token event')
  n=rf(36,st);rid=len(rawtr);rawtr.append({'raw_hex':src.hex(),'source_sha256':sha(src),'trace':trace,'actual_terminal':st,'actual_rows':n,'name_events':names,'opcode_events':ops,'partial_discarded':not bool(n)})
  if n:
   short=bool(st&(1<<46));head=set(range(1,10))|({10,11,12,13} if not short else set())|{100};req(head<=set(names),'complete native header and return names')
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
  def token(role):
   z=names[role];return src[z['start']:z['end']]
  header=[]
  for a,b in [(2,3),(8,9)]+([] if st&(1<<46) else list(zip(range(4,8),range(10,14)))):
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
   if not define(4+i,q('value_entry',ve,38,i)):return fail()
  expected_names=set(range(1,10))|({10,11,12,13} if not st&(1<<46) else set())|{100};expected_ops=set()
  for i in range(n):
   r=32+16*i;code=ops[r]['opcode'];expected_ops.add(r)
   if code<=6:
    expected_names.update((r,r+1,r+2));lhs,rhs=use(r+1),use(r+2)
    word=q('arith_row',arith,38,i,code,lhs,rhs);dst=r
   elif code==7:
    expected_names.update(range(r,r+7));expected_ops.add(r+1);req(ops[r+1]['opcode']==10,'actual unsigned native select event')
    lhs,rhs=use(r+1),use(r+2);cond=q('compare_entry',cmp,38,i,code,lhs,rhs)
    if not define(r,cond):return fail()
    cond,yes,no=use(r+4),use(r+5),use(r+6);word=q('select_row',sel,38,i,cond,yes,no);dst=r+3
   elif code==9:
    expected_names.update((r,r+1,r+3,r+4,r+7,r+8,r+9,r+10,r+11,r+12,r+13));expected_ops.update((r+1,r+2,r+3));req([ops[r+k]['opcode'] for k in (1,2,3)]==[9,8,10],'actual signed native cast/cmp/select events')
    aa=q('cast_entry',ce,38,i,0,use(r+1))
    if not define(r,aa):return fail()
    bb=q('cast_entry',ce,38,i,1,use(r+4))
    if not define(r+3,bb):return fail()
    cond=q('compare_entry',cmp,38,i,ops[r+2]['opcode'],use(r+8),use(r+9))
    if not define(r+7,cond):return fail()
    word=q('select_row',sel,38,i,use(r+11),use(r+12),use(r+13));dst=r+10
   else:return fail()
   if not word or not define(dst,q('value_entry',ve,38,i+4)):return fail()
   rows.append(word)
  ret=use(100);desc=q('descriptor_word',dw,38,n,ret,*((rows+[0]*3)[:3]))
  if not desc:return fail()
  req(set(names)==expected_names and set(ops)==expected_ops,'actual complete native role/op roster')
  return {'actual_descriptor':desc,'native_rows':rows,'typed_return':ret,'actual_row_count':n},header,obs,types
 def ordinaryout(src):
  try:c=assemble_program(src);return {'accepted':True,'core_sha256':c.sha256}
  except ValueError as e:return {'accepted':False,'error':str(e).split('\n')[0]}
 rng=random.Random(2026122419);cases=[]
 for n in (1,2,3):
  for code in range(1,9):
   rows=[(code,0,1,2,3)] if code>=7 else [(code,0,1,0,0)]
   for i in range(1,n):
    k=(code+i-1)%8+1
    rows.append((k,i+3,1,0,2) if k>=7 else (k,i+3,2,0,0))
   # Always retain a dependent path in most cases.
   cases.append((f'n{n}-op{code}',n,code,rows,(n+3 if code%3 else code%4),False))
 for code in (7,8):
  for a,b in [(0,1),(1,0),(0,0),(2,3),(3,2)]:
   cases.append((f'cmp{code}-{a}{b}',1,code,[(code,a,b,2,3)],4,False))
 cases.append(('all-signed-long',3,8,[(8,0,1,2,3),(8,4,2,3,0),(8,5,4,1,3)],6,True))
 sources=[]
 for label,n,code,rows,ret,longname in cases:
  ver=2 if code%2==0 else 1;short=ver==2 and code%4==0
  if longname:
   allnames=[b'X'*126+f'{i:02}'.encode() for i in range(16)];names=allnames[:7];temps=[allnames[7+3*i:10+3*i] for i in range(3)];meta=[b'M'*128,b'F'*128,b'B'*128]
  else:
   names=[f'v{i}'.encode() for i in range(4+n)];temps=[tuple(f't_{i}_{j}'.encode() for j in range(3)) for i in range(n)];meta=[b'mod_8',b'compute_7',b'_entry']
  src=source_case(ver,short,names,meta,rows,ret,temps);ne,oe,cnt,st,rid=rawrun(src);req(cnt==n,'actual native complete raw conditional rows '+label);desc,header,obs,types=binding(src,ne,oe,cnt,st);req(desc is not None,'actual native full typed binding '+label)
  # Exact independent ordinary Core description/map after actual native binding and descriptor.
  c,mp=assemble_program_with_map(src);expected,orows,oret=ordinary_descriptor(c);req(desc['actual_descriptor']==expected and orows==rows and oret==ret,'actual native conditional descriptor exact ordinary typed graph '+label)
  d=c.as_dict();f=d['functions'][0];req(src[ne[2]['start']:ne[2]['end']].decode()==d['exports'][0] and src[ne[3]['start']:ne[3]['end']].decode()==f['name'] and src[ne[8]['start']:ne[8]['end']].decode()==f['entry'] and src[ne[9]['start']:ne[9]['end']].decode()==f['blocks'][0]['id'],'actual native header identifier exact ordinary source')
  m={x['path']:x for x in mp['nodes']};pre='/functions/0';blk=pre+'/blocks/0';paths=['/module']+[pre+f'/params/{j}' for j in range(4)]+([] if short else [blk+f'/params/{j}' for j in range(4)])
  for j,oprow in enumerate(f['blocks'][0]['ops']):paths += [blk+f'/ops/{j}/out/0']+[blk+f'/ops/{j}/args/{k}' for k in range(len(oprow['args']))]
  paths+=[blk+'/term/values/0'];ordinary_spans=sorted((m[path]['byte_start'],m[path]['byte_end']) for path in paths)
  native_spans=sorted((x['start'],x['end']) for role,x in ne.items() if role not in (2,3,8,9));req(native_spans==ordinary_spans,'complete actual native typed-name spans exact ordinary map '+label)
  bsize=bp(desc['actual_descriptor'],0);osize=op(desc['actual_descriptor'],0);req(1<=bsize<=34 and 1<=osize<=34,'actual unchanged original two conditional planner metadata acceptance')
  (out/(label+'.hepta')).write_bytes(src);(out/(label+'.core.json')).write_bytes(c.canonical_bytes)
  sources.append({'name':label,'raw_id':rid,'source_sha256':sha(src),'core_sha256':c.sha256,'ordinary_source_map':mp,'native_descriptor':desc,'actual_header_equality':header,'actual_bindings':obs,'actual_typed_queries':types,'ordinary_descriptor_oracle':expected,'baseline_metadata_only':bsize,'optimized_metadata_only':osize,'no_target_codegen':True})
 # Raw unsupported grammar controls, genuine ordinary admission independently observed.
 names=[b'a',b'b',b'c',b'd',b'z'];meta=[b'm',b'f',b'e'];temps=[(b'sa',b'sb',b'cond')]
 unsigned=source_case(2,True,names,meta,[(7,0,1,2,3)],4,temps);signed=source_case(2,True,names,meta,[(8,0,1,2,3)],4,temps)
 bad={'eq':unsigned.replace(b'compare.lt',b'compare.eq'),'other_cmp':unsigned.replace(b'compare.lt',b'compare.le'),'wrong_cast_mode':signed.replace(b'"wrap"',b'"checked"'),'wrong_cast_type':signed.replace(b'sa:i64',b'sa:u64'),'wrong_cmp_type':unsigned.replace(b'cond:bool',b'cond:u64'),'unsupported_spelling':unsigned.replace(b'  cond',b'   cond'),'CRLF':unsigned.replace(b'\n',b'\r\n'),'trailing':unsigned+b' ','wrong_version':unsigned.replace(b'v2',b'v3',1),'v1_star':unsigned.replace(b'v2',b'v1',1),'name129':unsigned.replace(b'a:u64',b'A'*129+b':u64'),'missing_select':unsigned.replace(b'  z:u64 = select(cond,c,d)\n',b''),'four_rows':source_case(2,True,[b'a',b'b',b'c',b'd',b'z',b'x',b'y',b'w'],meta,[(1,0,1,0,0)]*4,7,[(b'sa',b'sb',b'cond')]*4)}
 neg=[]
 for name,src in bad.items():
  ne,oe,n,st,rid=rawrun(src);req(n==0,'native unsupported grammar refusal '+name);neg.append({'case':name,'raw_id':rid,'ordinary':ordinaryout(src),'actual_native_finish':n,'no_descriptor':True})
 semantic=[]
 sem=[('wrong_export',unsigned.replace(b'exports(f)',b'exports(g)')),('duplicate_param',unsigned.replace(b'b:u64',b'a:u64')),('unknown_cmp',unsigned.replace(b'compare.lt(a,b)',b'compare.lt(ghost,b)')),('future_cmp',unsigned.replace(b'compare.lt(a,b)',b'compare.lt(z,b)')),('wrong_cond_type',unsigned.replace(b'select(cond,c,d)',b'select(a,c,d)')),('wrong_selected_type',unsigned.replace(b'select(cond,c,d)',b'select(cond,cond,d)')),('cast_used_as_unsigned',signed.replace(b'select(cond,c,d)',b'select(cond,sa,d)')),('wrong_cmp_cast_order',signed.replace(b'compare.lt(sa,sb)',b'compare.lt(sb,sa)')),('same_cast_twice',signed.replace(b'compare.lt(sa,sb)',b'compare.lt(sa,sa)')),('unsigned_in_signed_cmp',signed.replace(b'compare.lt(sa,sb)',b'compare.lt(a,b)')),('duplicate_cast',signed.replace(b'sb:i64',b'sa:i64')),('unknown_return',signed.replace(b'ret(z)',b'ret(ghost)')),('bool_return',signed.replace(b'ret(z)',b'ret(cond)'))]
 for name,src in sem:
  ne,oe,n,st,rid=rawrun(src);req(n==1,'native lexical conditional semantic-control grammar '+name);desc,head,obs,types=binding(src,ne,oe,n,st);req(desc is None,'native actual invalid typed sequence refusal '+name);semantic.append({'case':name,'raw_id':rid,'ordinary':ordinaryout(src),'actual_header':head,'actual_bindings':obs,'actual_typed_queries':types,'no_descriptor':True})
 invalid=[]
 for kind,args in [('raw_start',(32,)),('raw_step',(36,1<<63,104)),('raw_step',(36,(8192<<24)|1,104)),('raw_step',(36,1,128)),('raw_event',(37,1,128)),('raw_finish',(36,1)),('lookup_request',(34,LOOK|129|(1<<8))),('lookup_finish',(34,LOOK|255)),('value_entry',(38,7)),('value_entry',(35,1)),('cast_entry',(38,3,0,1)),('cast_entry',(38,0,2,1)),('cast_entry',(38,0,0,3)),('cast_entry',(38,0,0,33)),('compare_entry',(38,0,7,2,9)),('compare_entry',(38,0,8,2,2)),('compare_entry',(38,0,8,258,2)),('compare_entry',(38,1,8,2,258)),('compare_entry',(38,0,6,1,9)),('arith_row',(38,0,7,1,9)),('arith_row',(38,0,1,1,3)),('select_row',(38,0,1,1,9)),('select_row',(38,1,3,1,9)),('select_row',(38,0,3,2,9)),('descriptor_word',(38,0,1,1,0,0)),('descriptor_word',(38,1,33,1,1,0)),('descriptor_word',(38,1,49,1,0,0)),('descriptor_word',(38,1,1,15,0,0)),('descriptor_word',(38,1,1,1<<16,0,0)),('descriptor_word',(38,1,1,1|(7<<4),0,0))]:
  f={'raw_start':rs,'raw_step':rt,'raw_event':revent,'raw_finish':rf,'lookup_request':br,'lookup_finish':bf,'value_entry':ve,'cast_entry':ce,'compare_entry':cmp,'arith_row':arith,'select_row':sel,'descriptor_word':dw}[kind];v=f(*args);req(v==(MASK if kind=='raw_event' else 0),'native malformed typed transport refuses '+str((kind,args,v)));invalid.append({'kind':kind,'args':args,'actual_result':v})
 for fd,_,symbols,raw in live:verify_loaded_symbols(fd,symbols);req(os.pread(fd,len(raw)+1,0)==raw,'same all sealed native artifacts and mapping after queries')
 ctrl={'sources':sources,'negative_raw':neg,'semantic_controls':semantic,'explicit_invalid':invalid};trace=wire({'raw':rawtr,'lexical':lextr,'pairs':pairtr,'bindings':bindtr});(out/'all-traces.json.gz').write_bytes(gzip.compress(trace,mtime=0,compresslevel=9));(out/'controls.json').write_bytes(wire(ctrl))
 report={'status':'ACTUAL_NATIVE_RAW_CONDITIONAL_V1_V2_TYPED_ROWS_DESCRIPTOR','native_core_sha256':core.sha256,'native_source_sha256':h(H/'front.hepta'),'native_object_sha256':h(o),'native_linked_sha256':h(so),'grammar_sha256':h(H/'grammar.json'),'exact_prior_conditional_planner_identities':[{'file':f,'sha256':v} for p,f,v in pins],'native_calls':counts,'actual_native_calls':sum(counts.values()),'actual_raw_sources':len(rawtr),'actual_ordinary_matching_descriptors':len(sources),'actual_native_lexical_streams':len(lextr),'actual_native_pair_streams':len(pairtr),'actual_native_scope_lookups':len(bindtr),'native_raw_refusals':len(neg),'semantic_refusals':len(semantic),'explicit_invalid_controls':len(invalid),'controls_sha256':h(out/'controls.json'),'raw_trace_sha256':sha(trace),'raw_trace_gzip_sha256':h(out/'all-traces.json.gz'),'ordinary_map_and_serializer_oracle_only':True,'ordinary_validation_required':True,'state_not_admission_authority':True,'three_sealed_native_artifacts_checked':True,'no_target_codegen':True,'general_parser':False,'native_B3':False,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
