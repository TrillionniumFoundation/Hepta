"""One bounded native diagnostic group; no compiler, adoption or default selector."""
from pathlib import Path
from dataclasses import asdict,replace
from contextlib import ExitStack
from unittest.mock import patch
import base64,ctypes,gzip,json,os,resource,secrets,struct,sys,time,traceback
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.qualify_hia_core_admission_result import native_child_context,digest
context=native_child_context()
BASE,ARTIFACTS,SOURCE=context["base"],context["artifacts"],context["source"]
os.umask(0o077)
for kind,limit in ((resource.RLIMIT_CORE,0),(resource.RLIMIT_CPU,10),(resource.RLIMIT_AS,256<<20),
 (resource.RLIMIT_STACK,8<<20),(resource.RLIMIT_FSIZE,16<<20),(resource.RLIMIT_NOFILE,32)):
 resource.setrlimit(kind,(limit,limit))
libc=ctypes.CDLL(None,use_errno=True)
libc.prctl.argtypes=[ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong]
libc.prctl.restype=ctypes.c_int
assert libc.prctl(4,0,0,0,0)==0 and libc.prctl(3,0,0,0,0)==0
sys.path.insert(0,str(SOURCE))
from hepta import hia_core_admission_result as result
import hepta.hia_program
group=sys.argv[1]
out=BASE/'groups'/group
assert out.is_dir()
plan=json.loads((BASE/'plan.json').read_bytes())
manifest=ARTIFACTS/'build/manifest.json'
manifest_raw=manifest.read_bytes();manifest_value=json.loads(manifest_raw);manifest_sha=digest(manifest_raw)
selected=result.FunctionShapeResultSelection(str(manifest),manifest_sha)
native=selected.image
assert type(native) is result.NativeFunctionShapeResult
native_calls=0;input_unchanged_checks=0;nonces=set();rows=0;started=time.monotonic()
record={'status':'STARTED','group':group,'manifest_sha256':manifest_sha,
 'source_sha256':manifest_value['source_sha256'],'image_sha256':manifest_value['image_sha256'],
 'plan_sha256':digest((BASE/'plan.json').read_bytes()),'runner_sha256':digest(Path(__file__).read_bytes()),
 'limits':{'cpu_seconds':10,'address_bytes':256<<20,'stack_bytes':8<<20,'file_bytes':16<<20,'descriptors':32,'core_dumpable':False}}
def image_identity(image):
 raw=ctypes.string_at(image._image_address,image._image_size)
 assert digest(raw)==manifest_value['image_sha256']
 matches=[]
 for line in Path('/proc/self/maps').read_text().splitlines():
  fields=line.split();left,right=(int(v,16) for v in fields[0].split('-'))
  if left<=image._image_address and image._image_address+image._image_size<=right:matches.append(fields[1])
 assert len(matches)==1 and matches[0].startswith('r-x') and 'w' not in matches[0]
 identity=image._observation_identity()
 assert identity=={'manifest_sha256':image.admitted_manifest_sha256,
  'source_sha256':manifest_value['source_sha256'],'image_sha256':manifest_value['image_sha256']}
 return {'loaded_bytes':len(raw),'loaded_sha256':digest(raw),'mapping_permissions':matches[0],
  'pointer_bits':ctypes.sizeof(ctypes.c_void_p)*8,'size_t_bits':ctypes.sizeof(ctypes.c_size_t)*8,
  'byteorder':sys.byteorder,'identity':identity}
def instrument(image,after=None):
 actual=image._entry
 def observed(*args):
  global native_calls,input_unchanged_checks
  original=ctypes.string_at(args[0],args[1])
  returned=actual(*args);native_calls+=1
  assert ctypes.string_at(args[0],args[1])==original
  input_unchanged_checks+=1
  if after is not None:after()
  return returned
 image._entry=observed
def no_host():
 stack=ExitStack()
 for name in ('json.loads','hepta.hia_program._decode','hepta.hia_program._function_shape',
  'hepta.hia_program._reference_function_shape','hepta.hia_program.verify_program'):
  stack.enter_context(patch(name,side_effect=AssertionError('host input policy/parser called')))
 return stack
def error_tuple(error):
 if error is None:return None
 return {'type':type(error).__module__+'.'+type(error).__qualname__,'code':error.code,
  'message':str(error),'location':error.location,'related_values':list(error.related_values)}
log=(out/'observations.jsonl').open('x')
def observe(value):
 global rows
 log.write(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n');log.flush();rows+=1
def verify_binding(diag,raw,flags):
 bind=diag.binding
 assert (bind.input_bytes,bind.input_sha256,bind.flags,bind.source_sha256,bind.image_sha256,bind.execution)==(
  len(raw),digest(raw),flags,manifest_value['source_sha256'],manifest_value['image_sha256'],'native')
 assert bind.challenge not in nonces
 nonces.add(bind.challenge)
def run_fixture(row):
 raw=base64.b64decode(row['input_base64'],validate=True)
 assert len(raw)==row['input_bytes'] and digest(raw)==row['input_sha256']
 for mode,owner in (('direct',native),('selection',selected)):
  with no_host():
   diag=owner.diagnose(raw,recursive_chain=bool(row['flags']&1),parameter_loan_returns=bool(row['flags']&2))
   actual=error_tuple(diag.exception())
  verify_binding(diag,raw,row['flags'])
  observe({'label':row['label'],'mode':mode,'input_bytes':len(raw),'input_sha256':digest(raw),'flags':row['flags'],
   'actual':actual,'expected':row['expected'],'status_u32':diag.status,'reason':diag.reason,
   'message_parameters':diag.message_parameters,'json_reason':diag.json_reason,
   'binding':{**asdict(diag.binding),'challenge':diag.binding.challenge.hex()}})
  assert actual==row['expected'],(row['label'],mode,actual,row['expected'])
def raw_invocation(raw,*,state_delta=0,arena_delta=0,flags=0,minimal=False):
 state_size,arena_size=result.scratch_sizes(len(raw))
 if minimal:state_size,arena_size=128+result.TRAILER_BYTES,128
 state_size+=state_delta;arena_size+=arena_delta
 source=ctypes.create_string_buffer(raw,max(1,len(raw)))
 state=ctypes.create_string_buffer(state_size);arena=ctypes.create_string_buffer(arena_size)
 binding=result.InvocationBinding(len(raw),digest(raw),min(flags,3),secrets.token_bytes(16),
  manifest_value['source_sha256'],manifest_value['image_sha256'],'native')
 state[state_size-result.TRAILER_BYTES:state_size-result.TRAILER_BYTES+16]=binding.challenge
 struct.pack_into('<Q',arena,40,flags)
 with no_host():returned=native._entry(source,len(raw),state,state_size,arena,arena_size)
 return returned,state.raw[-result.TRAILER_BYTES:],arena.raw,binding
def refusal(label,callback,error_type=result.ResultProtocolError):
 try:callback()
 except error_type as error:observe({'label':label,'expected_rejection':type(error).__name__,'message':str(error)})
 else:raise AssertionError('expected rejection missing: '+label)
try:
 record['loaded_before']=image_identity(native);instrument(native)
 if group!='protocol-and-custody':
  item=next(r for r in plan['diagnostic_groups'] if r['group']==group)
  fixture=BASE/item['path'];assert digest(fixture.read_bytes())==item['sha256'];count=0
  with gzip.open(fixture,'rb') as stream:
   for line in stream:
    run_fixture(json.loads(line));count+=1
  assert count==item['cases'] and rows==2*count
  record['fixture_cases']=count;record['fixture_sha256']=item['sha256']
 else:
  with gzip.open(BASE/'fixtures/group-fixed.jsonl.gz','rb') as stream:
   duplicate=next(json.loads(line) for line in stream if json.loads(line)['label']=='params-duplicate-before-returns')
  raw=base64.b64decode(duplicate['input_base64'])
  returned,packet,arena,binding=raw_invocation(raw)
  with no_host():diag=result.decode_result(packet,arena,returned,binding)
  assert error_tuple(diag.exception())==duplicate['expected']
  observe({'label':'native-packet-baseline','status':returned,'packet_hex':packet.hex(),
   'arena_sha256':digest(arena),'actual':error_tuple(diag.exception())})
  changes={2:0,3:2,4:2,5:0,6:999,7:binding.input_bytes+1,8:3,9:7,10:8,11:0,12:len(arena),13:129,
   14:1,15:1,16:len(arena),17:129,18:4,19:1,20:1,21:0,22:1,23:1,24:1,33:1,39:1}
  assert len(changes)==25
  for index,value in changes.items():
   other=bytearray(packet);struct.pack_into('<Q',other,index*8,value)
   with no_host():refusal('packet-word-'+str(index),lambda:result.decode_result(bytes(other),arena,returned,binding))
  for label,other in (('tag',replace(binding,challenge=b'Z'*16)),('flags',replace(binding,flags=1)),
   ('length',replace(binding,input_bytes=binding.input_bytes+1))):
   with no_host():refusal('binding-'+label,lambda:result.decode_result(packet,arena,returned,other))
  for i,other in enumerate((packet[:-1],packet+b'\0',bytearray(packet))):
   with no_host():refusal('packet-shape-'+str(i),lambda:result.decode_result(other,arena,returned,binding))
  for offset,value in ((0,0),(8,0),(16,len(arena)+1),(24,len(arena)+1),(32,0),(40,0),(48,0),(56,1)):
   other=bytearray(arena);struct.pack_into('<Q',other,offset,value)
   with no_host():refusal('arena-'+str(offset),lambda:result.decode_result(packet,bytes(other),returned,binding))
  for name,kwargs in (('short-state',{'state_delta':-1}),('short-arena',{'arena_delta':-1}),('invalid-flags',{'flags':4})):
   ret,p,a,b=raw_invocation(raw,**kwargs);assert ret==result.ABI
   refusal(name,lambda:result.decode_result(p,a,ret,b))
  too_large=b'x'*(result.MAX_BYTES+1);count=native_calls
  for name,owner in (('direct',native),('selection',selected)):
   refusal('public-over-byte-'+name,lambda:owner.diagnose(too_large),ValueError)
  assert native_calls==count
  ret,p,a,b=raw_invocation(too_large,minimal=True);diag=result.decode_result(p,a,ret,b)
  assert (diag.status,diag.reason,diag.code,diag.message,diag.location,diag.related_values)==(
   0xfffffffe,'BYTE_LIMIT','E_HIA_LIMIT','program exceeds byte budget',None,())
  observe({'label':'raw-ABI-HIA-BYTE_LIMIT','input_bytes':len(too_large),'input_sha256':digest(too_large),
   'status_u32':ret,'reason':diag.reason,'not_public_owner_profile':True})
  del too_large
  refusal('wrong-manifest-hash',lambda:result.FunctionShapeResultSelection(str(manifest),'0'*64),ValueError)
  for drift in ('source','image','manifest'):
   folder=ARTIFACTS/('custody-'+drift);folder.mkdir(mode=0o700)
   paths={'source':folder/'source.hepta','image':folder/'image.bin','manifest':folder/'manifest.json'}
   paths['source'].write_bytes((SOURCE/'examples/hia_bootstrap/core_admission_result.hepta').read_bytes())
   paths['image'].write_bytes((ARTIFACTS/'build'/manifest_value['image_path']).read_bytes())
   paths['manifest'].write_text(json.dumps({**manifest_value,'image_path':'image.bin'}))
   wanted=digest(paths['manifest'].read_bytes())
   with patch.object(result,'source_path',return_value=paths['source']):
    local=result.FunctionShapeResultSelection(str(paths['manifest']),wanted);image_identity(local.image)
    instrument(local.image,after=lambda path=paths[drift]:path.write_bytes(path.read_bytes()+b' '))
    with no_host():refusal('real-during-call-drift-'+drift,lambda:local.diagnose(raw),ValueError)
   observe({'label':'custody-'+drift+'-mapped-original-bytes','mapping':image_identity(local.image)})
 selected.check();record['loaded_after']=image_identity(native)
 assert record['loaded_before']==record['loaded_after'] and input_unchanged_checks==native_calls
 record.update(status='NATIVE_DIAGNOSTIC_GROUP_PASS',observations=rows,native_entry_calls=native_calls,
  private_input_unchanged_checks=input_unchanged_checks,distinct_result_tags=len(nonces),
  wall_seconds=time.monotonic()-started,ru_maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
except BaseException as error:
 record.update(status='FAILED',error_type=type(error).__name__,error=str(error),observations=rows,
  native_entry_calls=native_calls,wall_seconds=time.monotonic()-started)
 traceback.print_exc();raise
finally:
 log.flush();os.fsync(log.fileno());log.close()
 raw=(out/'observations.jsonl').read_bytes();record.update(observation_bytes=len(raw),observation_sha256=digest(raw))
 with (out/'result.json').open('x') as stream:
  json.dump(record,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
 print(json.dumps(record),flush=True)

