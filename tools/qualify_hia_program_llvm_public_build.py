"""Actual build_program_native composition, ordering, policy and custody oracles."""
from pathlib import Path
import argparse,ctypes as C,hashlib,json,os,platform,signal,struct,time,traceback
from unittest.mock import patch
from tools.qualify_hia_program_llvm_public_support import Fixture,ZERO,pin,wire,call,native,q,WORK,GUARD
from tools.hia_program_llvm_public_original_fixtures import small
from tools.qualify_hia_program_llvm_budget_graph import module
from hepta import hia_program_llvm as original
from hepta.hia_program import verify_program,VerifiedProgram

DEFAULT=dict(max_allocator_interactions=1000000,max_vm_ticks=10000000,max_call_depth=256,max_live_heap_bytes=1073741824)
FIELDS=dict(output=64,clang=88,command_log=112,target=136,layout=160,kind=184,bounded_resource_limits=208)

class BuildFixture(Fixture):
    def build(self,program,**caps):
        w,out=self.session();raw=wire(b'HIACVPB1',0,256)
        struct.pack_into('<3Q',raw,16,*program)
        for name,cap in caps.items():struct.pack_into('<3Q',raw,FIELDS[name],*cap)
        entry=native(self.lib,'hia_program_llvm_public_build')
        rc=call(entry,raw,out,w,WORK);data=out.raw[:192]
        row={name:q.get(data,at)for name,at in dict(status=8,operation=16,disposition=48,pending=80,known=88,delivered=96,local_pending=104,detail=112,retired=120,queue=128,unknown=136,guard=144).items()}
        row.update(rc=rc,magic=data[:8].decode('ascii','replace'),root_active=q.get(self.owner.context,72),public_guard=q.get(w,GUARD),outer_state=q.get(w,136),build_phase=q.get(w,522190888))
        self.calls.append(row)
        assert rc==0 and data[:8]==b'HIAPBUR1',row
        cap=ZERO
        if row['delivered']==1:
            assert all(struct.unpack_from('<3Q',data,24)),row
            cap=self.v.keep(data)
        else:assert data[24:48]==bytes(24),row
        assert row['known']==1 and row['retired']==1 and row['pending']==row['local_pending']==row['unknown']==row['guard']==row['public_guard']==0,row
        assert row['root_active']==self.active,row
        self.sessions.pop()
        return cap,row,data

    def document(self,obj):
        if isinstance(obj,VerifiedProgram):
            canonical=self.value(obj.canonical_bytes);structured=self.value(obj.structured_bytes)
            result=self.v.keep(self.v.raw(67,a=canonical,b=structured))
            self.v.drop(canonical);self.v.drop(structured)
            return result
        return self.value(obj)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--root-build',type=Path,required=True);ap.add_argument('--public-build',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args();assert platform.python_version()=='3.14.4'
    signal.alarm(300);a.output.mkdir(parents=True,exist_ok=False)
    f=BuildFixture(a.root_build,a.public_build);v=f.v
    report=dict(schema='hia.program-llvm.public-build.original-comparison.v1',passed=False,groups=[],calls=f.calls,root=pin(f.root_path.read_bytes()),public=pin(f.path.read_bytes()),whole_public_llvm_qualified=False)
    save=lambda:(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True,default=repr)+'\n')
    started=time.monotonic()
    good=verify_program(small(7)).canonical_bytes
    bounded=verify_program(module(1)).canonical_bytes

    def test(name,document=good,**kwargs):
        held=set(v.held);dest=a.output/(name+'.so');opts=dict(output=str(dest));opts.update(kwargs)
        oracle=None;error=None
        py=dict(opts)
        if 'command_log'in py and type(py['command_log'])is list:py['command_log']=[]
        try:
            with patch.object(original,'_implementation_hash',lambda:f.implementation):
                oracle=original.build_program_native(document,**py)
        except BaseException as exc:error=exc
        original_artifact=None
        if error is None:
            assert dest.is_file()
            original_artifact=pin(dest.read_bytes());dest.unlink()
        source=f.document(document)
        caps={key:f.value(value)for key,value in opts.items()}
        result,row,data=f.build(source,**caps)
        case=dict(case=name,passed=False,native=row)
        (a.output/(name+'.response.bin')).write_bytes(data)
        try:
            if error is not None:
                assert row['disposition']==2 and row['delivered']==1,row
                actual=f.exception(result)
                case['exception']=actual;case['oracle_exception']=dict(name=type(error).__name__,args=error.args)
                assert (actual['name'],actual['args'])==(type(error).__name__,error.args),(actual,type(error).__name__,error.args)
                if hasattr(error,'code'):assert actual['namespace'].get('code')==error.code
            else:
                assert row['status']==0 and row['disposition']==1 and row['delivered']==1,row
                actual=v.python_value(result)
                case['result']=actual;case['oracle_result']=oracle
                assert actual==oracle,(actual,oracle)
                assert dest.is_file() and pin(dest.read_bytes())==original_artifact,(pin(dest.read_bytes()),original_artifact)
                assert actual['artifact_bytes']==dest.stat().st_size and actual['artifact_sha256']==hashlib.sha256(dest.read_bytes()).hexdigest()
            if type(opts.get('command_log'))is list:
                log=v.python_value(caps['command_log'])
                case['command_log']=log
                assert [x['status']for x in log]==[x['status']for x in py['command_log']],(log,py['command_log'])
                assert len(log)==len(py['command_log'])
            case['passed']=True
        except BaseException as exc:
            case.update(error=repr(exc),traceback=traceback.format_exc())
            raise
        finally:
            f.discard_new(held);report['groups'].append(case);save()
            print('PUBLIC_NATIVE_BUILD',name,case['passed'],case.get('error',''),flush=True)
    try:
        test('default')
        test('explicit-none-limits',bounded_resource_limits=None)
        test('actual-verified-program',document=verify_program(small(7)))
        test('bounded-success',document=bounded,bounded_resource_limits=dict(DEFAULT))
        test('bounded-success-with-log',document=bounded,bounded_resource_limits=dict(DEFAULT),command_log=[])
        test('unbounded-with-log',command_log=[])
        for value,label in [({},'empty'),([], 'list'),(0,'int'),(True,'bool'),('policy','str'),(tuple(),'tuple')]:
            test('invalid-policy-'+label,document=bounded,bounded_resource_limits=value)
        for key in DEFAULT:
            test('missing-policy-'+key,document=bounded,bounded_resource_limits={k:x for k,x in DEFAULT.items()if k!=key})
            test('negative-policy-'+key,document=bounded,bounded_resource_limits={**DEFAULT,key:-1})
            test('bool-policy-'+key,document=bounded,bounded_resource_limits={**DEFAULT,key:True})
            test('exceed-policy-'+key,document=bounded,bounded_resource_limits={**DEFAULT,key:0})
        test('policy-before-invalid-target',document=bounded,bounded_resource_limits={},target='bad-target')
        test('policy-before-invalid-layout',document=bounded,bounded_resource_limits={},layout=None)
        test('policy-before-invalid-kind',document=bounded,bounded_resource_limits={},kind=[])
        test('policy-before-invalid-log',document=bounded,bounded_resource_limits={},command_log=123)
        test('verify-before-policy',document=b'not a HIA program',bounded_resource_limits={},command_log=123)
        test('verify-before-target',document=b'not a HIA program',target=[])
        test('verify-before-output',document=b'not a HIA program',output=None)
        for value,label in [(None,'none'),([], 'list'),('wrong','str'),(False,'bool')]:
            test('target-'+label,target=value,command_log=123)
        for value,label in [(None,'none'),([], 'list'),('wrong','str')]:
            test('layout-'+label,layout=value,command_log=123)
        for value,label in [(None,'none'),([], 'list'),('wrong','str')]:
            test('kind-'+label,kind=value)
        for value,label in [(None,'none'),([], 'list'),(1,'int')]:
            test('output-'+label,output=value)
        for value,label in [(None,'none'),(1,'int'),('does-not-exist-hia-620a','missing')]:
            test('clang-'+label,clang=value)
        test('log-before-kind',command_log=123,kind='bad')
        test('bad-verified-program-rechecked',document=VerifiedProgram(verify_program(small(7)).canonical_bytes,b'bad'),command_log=123)
        from tests.test_hia_program_composite import stored_loan_program
        structured=stored_loan_program()
        raw=json.dumps(structured,ensure_ascii=False,separators=(',',':')).encode()
        test('structured-original-input',document=raw)
        test('structured-verified-record',document=verify_program(raw))
        f.close();report.update(passed=True,retired=True,wall_seconds=time.monotonic()-started);save()
    except BaseException as exc:
        report.update(error=repr(exc),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-started);save();raise
    print('PUBLIC_NATIVE_BUILD_ALL_PASS',len(report['groups']),flush=True)
if __name__=='__main__':main()
