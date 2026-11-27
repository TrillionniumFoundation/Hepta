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
 r,_=obs(0);assert word(r,16)==1 and word(r,64)==0;close(triple(r));assert word(public.ctx,48)==0
 report['cases'].append(dict(case='empty-native-wait-owned-close',passed=True))
 fac=public.factory();cap,weak=resource(fac);strong,borrowed=acquire(cap);value=v.scalar(31)
 public.call(22,*borrowed,value=value,kind=1);v.drop(value);v.drop(strong)
 r,_=obs(0,[cap,cap]);assert(word(r,48),word(r,56),word(r,64))==(1,0,1);handle=triple(r)
 v.drop(cap)
 item,_=obs(3,handle=handle,index=0);outgoing=v.keep(item);assert word(item,16)==3
 revived=v.keep(v.raw(80,a=weak,arg0=1));assert v.same(outgoing,revived);v.drop(revived)
 strong,borrowed=acquire(outgoing);got=v.keep(public.call(10,*borrowed),72);assert v.python_value(got)==31
 v.drop(got);v.drop(strong);v.drop(outgoing);close(handle);v.raw(80,a=weak,arg0=1,want=3);release_fac(fac)
 assert word(v.raw(47),48)==base and word(public.ctx,48)==0
 report['cases'].append(dict(case='canonical-identity-dedup-outgoing-pin-and-lastdrop',passed=True))
 fac=public.factory();first,w1=resource(fac);second,w2=resource(fac)
 strong,borrowed=acquire(first);none=v.scalar(None);public.call(23,*borrowed,value=none,kind=1);v.drop(none);v.drop(strong)
 timeout=v.scalar(0.03);r,elapsed=obs(0,[first,second],when=1,timeout=timeout)
 assert (word(r,48),word(r,56),word(r,64))==(1,1,2)and elapsed>=0.02,(r[:160].hex(),elapsed)
 close(triple(r));v.drop(timeout);v.drop(first);v.drop(second);release_fac(fac)
 assert word(v.raw(47),48)==base and word(public.ctx,48)==0
 report['cases'].append(dict(case='FIRST_EXCEPTION-real-is-not-None-finite-deadline',passed=True,elapsed=elapsed))

 def complete(cap,number):
  strong,pair=acquire(cap);x=v.scalar(number);public.call(22,*pair,value=x,kind=1);v.drop(x);v.drop(strong)
 def checkpoint(name,**kw):
  assert word(v.raw(47),48)==base and word(public.ctx,48)==0,(name,word(v.raw(47),48),base,word(public.ctx,48))
  report['cases'].append(dict(case=name,passed=True,**kw))
 r,_=obs(1,when=0);empty=triple(r);assert word(r,16)==2
 r,_=obs(2,handle=empty);assert word(r,16)==4 and word(r,112)==1
 r,_=obs(2,handle=empty,want=1);assert word(r,16)==102
 checkpoint('empty-as-completed-exhaustion-is-owned-and-stale')
 fac=public.factory();a,wa=resource(fac);b,wb=resource(fac);c,wc=resource(fac)
 complete(a,11);complete(b,12)
 r,_=obs(1,[a,b,a,c],when=0);handle=triple(r);assert(word(r,48),word(r,56),word(r,64))==(2,1,3)
 out=[]
 for expected in [a,b]:
  rr,_=obs(2,handle=handle);item=v.keep(rr);out.append(item);assert word(rr,16)==3 and v.same(item,expected)
 complete(c,13)
 rr,_=obs(2,handle=handle);item=v.keep(rr);out.append(item);assert v.same(item,c)
 rr,_=obs(2,handle=handle);assert word(rr,16)==4 and word(rr,112)==1
 for cap in out+[a,b,c]:v.drop(cap)
 for weak in [wa,wb,wc]:v.raw(80,a=weak,arg0=1,want=3)
 release_fac(fac);checkpoint('as-completed-initial-set-dedup-and-later-notification')
 fac=public.factory();cap,weak=resource(fac);t=v.scalar(0.02)
 r,_=obs(1,[cap],when=0,timeout=t);handle=triple(r);v.drop(t)
 r,elapsed=obs(2,handle=handle,want=1);assert word(r,16)==101 and word(r,96)==1 and elapsed>=0.01,(r[:160].hex(),elapsed)
 assert word(r,112)==1 and word(public.ctx,48)==0
 v.drop(cap);v.raw(80,a=weak,arg0=1,want=3);release_fac(fac);checkpoint('as-completed-finite-deadline-retires-pending-pin',elapsed=elapsed)
 fac=public.factory();a,wa=resource(fac);b,wb=resource(fac)
 cls=v.builtin(24);message=v.scalar('actual ValueError');args=v.tuple([message]);error=v.exception(cls,args)
 strong,pair=acquire(a);public.call(23,*pair,value=error,kind=1);v.drop(strong)
 for cap in [error,args,message,cls]:v.drop(cap)
 r,elapsed=obs(0,[a,b],when=1);assert(word(r,48),word(r,56),word(r,64))==(1,1,2)
 close(triple(r));v.drop(a);v.drop(b);release_fac(fac);checkpoint('FIRST_EXCEPTION-real-ValueError-kind8-is-not-None',elapsed=elapsed)
 import threading
 fac=public.factory();cap,weak=resource(fac);result=[];failure=[]
 def waiting_thread():
  try:result.append(obs(0,[cap],when=0))
  except BaseException as exc:failure.append(repr(exc))
 thread=threading.Thread(target=waiting_thread,daemon=True);thread.start()
 until=time.monotonic()+5
 node=0
 while time.monotonic()<until:
  node=word(public.ctx,48)
  if node and word((C.c_char*256).from_address(node),96)==1:break
  time.sleep(0.0001)
 assert node and word((C.c_char*256).from_address(node),96)==1
 complete(cap,44);thread.join(5);assert not thread.is_alive()and not failure,(failure,thread.is_alive())
 r,elapsed=result.pop();assert(word(r,48),word(r,56))==(1,0)
 close(triple(r));v.drop(cap);release_fac(fac);checkpoint('blocking-wait-real-native-notification',elapsed=elapsed)
 fac=public.factory();cap,weak=resource(fac);r,_=obs(1,[cap],when=0);handle=triple(r)
 result=[];failure=[]
 def next_thread():
  try:result.append(obs(2,handle=handle))
  except BaseException as exc:failure.append(repr(exc))
 thread=threading.Thread(target=next_thread,daemon=True);thread.start()
 until=time.monotonic()+5
 while word((C.c_char*256).from_address(handle[0]),152)!=1 and time.monotonic()<until:time.sleep(0.0001)
 assert word((C.c_char*256).from_address(handle[0]),152)==1
 complete(cap,55);thread.join(5);assert not thread.is_alive()and not failure,(failure,thread.is_alive())
 r,elapsed=result.pop();item=v.keep(r);assert word(r,16)==3 and v.same(item,cap);v.drop(item)
 r,_=obs(2,handle=handle);assert word(r,16)==4
 v.drop(cap);release_fac(fac);checkpoint('as-completed-blocking-next-native-notification',elapsed=elapsed)

 f.finish();report['passed']=True
except BaseException as e:
 import traceback
 report['error']=repr(e);report['traceback']=traceback.format_exc();raise
finally:(D/'report.json').write_text(json.dumps(report,indent=2)+'\n')
signal.alarm(0);print('ACTUAL_MANAGED_OBSERVER_EXTENDED_PASS',len(report['cases']),flush=True)
