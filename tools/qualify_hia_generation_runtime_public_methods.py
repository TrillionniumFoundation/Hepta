"""Actual public Lease Value methods against the installed native owner."""
from pathlib import Path
import argparse,ctypes as C,json,mmap,struct,traceback,threading
from concurrent import futures
from tools import qualify_hia_generation_runtime_public_lease as lease
q=lease.q
OUT=lease.OUT

def method(owner,entry,op,cap,function=None,arguments=None):
    if op==11:
        body=b'HIAGLCQ1'+struct.pack('<9Q',*cap,*function,*arguments)
    else:
        body=b'HIAGLLQ1'+struct.pack('<3Q',*cap)
    frame=struct.pack('<8Q',int.from_bytes(b'HIAGLOQ2','little'),op,len(body),0,0,0,0,0)+body
    source=C.create_string_buffer(frame)
    with mmap.mmap(-1,OUT)as output:
        rc=entry(source,len(frame),q.address(output),OUT,owner.context,len(owner.context))
        header=bytes(output[:704]);child=bytes(output[16384:32768])
    assert rc==0 and header[:8]==b'HIAGLOR1',(rc,header[:192].hex())
    assert header[128:136]==b'HIAGLMR1',header[:192].hex()
    row={key:q.get(header,at)for key,at in {'status':8,'kind':16,'child_rc':24,'state':32,'active':48,'cleanup_count':64,'cleanup_status':72,'known':136,'pending':144,'delivered':152,'disposition':160,'stage':168,'owned_cleanup_count':176,'owned_cleanup_offset':184}.items()}
    row['operation']=op;row['cleanup']=[]
    for i in range(row['owned_cleanup_count']):
        at=192+64*i
        row['cleanup'].append(dict(cap=list(struct.unpack_from('<3Q',header,at)),known=q.get(header,at+24),consumed=q.get(header,at+32),pending=q.get(header,at+40),mapping=q.get(header,at+48),queue=q.get(header,at+56)))
    return row,child

def delivered(v,row,raw,disposition=1):
    cap=v.keep(raw)if raw[:8]==b'HIABVR01'and q.get(raw,24)!=0 else None
    assert row['status']==row['pending']==row['cleanup_status']==row['cleanup_count']==row['owned_cleanup_count']==0,row
    assert row['known']==row['delivered']==1 and row['disposition']==disposition,row
    assert row['kind']==4 and cap is not None,row
    return cap

def exception(v,cap,message):
    cls=v.keep(v.raw(36,a=cap));expected=v.builtin(41)
    assert v.same(cls,expected)
    ns,args,name=v.parts(cap)
    assert v.python_value(args)==('E_HIA_MULTIVERSION: '+message,),v.python_value(args)
    assert v.python(name)=='MultiversionRejected',v.python(name)
    for item in (cls,expected,ns,args,name):v.drop(item)

def normal(path,out):
    f,v,runtime,initial,inputs=lease.shared_setup(path,out);entry=f.entry('hia_generation_lease_owner')
    report=dict(passed=False,calls=[])
    def save():(out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    try:
        row,raw=lease.acquire(f.owner,entry,runtime);assert row['status']==row['cleanup_count']==row['cleanup_status']==row['pending']==0 and row['known']==row['delivered']==row['disposition']==1,row;item=v.keep(raw)
        fn=v.scalar('calculate');arguments=v.lst([v.scalar(37)])
        for number in (0,37,(1<<64)-1):
            args=v.lst([v.scalar(number)])
            row,raw=method(f.owner,entry,11,item,fn,args);report['calls'].append(row);save()
            result=delivered(v,row,raw);assert v.python_value(result)==number
            v.drop(result)
        row,raw=method(f.owner,entry,13,item);report['calls'].append(row);save()
        entered=delivered(v,row,raw);assert v.same(item,entered);v.drop(entered)
        before,raw=lease.info(f.owner,entry,item);assert before['status']==0;first=v.keep(raw)
        v.drop(runtime);f.guard(1)
        for _ in range(2):
            row,raw=method(f.owner,entry,12,item);report['calls'].append(row);save()
            result=delivered(v,row,raw);assert v.python_value(result)is None;v.drop(result)
        after,raw=lease.info(f.owner,entry,item);assert after['status']==0;second=v.keep(raw)
        assert v.same(first,second)
        for op in (11,13):
            row,raw=method(f.owner,entry,op,item,fn,arguments);report['calls'].append(row);save()
            result=delivered(v,row,raw,2);exception(v,result,'generation lease is closed');v.drop(result)
        report.update(actual_Value_return=True,actual_canonical_exception=True,enter_same_identity=True,close_idempotent=True,Info_identity_after_close=True)
        return lease.shared_finish(f,v,initial,report,out)
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc());save();raise

def errors(path,out):
    f,v,runtime,initial,inputs=lease.shared_setup(path,out);entry=f.entry('hia_generation_lease_owner')
    row,raw=lease.acquire(f.owner,entry,runtime);assert row['status']==row['cleanup_count']==row['cleanup_status']==row['pending']==0 and row['known']==row['delivered']==row['disposition']==1,row;item=v.keep(raw)
    fn=v.scalar('calculate');missing=v.scalar('missing');invalid=v.scalar(None)
    report=dict(passed=False,calls=[])
    cases=[(missing,invalid,'unknown function in this generation'),
           (v.scalar(None),v.lst([]),'unknown function in this generation'),
           (fn,invalid,'native arguments must be an exact scalar list or tuple'),
           (fn,v.lst([]),'native arguments differ from the exact scalar ABI'),
           (fn,v.lst([v.scalar(True)]),'native arguments differ from the exact scalar ABI'),
           (fn,v.lst([v.scalar(-1)]),'native arguments differ from the exact scalar ABI'),
           (fn,v.lst([v.scalar(1<<64)]),'native arguments differ from the exact scalar ABI'),
           (fn,v.lst([v.scalar(1),v.scalar(2)]),'native arguments differ from the exact scalar ABI')]
    for fc,ac,msg in cases:
        row,raw=method(f.owner,entry,11,item,fc,ac);report['calls'].append(row)
        (out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        cap=delivered(v,row,raw,2);exception(v,cap,msg);v.drop(cap)
    row,raw=method(f.owner,entry,12,item);cap=delivered(v,row,raw);v.drop(cap)
    row,raw=method(f.owner,entry,11,item,missing,invalid);cap=delivered(v,row,raw,2)
    exception(v,cap,'generation lease is closed');v.drop(cap)
    report.update(original_error_precedence=True,real_class41_and_args=True,closed_before_function_and_arguments=True)
    return lease.shared_finish(f,v,initial,report,out)

def concurrent(path,out):
    f,v,runtime,initial,inputs=lease.shared_setup(path,out);entry=f.entry('hia_generation_lease_owner')
    row,raw=lease.acquire(f.owner,entry,runtime);assert row['status']==row['cleanup_count']==row['cleanup_status']==row['pending']==0 and row['known']==row['delivered']==row['disposition']==1,row;item=v.keep(raw)
    fn=v.scalar('calculate');args=v.lst([v.scalar(37)]);gate=threading.Barrier(8)
    def worker(index):
        gate.wait()
        return [method(f.owner,entry,11,item,fn,args)for _ in range(8)]
    with futures.ThreadPoolExecutor(max_workers=8)as pool:groups=list(pool.map(worker,range(8)))
    rows=[]
    for group in groups:
        for row,raw in group:
            cap=delivered(v,row,raw);assert v.python_value(cap)==37;v.drop(cap);rows.append(row)
    report=dict(passed=False,threads=8,per_thread=8,calls=rows,same_Lease_actual_native_calls=True)
    return lease.shared_finish(f,v,initial,report,out)

def queued(path,out):
    from tools import qualify_hia_generation_runtime_info_pending as pending
    f,v,runtime,initial,inputs=lease.shared_setup(path,out);entry=f.entry('hia_generation_lease_owner')
    row,raw=lease.acquire(f.owner,entry,runtime);assert row['status']==row['cleanup_count']==row['cleanup_status']==row['pending']==0 and row['known']==row['delivered']==row['disposition']==1,row;item=v.keep(raw)
    fn=v.scalar('calculate');args=v.lst([v.scalar(37)])
    rc,rcpt,raw=lease.factory.construct(f,list(inputs));assert rc==0 and rcpt['status']==0
    other=v.keep(raw);f.guard(2)
    retired=pending.private(f.owner,78,other)
    assert retired[:8]==b'HIABVR02'and q.get(retired,88)==q.get(retired,96)==1 and q.get(retired,120)==1
    v.held.remove(other);before=q.get(f.owner.context,688);assert before>0
    row,raw=method(f.owner,entry,11,item,fn,args);result=delivered(v,row,raw)
    assert v.python_value(result)==37
    after=q.get(f.owner.context,688);assert after==0;f.guard(1)
    report=dict(passed=False,call=row,queue_before=before,queue_after=after,actual_foreign_Runtime_retired_outside_root_mutex=True)
    return lease.shared_finish(f,v,initial,report,out)

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cases',nargs='+',default=['normal','errors','concurrent','queued']);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False);rows=[]
    cases={'normal':normal,'errors':errors,'concurrent':concurrent,'queued':queued}
    for name in a.cases:
        rows.append(lease.factory.isolated(name,lambda name=name:cases[name](a.root,a.output/name)))
        (a.output/'progress.json').write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
        print('PUBLIC_LEASE_METHODS_PASS',name,flush=True)
    report=dict(passed=True,groups=len(rows),cases=rows,actual_public_Lease_methods=True,immediate_generation_cache_retirement_qualified=False,whole_runtime_qualified=False)
    (a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('PUBLIC_LEASE_METHODS_ALL_PASS',len(rows),flush=True)
if __name__=='__main__':main()
