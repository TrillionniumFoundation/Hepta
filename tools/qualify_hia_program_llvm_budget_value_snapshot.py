"""Actual atomic dictionary snapshot under concurrent public mutation."""
from pathlib import Path
import argparse,ctypes as C,errno,json,os,platform,queue,select,signal,threading,time,traceback
from tools.qualify_hia_program_llvm_budget_values import Fixture,DEFAULT,word,pin,module,verify_program,original,sweep
from tools.qualify_hia_native_callable_code_owner import listener
from tools.qualify_hia_result_value_cleanup import Notification,Response,LIBC
from tools.qualify_hia_result_value_invocation_custody import ip_at
from tools import generate_hia_result_value_platform_packer as values_pack

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--owner',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 assert platform.python_version()=='3.14.4';signal.alarm(300);a.output.mkdir()
 before=set(os.listdir('/proc/self/fd'));fix=Fixture(a.build,a.owner);v=fix.values;checked=verify_program(module(2,2,False))
 report=dict(schema='hia.program-llvm.budget-values.atomic-snapshot.v1',passed=False,product=fix.native.pin,groups=[],whole_public_llvm_qualified=False)
 def save():(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 notices=[];ready=queue.Queue();result=queue.Queue();mutated=False
 try:
  limits=fix.make(DEFAULT);key=v.scalar('max_vm_ticks');zero=v.scalar(0)
  ip=ip_at(fix.bound.value,values_pack)
  def execute():
   try:
    ready.put(listener(ip,[39]))
    result.put(fix.run(checked,limits))
   except BaseException as exc:
    ready.put(exc);result.put(exc)
  worker=threading.Thread(target=execute);worker.start()
  fd=ready.get(timeout=30)
  if isinstance(fd,BaseException):raise fd
  try:
   deadline=time.monotonic()+120
   while worker.is_alive():
    assert time.monotonic()<deadline,'real snapshot notification timeout'
    if not select.select([fd],[],[],0.2)[0]:continue
    notice=Notification()
    if LIBC.ioctl(fd,0xc0502100,C.byref(notice))<0:
     if C.get_errno()in(errno.EINTR,errno.ENOENT):continue
     raise OSError(C.get_errno(),'SECCOMP_IOCTL_NOTIF_RECV')
    assert notice.data.ip==ip and notice.data.nr==39
    index=len(notices)
    row=dict(index=index,tid=notice.pid,ip=notice.data.ip,number=notice.data.nr,phase=word(fix.out,256),snapshot_count=word(fix.out,376-8))
    if index==3:
     # The native 91/type/single23 calls have already completed. The
     # native literal construction is paused before acquiring Value mutex.
     assert word(fix.out,256)==23 and word(fix.out,368)==4
     snapshot=[tuple(word(fix.out,1024+(6+i)*32+j*8)for j in range(3))for i in range(4)]
     assert all(all(cap)for cap in snapshot)
     mutation=v.raw(10,a=limits,b=key,c=zero)
     assert word(mutation,8)==0
     assert v.python_value(limits)['max_vm_ticks']==0
     row.update(actual_snapshot_caps=snapshot,original_dictionary_after=v.python_value(limits))
     mutated=True
    notices.append(row);(a.output/'notifications.json').write_text(json.dumps(notices,indent=2)+'\n')
    reply=Response(notice.id,0,0,1)
    assert LIBC.ioctl(fd,0xc0182101,C.byref(reply))==0,C.get_errno()
   worker.join(1)
  finally:os.close(fd);worker.join(10)
  assert not worker.is_alive()and mutated
  response=result.get_nowait()
  if isinstance(response,BaseException):raise response
  head,value=response
  (a.output/'reply.bin').write_bytes(head)
  assert word(head,8)==0 and word(head,16)==1 and word(head,96)==word(head,120)==1,head.hex()
  actual=v.python_value(value);expected=original.qualify_bounded_resources(checked,limits=DEFAULT)
  assert actual==expected,(actual,expected)
  try:original.qualify_bounded_resources(checked,limits={**DEFAULT,'max_vm_ticks':0})
  except original.HIAStaticBudgetRejected:pass
  else:raise AssertionError('mutated policy must be rejected by original oracle')
  assert word(fix.bound.owner.context,72)==fix.baseline
  for cap in(value,limits,key,zero):v.drop(cap)
  report['groups'].append(dict(case='single-native-snapshot-keeps-original-strong-values-through-concurrent-real-dictset',passed=True,notifications=len(notices),report_sha256=actual['sha256']))
  sweep(v,fix.bound);fix.close();fix=None
  assert set(os.listdir('/proc/self/fd'))==before
  report['passed']=True;save()
 except BaseException as exc:
  report.update(error=repr(exc),traceback=traceback.format_exc());save()
  if fix is not None:(a.output/'failed-state.bin').write_bytes(bytes(fix.out[:65536]))
  raise
 print('NATIVE_VALUE_BUDGET_SNAPSHOT_PASS',len(report['groups']),flush=True)
if __name__=='__main__':main()
