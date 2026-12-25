"""Prospective bounded historical B3 residual classifier proof; not live author integration."""
import argparse,ctypes,gzip,hashlib,json,struct
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
CAP='cf81bd569273dc92ea36dbc82f4393bcbd00ebdcf19aca78b8c3642239816718'
STMT='f5e642d4982098a4ff56c89637ee2614f944a8b8ee7e6e607627094a5f0df514'
LEX='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e'
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
OBS='830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
MAGIC=int.from_bytes(b'HIAREX02','little');OUT=int.from_bytes(b'HIAREO02','little')
TYPES={k:i+1 for i,k in enumerate(('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit'))}
INVALID=0xffffffff;LIMIT=INVALID-1;GUARD=bytes(range(32))
def need(v,m):
 if not v:raise AssertionError(m)
def wire(node,total,flag,key,nxt,env,tokens,rawsize,desc,token,nodes):
 return struct.pack('<11Q',MAGIC,2,node,total,flag,key,nxt,len(env),tokens,rawsize,nodes)+desc+token+b''.join(struct.pack('<3Q',*r) for r in env)
def answer(action,node,total,value,typ,count):
 return struct.pack('<8Q',OUT,2,action,node,total,value,typ,count)
def slot(v):
 need(v.startswith('v') and v=='v'+str(int(v[1:])),'exact SSA slot spelling')
 return int(v[1:])+1
def frames(data,statement,lex):
 records={r['label']:bytes.fromhex(r['actual_output_hex']) for r in statement['native_expression_rows_by_statement']}
 flags=bytes.fromhex(statement['native_totality']['flags_hex'])
 need(H(flags)==statement['native_totality']['flags_sha256'],'exact actual totality flags identity')
 queries={q['expression_visit']:q for q in data['nonclassifier_totality_queries']}
 toks,rawsize=struct.unpack_from('<2Q',lex,8)
 need((toks,rawsize)==(32495,109674),'exact actual native lex header')
 for r in data['actual_expression_visits']:
  if r['route']!='HOST_RESIDUAL':continue
  ref=r['expression_ref'];node=ref['node'];total=ref['totality_node']
  w=records['original:'+ref['function']+':'+str(ref['statement_row'])]
  desc=w[64+256*(node-1):64+256*node];kind,sub,start,end,leaf,count=struct.unpack_from('<6Q',desc)
  token=lex[64+32*leaf:64+32*(leaf+1)] if leaf else bytes(32)
  env_names={};env=[]
  for name,(value,typ) in r['before']['ordered_env']:
   need(name not in env_names,'unique exact original env keys')
   env_names[name]=len(env_names)+1;env.append((env_names[name],slot(value),TYPES[typ]))
  # Neutral source name-to-opaque identity binding only, not value lookup.
  key=0;flag=2
  if r['kind']=='Name':
   need(kind==1,'exact native Name descriptor')
   name=r['name']
   if name not in env_names:env_names[name]=len(env_names)+1
   key=env_names[name]
   value,typ=r['result'];expected=answer(1,node,total,slot(value),TYPES[typ],0)
  elif r['kind']=='Constant':
   need(kind==2 and len(r['direct_effects'])==1,'exact native constant descriptor')
   effect=data['actual_direct_effects'][r['direct_effects'][0]]
   need(effect['kind']=='memo' and effect['is_constant'] and effect['constant']==r['literal']['value'] and effect['result']==r['result'],'actual original static literal/memo result attribution')
   expected=answer(2,node,total,int(effect['constant']),TYPES[effect['type']],0)
  else:
   need(kind==5 and r['kind']=='BoolOp','exact native BoolOp descriptor')
   q=queries[r['coordinate']];flag=flags[total-1]
   need(flag in (0,1) and bool(flag)==q['expression_total'] and q['node']==total,'actual original prior totality flag')
   expected=answer({'EAGER_TOTAL':3,'SHORT_CIRCUIT_CFG':4}[r['bool_policy']],node,total,0,{'And':6,'Or':7}[r['bool_operator']],r['operand_count'])
  nodes=(len(w)-64)//256;need(len(w)==64+nodes*256 and 1<=node<=nodes,'exact descriptor inventory extent')
  packet=wire(node,total,flag,key,r['before']['serial']+1,env,toks,rawsize,desc,token,nodes)
  yield r,packet,expected
def descriptor(kind,sub,start,end,leaf,children=()):
 vals=[kind,sub,start,end,leaf,len(children),*children];return struct.pack('<32Q',*(vals+[0]*(32-len(vals))))
def token(kind,sub,num=0):
 return struct.pack('<4Q',kind+256*sub,10+(12<<32),1+(2<<16)+(1<<32)+(4<<48),num)
def synthetic():
 def w(desc,tok,flag=2,key=1,env=((1,1,6),),nxt=2,node=1,total=1,nodes=None):
  return wire(node,total,flag,key,nxt,env,128,128,desc,tok,node if nodes is None else nodes)
 def ok(name,p,v,c=81):return name,p,len(v),v,c
 def bad(name,p,rc=INVALID,c=81):return name,p,rc,b'',c
 nd=descriptor(1,0,1,1,1);nt=token(1,0);valid=w(nd,nt)
 yield ok('one-name',valid,answer(1,1,1,1,6,0))
 yield ok('name-selected-alias',w(nd,nt,key=512,env=((1,1,6),(512,1,6))),answer(1,1,1,1,6,0))
 full=tuple((i,1,7) for i in range(1,257));yield ok('name-full256',w(nd,nt,key=256,env=full),answer(1,1,1,1,7,0))
 yield ok('name-last-slot',w(nd,nt,env=((1,2048,16),),nxt=2049),answer(1,1,1,2048,16,0))
 for n in range(1,17):yield ok('name-type-'+str(n),w(nd,nt,env=((1,1,n),)),answer(1,1,1,1,n,0))
 for sub in (1,2):
  for value in (0,1,(1<<64)-1):
   yield ok('number-'+str(sub)+'-'+str(value),w(descriptor(2,sub,1,1,1),token(2,sub,value),key=0),answer(2,1,1,value,1,0))
 for sub in (8,9):
  yield ok('static-bool-'+str(sub),w(descriptor(2,3,1,1,1),token(1,sub),key=0),answer(2,1,1,int(sub==8),5,0))
 for op in (6,7):
  for flag in (0,1):
   desc=descriptor(5,op,1,22,0,tuple(range(1,17)));p=w(desc,bytes(32),flag=flag,key=0,node=17,env=(),nxt=1)
   yield ok('bool16-'+str(op)+'-'+str(flag),p,answer(3 if flag else 4,17,1,0,op,16))
 yield ok('forward-local-child-id',w(descriptor(5,6,1,3,0,(1,4)),bytes(32),flag=0,key=0,node=2,nodes=4),answer(4,2,1,0,6,2))
 yield ok('exact-output',valid,answer(1,1,1,1,6,0),64)
 yield bad('short-output',valid,LIMIT,63);yield bad('zero-output',valid,LIMIT,0)
 for name,p in [
  ('missing-name-key',w(nd,nt,key=2)),('duplicated-env-key',w(nd,nt,env=((1,1,6),(1,1,7)))),
  ('future-slot',w(nd,nt,env=((1,2,6),))),('bad-type',w(nd,nt,env=((1,1,17),))),
  ('wrong-name-token',w(nd,token(2,1))),('nonzero-name-numeric',w(nd,token(1,0,1))),
  ('wrong-name-flag',w(nd,nt,flag=1)),('wrong-name-subtype',w(descriptor(1,1,1,1,1),nt)),
  ('unknown-selected-kind',w(descriptor(3,6,1,2,0,(1,2)),bytes(32),flag=1,key=0,node=3)),
  ('wrong-constant-token',w(descriptor(2,1,1,1,1),token(2,2),key=0)),
  ('bad-constant-key',w(descriptor(2,1,1,1,1),token(2,1))),
  ('bad-bool-flag',w(descriptor(5,6,1,3,0,(1,2)),bytes(32),flag=2,key=0,node=3)),
  ('bad-bool-op',w(descriptor(5,8,1,3,0,(1,2)),bytes(32),flag=1,key=0,node=3)),
  ('nonzero-bool-token',w(descriptor(5,6,1,3,0,(1,2)),nt,flag=1,key=0,node=3)),
  ('duplicate-child',w(descriptor(5,6,1,3,0,(1,1)),bytes(32),flag=1,key=0,node=3)),
  ('self-child',w(descriptor(5,6,1,3,0,(1,3)),bytes(32),flag=1,key=0,node=3)),
  ('out-of-inventory-child',w(descriptor(5,6,1,3,0,(1,4)),bytes(32),flag=1,key=0,node=3)),
  ('padding',valid[:336]+struct.pack('<Q',1)+valid[344:]),('truncated',valid[:-1]),('extra',valid+b'\0'),
  ('bad-magic',b'WRONG!!!'+valid[8:])]:yield bad(name,p)
 yield bad('env-overcap',w(nd,nt,env=tuple((i,1,1) for i in range(1,258))),LIMIT)
def main():
 p=argparse.ArgumentParser()
 for n in ('compiler','cold','observer','source','capture','statement','lex','output'):
  p.add_argument('--'+n,type=lambda x:Path(x).resolve(),required=True)
 a=p.parse_args();D=a.output;D.mkdir()
 from tools import qualify_hia_selfhost as build
 from tools.build_hia_json_preflight import admit_cold_build
 from hepta.hia_json_preflight_native import NativeHiaJsonImage
 for f,pin in ((a.compiler,B3),(a.cold,COLD),(a.observer,OBS)):need(H(f.read_bytes())==pin,'exact historical artifact')
 raw=gzip.decompress(a.capture.read_bytes());st=gzip.decompress(a.statement.read_bytes());lx=gzip.decompress(a.lex.read_bytes())
 need((H(raw),H(st),H(lx))==(CAP,STMT,LEX),'exact observed input ledgers')
 data=json.loads(raw);statement=json.loads(st)
 admitted=admit_cold_build(a.compiler.read_bytes(),a.cold.read_bytes());need(len(admitted)==5418,'historical original source admission')
 build.NATIVE_OBSERVER=a.observer;src=a.source.read_bytes()
 first,_=build.compile_stage(D,'first',a.compiler,src);second,_=build.compile_stage(D,'second',a.compiler,src,workspace_fill=255)
 image=first.read_bytes();need(image==second.read_bytes(),'two exact builds')
 native=NativeHiaJsonImage(image,H(image))
 def rx():
  need(ctypes.string_at(native._image_address,native._image_size)==image,'exact RX readback')
  found=[]
  for line in Path('/proc/self/maps').read_text().splitlines():
   lo,hi=(int(v,16) for v in line.split()[0].split('-'))
   if lo<=native._image_address and native._image_address+native._image_size<=hi:found.append(line.split()[1])
  need(len(found)==1 and found[0].startswith('r-x'),'read-execute mapping')
 def call(inp,rc,expect,cap=81):
  initial=(inp,b'\xa5'*cap,b'\x6b'*32)
  b=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial];addr=[ctypes.addressof(z)+32 for z in b]
  status=int(native._entry(addr[0],len(inp),addr[1],cap,addr[2],32))
  actual=[bytes(z.raw[:-1]) for z in b]
  need(all(z[:32]==GUARD and z[-32:]==GUARD for z in actual),'outer guards')
  s,o,w=(z[32:-32] for z in actual)
  need(s==inp and w==initial[2],'immutable input/workspace')
  need(status==rc and o==expect+b'\xa5'*(cap-len(expect)),('exact output/canary',status,rc))
  return {'frame_sha256':H(inp),'actual_output_sha256':H(expect),'native_return':status,'output_cap':cap}
 rows=[];controls=[];counts={};actions={}
 rx()
 try:
  for r,p,e in frames(data,statement,lx):
   rec=call(p,len(e),e);act=struct.unpack_from('<Q',e,16)[0]
   rec.update({'visit':r['coordinate'],'function':r['function'],'expression_ref':r['expression_ref'],'kind':r['kind'],'action':act})
   rows.append(rec);counts[r['kind']]=counts.get(r['kind'],0)+1;actions[act]=actions.get(act,0)+1
  need(counts=={'Name':4827,'Constant':4253,'BoolOp':262} and actions=={1:4827,2:4253,3:180,4:82},'exact full residual distribution')
  for name,p,rc,e,cap in synthetic():
   r=call(p,rc,e,cap);r.update({'case':name,'packet_hex':p.hex(),'expected_hex':e.hex()});controls.append(r)
  rx()
 finally:native._mapping.close()
 b=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();(D/'ROWS.json.gz').write_bytes(gzip.compress(b,mtime=0))
 report={'status':'PASS_NATIVE_RESIDUAL_EXPRESSION_STATIC_CLASSIFIER_REPLAY','actual_counts':counts,'actual_actions':actions,'total':len(rows),
  'observed_capture_sha256':CAP,'descriptor_statement_sha256':STMT,'lexer_sha256':LEX,'rows_raw_sha256':H(b),
  'source_sha256':H(src),'image_sha256':H(image),'historical_admitted_sources':len(admitted),'two_builds_exact':True,
  'controls':controls,'all_guards_and_canaries_exact':True,'existing_native_selected_expression_visits_untouched':4068,
  'runtime_value_or_condition_evaluated':False,'live_author_integration_tested':False,'default_changed':False,'current_cold_admission':False}
 (D/'REPORT.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 print(json.dumps({**{k:v for k,v in report.items() if k!='controls'},'controls':len(controls)},sort_keys=True))
if __name__=='__main__':main()
