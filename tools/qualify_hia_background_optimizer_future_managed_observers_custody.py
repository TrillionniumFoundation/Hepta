from pathlib import Path
import sys,os,json,struct,ctypes as C,hashlib,signal,time
import argparse
_parser=argparse.ArgumentParser()
_parser.add_argument('--root',type=Path,required=True)
_parser.add_argument('--image',type=Path,required=True)
_parser.add_argument('--output',type=Path,required=True)
_parser.add_argument('--reference-root',type=Path,required=True)
_parser.add_argument('--runtime-checkpoint',type=Path,required=True)
_parser.add_argument('--runtime-tools-root',type=Path,required=True)
args=_parser.parse_args()
B=Path(__file__).resolve().parents[1]
R=args.reference_root
W=args.runtime_tools_root
FROZEN=args.runtime_checkpoint
D=args.output;D.mkdir(exist_ok=False);signal.alarm(400)
sys.path[:0]=[str(B),str(R)]
import tools,importlib.abc,importlib.machinery
tools.__path__=[str(FROZEN/'source/tools'),str(B/'tools'),str(W/'tools'),str(R/'tools')]
class FrozenTools(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.startswith('tools.'):return importlib.machinery.PathFinder.find_spec(fullname,[str(FROZEN/'source/tools'),str(B/'tools'),str(W/'tools'),str(R/'tools')])
sys.meta_path.insert(0,FrozenTools())
from tools import qualify_hia_generation_runtime_public_factory as factory
from tools import qualify_hia_result_value_invocations as inv
from tools import qualify_hia_future_managed_edges as managed
from tools.qualify_hia_multiversion_components import Image
from types import SimpleNamespace
word=lambda b,p:struct.unpack_from('<Q',b,p)[0]
triple=lambda b,p=24:struct.unpack_from('<3Q',b,p)
pin=lambda p:dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
root=args.root
product=args.image
report=dict(passed=False,whole_future_closed=False,root=pin(root),product=pin(product),cases=[],calls=[])
(D/'report.json').write_text(json.dumps(report,indent=2)+'\n')
try:
 f=factory.installed.InstalledFixture(root,D);n=f.owner
 bound=SimpleNamespace(owner=n,value=word(n.context,40));v=inv.Values(inv.Engine(bound))
 sidecar=word(n.context,1152);public=managed.PrivatePublic.__new__(managed.PrivatePublic)
 public.value=v;public.calls=0;public.factories=[];public.futures=[]
 public.ctx=(C.c_char*256).from_address(sidecar+1280);public.image=SimpleNamespace(entry=n.lib.hia_background_optimizer_future_public)
 public.image.entry.argtypes=[C.c_void_p,C.c_uint64]*3;public.image.entry.restype=C.c_uint32
 assert word(public.ctx,72)==word(n.context,40)and word(public.ctx,112)==C.addressof(n.context)+512 and word(public.ctx,120)==256
 assert word(public.ctx,88)==C.cast(public.image.entry,C.c_void_p).value
 holder=SimpleNamespace(provider_ctx=(C.c_char*512).from_address(word(n.context,744)),provider=SimpleNamespace(entry=inv.ENTRY(word(n.context,736))))
 base=word(v.raw(47),48);image=Image(product)
 def obs(op,values=(),handle=(0,0,0),when=2,timeout=(0,0,0),index=0,want=0):
  raw=bytearray(128);raw[:8]=b'HIABFO03';struct.pack_into('<Q',raw,8,op)
  if op<2:
   struct.pack_into('<QQ3Q',raw,16,len(values),when,*timeout)
   for value in values:raw+=struct.pack('<3Q',*value)
  else:struct.pack_into('<4Q',raw,16,*handle,index)
  src=C.create_string_buffer(bytes(raw),len(raw));out=C.create_string_buffer(b'\xa5'*(131072+32),131072+32)
  started=time.monotonic();rc=image.entry(src,len(raw),out,131072,public.ctx,256);elapsed=time.monotonic()-started;r=out.raw[:131072]
  row=dict(op=op,rc=rc,head=[word(r,p)for p in range(0,160,8)],elapsed=elapsed)
  report['calls'].append(row);(D/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('ACTUAL_OBSERVER_CALL',json.dumps(row),flush=True)
  assert src.raw==bytes(raw)and out.raw[131072:]==b'\xa5'*32
  assert rc==0 and r[:8]==b'HIABFOR2'and word(r,8)==want,(rc,r[:256].hex())
  assert all(word(r,p)<=1 for p in(104,112,120,128,136,144,152))
  return r,elapsed
 def resource(fac):
  r=managed.Fixture.create_native(holder,fac);cap=v.keep(r);weak=triple(v.raw(80,a=cap));return cap,weak
 def acquire(cap):
  r=managed.Fixture.acquire_native(holder,cap);return v.keep(r),(triple(r,48),triple(r,72))
 def close(handle):
  r,_=obs(4,handle=handle);assert word(r,104)==word(r,112)==1 and word(r,120)==word(r,128)==word(r,144)==0
 def release_fac(fac):
  r=public.typed(27,*fac);assert (word(r,96),word(r,104),word(r,112))==(1,1,0),r[:192].hex();public.factories.remove(fac)

 import threading,errno
 from tools.qualify_hia_native_callable_code_owner import deny_native
 from tools import generate_hia_background_optimizer_future_managed_observers_packer as pack
 def complete(cap,number):
  strong,pair=acquire(cap);x=v.scalar(number);public.call(22,*pair,value=x,kind=1);v.drop(x);v.drop(strong)
 def checkpoint(name,**kw):
  assert word(v.raw(47),48)==base and word(public.ctx,48)==0,(name,word(v.raw(47),48),base,word(public.ctx,48))
  report['cases'].append(dict(case=name,passed=True,**kw))
 fac=public.factory();cap,weak=resource(fac);strong,pair=acquire(cap)
 rr=public.call(7,*pair);assert word(rr,96)==1 and word(public.call(15,*pair),96)==1;v.drop(strong)
 rr,_=obs(0,[cap],when=2);assert(word(rr,48),word(rr,56))==(1,0);close(triple(rr))
 rr,_=obs(1,[cap],when=0);handle=triple(rr);rr,_=obs(2,handle=handle);out=v.keep(rr);assert v.same(out,cap);v.drop(out)
 rr,_=obs(2,handle=handle);assert word(rr,16)==4
 v.drop(cap);release_fac(fac);checkpoint('actual-cancelled-future-belongs-to-done-and-yields')
 fac=public.factory();cap,weak=resource(fac);strong,pair=acquire(cap)
 assert word(public.call(24,*pair),96)==1 and word(public.call(16,*pair),96)==1
 assert word(public.call(7,*pair),96)==0 and word(public.call(15,*pair),96)==0
 v.drop(strong);complete(cap,77)
 rr,_=obs(0,[cap]);assert(word(rr,48),word(rr,56))==(1,0);close(triple(rr))
 v.drop(cap);release_fac(fac);checkpoint('running-cancel-refusal-preserves-eventual-publication')
 fac=public.factory();cap,weak=resource(fac);rr,_=obs(1,[cap],when=0);handle=triple(rr);result=[];failure=[]
 def blocked_next():
  try:result.append(obs(2,handle=handle))
  except BaseException as exc:failure.append(repr(exc))
 thread=threading.Thread(target=blocked_next,daemon=True);thread.start()
 until=time.monotonic()+5
 while word((C.c_char*256).from_address(handle[0]),152)!=1 and time.monotonic()<until:time.sleep(0.0001)
 assert word((C.c_char*256).from_address(handle[0]),152)==1
 rr,_=obs(4,handle=handle,want=1);assert word(rr,16)==102 and word(rr,112)==0
 complete(cap,88);thread.join(5);assert not thread.is_alive()and not failure,(failure,thread.is_alive())
 rr,_=result.pop();out=v.keep(rr);assert v.same(out,cap);v.drop(out)
 rr,_=obs(2,handle=handle);assert word(rr,16)==4
 v.drop(cap);release_fac(fac);checkpoint('concurrent-close-refuses-active-next-without-consuming-node')
 before=bytes(public.ctx)
 controls=[]
 for magic,op,at,value,length in [(b'HIABFO01',0,0,0,128),(b'HIABFO02',0,0,0,128),(b'HIABFO03',5,0,0,128),(b'HIABFO03',0,56,1,128),(b'HIABFO03',1,24,1,128),(b'HIABFO03',0,16,1,128),(b'HIABFO04',0,0,0,128),(b'HIABFO03',4,40,1,128)]:
  raw=bytearray(length);raw[:8]=magic;struct.pack_into('<Q',raw,8,op)
  if at:struct.pack_into('<Q',raw,at,value)
  src=C.create_string_buffer(bytes(raw),len(raw));out=C.create_string_buffer(b'\xa5'*131104,131104)
  rc=image.entry(src,len(raw),out,131072,public.ctx,256)
  assert rc==0xfffffffd and src.raw==bytes(raw)and out.raw[:128]==b'\xa5'*128 and out.raw[131072:]==b'\xa5'*32 and bytes(public.ctx)==before
  controls.append(dict(magic=magic.decode(),op=op,at=at,value=value,rc=rc))
 checkpoint('new-domain-grammar-preserves-retained-domain-and-context',controls=controls)
 addr=C.cast(image.entry,C.c_void_p).value;actual=bytearray(C.string_at(addr,len(pack.PREFIX)))
 for at in (pack.MAIN_HOLE,pack.MATH_HOLE):actual[at:at+4]=bytes(4)
 assert bytes(actual)==pack.PREFIX
 sites=[i+2 for i in range(len(pack.PREFIX)-1)if pack.PREFIX[i:i+2]==b'\x0f\x05']
 assert len(sites)==3,sites
 results=[];errors=[]
 def denied_allocate():
  try:
   deny_native(addr+sites[1],9,errno.ENOMEM)
   rr,_=obs(0,want=3);assert word(rr,16)==103 and triple(rr)==(0,0,0) and word(rr,120)==0
   results.append('actual mmap ENOMEM admitted no node or PIN')
  except BaseException as e:errors.append(repr(e))
 thread=threading.Thread(target=denied_allocate,daemon=True);thread.start();thread.join(5)
 assert not thread.is_alive()and not errors,(errors,thread.is_alive())
 checkpoint('actual-mmap-ENOMEM-no-native-custody-leak',evidence=results)
 fac=public.factory();cap,weak=resource(fac);complete(cap,99)
 rr,_=obs(0,[cap]);handle=triple(rr);results=[];errors=[]
 def denied_close():
  try:
   deny_native(addr+sites[2],11,errno.EIO)
   rr,_=obs(4,handle=handle,want=1)
   assert word(rr,104)==1 and word(rr,112)==0 and word(rr,120)==1 and word(rr,144)==0 and triple(rr)==handle
   results.append(dict(receipt=[word(rr,p)for p in range(0,160,8)]))
  except BaseException as e:errors.append(repr(e))
 thread=threading.Thread(target=denied_close,daemon=True);thread.start();thread.join(5)
 assert not thread.is_alive()and not errors,(errors,thread.is_alive())
 assert word(public.ctx,48)==handle[0]
 rr,_=obs(4,handle=handle);assert word(rr,104)==1 and word(rr,112)==1 and word(rr,120)==0
 v.drop(cap);release_fac(fac);checkpoint('actual-munmap-EIO-keeps-record-then-native-close-retries',evidence=results)
 f.finish();report['passed']=True
except BaseException as e:
 import traceback
 report['error']=repr(e);report['traceback']=traceback.format_exc();raise
finally:(D/'report.json').write_text(json.dumps(report,indent=2)+'\n')
signal.alarm(0);print('ACTUAL_MANAGED_OBSERVER_CANCEL_CUSTODY_PASS',len(report['cases']),flush=True)
