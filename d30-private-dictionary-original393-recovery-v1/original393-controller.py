"""Execute the unchanged original393 script on the exact D30 plus five actual native-authored source changes."""
import ast
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

BASE=Path('/home/alex/HeptaRuntimeTasks/hia-d30-cold-private-dictionary-source-a0c846c577cc-v1')
SOURCE=BASE/'source'
REFERENCE=BASE/'reference'
OUT=BASE/'original393-v2'
VENV=Path('/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1/original393-venv-v1/venv')
HEAD='cebadcf62caa95c50ba989751963c5edc82b42de'
BASE_TREE='a9d166a94f1398bee7841a74c4b65b53fece69af'
CANDIDATE_TREE='d9faa0a6f85b7676c697c96198196c9701f5688b'
CHANGED=('docs/HIA_SELFHOST_CORE_SUPPORT.json', 'examples/hia_bootstrap/cold_qualification_driver.hepta', 'tests/test_hia_cold_codec_loops.py', 'tools/generate_hia_cold_qualification_driver.py', 'tools/hia_cold_codec_loops.py')
EXPECTED={'jsonschema':'4.26.0','setuptools':'78.1.1','z3-solver':'4.15.4.0'}

def need(ok,message):
    if not ok:raise ValueError(message)

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
        'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def save(name,value,compressed=False):
    raw=value if type(value)is bytes else (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    decoded=pin(raw)
    if compressed:raw=gzip.compress(raw,mtime=0)
    target=OUT/name;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb')as f:need(f.write(raw)==len(raw),'short owned evidence write')
    need(target.read_bytes()==raw,'owned evidence writeback differs')
    return {'path':name,'stored':pin(raw),'decoded':decoded}

def load_checked(path,git_blob):
    raw=path.read_bytes();need(pin(raw)['git_blob']==git_blob,'complete prerequisite differs: '+str(path));return raw

def process_identity(pid):
    try:
        raw=Path('/proc/'+str(pid)+'/stat').read_bytes()
    except FileNotFoundError:
        return None
    end=raw.rfind(b')')
    parts=raw[end+2:].split()
    need(end>0 and len(parts)>=20,'owned process stat differs')
    return {'pid':pid,'starttime_ticks':parts[19].decode(),'stat':raw.decode()}

def git_state():
    def run(*args):
        p=subprocess.run(['git',*args],cwd=SOURCE,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
        need(p.returncode==0,'git source identity command failed')
        return p.stdout
    head=run('rev-parse','HEAD').decode().strip()
    tree=run('write-tree').decode().strip()
    changed=sorted(x.decode()for x in run('diff','--name-only','-z','HEAD').split(b'\0')if x)
    staged=run('diff','--cached','--name-only','-z')
    need(head==HEAD and tree==BASE_TREE and changed==list(CHANGED) and not staged,'explicit reviewed D30 plus five actual native-authored source changes differ')
    return {'head':head,'index_tree':tree,'worktree_changes':changed,'cached_changes':[],'physical_candidate_tree':CANDIDATE_TREE,'clean_frozen_source':False}

def main():
    payload=json.load(sys.stdin)
    OUT.mkdir(exist_ok=False)
    save('driver.py',payload['driver'].encode())
    start=time.monotonic_ns()
    report={'schema':'hepta.d30.private-dictionary.original393.source-only.v2','status':'NOT_COMPLETE','physical_current_source_qualified':False,'current_product_execution_qualified':False,'whole_native_stack_qualified':False,'whole_source_count':8603,'original_inner_seconds':900,'original_inner_cleanup_seconds':3,'original_workflow_minutes':30,'remote_outer_seconds':1800,'scope':'EXPLICIT_RETAINED_393_SOURCE_CONTROL_DOMAIN','specialized_worker43_or_dynamic_address_experiments':False}
    helper=None;candidate_before=None;reference_before=None
    try:
        helper_path=BASE/'capture_helper.py'
        helper_raw=load_checked(helper_path,'99d5f4574ab56129971a79587580a7c7746fe078')
        spec=importlib.util.spec_from_file_location('original393_frozen_data_capture',helper_path)
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        need(helper_path.read_bytes()==helper_raw,'capture helper changed while loading')
        before_raw=load_checked(BASE/'evidence/baseline-inventory.json','e718acb63274bb4f5a16eddfcdcb3b7fd41a101c')
        after_raw=load_checked(BASE/'evidence/candidate-inventory.json','8efe52776fd6a9dbac27cad4ebf61450fa7b4bd0')
        baseline=json.loads(before_raw);candidate=json.loads(after_raw)
        need(len(baseline)==len(candidate)==8603 and helper.content_tree(baseline)==BASE_TREE and helper.content_tree(candidate)==CANDIDATE_TREE,'full source inventory Merkle differs')
        report['git_before']=git_state()
        candidate_before=helper.capture(SOURCE,candidate)
        reference_before=helper.capture(REFERENCE,baseline)
        report['candidate_before']=save('candidate-before.json.gz',candidate_before,True)
        report['reference_before']=save('reference-before.json.gz',reference_before,True)
        workflow=load_checked(SOURCE/'.github/workflows/hia-core.yml','d8c89453f4f81244c5442abefa0b51c0145e7cd8')
        text=workflow.decode()
        marker='      - name: Complete original393 Source domain with caller admission and independent readback'
        need(text.count(marker)==1,'original workflow step not unique')
        pos=text.index(marker);end=text.find('\n      - ',pos+len(marker))
        block=text[pos:end if end>=0 else len(text)]
        body=block.split('        run: |\n',1)[1]
        lines=body.splitlines(keepends=True)
        need(all(not line.strip()or line.startswith('          ')for line in lines),'workflow body indentation differs')
        script=''.join(line[10:]if line.startswith('          ')else line for line in lines)
        if not script.endswith('\n'):script+='\n'
        need(script==payload['workflow_script'],'original entire workflow run script differs')
        need('        timeout-minutes: 30\n' in block,'original outer budget differs')
        report['workflow']=pin(workflow)
        report['workflow_block']=save('original-workflow-block.txt',block.encode())
        report['workflow_script']=save('step.sh',script.encode())
        qualifier=(SOURCE/'tools/qualify_hia_current_source_generation.py').read_bytes()
        qtree=ast.parse(qualifier)
        literals={}
        for node in qtree.body:
            if isinstance(node,ast.Assign)and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('EXPECTED_TESTS','ORIGINAL_TIMEOUT','SELECTORS'):
                literals[node.targets[0].id]=ast.literal_eval(node.value)
        need(literals['EXPECTED_TESTS']==393 and literals['ORIGINAL_TIMEOUT']==900 and len(literals['SELECTORS'])==47,'original method inventory/budget differs')
        need("code = child.wait(timeout=3)"in qualifier.decode(),'original timeout cleanup changed')
        report['original_qualifier']=pin(qualifier)
        report['original_selectors']=list(literals['SELECTORS'])
        prior=load_checked(BASE/'host-dependency-report.json','feed2fddcd3d5c9c016b04ca514ba305da48f782')
        prior_report=json.loads(prior)
        need(prior_report['status']=='PASS_EXACT_ORIGINAL_THREE_HOST_DEPENDENCIES'and prior_report['actual_environment']['packages']==EXPECTED,'private original dependency setup incomplete')
        report['private_dependency_setup']=save('host-dependency-report.json',prior)
        python=str(VENV/'bin/python')
        inspect="import importlib.metadata as m,json,sys;print(json.dumps({'python':sys.executable,'packages':{n:m.version(n)for n in ('jsonschema','setuptools','z3-solver')}},sort_keys=True))"
        env={'PATH':str(VENV/'bin')+':/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'}
        check=subprocess.run([python,'-I','-B','-c',inspect],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False,timeout=30)
        report['actual_environment']=save('host-environment.stdout',check.stdout)
        report['actual_environment_stderr']=save('host-environment.stderr',check.stderr)
        need(check.returncode==0 and json.loads(check.stdout)['packages']==EXPECTED,'current private dependency environment differs')
        runtime=OUT/'runtime';runtime.mkdir()
        env.update(RUNNER_TEMP=str(runtime),HEPTA_HIA_CALLER_TERMINAL_SOURCE_EVIDENCE=str(runtime/'hia-caller-terminal-source'),HEPTA_HIA_CALLER_TERMINAL_READBACK_SOURCE_EVIDENCE=str(runtime/'hia-caller-terminal-readback-source'))
        report['env']=env
        report['argv']=['/bin/bash','--noprofile','--norc',str(OUT/'step.sh')]
        report['cwd']=str(SOURCE)
        run_started=time.monotonic_ns()
        with(OUT/'stdout').open('xb')as stdout,(OUT/'stderr').open('xb')as stderr:
            child=subprocess.Popen(report['argv'],cwd=SOURCE,env=env,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True)
            report['child_start']=process_identity(child.pid)
            need(report['child_start']is not None,'original workflow leader identity not captured')
            save('execution-start.json',{'argv':report['argv'],'cwd':report['cwd'],'env':env,'child':report['child_start'],'started_ns':str(run_started)})
            print(json.dumps({'event':'original393_started','pid':child.pid,'original_inner_seconds':900,'workflow_minutes':30,'candidate_tree':CANDIDATE_TREE},sort_keys=True),flush=True)
            timed_out=False
            try:rc=child.wait(timeout=1800)
            except subprocess.TimeoutExpired:
                timed_out=True
                os.killpg(child.pid,signal.SIGKILL)
                rc=child.wait(timeout=3)
            report['returncode']=rc;report['timed_out']=timed_out
            report['elapsed_execution_ns']=str(time.monotonic_ns()-run_started)
            report['workflow_leader_reaped']=True
            report['workflow_leader_after']=process_identity(child.pid)
        report['stdout']=save('stdout-pin.json',pin((OUT/'stdout').read_bytes()))
        report['stderr']=save('stderr-pin.json',pin((OUT/'stderr').read_bytes()))
        result_path=runtime/'hia-retained-original393-source/result.json'
        if result_path.is_file():
            raw=result_path.read_bytes()
            report['original_result']=save('original-result.json',raw)
            result=json.loads(raw)
            report['original_outcome']={k:result.get(k)for k in ('domain','scope','source_head','expected_tests','original_timeout_seconds','returncode','timed_out','elapsed_seconds','reported_tests','reported_unittest_seconds','passed','error','physical_current_source_qualified','current_product_execution_qualified','whole_native_stack_qualified')}
            for name in ('tests.stdout','tests.stderr'):
                path=result_path.parent/name
                if path.is_file():report[name]=save(name,path.read_bytes())
            report['original_gate_passed']=(rc==0 and not timed_out and result.get('passed')is True and result.get('reported_tests')==393 and result.get('source_head')==HEAD and result.get('original_timeout_seconds')==900)
        else:
            report['original_gate_passed']=False
            report['original_result_missing']=True
        report['status']='PASS_ORIGINAL_RETAINED_393_SOURCE_DOMAIN'if report['original_gate_passed']else'FAIL_ORIGINAL_RETAINED_393_SOURCE_DOMAIN'
    except BaseException as exc:
        report['error']={'type':type(exc).__name__,'text':str(exc)}
        raise
    finally:
        try:
            if helper is not None and candidate_before is not None:
                after=helper.capture(SOURCE,candidate)
                report['candidate_after']=save('candidate-after.json.gz',after,True)
                report['candidate_nine_attributes_equal']=after==candidate_before
                need(after==candidate_before,'source content or nine attributes changed during original393')
            if helper is not None and reference_before is not None:
                after=helper.capture(REFERENCE,baseline)
                report['reference_after']=save('reference-after.json.gz',after,True)
                report['reference_nine_attributes_equal']=after==reference_before
                need(after==reference_before,'original reference changed during original393')
            if candidate_before is not None:
                report['git_after']=git_state()
                need(report['git_after']==report['git_before'],'Git source state changed during original393')
        except BaseException as exc:
            report['custody_error']={'type':type(exc).__name__,'text':str(exc)}
            report['status']='FAIL_SOURCE_CUSTODY_AFTER_ORIGINAL_GATE'
        report['elapsed_total_ns']=str(time.monotonic_ns()-start)
        record=save('report.json',report)
        print(json.dumps({'status':report['status'],'report':record,'returncode':report.get('returncode'),'reported_tests':report.get('original_outcome',{}).get('reported_tests')},sort_keys=True),flush=True)
    return 0 if report['status']=='PASS_ORIGINAL_RETAINED_393_SOURCE_DOMAIN'else 1

if __name__=='__main__':raise SystemExit(main())
