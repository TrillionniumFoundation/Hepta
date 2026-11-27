"""Actual public LLVM sibling binding, fresh verification and immutable record."""
from pathlib import Path
import argparse,ctypes as C,os,json,hashlib,struct,traceback,signal
from tools import qualify_hia_generation_lease_owner as q
from tools.qualify_hia_generation_runtime_global import Global,sidecar
from tools.qualify_hia_native_runtime_resources import ready,retired
from tools.qualify_hia_result_value_exceptions import Values,ZERO
from tools.hia_program_llvm_public_original_fixtures import small
from hepta.hia_program import verify_program
from hepta.hia_program_llvm import emit_program_llvm
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root-build',type=Path,required=True);ap.add_argument('--public-build',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
 a=ap.parse_args();signal.alarm(300);O=a.output;O.mkdir(parents=True)
 pin=lambda b:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
 rp=a.root_build/'install/hia-generation-component-root.so';pp=a.public_build/'build/public-llvm.so'
 rb=json.loads((a.root_build/'build.json').read_text());pb=json.loads((a.public_build/'build.json').read_text())
 assert pin(rp.read_bytes())==rb['products'][rp.name]
 assert pin(pp.read_bytes())==pb['products'][pp.name]
 report=dict(passed=False,root=pin(rp.read_bytes()),public=pin(pp.read_bytes()),calls=[],whole_public_llvm_qualified=False)
 def save():(O/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 def capture(name,**row):report['calls'].append(dict(name=name,**row));save();print(name,json.dumps(row),flush=True)
 def wire(magic,op=0,n=128):
  b=bytearray(n);b[:8]=magic;struct.pack_into('<Q',b,8,op);return bytes(b)
 def native(lib,name):
  f=getattr(lib,name);f.argtypes=[C.c_void_p,C.c_uint64]*3;f.restype=C.c_uint32;return f
 def call(f,raw,out,ctx,extent):
  src=C.create_string_buffer(raw);rc=int(f(src,len(raw),out,len(out),ctx,extent));assert src.raw==raw+b'\0';return rc
 owner=q.Owner(rp);owner.initialize();g=Global(owner);initial_fds=set(os.listdir('/proc/self/fd'))
 ready(g.call(0));assert sidecar(owner,0)['status']==0
 v=Values(q.ValueTransport(owner));lib=C.CDLL(str(pp))
 front=C.create_string_buffer(1<<20);fb=native(owner.lib,'hia_generation_runtime_frontend_bind')
 w=C.create_string_buffer(538968064);out=C.create_string_buffer(1049088)
 try:
  rc=call(fb,wire(b'HIARTBQ1'),front,owner.context,2048)
  assert rc==0 and front.raw[1024:1032]==b'HIARTBR1' and q.get(front,1032)==0
  held=q.get(owner.context,72)
  fd=os.open(a.public_build/'source',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
  raw=wire(b'HIACVB03',fd,n=32)
  bind=native(lib,'hia_program_llvm_public_bind_owner')
  rc=call(bind,raw,w,owner.context,2048)
  capture('public-native-bind',rc=rc,outer_state=q.get(w,136),root_active=q.get(owner.context,72),before_active=held,
   guard=q.get(w,310394872),prefix=w.raw[310378496:310378560].hex(),outer=w.raw[:160].hex())
  assert rc==0 and q.get(w,136)==1 and q.get(w,310394872)==1 and q.get(owner.context,72)==held+1
  os.close(fd)
  rc=call(fb,wire(b'HIARTBQ1',1),front,owner.context,2048)
  assert rc==0 and q.get(front,1032)==0 and q.get(front,1128)==1
  program=verify_program(small(7));source=v.scalar(program.canonical_bytes)
  raw=bytearray(wire(b'HIACVPU1',n=256));struct.pack_into('<3Q',raw,16,*source)
  run=native(lib,'hia_program_llvm_public')
  capture('before-actual-emit',root_active=q.get(owner.context,72))
  rc=call(run,bytes(raw),out,w,538968064)
  data=out.raw; (O/'emit-response.bin').write_bytes(data)
  cap=struct.unpack_from('<3Q',data,24)
  row={k:q.get(data,off)for k,off in dict(status=8,mode=16,disposition=48,pending=80,known=88,delivered=96,cleanup=104,cleanup_errno=112,retired=120).items()}
  capture('actual-emit-response',rc=rc,magic=data[:8].hex(),cap=cap,fields=row,outer_phase=q.get(w,256),outer_state=q.get(w,136),outer_error=q.get(w,272),
   inner_phase=q.get(w,2097152),inner_error=q.get(w,2097168),record_phase=q.get(w,308281344),record_state=q.get(w,308281352),
   guard=q.get(w,310394872),root_active=q.get(owner.context,72))
  assert rc==0 and data[:8]==b'HIAPLUR1' and row['status']==0 and row['disposition']==1 and row['known']==row['delivered']==row['retired']==1,row
  result=v.keep(data)
  expected=emit_program_llvm(program)
  catalog=(a.public_build/'build/catalog.component').read_bytes()
  assert catalog[:8]==b'HIACLST1' and q.get(catalog,24)==len(catalog)
  at=32;source_digest=hashlib.sha256();source_names=[]
  for _ in range(q.get(catalog,16)):
   count=q.get(catalog,at);at+=8;name=catalog[at:at+count];at+=count
   data=(a.public_build/'source'/name.decode()).read_bytes()
   source_digest.update(struct.pack('<Q',len(name)));source_digest.update(name)
   source_digest.update(struct.pack('<Q',len(data)));source_digest.update(hashlib.sha256(data).digest())
   source_names.append(name.decode())
  assert at==len(catalog) and source_names==sorted(set(source_names))
  expected_implementation=source_digest.hexdigest()
  actual={}
  for i,name in enumerate(expected.__dataclass_fields__):
   field=v.keep(v.raw(43,a=result,arg0=i));actual[name]=v.python_value(field);v.drop(field)
   wanted=expected_implementation if name=='implementation_sha256' else getattr(expected,name)
   assert actual[name]==wanted,(name,actual[name],wanted)
  assert len(actual)==9
  capture('native-nine-fields-equal-independent-oracles',names=list(actual),llvm_bytes=len(expected.text.encode()),implementation_sha256=expected_implementation,actual_native_source_count=len(source_names))
  # A retired frontend is immutable; the second session receives a fresh native context.
  front=C.create_string_buffer(1<<20)
  rc=call(fb,wire(b'HIARTBQ1'),front,owner.context,2048)
  capture('second-session-native-frontend-bind',rc=rc,status=q.get(front,1032),state=q.get(front,128))
  assert rc==0 and q.get(front,1032)==0
  w2=C.create_string_buffer(538968064);out2=C.create_string_buffer(1049088)
  fd=os.open(a.public_build/'source',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
  rc=call(bind,wire(b'HIACVB03',fd,n=32),w2,owner.context,2048);os.close(fd)
  assert rc==0 and q.get(w2,310394872)==1,(rc,q.get(w2,136))
  rc=call(fb,wire(b'HIARTBQ1',1),front,owner.context,2048)
  assert rc==0 and q.get(front,1128)==1
  destination=O/'actual-native.so';outputcap=v.scalar(str(destination));log=v.lst([])
  raw=bytearray(wire(b'HIACVPU1',1,n=256))
  for at,cap in [(16,source),(40,result),(64,outputcap),(112,log)]:struct.pack_into('<3Q',raw,at,*cap)
  capture('before-actual-compile',root_active=q.get(owner.context,72))
  rc=call(run,bytes(raw),out2,w2,538968064)
  data=out2.raw;(O/'compile-response.bin').write_bytes(data)
  row={k:q.get(data,off)for k,off in dict(status=8,mode=16,disposition=48,pending=80,known=88,delivered=96,cleanup=104,cleanup_errno=112,retired=120).items()}
  capture('actual-compile-response',rc=rc,magic=data[:8].hex(),cap=struct.unpack_from('<3Q',data,24),fields=row,
   outer_phase=q.get(w2,256),outer_state=q.get(w2,136),outer_error=q.get(w2,272),outer_errno=q.get(w2,280),
   inner_phase=q.get(w2,2097152),inner_error=q.get(w2,2097168),inner_errno=q.get(w2,2097176),
   inner_error_phase=q.get(w2,2097152+696),guard=q.get(w2,310394872),root_active=q.get(owner.context,72),
   output_stage=q.get(w2,310378856),output_fd=q.get(w2,310378928),output_pending=q.get(w2,310378960))
  if row['delivered']==1:
   returned=v.keep(data)
   if row['disposition']==2:
    ns,args,name=v.parts(returned);actual_error=v.python_value(args);capture('actual-compile-raised-cap',args=repr(actual_error))
    for cap in [ns,args,name]:v.drop(cap)
   else:
    actual_receipt=v.python_value(returned);(O/'actual-receipt.json').write_text(json.dumps(actual_receipt,indent=2,sort_keys=True)+'\n')
  actual_log=v.python_value(log);capture('actual-command-log',rows=actual_log)
  assert rc==0 and data[:8]==b'HIAPLUR1' and row['status']==0 and row['disposition']==1 and row['known']==row['delivered']==row['retired']==1,row
  assert destination.is_file() and destination.read_bytes()[:4]==b'\x7fELF'
  assert tuple(actual_receipt['exports'])==expected.exports
  compiled=C.CDLL(str(destination));fn=getattr(compiled,expected.exports[0]);fn.argtypes=[C.c_uint64];fn.restype=C.c_uint64
  assert fn(0)==7 and fn(64)==71
  capture('actual-native-mapped-function-result',export=expected.exports[0],inputs=[0,64],outputs=[7,71])
  for cap in list(v.held):v.drop(cap)
  assert sidecar(owner,1)['retired']==1
  retired(g.call(1));last=owner.call(3);assert last['status']==0 and last['state']==3,last
  assert set(os.listdir('/proc/self/fd'))==initial_fds
  report.update(passed=True,actual_native_binding=True,fresh_verified=True,all_nine_fields_equal=True,caps_fds_and_guards_retired=True)
 except BaseException as error:
  report.update(error=repr(error),traceback=traceback.format_exc());raise
 finally:save()
 print('PUBLIC_LLVM_ACTUAL_EMIT_COMPILE_PASS',flush=True)
if __name__=='__main__':main()
