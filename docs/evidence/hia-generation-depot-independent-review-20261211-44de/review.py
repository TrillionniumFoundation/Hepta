from pathlib import Path
from hashlib import sha256,sha1
import gzip,json,os,stat,struct,subprocess,time,traceback
TASK=Path('/home/qq/hepta-core-audit-44de-default-fix-v1')
SOURCE=TASK/'source-6727d9d'
CAS=TASK/'generation-depots-native-v1/native-cas'
OUT=TASK/'stage24-independent-readback-v1'
PUBLIC='d427ccd73fa802abc86c86c58beeadf70e4b6869'
BASE='a8c77836931c0c40820513c074677f539fbeff44'
PROFILE='docs/HIA_CURRENT_GENERATION_DEPOT_SUCCESSOR_V1.json'
OBSERVATION='docs/hia_current_generation_depot_evidence/observations.json'
EXPECTED_REPORT={'bytes':1715711,'sha256':'f909f67249a7b65ee1e1f49376f995dcc4391a37c9dd828e3e4d9cf6329e43c1'}
env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
def git(*args): return subprocess.check_output(['/usr/bin/git',*args],cwd=SOURCE,env=env,timeout=20)
def raw(commit,name): return git('show',commit+':'+name)
def pin(value): return {'bytes':len(value),'sha256':sha256(value).hexdigest()}
def require(ok,message):
 if not ok:raise ValueError(message)
def tree(commit):return git('rev-parse',commit+'^{tree}').decode().strip()
def parse(value):
 require(value[:8]==b'HIASTD01','original graph framing differs')
 published,nodes=struct.unpack_from('<2Q',value,8)
 at=24;result=[]
 for i in range(nodes):
  op,h,n,l=struct.unpack_from('<4Q',value,at);at+=32
  args=struct.unpack_from('<'+'Q'*n,value,at);at+=8*n
  payload=value[at:at+l];at+=l
  result.append((op,h,args,payload))
 require(at==len(value),'graph trailing bytes differ')
 return published,result
def save(record): (OUT/'result.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
OUT.mkdir(mode=0o700,exist_ok=False)
start=time.monotonic()
result={'schema':'hepta.hia.generation-depot-independent-readback.v1','passed':False,'scope':'COMPLETE_EXISTING_BYTES_AND_SOURCE_RELATIONS','public_source':PUBLIC,'native_execution_repeated':False,'whole_cold_qualified':False,'whole_native_delivery_qualified':False,'original_controls_edited':False}
try:
 require(tree(PUBLIC)=='0487b9bcc8d3d910cbbd3b3d3e3be34e11c7a81d','public tree differs')
 require(git('show','-s','--format=%P',PUBLIC).decode().strip()==BASE,'unique public parent differs')
 pr=raw(PUBLIC,PROFILE);profile=json.loads(pr)
 rr=raw(PUBLIC,OBSERVATION);require(pin(rr)==EXPECTED_REPORT,'complete public native report differs')
 report=json.loads(rr)
 require((TASK/'generation-depots-native-v1/report.json').read_bytes()==rr,'actual completed report differs from publication')
 result['profile']=pin(pr);result['construction_report']=pin(rr)
 require(tree(report['source_before']['commit'])==report['source_before']['tree'],'actual executed source tree differs')
 require(git('diff','--name-only',BASE,report['source_before']['commit']).decode().splitlines()==sorted(['tools/build_hia_current_generation_depots.py','tools/hia_current_depot_catalogs.py']),'construction source extends wrong domain')
 all_current={};all_old={}
 for name,relation in profile['relations'].items():
  old=raw(BASE,name);new=raw(PUBLIC,name)
  require(pin(old)==relation['before'] and pin(new)==relation['after'],'complete source endpoint differs: '+name)
  all_current[name]=new;all_old[name]=old
 graph='examples/hia_bootstrap/release_stage_generation_root.hiastd'
 # Use the original retained parser, authenticated against its full public source.
 import sys,importlib
 sys.path.insert(0,str(SOURCE))
 name='tools.hia_native_toolchain_binding'
 source_name=name.replace('.','/')+'.py'
 require((SOURCE/source_name).read_bytes()==raw(BASE,source_name),'original graph parser physical bytes differ')
 parser=importlib.import_module(name).parse_graph
 opub,oldnodes=parser(all_old[graph]);npub,newnodes=parser(all_current[graph])
 require(opub==npub==1 and len(oldnodes)==len(newnodes)==1867,'complete graph inventory differs')
 require([x[:3] for x in oldnodes]==[x[:3] for x in newnodes],'non-payload graph operation or operand changed')
 require(sum(x[0]==8 for x in oldnodes)==sum(x[0]==8 for x in newnodes)==578,'original comparisons differ')
 changed=[i for i,(a,b) in enumerate(zip(oldnodes,newnodes,strict=True))if a!=b]
 require(changed==[row['node']for row in profile['literal_edits']]and len(changed)==23,'complete graph delta differs')
 for row in profile['literal_edits']:
  before,after=oldnodes[row['node']],newnodes[row['node']]
  require(before[0]==12 and before[1]==row['handle'] and before[2]==() and before[3].hex()==row['before_hex'] and after[3].hex()==row['after_hex'],'identity literal relation differs')
  subject=report['discovery']['subjects'][row['role']]
  wanted=bytes.fromhex(subject['sha256']) if row['field']=='sha256' else struct.pack('<Q',subject['bytes'])
  require(after[3]==wanted,'current identity is not actual native observed subject')
 cat='docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json'
 oldcat,newcat=json.loads(all_old[cat]),json.loads(all_current[cat])
 require(len(oldcat['components'])==len(newcat['components'])==7,'component row count differs')
 relation={k:newcat['components'][2][k]for k in ('bytes','sha256')}
 require(relation==report['current-prepare']['publications']['hia-generation-prepare.so'],'component id3 is not actual Prepare')
 require(newcat['components'][2]['id']==3 and len(newcat['components'][2]['exports'])==10,'component id3 exports differ')
 newcat['components'][2].update({k:oldcat['components'][2][k]for k in ('bytes','sha256')})
 require(newcat==oldcat,'unrelated catalog fields differ')
 q2=[]
 for name in ('examples/hia_bootstrap/background_rank_proof_depot_catalog.hepta','examples/hia_bootstrap/native_runtime_depot_resource_catalog.hepta'):
  old,new=all_old[name],all_current[name]
  before,after=old.splitlines(),new.splitlines()
  indices=[i for i,(a,b)in enumerate(zip(before,after,strict=True))if a!=b]
  require(len(indices)==5,'Q2 changed more than five identity lines')
  for i in indices:
   require(b':u64 = const() {"value":'in before[i]and b':u64 = const() {"value":'in after[i],'Q2 changed a nonidentity source line')
  q2.append({'path':name,'changed_lines':[i+1 for i in indices]})
 for label,nodes,count in (('retained-prepare',768,246),('current-prepare',768,246),('retained_root',1867,578),('replay_1',1867,578),('replay_2',1867,578)):
  item=report[label]
  require(item['nodes']==nodes and item['original_publications']==1 and len(item['comparisons'])==count and all(row['matched']is True for row in item['comparisons'])and not item['literal_edits'],'complete strict construction differs: '+label)
 require(report['replay_1']['publications']==report['replay_2']['publications']==profile['products'],'two strict products differ')
 require(report['budget_seconds']==1830 and report['per_native_call_seconds']==120 and report['elapsed_seconds']<=1830,'original time budgets differ')
 require(len(report['native_calls'])==413,'native call inventory differs')
 identities={}
 def add(identity):
  if type(identity)is dict and set(identity)=={'bytes','sha256'}:
   prior=identities.get(identity['sha256']);require(prior is None or prior==identity,'identity collision')
   identities[identity['sha256']]=identity
 for call in report['native_calls']:
  require(call['ordinal']==report['native_calls'].index(call)and call['returncode']==0 and call['stderr']==pin(b'')and call['sealed_memfd']is True and call['environment']=={'PATH':''}and call['per_call_limit_seconds']==120,'native call metadata differs')
  for field in ('image','stdin','stdout','stderr'):add(call[field])
 for value in report['inputs'].values():add(value)
 verified=[];total=0
 for digest,identity in sorted(identities.items()):
  path=CAS/(digest+'.gz');s=path.lstat()
  require(stat.S_ISREG(s.st_mode)and s.st_nlink==1,'CAS entry is not a single-link regular file')
  data=gzip.decompress(path.read_bytes())
  require(pin(data)==identity and len(data)<=64<<20,'complete native CAS bytes differ: '+digest)
  verified.append({'sha256':digest,'bytes':len(data),'compressed_bytes':s.st_size});total+=len(data)
 # Historical source captures are reconstructed at the actually executed commit,
 # never asserted equal to a later, deliberately changed working tree.
 capture_rows=[]
 for path,identity in sorted(report['input_captures'].items()):
  absolute=Path(path)
  if absolute.is_relative_to(SOURCE):
   relative=absolute.relative_to(SOURCE).as_posix()
   value=raw(report['source_before']['commit'],relative)
   source='captured-source-git-object'
  else:
   value=absolute.read_bytes();source='original-retained-physical-input'
  require(pin(value)=={k:identity[k]for k in ('bytes','sha256')},'complete original captured bytes differ: '+path)
  capture_rows.append({'path':path,'bytes':len(value),'sha256':sha256(value).hexdigest(),'read_domain':source})
 require(len(capture_rows)==441,'complete input capture count differs')
 (OUT/'cas-readback.json').write_text(json.dumps(verified,indent=2,sort_keys=True)+'\n')
 (OUT/'input-readback.json').write_text(json.dumps(capture_rows,indent=2,sort_keys=True)+'\n')
 result.update(passed=True,public_tree=tree(PUBLIC),source_relations=profile['relations'],complete_graph_nodes=1867,original_comparisons=578,changed_identity_literals=23,q2_changes=q2,native_calls=413,cas_files=len(verified),cas_uncompressed_bytes=total,complete_captured_inputs=len(capture_rows),products=profile['products'],construction_source=report['source_before'])
except BaseException:
 result['error']=traceback.format_exc()
 raise
finally:
 result['elapsed_seconds']=time.monotonic()-start
 save(result)
 print(json.dumps(result,sort_keys=True),flush=True)
