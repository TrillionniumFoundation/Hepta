"""Actual late output conversion, native callable protocols and command-log ordering."""
from pathlib import Path,PurePosixPath,PureWindowsPath,PosixPath
import argparse,ctypes as C,dataclasses,hashlib,json,os,platform,signal,time,traceback
from unittest.mock import patch
from tools.qualify_hia_program_llvm_public_support import Fixture,ZERO,pin
from tools.qualify_hia_result_value_invocations import Values,echo_field
from tools.hia_program_llvm_public_original_fixtures import small
from hepta import hia_program_llvm as original
from hepta.hia_program import verify_program

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root-build',type=Path,required=True);ap.add_argument('--public-build',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    assert platform.python_version()=='3.14.4'
    signal.alarm(300);a.output.mkdir(parents=True,exist_ok=False)
    f=Fixture(a.root_build,a.public_build);f.v=Values(f.v.engine);v=f.v
    report=dict(schema='hia.public-llvm.output-protocol-native.v2',passed=False,groups=[],root=pin(f.root_path.read_bytes()),public=pin(f.path.read_bytes()),whole_public_llvm_qualified=False)
    save=lambda:(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True,default=repr)+'\n')
    start=time.monotonic();cwd=os.open('.',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
    program=verify_program(small(7));source=f.value(program.canonical_bytes)
    with patch.object(original,'_implementation_hash',lambda:f.implementation):expected=original.emit_program_llvm(program)
    ir,row,_=f.run(0,source);assert row['status']==0 and f.record_fields(ir)==list(dataclasses.astuple(expected))
    def native_class_value(name,builtin,base,namespace=None,path=False):
        b=v.builtin(builtin);cls=v.cls(name,[b],namespace)
        value=v.instance(cls,base)if path else v.inherited(cls,base)
        return value
    def pathlike(name,returned,python_return,*,raises=False,base_index=None,base=ZERO,python_base=None):
        callback=v.function(echo_field(1,2 if raises else 1),env=returned,name='__fspath__')
        namespace=v.dictionary([]);key=v.scalar('__fspath__');v.raw(10,a=namespace,b=key,c=callback)
        bases=[]if base_index is None else [v.builtin(base_index)]
        cls=v.cls(name,bases,namespace);obj=v.instance(cls,base)
        def method(self):
            if raises:raise python_return
            return python_return
        pycls=type(name,()if python_base is None else (type(python_base),),{'__fspath__':method})
        return obj,pycls()if python_base is None else pycls(python_base)
    def check(name,factory):
        held=set(v.held);case=dict(case=name,passed=False);directory=a.output/name;directory.mkdir();os.chdir(directory)
        try:
            ndest=directory/'native.so';odest=directory/'oracle.so'
            native_output,pyoutput=factory(ndest,odest)
            log=v.lst([]);result,row,response=f.run(1,source,ir=ir,output=native_output,log=log)
            native_log=v.python_value(log);case.update(native=row,native_log=native_log)
            (directory/'response.bin').write_bytes(response)
            reference_log=[]
            try:
                with patch.object(original,'_implementation_hash',lambda:f.implementation):
                    ref=original.compile_program_llvm(expected,program=program,output=pyoutput,command_log=reference_log)
                oracle=dict(success=True,result=ref)
            except BaseException as error:oracle=dict(success=False,name=type(error).__name__,args=error.args)
            case['oracle']=oracle;case['oracle_log']=reference_log
            if row['disposition']==2 and row['delivered']==1:case['actual_exception']=f.exception(result)
            assert len(native_log)==len(reference_log),(len(native_log),len(reference_log))
            assert native_log[:2]==reference_log[:2],(native_log[:2],reference_log[:2])
            if oracle['success']:
                assert row['status']==0 and row['disposition']==1,row
                actual=v.python_value(result);compare=dict(ref);compare['output']=actual['output']
                assert actual==compare,[(k,actual.get(k),compare.get(k))for k in set(actual)|set(compare)if actual.get(k)!=compare.get(k)]
                assert Path(actual['output']).read_bytes()==Path(ref['output']).read_bytes()
                if len(native_log)==3:
                    normal=dict(reference_log[2]);args=list(normal['argv'])
                    assert args[-3].endswith('/program.ll')and args[-2]=='-o'and args[-1].endswith('/program.so')
                    args[-3]=native_log[2]['argv'][-3];args[-1]=native_log[2]['argv'][-1];normal['argv']=args
                    assert native_log[2]==normal,(native_log[2],normal)
            else:
                assert row['disposition']==2 and row['delivered']==1,row
                error=f.exception(result);case['actual_exception']=error
                assert (error['name'],error['args'])==(oracle['name'],oracle['args']),(error,oracle)
            case['passed']=True
        except BaseException as error:case.update(error=repr(error),traceback=traceback.format_exc())
        finally:
            os.fchdir(cwd);f.discard_new(held);report['groups'].append(case);save();print(name,case['passed'],case.get('error',''),flush=True)
    try:
        check('absolute-str',lambda n,o:(f.value(str(n)),str(o)))
        check('relative-str',lambda n,o:(f.value(n.name),o.name))
        check('lexical-normalization',lambda n,o:(f.value('absent/../'+n.name),'absent/../'+o.name))
        check('unicode-str',lambda n,o:(f.value(str(n.with_name('native-\u03bb-\U0001f600.so'))),str(o.with_name('oracle-\u03bb-\U0001f600.so'))))
        check('surrogateescape-str',lambda n,o:(f.value(str(n.with_name('native-\udcff.so'))),str(o.with_name('oracle-\udcff.so'))))
        def pure_path(n,o,index,python_cls):
            parts=f.value([str(n)]);return v.instance(v.builtin(index),parts),python_cls(o)
        check('actual-posixpath',lambda n,o:pure_path(n,o,18,PosixPath))
        check('actual-pureposixpath',lambda n,o:pure_path(n,o,15,PurePosixPath))
        def windows(n,o):
            return v.instance(v.builtin(16),f.value(['C:','native.so'])),PureWindowsPath('C:','oracle.so')
        check('actual-purewindowspath',windows)
        def string_alias(n,o):
            cls=v.cls('StringAlias',[v.builtin(6)]);return v.inherited(cls,f.value(str(n))),type('StringAlias',(str,),{})(str(o))
        check('actual-str-subclass',string_alias)
        for i,bad in enumerate([None,False,7,3.5,[],{},()]):
            check('invalid-scalar-'+str(i),lambda n,o,bad=bad:(f.value(bad),bad))
        check('absolute-bytes',lambda n,o:(f.value(os.fsencode(n)),os.fsencode(o)))
        check('relative-bytes',lambda n,o:(f.value(b'native.so'),b'oracle.so'))
        check('empty-path',lambda n,o:(f.value(''),''))
        def existing(n,o):
            n.write_bytes(b'kept');return f.value(str(n)),str(n)
        check('existing-file',existing)
        check('missing-parent',lambda n,o:(f.value(str(n.parent/'missing'/'out.so')),str(n.parent/'missing'/'out.so')))
        def symlink(n,o):
            n.symlink_to('absent-target');return f.value(str(n)),str(n)
        check('dangling-symlink',symlink)
        check('lone-surrogate-path',lambda n,o:(f.value('bad-\ud800.so'),'bad-\ud800.so'))
        check('embedded-nul-path',lambda n,o:(f.value('bad\0.so'),'bad\0.so'))
        check('low-surrogate-path',lambda n,o:(f.value('bad-\udc00.so'),'bad-\udc00.so'))
        check('escaped-then-invalid-surrogate',lambda n,o:(f.value('bad-\udcff\ud800.so'),'bad-\udcff\ud800.so'))
        check('invalid-then-escaped-surrogate',lambda n,o:(f.value('bad-\ud800\udcff.so'),'bad-\ud800\udcff.so'))
        check('surrogate-run',lambda n,o:(f.value('bad-\ud800\ud801.so'),'bad-\ud800\ud801.so'))
        check('nul-before-surrogate',lambda n,o:(f.value('bad\0\ud800.so'),'bad\0\ud800.so'))
        check('invalid-parent-surrogate',lambda n,o:(f.value('bad-\ud800/out.so'),'bad-\ud800/out.so'))
        check('invalid-parent-nul',lambda n,o:(f.value('bad\0/out.so'),'bad\0/out.so'))
        check('normalized-away-surrogate',lambda n,o:(f.value('bad-\ud800/../'+n.name),'bad-\ud800/../'+o.name))
        check('native-fspath-str',lambda n,o:pathlike('NativePath',f.value(str(n)),str(o)))
        check('native-fspath-bytes',lambda n,o:pathlike('NativeBytesPath',f.value(os.fsencode(n)),os.fsencode(o)))
        check('native-fspath-int',lambda n,o:pathlike('NativeIntPath',f.value(7),7))
        check('native-fspath-none',lambda n,o:pathlike('NativeNonePath',f.value(None),None))
        def returning_alias(n,o):
            name='ReturnedString';cls=v.cls(name,[v.builtin(6)]);cap=v.inherited(cls,f.value(str(n)))
            return pathlike('NativeAliasPath',cap,type(name,(str,),{})(str(o)))
        check('native-fspath-str-subclass',returning_alias)
        def raises(n,o):
            error=v.exception(v.builtin(24),f.value(('path sentinel',)))
            return pathlike('NativeRaisingPath',error,ValueError('path sentinel'),raises=True)
        check('native-fspath-raised-exception',raises)
        def noncallable(n,o):
            ns=v.dictionary([]);key=f.value('__fspath__');none=f.value(None);v.raw(10,a=ns,b=key,c=none)
            cls=v.cls('NoncallablePath',[],ns)
            return v.instance(cls),type('NoncallablePath',(),{'__fspath__':None})()
        check('native-noncallable-fspath',noncallable)
        def pathless(n,o):
            cls=v.cls('Pathless',[]);return v.instance(cls),type('Pathless',(),{})()
        check('native-pathless-object',pathless)
        check('path-subclass-fspath-override',lambda n,o:pathlike('PathOverride',f.value(str(n)),str(o),base_index=18,base=f.value(['ignored']),python_base=PosixPath('ignored')))
        def str_ignored(n,o):
            error=v.exception(v.builtin(24),f.value(('must not call',)));function=v.function(echo_field(1,2),env=error)
            ns=v.dictionary([]);v.raw(10,a=ns,b=f.value('__fspath__'),c=function)
            cap=native_class_value('StringOverride',6,f.value(str(n)),ns)
            def fail(self):raise ValueError('must not call')
            return cap,type('StringOverride',(str,),{'__fspath__':fail})(str(o))
        check('str-subclass-ignores-fspath',str_ignored)
        os.close(cwd);cwd=-1;f.close();report['retired']=True
        report.update(passed=all(x['passed']for x in report['groups']),wall_seconds=time.monotonic()-start);save()
        assert report['passed'],[(x['case'],x.get('error'))for x in report['groups']if not x['passed']]
    except BaseException as error:
        if cwd>=0:os.fchdir(cwd);os.close(cwd)
        report.update(error=repr(error),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-start);save();raise
    print('PUBLIC_LLVM_OUTPUT_PROTOCOLS_PASS',len(report['groups']),flush=True)
if __name__=='__main__':main()
