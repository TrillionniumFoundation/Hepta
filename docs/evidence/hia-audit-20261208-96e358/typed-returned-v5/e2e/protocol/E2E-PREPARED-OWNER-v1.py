from pathlib import Path
from hashlib import sha1, sha256
import argparse, ctypes, io, json, os, signal, stat, subprocess, sys, tarfile, time, traceback

class WorkflowInterrupted(BaseException):
    pass

class WorkflowProcessOwner:
    """Ordinary Linux descendants; no privileged/PID-namespace isolation claim.

    Uses the repository owner's single-threaded subreaper, retained waitid
    identity and final ECHILD mechanism. This is an audit wrapper owner; the
    product's separate 180+3 second owner and its interface remain unchanged.
    """

    def __init__(self):
        self.enabled = False
        self.cleaning = False
        self.hold = False
        self.signals = []
        assert sys.platform == 'linux' and hasattr(os, 'WNOWAIT')
        assert signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL
        assert not self.children(), 'fresh workflow owner already has children'
        try:
            os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        except ChildProcessError:
            pass
        else:
            raise RuntimeError('fresh workflow owner lacks kernel ECHILD')
        parent = os.getppid()
        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl.restype = ctypes.c_int
        assert libc.prctl(36, 1, 0, 0, 0) == 0, 'subreaper unavailable'
        observed = ctypes.c_int()
        assert libc.prctl(37, ctypes.byref(observed), 0, 0, 0) == 0 and observed.value == 1
        self.enabled = True
        for number in (signal.SIGTERM, signal.SIGINT):
            signal.signal(number, self.interrupt)
        assert libc.prctl(1, signal.SIGTERM, 0, 0, 0) == 0, 'parent-death notification unavailable'
        assert os.getppid() == parent, 'workflow owner parent changed'

    def interrupt(self, number, _frame):
        self.signals.append(number)
        if not self.cleaning:
            raise WorkflowInterrupted('received signal %d' % number)

    @staticmethod
    def identity(pid):
        raw = Path('/proc/%d/stat' % pid).read_bytes()
        assert len(raw) <= 65536 and raw.startswith((str(pid) + ' (').encode())
        end = raw.rfind(b')')
        fields = raw[end + 2:].split()
        assert end >= 0 and len(fields) >= 20
        return {'pid': pid, 'ppid': int(fields[1]), 'pgid': int(fields[2]),
                'sid': int(fields[3]), 'start_ticks': int(fields[19])}

    @classmethod
    def children(cls):
        tasks = list(Path('/proc/self/task').iterdir())
        assert len(tasks) == 1 and tasks[0].name == str(os.getpid()), 'owner must remain single-threaded'
        entries = [p for p in Path('/proc').iterdir() if p.name.isdigit()]
        assert len(entries) <= 16384, 'process metadata enumeration bound exceeded'
        result = []
        for entry in entries:
            try:
                item = cls.identity(int(entry.name))
            except (FileNotFoundError, ProcessLookupError):
                continue
            if item['ppid'] == os.getpid():
                result.append(item)
        assert len(result) <= 4096, 'owned child bound exceeded'
        return result

    def finish(self, child=None):
        if self.hold:
            return {'complete': False, 'observed_echild': False,
                    'external_operator_unit_cleanup_required': True,
                    'error': 'earlier cleanup could not confirm the owned tree is empty'}
        began = time.monotonic()
        end = began + 3.0
        result = {'mechanism': 'Linux subreaper + waitid(WNOWAIT) + terminal ECHILD',
                  'cleanup_budget_seconds': 3, 'complete': False, 'observed_echild': False,
                  'live_children_killed': [], 'reaped': [], 'errors': []}
        signalled = set()
        self.cleaning = True
        try:
            assert self.enabled, 'subreaper was not enabled'
            while time.monotonic() < end:
                for item in self.children():
                    assert time.monotonic() < end, 'cleanup deadline expired'
                    pid, key = item['pid'], (item['pid'], item['start_ticks'])
                    # No handler/thread reaps here. The unreaped direct-child
                    # identity prevents PID reuse between observation and kill.
                    info = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    if info is None and key not in signalled:
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            assert os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None
                        signalled.add(key)
                        result['live_children_killed'].append(item)
                while time.monotonic() < end:
                    try:
                        info = os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    except ChildProcessError:
                        result['observed_echild'] = True
                        break
                    if info is None:
                        break
                    item = self.identity(info.si_pid)
                    assert item['ppid'] == os.getpid()
                    pid, status = os.waitpid(info.si_pid, os.WNOHANG)
                    assert pid == info.si_pid
                    code = os.waitstatus_to_exitcode(status)
                    result['reaped'].append(dict(item, returncode=code))
                    assert len(result['reaped']) <= 16384, 'cleanup event bound exceeded'
                    if child is not None and pid == child.pid:
                        child.returncode = code
                if result['observed_echild']:
                    break
                time.sleep(min(0.01, max(0.0, end - time.monotonic())))
            result['remaining_direct_children'] = self.children()
            result['complete'] = bool(result['observed_echild'] and not result['remaining_direct_children']
                                      and time.monotonic() <= end)
        except BaseException as error:
            result['errors'].append(type(error).__name__ + ': ' + str(error))
        finally:
            result['elapsed_seconds'] = time.monotonic() - began
            result['complete'] = bool(result['complete'] and not result['errors']
                                      and result['elapsed_seconds'] <= 3.0)
            result['interrupted_signals'] = list(self.signals)
            result['external_operator_unit_cleanup_required'] = not result['complete']
            self.hold = not result['complete']
            self.cleaning = False
        return result


def pin(raw):
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}

def physical(info):
    return (info.st_dev,info.st_ino,info.st_mode,info.st_nlink,info.st_uid,info.st_gid,
            info.st_size,info.st_mtime_ns,info.st_ctime_ns)

def read_file(path, limit):
    path=Path(path)
    assert path.is_absolute() and '..' not in path.parts and type(limit) is int and limit>=0
    directory=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
    try:
        for part in path.parts[1:-1]:
            following=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=directory)
            os.close(directory);directory=following
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=directory)
        try:
            first=os.fstat(fd)
            assert stat.S_ISREG(first.st_mode) and first.st_nlink==1 and first.st_uid in (0,os.getuid())
            assert not first.st_mode&0o022 and 0<=first.st_size<=limit
            chunks=[];left=first.st_size+1
            while left:
                raw=os.read(fd,min(left,65536))
                if not raw:break
                chunks.append(raw);left-=len(raw)
            raw=b''.join(chunks)
            assert len(raw)==first.st_size and physical(os.fstat(fd))==physical(first)
            assert physical(os.stat(path.name,dir_fd=directory,follow_symlinks=False))==physical(first)
            return raw,physical(first)
        finally:os.close(fd)
    finally:os.close(directory)

def write_new(path,raw,mode=0o600):
    path=Path(path)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,mode)
    with os.fdopen(fd,'wb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert read_file(path,len(raw))[0]==raw
    return pin(raw)

def write_json(path,value):
    return write_new(path,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())

def remaining():
    value=deadline-time.monotonic()
    if value<=0:raise TimeoutError('new record E2E component aggregate 300 seconds expired')
    return value

def git(*args):
    result=subprocess.run(['/usr/bin/git','--no-replace-objects','-c','diff.autoRefreshIndex=false','-C',str(source),*args],
                          env=env,capture_output=True,timeout=remaining(),start_new_session=True)
    if result.stderr:
        report['git_stderr_observations'].append({'args':list(args),'stderr':result.stderr.decode('utf-8','replace')})
    assert result.returncode==0,(args,result.returncode,result.stderr)
    return result.stdout

def inventory(directory, *, exclude_git=False):
    assert directory.is_absolute() and directory.resolve(strict=True)==directory
    names=[]
    for current,folders,files in os.walk(directory,followlinks=False):
        remaining();current=Path(current)
        if exclude_git and current==directory:folders[:]=[n for n in folders if n!='.git']
        for name in folders:
            mode=(current/name).lstat().st_mode
            assert stat.S_ISDIR(mode) and not stat.S_ISLNK(mode)
        for name in files:
            path=current/name;mode=path.lstat().st_mode
            assert stat.S_ISREG(mode) and not stat.S_ISLNK(mode)
            names.append(path.relative_to(directory).as_posix())
        assert len(names)<=100000
    return sorted(names)

def source_capture(new_files):
    assert git('rev-parse','--show-toplevel').decode().strip()==str(source)
    assert git('rev-parse','HEAD').decode().strip()==baseline['head']
    assert git('rev-parse','HEAD^{tree}').decode().strip()==baseline['tree']
    assert git('write-tree').decode().strip()==baseline['tree']
    raw=git('cat-file','commit',baseline['head'])
    assert pin(raw)==baseline['raw_commit']
    assert sha1(b'commit '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==baseline['head']
    headers=raw.split(b'\n\n',1)[0].splitlines()
    assert [v for v in headers if v.startswith(b'tree ')]==[('tree '+baseline['tree']).encode()]
    assert [v for v in headers if v.startswith(b'parent ')]==[('parent '+baseline['parent']).encode()]
    staged={}
    for item in git('ls-files','--stage','-z').split(b'\0'):
        if not item:continue
        meta,name=item.split(b'\t',1);mode,blob,stage=meta.decode().split();name=name.decode()
        assert stage=='0' and name not in staged
        staged[name]={'git_mode':mode,'git_blob':blob}
    assert staged=={name:{'git_mode':v['git_mode'],'git_blob':v['git_blob']} for name,v in base_rows.items()}
    status=git('status','--porcelain=v1','--untracked-files=all','-z')
    assert all(line in {b'?? '+name.encode() for name in new_files} for line in status.split(b'\0') if line)
    expected={**base_rows,**{name:{**row,'mode':0o644,'git_mode':'100644'} for name,row in new_files.items()}}
    assert inventory(source,exclude_git=True)==sorted(expected)
    actual={}
    for name,row in sorted(expected.items()):
        remaining();body,identity=read_file(source/name,row['bytes'])
        assert pin(body)=={'bytes':row['bytes'],'sha256':row['sha256']}
        assert stat.S_IMODE(identity[2])==row['mode']
        assert sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==row['git_blob']
        actual[name]={**pin(body),'git_blob':row['git_blob'],'git_mode':row['git_mode'],
                      'mode':row['mode'],'physical':list(identity)}
    rawindex,_=read_file(source/'.git/index',16<<20)
    return {'head':baseline['head'],'tree':baseline['tree'],'parent':baseline['parent'],
            'raw_commit':pin(raw),'staged':staged,'status_hex':status.hex(),'files':actual,
            'raw_index_observation_only':pin(rawindex)}

def semantic_source(value):
    return {key:item for key,item in value.items() if key!='raw_index_observation_only'}

def regular_tree(directory):
    rows={}
    for name in inventory(directory):
        remaining();raw,identity=read_file(directory/name,512<<20)
        rows[name]={**pin(raw),'physical':list(identity)}
    return rows

def environment_capture(directory):
    assert directory.is_absolute() and directory.resolve(strict=True)==directory
    rows={}
    for current,folders,files in os.walk(directory,followlinks=False):
        remaining();current=Path(current)
        for name in sorted(set(folders+files)):
            path=current/name;rel=path.relative_to(directory).as_posix();before=path.lstat()
            if stat.S_ISLNK(before.st_mode):
                target=os.readlink(path)
                assert physical(path.lstat())==physical(before)
                rows[rel]={'kind':'symlink','target':target,'physical':list(physical(before))}
            elif stat.S_ISDIR(before.st_mode):
                rows[rel]={'kind':'directory','mode':stat.S_IMODE(before.st_mode)}
            else:
                raw,identity=read_file(path,512<<20)
                rows[rel]={'kind':'regular',**pin(raw),'physical':list(identity)}
        assert len(rows)<=100000
    assert rows
    executable=Path(sys.executable).resolve(strict=True);raw,identity=read_file(executable,64<<20)
    return {'venv_files':rows,'interpreter':{'path':str(executable),**pin(raw),'physical':list(identity)},
            'scope':'COMPLETE_PRIVATE_VENV_AND_INTERPRETER_FILE; NOT_ALL_SYSTEM_STDLIB_OR_LOADER'}

def products_capture():
    rows={}
    for role,item in baseline['products'].items():
        remaining();raw,identity=read_file(Path(item['path']),item['bytes'])
        assert pin(raw)=={'bytes':item['bytes'],'sha256':item['sha256']}
        assert stat.S_IMODE(identity[2])==item['mode']
        rows[role]={'path':item['path'],**pin(raw),'physical':list(identity)}
    return rows

def phase(label,argv):
    began=time.monotonic();child=None
    item={'label':label,'argv':argv,'started_monotonic':began,'passed':False,'errors':[]}
    report['steps'].append(item)
    stdout=out/(label+'.stdout');stderr=out/(label+'.stderr')
    try:
        with stdout.open('xb') as first,stderr.open('xb') as second:
            remaining()
            child=subprocess.Popen(argv,cwd=source,env=env,stdout=first,stderr=second,start_new_session=True)
            item['pid']=child.pid
            child.wait(timeout=remaining())
            item['returncode']=child.returncode
            assert child.returncode==0,'component phase returned nonzero'
    except BaseException:
        item['errors'].append(traceback.format_exc())
        raise
    finally:
        cleanup=owner.finish(child);item['process_owner']=cleanup
        for key,path in (('stdout',stdout),('stderr',stderr)):
            try:
                remaining();raw,identity=read_file(path,64<<20)
                item[key]={'path':str(path),**pin(raw),'physical':list(identity)}
            except BaseException:
                item[key+'_capture_error']=traceback.format_exc()
        item['elapsed_seconds']=time.monotonic()-began
        item['passed']=bool(not item['errors'] and item.get('returncode')==0 and cleanup['complete']
                            and cleanup['observed_echild'] and not cleanup['live_children_killed']
                            and 'stdout' in item and 'stderr' in item and time.monotonic()<=deadline)
        write_json(out/(label+'.RESULT.json'),item)
    assert item['passed'],item
    remaining()

def main():
    global baseline,source,base_rows,env,deadline,out,owner,report
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--baseline-sha256',required=True);p.add_argument('--runner-sha256',required=True);a=p.parse_args()
    assert sys.flags.isolated==1 and sys.flags.optimize==0 and sys.dont_write_bytecode and sys.version_info[:3]==(3,14,4)
    os.umask(0o022);began=time.monotonic();deadline=began+300;owner=None;captured=False
    baseline_raw,baseline_identity=read_file(a.baseline,65536);assert sha256(baseline_raw).hexdigest()==a.baseline_sha256
    baseline=json.loads(baseline_raw)
    assert baseline['budgets']=={'aggregate_seconds':300,'supervisor_seconds':330,'each_original_native_compile_seconds':20,'each_nominal_subprocess_seconds':30,'actual_machine_call_seconds':20,'process_cleanup_seconds':3}
    source=Path(baseline['source']);out=Path(baseline['output']);out.mkdir(mode=0o700)
    assert Path(sys.executable)==Path(baseline['python']) and Path(sys.prefix)==Path(baseline['venv'])
    cleared=[key for key in os.environ if key.startswith(('GIT_','HIA_','HEPTA_HIA_')) or key in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE','PYTHONPYCACHEPREFIX')]
    env={key:value for key,value in os.environ.items() if key not in cleared}
    env.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
    (out/'tmp').mkdir(mode=0o700);env['TMPDIR']=str(out/'tmp');env['PATH']=''
    report={'schema':'hepta.audit.returned-workspace-machine-functional-component.v1','passed':False,
            'scope':'ONE_NATIVE_RETURNED_LOAN_FUNCTIONAL_PROGRAM_AND_TWO_NOMINAL_REFUSALS; PUBLISHED_0745_PLUS_14_FILES; DEVELOPMENT_ONLY',
            'base_head':baseline['head'],'base_tree':baseline['tree'],'base_parent':baseline['parent'],
            'source':str(source),'source_file_count':9372,'source_bytes':605946454,'aggregate_budget_seconds':300,
            'original_compile_seconds':20,'nominal_call_seconds':30,'actual_machine_call_seconds':20,
            'new_source_matching_cold':False,'whole_language_selfhost_qualified':False,'single_executable_pipeline':False,
            'github_actions_executed':False,'production_activated':False,'performance_or_ABI_research':False,
            'cleared_inherited_keys':cleared,'steps':[],'errors':[],'git_stderr_observations':[]}
    try:
        owner=WorkflowProcessOwner()
        own=read_file(Path(__file__).resolve(strict=True),65536);assert sha256(own[0]).hexdigest()==a.runner_sha256
        driver=read_file(Path(baseline['component_driver']['path']),65536);assert pin(driver[0])=={k:baseline['component_driver'][k] for k in ('bytes','sha256')}
        specimen=read_file(Path(baseline['input']['path']),65536);assert pin(specimen[0])=={k:baseline['input'][k] for k in ('bytes','sha256')}
        refused_specimens=[read_file(Path(row['path']),65536) for row in baseline['refused_inputs']]
        assert len(refused_specimens)==2
        assert all(pin(value[0])=={k:row[k] for k in ('bytes','sha256')} for row,value in zip(baseline['refused_inputs'],refused_specimens))
        map_before=read_file(Path(baseline['original_map']['path']),4<<20);assert pin(map_before[0])=={k:baseline['original_map'][k] for k in ('bytes','sha256')}
        original=json.loads(map_before[0]);assert original['head']==baseline['head'] and original['tree']==baseline['tree']
        base_rows={row['path']:row for row in original['files']};assert len(base_rows)==9358 and sum(v['bytes'] for v in base_rows.values())==604161609
        before=source_capture(baseline['new_files']);assert len(before['files'])==9372 and sum(v['bytes'] for v in before['files'].values())==605946454
        report['source_before']=write_json(out/'INPUTS-before.json',before);captured=True
        for name,row in baseline['e2e_original_source_pins'].items():
            assert pin(read_file(source/name,row['bytes'])[0])=={k:row[k] for k in ('bytes','sha256')}
        environment=environment_capture(Path(baseline['venv']));report['environment_before']=write_json(out/'ENVIRONMENT-before.json',environment)
        products=products_capture();report['products_before']=write_json(out/'PRODUCTS-before.json',products)
        code="import sys,json,importlib.metadata,z3,jsonschema; assert sys.version_info[:3]==(3,14,4); print(json.dumps({'version':sys.version,'executable':sys.executable,'prefix':sys.prefix,'z3_runtime':z3.get_version_string(),'dependencies':{k:importlib.metadata.version(k) for k in ['setuptools','wheel','z3-solver','jsonschema']}}))"
        phase('00-environment',[baseline['python'],'-I','-B','-c',code])
        identity=json.loads(read_file(out/'00-environment.stdout',65536)[0]);assert identity['dependencies']=={'setuptools':'78.1.1','wheel':'0.46.3','z3-solver':'4.15.4.0','jsonschema':'4.26.0'}
        assert identity['executable']==baseline['python'] and identity['prefix']==baseline['venv'];report['actual_python']=identity
        command=[baseline['python'],'-I','-B',baseline['component_driver']['path'],'--baseline',str(a.baseline),'--mode']
        phase('01-support-native-compiles',command+['build'])
        support=json.loads(read_file(out/'support/SUPPORT-RESULT.json',65536)[0]);assert support['passed'] and set(support['roles'])=={'frontend','shared-linker'}
        for value in support['roles'].values():
            receipt=value['native_compile_receipt'];assert receipt['status']=='returned' and receipt['source_unchanged'] and receipt['forbidden_compiler_modules_loaded']==[] and receipt['wall_elapsed_ns']<20_000_000_000
        support_before=regular_tree(out/'support');report['support_before']=write_json(out/'SUPPORT-before.json',support_before)
        phase('02-typed-json-to-native-ELF',command+['pipeline'])
        pipeline=json.loads(read_file(out/'pipeline/PIPELINE-RESULT.json',65536)[0]);assert pipeline['passed'] and pipeline['native_json_frontend'] and pipeline['native_machine_code_emission'] and pipeline['native_shared_linker']
        assert pipeline['primitive_core']==baseline['prior_actual_primitive_core'] and pipeline['input']=={k:baseline['input'][k] for k in ('bytes','sha256')}
        assert pipeline['shared_elf_inspection']['dynamic_exports']==['main'] and pipeline['shared_elf_inspection']['unresolved_imports']==['calloc','free']
        assert pipeline['object_inspection']['undefined']==['calloc','free']
        assert pipeline['external_allocator_and_dynamic_loader_in_trusted_runtime'] is True and pipeline['freestanding_allocation'] is False
        assert pipeline['system_C_compiler_or_linker'] is False and pipeline['host_IR_resolver_or_emitter'] is False
        refusal=json.loads(read_file(out/'pipeline/RETURNED-REFUSAL-RESULT.json',65536)[0])
        assert refusal['passed'] and refusal['native_refused_programs']==2 and refusal['all_refused_before_program_compile']
        assert len(refusal['cases'])==2
        for item,expected in zip(refusal['cases'],baseline['refused_inputs']):
            assert item['passed'] and item['stage']=='nominal' and item['case']==expected['case']
            assert item['input']=={k:expected[k] for k in ('bytes','sha256')}
            assert item['expected_diagnostic']==expected['diagnostic']
            assert item['actual_refusal']==expected['diagnostic']['code']+': '+expected['diagnostic']['message']
            assert not item['program_compile_started'] and not item['object_or_library_created']
            assert item['exact_native_stdin_and_stdout_retained']
        report['returned_refusal_result']=pin(read_file(out/'pipeline/RETURNED-REFUSAL-RESULT.json',65536)[0])
        pipeline_before=regular_tree(out/'pipeline');report['pipeline_before']=write_json(out/'PIPELINE-before.json',pipeline_before)
        phase('03-actual-native-entry',command+['execute'])
        execution=json.loads(read_file(out/'EXECUTION-RESULT.json',65536)[0]);assert execution['passed'] and execution['returncode']==0 and execution['execution_timeout_seconds']==20
        call=execution['actual_call'];assert call['passed'] and call['actual']==call['expected']==call['argument']==42 and call['actual_ctypes_machine_code_call']
        assert call['native_shared_library']=={k:pipeline['shared_library'][k] for k in ('bytes','sha256')}
        assert call['private_library_exports_absent']==['read_leaf','read_envelope','mut_leaf','mut_envelope','f1','f2','f3','f4'] and call['sealed_memfd']
        report['actual_functional_programs']=1;report['actual_argument']=42;report['actual_return_value']=42
        report['source_case']='three_module_nested_mutable_then_read_return';report['native_refused_programs']=2;report['actual_new_native_compile_calls']=3
        report['native_type_policy_before_erasure']=True;report['entry_only_dynamic_export']=['main']
        report['native_pipeline_result']=pin(read_file(out/'pipeline/PIPELINE-RESULT.json',65536)[0]);report['actual_execution_result']=pin(read_file(out/'EXECUTION-RESULT.json',65536)[0])
        support_after=regular_tree(out/'support');pipeline_after=regular_tree(out/'pipeline')
        assert support_after==support_before and pipeline_after==pipeline_before
        report['support_after']=write_json(out/'SUPPORT-after.json',support_after);report['pipeline_after']=write_json(out/'PIPELINE-after.json',pipeline_after)
        after_environment=environment_capture(Path(baseline['venv']));report['environment_after']=write_json(out/'ENVIRONMENT-after.json',after_environment);assert after_environment==environment
        after_products=products_capture();report['products_after']=write_json(out/'PRODUCTS-after.json',after_products);assert after_products==products
        assert read_file(a.baseline,65536)==(baseline_raw,baseline_identity) and read_file(Path(__file__).resolve(strict=True),65536)==own
        assert read_file(Path(baseline['component_driver']['path']),65536)==driver and read_file(Path(baseline['input']['path']),65536)==specimen
        assert all(read_file(Path(row['path']),65536)==saved for row,saved in zip(baseline['refused_inputs'],refused_specimens))
        assert read_file(Path(baseline['original_map']['path']),4<<20)==map_before
        after=source_capture(baseline['new_files']);report['source_after']=write_json(out/'INPUTS-after.json',after);assert semantic_source(after)==semantic_source(before)
        report['raw_index_before_observation']=before['raw_index_observation_only'];report['raw_index_after_observation']=after['raw_index_observation_only']
        report['full_source_environment_products_unchanged']=True
        remaining();report['passed']=True
    except BaseException:report['errors'].append(traceback.format_exc())
    finally:
        if not report['passed'] and captured:
            for label,read in (('failure_source_after',lambda:source_capture(baseline['new_files'])),('failure_environment_after',lambda:environment_capture(Path(baseline['venv']))),('failure_products_after',products_capture)):
                try:remaining();value=read();report[label]=write_json(out/(label+'.json'),value)
                except BaseException:report[label+'_error']=traceback.format_exc()
        report['terminal_process_owner']=owner.finish() if owner else {'complete':False,'observed_echild':False}
        cleanup=report['terminal_process_owner'];report['elapsed_seconds']=time.monotonic()-began
        report['passed']=bool(report['passed'] and not report['errors'] and cleanup['complete'] and cleanup['observed_echild'] and not cleanup.get('live_children_killed') and report['elapsed_seconds']<=300)
        result_pin=write_json(out/'RESULT.json',report);print(json.dumps({'passed':report['passed'],'result':result_pin,'output':str(out)}),flush=True)
    return 0 if report['passed'] and time.monotonic()<=deadline else 1

if __name__=='__main__':raise SystemExit(main())
