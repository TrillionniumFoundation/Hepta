"""Bind original393 inputs to actual completed native-author artifacts; no test or artifact execution."""
import base64
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import time
import traceback

BASE=Path('/home/alex/HeptaRuntimeTasks/hia-d30-cold-private-dictionary-source-a0c846c577cc-v1')
NATIVE=BASE/'source-authoring-v2/evidence'
OUT=BASE/'original393-input-preparation-v2'
DATA=BASE/'evidence'
HEAD='cebadcf62caa95c50ba989751963c5edc82b42de'
TREE='a9d166a94f1398bee7841a74c4b65b53fece69af'
CANDIDATE='d9faa0a6f85b7676c697c96198196c9701f5688b'
VENV=Path('/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1/original393-venv-v1/venv')
PATHS=('docs/HIA_SELFHOST_CORE_SUPPORT.json','examples/hia_bootstrap/cold_qualification_driver.hepta',
       'tests/test_hia_cold_codec_loops.py','tools/generate_hia_cold_qualification_driver.py','tools/hia_cold_codec_loops.py')

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def physical(path,oid=None):
    a=path.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and not path.is_symlink()
    raw=path.read_bytes();b=path.lstat()
    keys=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
    assert all(getattr(a,k)==getattr(b,k) for k in keys) and len(raw)==a.st_size
    if oid is not None:assert pin(raw)['git_blob']==oid,str(path)
    return raw

def write(path,raw):
    with path.open('xb') as f:
        assert f.write(raw)==len(raw);f.flush();os.fsync(f.fileno())
    assert physical(path)==raw
    return {'path':str(path),**pin(raw)}

def main():
    OUT.mkdir(mode=0o700,exist_ok=False)
    report={'schema':'hepta.d30-private-dictionary.original393-actual-native-input-preparation.v2',
        'passed':False,'native_executed':False,'tests_executed':False,'script':pin(Path(__file__).read_bytes())}
    started=time.monotonic_ns()
    try:
        helper_path=BASE/'capture_helper.py'
        helper_raw=physical(helper_path,'99d5f4574ab56129971a79587580a7c7746fe078')
        spec=importlib.util.spec_from_file_location('original393_data_capture',helper_path)
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        assert physical(helper_path)==helper_raw
        baseline_compressed=physical(BASE/'prepare-evidence-v2/baseline-inventory.json.gz','199753c047f29ffc3193ccbf621e54ae1cade27c')
        before=gzip.decompress(baseline_compressed)
        assert pin(before)['git_blob']=='e718acb63274bb4f5a16eddfcdcb3b7fd41a101c'
        after=physical(NATIVE/'source-after.json','8efe52776fd6a9dbac27cad4ebf61450fa7b4bd0')
        baseline=json.loads(before);candidate=json.loads(after)
        assert len(baseline)==len(candidate)==8603
        assert helper.content_tree(baseline)==TREE and helper.content_tree(candidate)==CANDIDATE
        native_report_raw=physical(NATIVE/'report.json','0108afca2622a9db1e08155f4078b491703a1ba5')
        native_report=json.loads(native_report_raw)
        assert native_report['passed'] is True and native_report['actual_complete_source_tree']==CANDIDATE
        assert native_report['base_commit']==HEAD and native_report['base_tree']==TREE
        assert not native_report['whole_cold_qualified'] and not native_report['whole_native_delivery_qualified']
        assert len(native_report['stages'])==3
        for stage,seconds in zip(native_report['stages'],(60,180,180)):
            result=stage['result'];cleanup=result['cleanup']
            assert result['status']=='OWNED_PROCESS_COMPLETED' and result['returncode']==0 and not result['timed_out']
            assert result['qualification_seconds']==seconds and result['cleanup_seconds']==3
            assert cleanup['complete'] and cleanup['leader_reaped'] and cleanup['observed_echild']
            assert not cleanup['deadline_exceeded'] and not cleanup['remaining_direct_children'] and not cleanup['errors']
            assert cleanup['elapsed_ns']<=3000000000
        packet_raw=physical(NATIVE/'candidate-source-changes.json','2dcfae3271885e03b9a7dc3d7db5b86c3a9f378a')
        packet=json.loads(packet_raw)
        assert packet['base_commit']==HEAD and packet['base_tree']==TREE
        assert [row['path'] for row in packet['changed']]==list(PATHS)
        report['actual_five_source_products']=[]
        oldmap={r['path']:r for r in baseline};newmap={r['path']:r for r in candidate}
        for row in packet['changed']:
            path=row['path'];old=base64.b64decode(row['before_base64'],validate=True);new=base64.b64decode(row['after_base64'],validate=True)
            assert pin(old)=={k:row['before'][k] for k in ('bytes','sha256','git_blob')}
            assert pin(new)=={k:row['after'][k] for k in ('bytes','sha256','git_blob')}
            assert oldmap[path]['git_blob']==pin(old)['git_blob'] and newmap[path]['git_blob']==pin(new)['git_blob']
            assert physical(BASE/'source'/path)==new
            report['actual_five_source_products'].append({'path':path,'before':pin(old),'after':pin(new)})
        actual_contract=physical(NATIVE/'preparation/native-contract-producer.stdout','4c1dc2dafb2e81a04de7c80ce6d2031ff0c8f49c')
        assert actual_contract==physical(BASE/'source/docs/HIA_SELFHOST_CORE_SUPPORT.json')
        DATA.mkdir(mode=0o700,exist_ok=False)
        report['baseline_input']=write(DATA/'baseline-inventory.json',before)
        report['candidate_input']=write(DATA/'candidate-inventory.json',after)
        report['native_report']=write(OUT/'native-author-report.json',native_report_raw)
        report['native_change_packet']=pin(packet_raw)
        report['native_contract_original_producer_stdout']=pin(actual_contract)
        prior=physical(BASE/'host-dependency-report.json','feed2fddcd3d5c9c016b04ca514ba305da48f782')
        expected={'jsonschema':'4.26.0','setuptools':'78.1.1','z3-solver':'4.15.4.0'}
        assert json.loads(prior)['actual_environment']['packages']==expected
        argv=[str(VENV/'bin/python'),'-I','-B','-c',"import importlib.metadata as m,json,sys;print(json.dumps({'version':sys.version,'python':sys.executable,'packages':{n:m.version(n)for n in ('jsonschema','setuptools','z3-solver')}},sort_keys=True))"]
        check=subprocess.run(argv,env={'PATH':str(VENV/'bin')+':/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'},stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
        report['environment_stdout']=write(OUT/'environment.stdout',check.stdout)
        report['environment_stderr']=write(OUT/'environment.stderr',check.stderr)
        assert check.returncode==0 and not check.stderr and json.loads(check.stdout)['packages']==expected
        report.update(passed=True,head=HEAD,index_tree=TREE,actual_candidate_tree=CANDIDATE,
                      source_files=8603,actual_environment=json.loads(check.stdout))
    except BaseException:
        report['error']=traceback.format_exc();raise
    finally:
        report['elapsed_ns']=time.monotonic_ns()-started
        raw=(json.dumps(report,indent=2,sort_keys=True)+'\n').encode();record=write(OUT/'report.json',raw)
        print(json.dumps({'passed':report['passed'],'report':record,'native_executed':False,'tests_executed':False},sort_keys=True),flush=True)

if __name__=='__main__':main()
