"""Construct native NDU components and run every original architecture control.

This component observation does not grant native DAG, cold, wheel, Worker or
whole delivery qualification. Existing prerequisite products are captured as
bytes and must match the current contracts; no previous execution is inherited.
"""
from pathlib import Path
from hashlib import sha256, sha1
import argparse
import gzip
import json
import os
import shutil
import stat
import subprocess
import sys
import time
import traceback

MODULES=['tests.test_hia_agent_macro_policy','tests.test_hia_program_selfhost_deadline','tests.test_hia_ndu_binding_strict_types']
COUNTS=[46,12,14]

def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def identity(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read(path):
    before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid(),str(path)
    for parent in path.parents:assert stat.S_ISDIR(parent.lstat().st_mode),str(parent)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as f:
        opened=os.fstat(f.fileno());raw=f.read();after=os.fstat(f.fileno())
    assert identity(before)==identity(opened)==identity(after)==identity(path.lstat()) and len(raw)==before.st_size,str(path)
    return raw,identity(before)

CHILD=r'''
import json,sys,unittest,os
from pathlib import Path
installed,source,output=map(Path,sys.argv[1:4]);modules=json.loads(sys.argv[4]);counts=json.loads(sys.argv[5])
sys.path[:0]=[str(installed),str(source)]
for name in ('HEPTA_NDU_BRIDGE','HEPTA_NDU_BUILD'):os.environ.pop(name,None)
import hepta.hia_ndu_rank_native as rank
assert Path(rank.__file__).resolve()==installed/'hepta/hia_ndu_rank_native.py'
rank._admit()
from tools.run_hia_unittest_gate import load_declared_suite
suite,ids=load_declared_suite(modules)
assert [sum(i.startswith(m+'.') for i in ids) for m in modules]==counts
assert suite.countTestCases()==sum(counts)==72
class Observed(unittest.TextTestResult):
 def __init__(self,*a,**k):super().__init__(*a,**k);self.started=[];self.stopped=[]
 def startTest(self,test):self.started.append(test.id());super().startTest(test)
 def stopTest(self,test):self.stopped.append(test.id());super().stopTest(test)
r=unittest.TextTestRunner(verbosity=2,resultclass=Observed).run(suite)
clean=all(not getattr(r,k) for k in ('failures','errors','skipped','expectedFailures','unexpectedSuccesses'))
v={'expected_ids':list(ids),'started':r.started,'stopped':r.stopped,'tests_run':r.testsRun,
 'failures':len(r.failures),'errors':len(r.errors),'skips':r.skipped,'expected_failures':len(r.expectedFailures),
 'unexpected_successes':len(r.unexpectedSuccesses),'passed':r.wasSuccessful() and clean and r.testsRun==72 and r.started==list(ids)==r.stopped}
(output/'observed-tests.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
raise SystemExit(0 if v['passed'] else 1)
'''

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--head',required=True)
    p.add_argument('--tree',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--source-builder',type=Path,required=True)
    p.add_argument('--normalizer',type=Path,required=True);a=p.parse_args()
    assert len(a.head)==len(a.tree)==40 and all(c in '0123456789abcdef' for c in a.head+a.tree)
    S=a.source;O=a.output;B=a.source_builder;N=a.normalizer
    assert S.is_absolute() and S.resolve(strict=True)==S and S.is_dir()
    assert B.is_absolute() and N.is_absolute()
    assert O.is_absolute() and O.parent.resolve(strict=True)==O.parent
    assert not O.exists() and not O.is_symlink() and not O.is_relative_to(S)
    assert shutil.disk_usage(O.parent).free>=1024**3
    O.mkdir(mode=0o700);tmp=O/'temporary';tmp.mkdir(mode=0o700);os.environ['TMPDIR']=str(tmp)
    sys.dont_write_bytecode=True;sys.path.insert(0,str(S));began=time.monotonic()
    report={'schema':'hepta.hia.current-native-ndu-architecture-component-observation.v1','passed':False,
      'scope':'fresh ordinary native component construction and original complete architecture controls',
      'source_head':a.head,'source_tree':a.tree,
      'prerequisite_origins':{'source_builder':str(B),'normalizer':str(N)},
      'prior_failed_whole_gate_qualification_inherited':False,'native_stage18_dag_qualified':False,
      'whole_cold_qualified':False,'whole_native_delivery_qualified':False,'native_calls':[],
      'original_per_call_limit_seconds':120,'component_construction_limit_seconds':180,
      'architecture_control_limit_seconds':360,'original_test_modules':MODULES,'original_test_counts':COUNTS}
    def save():report['elapsed_seconds']=time.monotonic()-began;(O/'report.json').write_bytes(encoded(report))
    git_env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    git_env.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
    def git(*args):return subprocess.check_output(['/usr/bin/git','--no-replace-objects','-C',str(S),*args],env=git_env,timeout=60)
    captured={}
    def take(path):
        value=read(path)
        if path in captured:assert captured[path]==value,str(path)
        captured[path]=value;return value[0]
    def unchanged():
        for path,value in captured.items():assert read(path)==value,str(path)
    try:
        assert git('rev-parse','HEAD').decode().strip()==a.head
        assert git('rev-parse','HEAD^{tree}').decode().strip()==a.tree
        assert git('status','--porcelain','--untracked-files=no')==b''
        from tests.hia_cli_installed_source_fixture import capture_committed_source,CommittedSourceFixture
        cap=capture_committed_source(S,a.head,a.tree,O/'source-capture.json')
        fixture=CommittedSourceFixture(S,O/'source-capture.json',cap['sha256'])
        report['complete_source_capture']=cap
        for name in ('tools/build_hia_native_store_release.py','tools/build_hia_source_build.py',
                     'tools/hia_ndu_evaluator_release.py','tools/hia_ndu_rank_release.py','tools/hia_ndu_release_members.py'):
            take(S/name)
        take(Path(__file__).absolute())
        from tools.build_hia_native_store_release import NativeReleaseSources
        from tools.build_hia_source_build import _run_captured,_compiled_sources,_named_source_request
        from tools.hia_ndu_evaluator_release import stage_ndu_evaluator
        from tools.hia_ndu_rank_release import stage_ndu_rank
        from tools import hia_ndu_release_members as deployment
        rank_raw=take(S/'docs/HIA_NATIVE_NDU_RANK_BUILD.json');leaf_raw=take(S/'docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json')
        expected=deployment.expected_members(leaf_raw,rank_raw);rank=json.loads(rank_raw);leaf=json.loads(leaf_raw)
        seed=take(B);normalizer=take(N)
        assert pin(seed)==rank['current_construction']['source_builder']
        assert pin(normalizer)=={k:rank['products']['normalizer'][k] for k in ('bytes','sha256')}
        report['existing_prerequisites']={'source_builder':pin(seed),'normalizer':pin(normalizer)}
        products=O/'products';products.mkdir(mode=0o700);calls=O/'native-calls';calls.mkdir(mode=0o700)
        deadline=time.monotonic()+180
        def call(program,operation,wire):
            remaining=deadline-time.monotonic();assert remaining>0,'original component construction deadline reached'
            index=len(report['native_calls']);start=time.monotonic()
            (calls/(str(index)+'.input.gz')).write_bytes(gzip.compress(wire,compresslevel=1,mtime=0))
            result=_run_captured(program,operation,wire,tmp,timeout=min(120,remaining))
            for name,raw in (('stdout',result.stdout),('stderr',result.stderr)):
                (calls/(str(index)+'.'+name+'.gz')).write_bytes(gzip.compress(raw,compresslevel=1,mtime=0))
            row={'index':index,'operation':operation,'program':pin(program),'input':pin(wire),'stdout':pin(result.stdout),
                 'stderr':pin(result.stderr),'returncode':result.returncode,'elapsed_seconds':time.monotonic()-start}
            report['native_calls'].append(row);save()
            assert result.returncode==0 and not result.stderr and result.stdout,'actual native call failed: '+str(row)
            assert time.monotonic()<=deadline,'original component construction deadline reached'
            return result.stdout
        def capture_sources(named):
            rows={}
            for alias,name in named.items():
                name=name if name.startswith(('examples/','docs/','hepta/','tools/')) else 'examples/hia_bootstrap/'+name
                assert name in fixture.files and not Path(name).is_absolute() and '..' not in Path(name).parts
                rows[alias]=take(S/name)
            return rows
        def compile_sources(named):
            raw=capture_sources(named);compiled=call(seed,'sources',_named_source_request(raw))
            return compiled,_compiled_sources(compiled,raw),raw
        compiler=call(seed,'compile',take(S/'examples/hia_bootstrap/selfhost.hepta'))
        assert pin(compiler)==rank['current_construction']['compiler']
        builds=NativeReleaseSources(seed,compile_sources,capture_sources,call)
        def publish(path,expected):
            raw=path.read_bytes();assert sha256(raw).hexdigest()==expected
            path.chmod(0o500 if raw.startswith(b'\x7fELF') else 0o400)
        stage_ndu_evaluator(products,seed,builds,call,compiler,publish)
        stage_ndu_rank(products,seed,builds,call,compiler,normalizer,publish)
        assert time.monotonic()<=deadline
        assert {x.name for x in products.iterdir()}==set(expected)
        observed={}
        for name,row in expected.items():
            raw,ident=read(products/name)
            assert pin(raw)=={k:row[k] for k in ('bytes','sha256')} and stat.S_IMODE(ident[2])==row['mode']
            observed[name]={**pin(raw),'mode':row['mode']}
        report['native_products']=observed;report['ordinary_component_construction_passed']=True;save()
        I=O/'installed';I.mkdir(mode=0o700)
        for name in fixture.files:
            if name.startswith('hepta/') and name.endswith('.py') and '/_data/' not in name:
                raw=take(S/name)
                for target in (I/name,I/'hepta/_data'/name):
                    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);target.chmod(0o444)
        source_pins={}
        for contract in (leaf,rank):
            for name,digest in contract['source_files'].items():
                if name in source_pins:assert source_pins[name]==digest
                source_pins[name]=digest
        from hepta.hia_program_selfhost import SOURCE_FILES as COMPILER_SOURCE_FILES
        take(S/'hepta/hia_program_selfhost.py')
        compiler_sources=tuple(COMPILER_SOURCE_FILES)
        assert compiler_sources==('examples/hia_bootstrap/selfhost.hepta',
            'examples/hia_bootstrap/core_json_frontend.hepta',
            'examples/hia_bootstrap/core_json_cli_packer.hepta','docs/HIA_SELFHOST_CORE_SUPPORT.json')
        report['original_deadline_compiler_source_domain']=list(compiler_sources)
        for name in {*source_pins,*compiler_sources,'docs/HIA_NATIVE_NDU_RANK_BUILD.json','docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json'}:
            raw=take(S/name)
            if name in source_pins:assert sha256(raw).hexdigest()==source_pins[name]
            target=I/'hepta/_data'/name;target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():assert target.read_bytes()==raw
            else:target.write_bytes(raw);target.chmod(0o444)
        installed=deployment.install(products,I/'hepta');assert installed['products']==expected
        (O/'component-installation.json').write_bytes(encoded(installed))
        def installed_snapshot():
            rows={}
            for f in sorted(I.rglob('*')):
                if f.is_file():
                    raw,held=read(f)
                    rows[str(f.relative_to(I))]={**pin(raw),'mode':stat.S_IMODE(held[2]),'identity':held}
            return rows
        before=installed_snapshot();(O/'installed-before.json').write_bytes(encoded(before))
        env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME','HEPTA_NDU_BRIDGE','HEPTA_NDU_BUILD')}
        env.update(PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(tmp))
        with (O/'unittest.stdout').open('xb') as stdout,(O/'unittest.stderr').open('xb') as stderr:
            completed=subprocess.run([sys.executable,'-I','-B','-c',CHILD,str(I),str(S),str(O),json.dumps(MODULES),json.dumps(COUNTS)],
                                     cwd=O,env=env,stdout=stdout,stderr=stderr,timeout=360)
        result=json.loads((O/'observed-tests.json').read_bytes());report['returncode']=completed.returncode
        after=installed_snapshot();(O/'installed-after.json').write_bytes(encoded(after));assert before==after
        unchanged();fixture.verify()
        assert git('status','--porcelain','--untracked-files=no')==b''
        report['reports']={n:pin((O/n).read_bytes()) for n in ('observed-tests.json','unittest.stdout','unittest.stderr','component-installation.json','installed-before.json','installed-after.json')}
        report['captured_input_pins']={str(k):pin(v[0]) for k,v in captured.items()}
        report['complete_source_unchanged']=True;report['installed_component_unchanged']=True
        report['passed']=completed.returncode==0 and result['passed'] is True;save()
        assert report['passed'],'complete original architecture controls failed'
        print(json.dumps({'passed':True,'report':str(O/'report.json'),'native_calls':len(report['native_calls']),'original_tests':72}),flush=True)
    except BaseException:
        report['error']=traceback.format_exc();save();raise

if __name__=='__main__':main()
