"""Actual native allocation and retirement failures in the public build composer."""
from pathlib import Path
import argparse,ctypes as C,errno,hashlib,json,os,signal,struct,time,traceback
from tools.qualify_hia_program_llvm_public_build import BuildFixture,DEFAULT
from tools.qualify_hia_program_llvm_public_support import wire,call,native,q,WORK,GUARD,ZERO,pin
from tools.qualify_hia_native_callable_code_owner import deny_native
from tools import qualify_hia_generation_lease_owner_bound as faults
from tools import generate_hia_program_llvm_public_final_packer as packed
from tools.hia_program_llvm_public_original_fixtures import small
from tools.qualify_hia_program_llvm_budget_graph import module
from hepta.hia_program import verify_program

BASE=522190848
def symbols(path):
    b=path.read_bytes();at=struct.unpack_from('<Q',b,40)[0]
    rows=[struct.unpack_from('<IIQQQQIIQQ',b,at+64*i)for i in range(struct.unpack_from('<H',b,60)[0])]
    nr=rows[struct.unpack_from('<H',b,62)[0]];names=b[nr[4]:nr[4]+nr[5]]
    z=lambda raw,i:raw[i:raw.index(b'\0',i)].decode()
    sy=next(r for r in rows if z(names,r[0])=='.symtab');sr=rows[sy[6]];strings=b[sr[4]:sr[4]+sr[5]]
    return {z(strings,x[0]):x[4]for x in [struct.unpack_from('<IBBHQQ',b,p)for p in range(sy[4],sy[4]+sy[5],24)]}
def mapped(ptr):
    for line in Path('/proc/self/maps').read_text().splitlines():
        a,b=(int(x,16)for x in line.split()[0].split('-'))
        if a<=ptr<b:return True
    return False
def main():
    ap=argparse.ArgumentParser()
    for key in ('root-build','public-build','bridge-object','output'):ap.add_argument('--'+key,type=Path,required=True)
    a=ap.parse_args();signal.alarm(300);a.output.mkdir()
    f=BuildFixture(a.root_build,a.public_build);v=f.v;rows=[]
    report=dict(schema='hia.program-llvm.public-build.real-kernel-faults.v1',passed=False,groups=rows,public=pin(f.path.read_bytes()),whole_public_llvm_qualified=False)
    save=lambda:(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True,default=repr)+'\n')
    started=time.monotonic()
    entry=native(f.lib,'hia_program_llvm_public_build')
    off=symbols(a.bridge_object)['.Pb_syscall'];at=packed.BRIDGE.index(b'\x0f\x05',off,off+100)
    base=C.cast(f.entry,C.c_void_p).value
    assert C.string_at(base+off,at+2-off)==packed.BRIDGE[off:at+2]
    ip=base+at+2;report['actual_syscall_relative_ip']=at+2
    def invoke(w,out,req):
        rc=call(entry,req,out,w,WORK);data=out.raw[:192]
        row={key:q.get(data,idx)for key,idx in dict(status=8,disposition=48,pending=80,known=88,delivered=96,local_pending=104,detail=112,retired=120,queue=128,unknown=136,guard=144).items()}
        row['rc']=rc
        assert rc==0 and data[:8]==b'HIAPBUR1',row
        cap=ZERO
        if row['delivered']==1:cap=v.keep(data)
        else:assert data[24:48]==bytes(24)
        return row,cap,data
    def request(source,output,limits=ZERO):
        req=wire(b'HIACVPB1',0,256)
        for at,cap in [(16,source),(64,output),(208,limits)]:struct.pack_into('<3Q',req,at,*cap)
        return req
    try:
        for bounded in (False,True):
            held=set(v.held)
            source=f.value(verify_program(module(1)if bounded else small(7)).canonical_bytes)
            dest=f.value(str(a.output/('oom-bounded.so'if bounded else 'oom-emit.so')))
            limits=f.value(DEFAULT)if bounded else ZERO
            w,out=f.session();req=request(source,dest,limits)
            def denied():
                deny_native(ip,9,errno.ENOMEM)
                return invoke(w,out,req)
            row,cap,data=faults.thread_result(denied)
            assert row['status']==0 and row['disposition']==2 and row['delivered']==1 and row['known']==1 and row['retired']==1 and row['pending']==row['unknown']==0,row
            actual=f.exception(cap);assert actual['name']=='MemoryError'and actual['args']==()and actual['namespace']=={},actual
            assert q.get(f.owner.context,72)==f.active and q.get(w,GUARD)==0
            f.sessions.pop();f.discard_new(held)
            rows.append(dict(case='real-build-mmap-ENOMEM-'+('budget-loader'if bounded else 'emit-output'),passed=True,receipt=data.hex(),exception=actual));save()
        held=set(v.held);source=f.value(verify_program(small(7)).canonical_bytes);path=a.output/'published-before-retirement.so';dest=f.value(str(path))
        w,out=f.session();req=request(source,dest)
        def denied_unmap():
            deny_native(ip,11,errno.EIO)
            return invoke(w,out,req)
        row,cap,data=faults.thread_result(denied_unmap)
        ptr=q.get(w,BASE+136);extent=q.get(w,BASE+144)
        assert row['status']==11 and row['disposition']==1 and row['delivered']==1 and row['known']==1 and row['retired']==0 and row['local_pending']==1 and row['guard']==1,row
        assert ptr and extent==2097152 and mapped(ptr)
        actual=v.python_value(cap);assert path.is_file()and actual['artifact_sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
        assert q.get(f.owner.context,72)==f.active+1 and q.get(w,GUARD)==0
        retried,extra,retry=invoke(w,out,wire(b'HIACVPB1',1,256))
        assert retried['status']==0 and retried['delivered']==0 and extra==ZERO and retried['retired']==1 and retried['pending']==retried['unknown']==retried['guard']==0,retried
        assert q.get(w,BASE+136)==0 and not mapped(ptr)and q.get(f.owner.context,72)==f.active
        f.sessions.pop();f.discard_new(held)
        rows.append(dict(case='real-build-munmap-EIO-delivers-once-keeps-map-and-root-guard-retry-retires',passed=True,initial=data.hex(),retry=retry.hex(),map_bytes=extent));save()
        f.close();report.update(passed=True,retired=True,wall_seconds=time.monotonic()-started);save()
    except BaseException as exc:
        report.update(error=repr(exc),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-started);save()
        if 'w'in locals():(a.output/'actual-build-state.bin').write_bytes(w.raw[BASE:BASE+65536])
        raise
    print('PUBLIC_NATIVE_BUILD_KERNEL_PASS',len(rows),flush=True)
if __name__=='__main__':main()
