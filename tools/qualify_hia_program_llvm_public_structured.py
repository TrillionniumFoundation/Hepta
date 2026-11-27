"""Real structured input identity through fresh verification, LLVM and Clang."""
from pathlib import Path
import argparse,ctypes as C,_ctypes,dataclasses,hashlib,json,platform,signal,time,traceback
from unittest.mock import patch
from tools.qualify_hia_program_llvm_public_support import Fixture,ZERO,pin
from tests.test_hia_program_composite import stored_loan_program
from hepta.hia_program import verify_program
from hepta import hia_program_llvm as original

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root-build',type=Path,required=True);ap.add_argument('--public-build',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    assert platform.python_version()=='3.14.4'
    signal.alarm(300);a.output.mkdir(parents=True,exist_ok=False)
    f=Fixture(a.root_build,a.public_build);v=f.v;start=time.monotonic()
    report=dict(schema='hia.public-llvm.structured-input-native.v1',passed=False,groups=[],root=pin(f.root_path.read_bytes()),public=pin(f.path.read_bytes()),whole_public_llvm_qualified=False)
    def save():(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True,default=repr)+'\n')
    def passed(name,**facts):
        report['groups'].append(dict(case=name,passed=True,**facts));save();print(name,flush=True)
    try:
        document=stored_loan_program()
        raw=json.dumps(document,ensure_ascii=False,indent=2).encode()
        program=verify_program(raw)
        assert program.structured_bytes is not None
        original_sha=hashlib.sha256(program.structured_bytes).hexdigest()
        core_sha=hashlib.sha256(program.canonical_bytes).hexdigest()
        raw_sha=hashlib.sha256(raw).hexdigest()
        assert len({original_sha,core_sha,raw_sha})==3
        (a.output/'original-input.json').write_bytes(raw)
        (a.output/'verified-original.json').write_bytes(program.structured_bytes)
        (a.output/'verified-core.json').write_bytes(program.canonical_bytes)
        with patch.object(original,'_implementation_hash',lambda:f.implementation):
            expected=original.emit_program_llvm(program)
        assert expected.input_sha256==original_sha and expected.core_sha256==core_sha
        source=f.value(raw);canonical=f.value(program.canonical_bytes);structured=f.value(program.structured_bytes)
        checked=v.keep(v.raw(67,a=canonical,b=structured))
        ir_raw,row,_=f.run(0,source)
        assert row['status']==0 and row['disposition']==1
        assert f.record_fields(ir_raw)==list(dataclasses.astuple(expected))
        passed('raw-structured-fresh-nine-fields',original_sha256=original_sha,core_sha256=core_sha,user_raw_sha256=raw_sha,implementation_sha256=f.implementation,profile=expected.profile,receipt=row)
        ir_checked,row,_=f.run(0,checked)
        assert row['status']==0 and row['disposition']==1
        assert f.record_fields(ir_checked)==list(dataclasses.astuple(expected))
        passed('actual-verified-structured-fresh-nine-fields',receipt=row)
        for name,source_cap,ir,log in [('omitted-log',source,ir_raw,ZERO),('explicit-none-log',checked,ir_checked,f.value(None))]:
            destination=a.output/(name+'.so');out=f.value(str(destination))
            result,row,_=f.run(1,source_cap,ir=ir,output=out,log=log)
            if row['disposition']==2:raise AssertionError((name,row,f.exception(result)))
            assert row['status']==0 and row['disposition']==1
            actual=v.python_value(result)
            assert actual['input_sha256']==original_sha and actual['core_sha256']==core_sha
            assert actual['llvm_ir_sha256']==expected.sha256 and actual['implementation_sha256']==f.implementation
            data=destination.read_bytes()
            assert actual['artifact_sha256']==hashlib.sha256(data).hexdigest() and actual['artifact_bytes']==len(data)
            oracle_path=a.output/(name+'-oracle.so')
            with patch.object(original,'_implementation_hash',lambda:f.implementation):
                reference=original.compile_program_llvm(expected,program=program,output=oracle_path,command_log=None)
            oracle_data=oracle_path.read_bytes()
            assert data==oracle_data,(pin(data),pin(oracle_data))
            comparison=dict(reference);comparison['output']=str(destination)
            assert actual==comparison,[(k,actual.get(k),comparison.get(k))for k in sorted(set(actual)|set(comparison))if actual.get(k)!=comparison.get(k)]
            module=C.CDLL(str(destination));fn=module.stored;fn.argtypes=[C.c_bool];fn.restype=C.c_uint8
            outputs=[int(fn(False)),int(fn(True))]
            assert outputs==[91,91]
            _ctypes.dlclose(module._handle)
            (a.output/(name+'-receipt.json')).write_text(json.dumps(actual,indent=2,sort_keys=True)+'\n')
            passed(name+'-actual-compile-original-core-artifact-identities',receipt=row,artifact=pin(data),full_original_receipt_equal=True,actual_function_outputs=outputs)
            v.drop(result);v.drop(out)
        f.close();report.update(passed=True,caps_fds_and_guards_retired=True,wall_seconds=time.monotonic()-start);save()
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-start);save();raise
    print('PUBLIC_LLVM_STRUCTURED_NATIVE_PASS',len(report['groups']),flush=True)
if __name__=='__main__':main()
