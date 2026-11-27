"""Actual public Runtime Value -> public Lease Value producer checks."""
from pathlib import Path
import argparse,ctypes as C,hashlib,json,os,struct,traceback
from tools import qualify_hia_generation_runtime_public_factory as factory
q=factory.q
OUT=(96<<20)+32768
ZERO=(0,0,0)
def word(buf,at):
    return C.c_uint64.from_buffer(buf,at).value
def call(owner,entry,op,payload=b'',new=True):
    raw=struct.pack('<8Q',int.from_bytes(b'HIAGLOQ2' if new else b'HIAGLOQ1','little'),op,len(payload),0,0,0,0,0)+payload
    source=C.create_string_buffer(raw)
    output=C.create_string_buffer(OUT)
    rc=int(entry(source,len(raw),output,OUT,owner.context,len(owner.context)))
    row={k:word(output,v)for k,v in dict(status=8,kind=16,child_rc=40,state=48,active=56,cleanup_count=64,cleanup_status=72).items()}
    row.update(rc=rc,header=C.string_at(output,192).hex(),child=C.string_at(C.addressof(output)+16384,192).hex())
    child=C.string_at(C.addressof(output)+16384,8192)
    assert source.raw==raw+b'\0'
    assert rc==0 and C.string_at(output,8)==b'HIAGLOR1',row
    if new:
        assert C.string_at(C.addressof(output)+128,8)==b'HIAGLMR1',row
        row.update(known=word(output,136),pending=word(output,144),delivered=word(output,152),disposition=word(output,160),stage=word(output,168))
    return row,child
def acquire(owner,entry,runtime):
    return call(owner,entry,9,b'HIAGLAQ1'+struct.pack('<3Q',*runtime))
def info(owner,entry,lease):
    return call(owner,entry,8,b'HIAGLIQ1'+struct.pack('<3Q',*lease),False)
def normal(path,out):
    out.mkdir(parents=True,exist_ok=False)
    f=factory.installed.InstalledFixture(path,out)
    v=factory.Values(q.ValueTransport(f.owner))
    report=dict(passed=False,calls=[],actual_public_Runtime=True,actual_public_Lease_Value=False,private_carrier_or_capture_not_used_by_producer=True)
    entry=f.entry('hia_generation_lease_owner')
    def save():(out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    initial=q.get(v.raw(47),48)
    try:
        base=v.scalar(factory.directory.current_core());directory=v.scalar(str(f.parent))
        rc,r,raw=factory.construct(f,[base,directory])
        report['calls'].append(dict(operation='construct-Runtime',rc=rc,**r));save()
        assert rc==0 and r['status']==0 and r['disposition']==1 and r['delivered']==1 and r['retired']==1,r
        runtime=v.keep(raw);f.guard(1)
        row,child=acquire(f.owner,entry,runtime);report['calls'].append(dict(operation='public-lease',**row));save()
        assert row['status']==row['cleanup_count']==row['cleanup_status']==row['pending']==0,row
        assert row['known']==row['delivered']==row['disposition']==1 and row['kind']==4,row
        assert child[:8]==b'HIABVR01' and struct.unpack_from('<Q',child,8)[0]==0 and struct.unpack_from('<Q',child,16)[0]==8,child[:128].hex()
        lease=v.keep(child)
        cls=v.keep(v.raw(36,a=lease));expected=v.builtin(31);assert v.same(cls,expected)
        parts=v.parts(lease);assert v.same(parts[0],runtime)
        for cap in parts:v.drop(cap)
        v.drop(cls);v.drop(expected)
        row,child=info(f.owner,entry,lease);report['calls'].append(dict(operation='public-info',**row));save()
        assert row['status']==0 and row['kind']==4,row
        first=v.keep(child)
        v.drop(runtime);f.guard(1)
        row,child=info(f.owner,entry,lease);report['calls'].append(dict(operation='info-after-Runtime-drop',**row));save()
        assert row['status']==0
        second=v.keep(child);assert v.same(first,second)
        v.drop(first);v.drop(second);v.drop(lease)
        v.raw(47);f.guard(0)
        row,child=call(f.owner,entry,10);report['calls'].append(dict(operation='empty-native-retry',**row));save()
        assert row['status']==row['pending']==row['stage']==0 and row['known']==1,row
        while v.held:v.drop(next(iter(v.held)))
        final=q.get(v.raw(47),48);assert final==initial,(initial,final)
        report.update(passed=True,actual_public_Lease_Value=True,actual_canonical_class31=True,actual_Runtime_env_identity=True,Info_same_identity_after_Runtime_drop=True,initial_caps=initial,final_caps=final,**f.finish())
        save();return report
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc());save();raise
def shared_setup(path,out):
    out.mkdir(parents=True,exist_ok=False)
    f=factory.installed.InstalledFixture(path,out)
    v=factory.Values(q.ValueTransport(f.owner))
    initial=q.get(v.raw(47),48)
    base=v.scalar(factory.directory.current_core());directory=v.scalar(str(f.parent))
    rc,r,raw=factory.construct(f,[base,directory])
    assert rc==0 and r['status']==0 and r['known']==r['delivered']==r['retired']==1,r
    return f,v,v.keep(raw),initial,(base,directory)

def shared_finish(f,v,initial,report,out):
    while v.held:v.drop(next(iter(v.held)))
    v.raw(47);f.guard(0)
    final=q.get(v.raw(47),48);assert final==initial,(initial,final)
    report.update(passed=True,initial_caps=initial,final_caps=final,**f.finish())
    (out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report

def concurrent(path,out):
    import concurrent.futures,threading
    f,v,runtime,initial,inputs=shared_setup(path,out)
    entry=f.entry('hia_generation_lease_owner');gate=threading.Barrier(8)
    report=dict(passed=False,threads=8,per_thread=4,calls=[])
    def worker(index):
        gate.wait();rows=[]
        for _ in range(4):
            row,child=acquire(f.owner,entry,runtime)
            assert row['status']==row['pending']==row['cleanup_count']==0 and row['known']==row['delivered']==1,row
            rows.append((row,child))
        return rows
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        groups=list(pool.map(worker,range(8)))
    caps=[]
    for group in groups:
        for row,child in group:
            caps.append(v.keep(child));report['calls'].append(row)
    assert len(caps)==len(set(caps))==32
    first,blob=info(f.owner,entry,caps[0]);assert first['status']==0;shared=v.keep(blob)
    v.drop(runtime);f.guard(1)
    last,blob=info(f.owner,entry,caps[-1]);assert last['status']==0;other=v.keep(blob);assert v.same(shared,other)
    report.update(acquired=32,actual_Lease_Value_caps=True,same_generation_info_identity=True,Runtime_external_drop_survived=True)
    return shared_finish(f,v,initial,report,out)

def queued(path,out):
    from tools import qualify_hia_generation_runtime_info_pending as pending
    f,v,runtime,initial,inputs=shared_setup(path,out)
    rc,r,raw=factory.construct(f,list(inputs));assert rc==0 and r['status']==0
    other=v.keep(raw);f.guard(2)
    rc= pending.private(f.owner,78,other)
    assert rc[:8]==b'HIABVR02' and q.get(rc,88)==q.get(rc,96)==1 and q.get(rc,120)==1 and q.get(rc,104)==0
    v.held.remove(other)
    before=q.get(f.owner.context,688);assert before>0
    row,child=acquire(f.owner,f.entry('hia_generation_lease_owner'),runtime)
    assert row['status']==row['pending']==row['cleanup_count']==0 and row['delivered']==1,row
    lease=v.keep(child);after=q.get(f.owner.context,688);assert after==0
    f.guard(1)
    report=dict(passed=False,queue_before=before,queue_after=after,acquire=row,actual_Runtime_finalizer_and_ledger_completed=True)
    return shared_finish(f,v,initial,report,out)

def capture_failure(path,out):
    import errno,mmap,queue,select,threading,time
    from tools import qualify_hia_generation_runtime_info_unlocked_faults as faults
    from tools.qualify_hia_result_value_cleanup import Filter,Program,Notification,Response,LIBC
    f,v,runtime,initial,inputs=shared_setup(path,out)
    raw_value=(path.parent/'hia-generation-lease-values.core.bin').read_bytes()
    observer=faults.SharedConsumer(f.owner,raw_value)
    raw=struct.pack('<8Q',int.from_bytes(b'HIAGLOQ2','little'),9,32,0,0,0,0,0)+b'HIAGLAQ1'+struct.pack('<3Q',*runtime)
    source=C.create_string_buffer(raw);handoff=queue.Queue();result=queue.Queue();notices=[]
    count=q.get(v.raw(47),48);guard=q.get(f.owner.context,72)
    def listener(ip):
        items=(Filter(0x20,0,0,8),Filter(0x15,0,7,ip&0xffffffff),
               Filter(0x20,0,0,12),Filter(0x15,0,5,ip>>32),
               Filter(0x20,0,0,0),Filter(0x15,2,0,318),Filter(0x15,1,0,318),
               Filter(0x06,0,0,0x7fff0000),Filter(0x06,0,0,0x7fc00000),Filter(0x06,0,0,0x7fff0000))
        array=(Filter*len(items))(*items);p=Program(len(items),array)
        if LIBC.prctl(38,1,0,0,0):raise OSError(C.get_errno(),'prctl')
        fd=LIBC.syscall(317,1,8,C.byref(p))
        if fd<0:raise OSError(C.get_errno(),'seccomp')
        return int(fd)
    with mmap.mmap(-1,OUT) as output:
        def worker():
            try:
                fd=listener(observer.syscall_ip);handoff.put(fd)
                rc=f.owner.entry(source,len(raw),q.address(output),OUT,f.owner.context,len(f.owner.context))
                result.put((rc,bytes(output[:192]),bytes(output[16384:24576])))
            except BaseException as error:
                handoff.put(error);result.put(error)
        thread=threading.Thread(target=worker);thread.start();fd=handoff.get(timeout=30)
        if isinstance(fd,BaseException):raise fd
        try:
            deadline=time.monotonic()+120
            while thread.is_alive():
                assert time.monotonic()<deadline,'public Lease failure exceeded 120 seconds'
                ready,_,_=select.select([fd],[],[],0.2)
                if not ready:continue
                notice=Notification()
                if LIBC.ioctl(fd,0xc0502100,C.byref(notice))<0:
                    if C.get_errno()in(errno.EINTR,errno.ENOENT):continue
                    raise OSError(C.get_errno(),'notification receive')
                assert notice.data.ip==observer.syscall_ip and notice.data.nr==318
                phase=q.get(output,256)
                deny=phase==103 and bytes(output[4096:4104])==b'HIABVQ08' and q.get(output,4104)==48
                notices.append(dict(phase=phase,nr=318,errno=errno.EIO if deny else 0,root_mutex=q.get(f.owner.context,64)))
                (out/'notifications.json').write_text(json.dumps(notices,indent=2)+'\n')
                response=Response(notice.id,0,-errno.EIO if deny else 0,0 if deny else 1)
                assert LIBC.ioctl(fd,0xc0182101,C.byref(response))==0,C.get_errno()
            thread.join(1)
        finally:
            os.close(fd);thread.join(10)
        assert not thread.is_alive()
        got=result.get_nowait()
        if isinstance(got,BaseException):raise got
        rc,header,child=got
    assert any(x['errno']==errno.EIO for x in notices),notices
    assert rc==0 and header[:8]==b'HIAGLOR1',(rc,header.hex())
    assert q.get(header,8)!=0 and q.get(header,136)==1 and q.get(header,144)==0 and q.get(header,152)==0,header.hex()
    assert child[:8]==b'HIABVR01' and q.get(child,24)==0 and q.get(child,88)==1 and q.get(child,96)==0,child[:128].hex()
    assert q.get(f.owner.context,1024)==0 and q.get(f.owner.context,72)==guard
    assert q.get(v.raw(47),48)==count,(count,q.get(v.raw(47),48))
    recovered,blob=acquire(f.owner,f.entry('hia_generation_lease_owner'),runtime)
    assert recovered['status']==0 and recovered['delivered']==1,recovered
    lease=v.keep(blob);f.guard(1)
    report=dict(passed=False,notifications=notices,actual_Value_getrandom_EIO_after_native_Lease_acquire=True,
        no_Value_cap_published=True,actual_raw_Lease_compensated=True,no_pending_native_slot=True,
        original_Runtime_and_guard_preserved=True,recovered=recovered,failed_header=header.hex(),failed_child=child[:128].hex())
    return shared_finish(f,v,initial,report,out)

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cases',nargs='+',default=['normal','concurrent','queued','capture-failure']);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False);rows=[]
    cases={'normal':normal,'concurrent':concurrent,'queued':queued,'capture-failure':capture_failure}
    for name in a.cases:
        here=a.output/name
        rows.append(factory.isolated(name,lambda name=name,here=here:cases[name](a.root,here)))
        (a.output/'progress.json').write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
        print('PUBLIC_LEASE_CASE_PASS',name,flush=True)
    result=dict(passed=True,groups=len(rows),cases=rows,actual_public_Lease_acquisition=True,whole_runtime_qualified=False)
    (a.output/'report.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print('PUBLIC_LEASE_ALL_PASS',len(rows),flush=True)
if __name__=='__main__':main()
