"""Independent original public-LLVM boundary oracles on the actual native owner."""
from pathlib import Path
import argparse,dataclasses,json,platform,signal,traceback,time
from unittest.mock import patch
from tools.qualify_hia_program_llvm_public_support import Fixture,ZERO,pin
from tools.hia_program_llvm_public_original_fixtures import small
from hepta import hia_program_llvm as original
from hepta.hia_program import verify_program

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root-build',type=Path,required=True);ap.add_argument('--public-build',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    assert platform.python_version()=='3.14.4'
    signal.alarm(300);a.output.mkdir(parents=True,exist_ok=False)
    f=Fixture(a.root_build,a.public_build);v=f.v
    report=dict(schema='hia.public-llvm.boundaries.candidate.v1',passed=False,groups=[],whole_public_llvm_qualified=False,record_constructor_setup='actual_same_arena_public_owner_op4',record_constructor_public_route_qualified=True,root=pin(f.root_path.read_bytes()),public=pin(f.path.read_bytes()))
    save=lambda:(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True,default=repr)+'\n')
    started=time.monotonic()
    program=verify_program(small(7));source=f.value(program.canonical_bytes)
    with patch.object(original,'_implementation_hash',lambda:f.implementation):
        expected=original.emit_program_llvm(program)
    cap,row,_=f.run(0,source);assert row['disposition']==1 and row['status']==0
    assert f.record_fields(cap)==list(dataclasses.astuple(expected))
    report['groups'].append(dict(case='baseline-record-all-nine-fields',passed=True));save()
    base_fields=list(dataclasses.astuple(expected));base=cap
    def oracle(mode,py):
        try:
            with patch.object(original,'_implementation_hash',lambda:f.implementation):
                if mode==0:
                    obj=original.emit_program_llvm(py.pop('program',program),**py)
                    return dict(ok=True,value=obj)
                result=original.compile_program_llvm(py.pop('ir',expected),program=py.pop('program',program),output=py.pop('output',a.output/'oracle-must-not-publish.so'),**py)
                return dict(ok=True,value=result)
        except BaseException as error:return dict(ok=False,name=type(error).__name__,args=error.args)
    def check(name,mode,native,py,*,success=False):
        held=set(v.held);expected_error=oracle(mode,dict(py))
        result,actual,wire=f.run(mode,**native)
        case=dict(case=name,native=actual,oracle={k:repr(value)if k=='value' else value for k,value in expected_error.items()},passed=False)
        (a.output/(name+'.response.bin')).write_bytes(wire)
        try:
            if expected_error['ok']:
                assert success and actual['disposition']==1 and actual['status']==0
                if mode==0:assert f.record_fields(result)==list(dataclasses.astuple(expected_error['value']))
            else:
                assert actual['disposition']==2 and actual['delivered']==1,actual
                exc=f.exception(result);case['actual_exception']=exc
                assert (exc['name'],exc['args'])==(expected_error['name'],expected_error['args']),(exc,expected_error)
            case['passed']=True
        except BaseException as error:case.update(error=repr(error),traceback=traceback.format_exc())
        finally:
            f.discard_new(held);report['groups'].append(case);save();print(name,case['passed'],case.get('error',''),flush=True)
    try:
        output=f.value(str(a.output/'should-not-exist.so'))
        # Every dataclass field is independently changed; the real record constructor preserves arbitrary values.
        replacements=[expected.text+' ', '0'*64,'0'*64,'0'*64,expected.exports+('extra',),expected.profile+'-changed',original.TARGET_AARCH64,'0'*64,'bad-layout']
        for i,(field,replacement)in enumerate(zip(expected.__dataclass_fields__,replacements)):
            changed=list(base_fields);changed[i]=replacement;ir=f.record(changed)
            pyir=dataclasses.replace(expected,**{field:replacement})
            check('origin-field-'+field,1,dict(program=source,ir=ir,output=output),dict(ir=pyir))
            v.drop(ir)
        # A plain dataclass subclass has different dataclass equality identity.
        cls=v.keep(v.raw(99,arg0=46));derived=v.cls('LLVMAlias',[cls])
        subclass_ir=f.record(base_fields,derived)
        class LLVMAlias(original.HIAProgramLLVM):pass
        check('origin-real-dataclass-subclass',1,dict(program=source,ir=subclass_ir,output=output),dict(ir=LLVMAlias(*base_fields)))
        for item in (subclass_ir,derived,cls):v.drop(item)
        # Log validation precedes IR type/origin and program validation.
        for bad in (1,'log',{},(),False):
            log=f.value(bad);wrong=f.value(None);badprogram=f.value(b'not-json')
            check('log-type-'+type(bad).__name__,1,dict(program=badprogram,ir=wrong,output=output,log=log),dict(program=b'not-json',ir=None,command_log=bad))
            for item in (log,wrong,badprogram):v.drop(item)
        for bad in (None,False,0,'bad',b'bad'):
            wrong=f.value(bad)
            check('origin-wrong-type-'+type(bad).__name__,1,dict(program=source,ir=wrong,output=output),dict(ir=bad))
            v.drop(wrong)
        # Actual target set membership and exact layout type preserve original errors.
        for bad in ('unknown',None,False,0,[],{},()):
            value=f.value(bad)
            check('target-'+type(bad).__name__,0,dict(program=source,target=value),dict(target=bad))
            v.drop(value)
        for bad in ('unknown',None,False,0,b'canonical',[]):
            value=f.value(bad)
            check('layout-'+type(bad).__name__,0,dict(program=source,layout=value),dict(layout=bad))
            v.drop(value)
        for bad in ('bad',None,False,0,[],{},()):
            value=f.value(bad)
            check('kind-'+type(bad).__name__,1,dict(program=source,ir=base,output=output,kind=value),dict(kind=bad))
            v.drop(value)
        for target in (original.TARGET_AARCH64,original.TARGET_RISCV64):
            value=f.value(target)
            check('emit-'+target,0,dict(program=source,target=value),dict(target=target),success=True)
            v.drop(value)
        # Set-membership errors retain both actual top-level and nested unhashable class names.
        for i,bad in enumerate(([[]],([],),(1,(2,{})),(((),[1]),))):
            value=f.value(bad)
            check('target-nested-unhashable-'+str(i),0,dict(program=source,target=value),dict(target=bad))
            check('kind-nested-unhashable-'+str(i),1,dict(program=source,ir=base,output=output,kind=value),dict(kind=bad))
            v.drop(value)
        changed=list(base_fields);changed[0]=[];value=f.record(changed)
        python_record=dataclasses.replace(expected,text=[])
        check('target-record-unhashable-field',0,dict(program=source,target=value),dict(target=python_record))
        check('kind-record-unhashable-field',1,dict(program=source,ir=base,output=output,kind=value),dict(kind=python_record))
        v.drop(value)
        # A true VerifiedProgram is freshly reverified by the fixed VFY4 path.
        canonical=f.value(program.canonical_bytes);structured=f.value(None);checked=v.keep(v.raw(67,a=canonical,b=structured))
        check('actual-verified-program-fresh',0,dict(program=checked),dict(program=program),success=True)
        for item in (canonical,structured,checked):v.drop(item)
        f.close();report['retired']=True
        report.update(passed=all(x['passed']for x in report['groups']),wall_seconds=time.monotonic()-started)
        save();assert report['passed'],[(x['case'],x.get('error'))for x in report['groups']if not x['passed']]
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-started);save();raise
    print('PUBLIC_LLVM_BOUNDARIES_PASS',len(report['groups']),flush=True)
if __name__=='__main__':main()
