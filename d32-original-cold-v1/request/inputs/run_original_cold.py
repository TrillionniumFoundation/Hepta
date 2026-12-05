"""Run one unchanged original full cold gate on the clean actual D32 checkout."""
from pathlib import Path
import gzip,hashlib,importlib.metadata,json,os,resource,shutil,subprocess,sys,time,traceback
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cold_common import (BASE,REFERENCE,VENV,HEAD,TREE,REFERENCE_HEAD,REFERENCE_TREE,
    pin,physical,write_new,save_new,git,check_files,clean,trees)
from decode_cold_receipts import decode_owner

def owner(raw):
    decoded=decode_owner(raw)
    return {**decoded,'success':decoded['status']==0,
            'request_wall_ns':decoded['nested_elapsed_ns'],'cleanup_wall_ns':decoded['cleanup_elapsed_ns']}

def resources():
    value={'unix_ns':time.time_ns(),'monotonic_ns':time.monotonic_ns(),'python':sys.version,
           'cpu_count':os.cpu_count(),'affinity':sorted(os.sched_getaffinity(0)),
           'disk':shutil.disk_usage(BASE)._asdict()}
    for name in ('sys/kernel/random/boot_id','pressure/cpu','pressure/io','pressure/memory','meminfo','loadavg'):
        value[name]=(Path('/proc')/name).read_text()
    return value

def usage():
    row=resource.getrusage(resource.RUSAGE_CHILDREN)
    return {name:getattr(row,name)for name in ('ru_utime','ru_stime','ru_maxrss','ru_inblock','ru_oublock','ru_nvcsw','ru_nivcsw')}

def environment(out,source):
    value={'PATH':str(VENV)+':/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC',
           'PYTHONDONTWRITEBYTECODE':'1','RUNNER_TEMP':str(out/'runtime'),
           'GITHUB_ENV':str(out/'github-env'),'GITHUB_WORKSPACE':str(source),
           'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
    if 'HOME' in os.environ:value['HOME']=os.environ['HOME']
    return value

def tool_identity():
    result={}
    for name,path in (('python',VENV/'python'),('strace',Path('/usr/bin/strace')),
                       ('git',Path('/usr/bin/git')),('bash',Path('/bin/bash'))):
        actual=path.resolve(strict=True);body,stamp=physical(actual)
        result[name]={'requested':str(path),'resolved':str(actual),'pin':pin(body),'stamp':stamp}
    body,stamp=physical(VENV.parent/'pyvenv.cfg');result['pyvenv']={'pin':pin(body),'stamp':stamp}
    script="import importlib.metadata,json,sys; p={};\nfor n in ('setuptools','wheel','z3-solver','jsonschema'):\n try:p[n]=importlib.metadata.version(n)\n except importlib.metadata.PackageNotFoundError:p[n]=None\nprint(json.dumps({'version':sys.version,'executable':sys.executable,'base_executable':sys._base_executable,'prefix':sys.prefix,'packages':p},sort_keys=True))"
    body=subprocess.check_output([str(VENV/'python'),'-I','-B','-c',script],timeout=15)
    result['runtime']=json.loads(body)
    return result

# The complete validation function below is copied verbatim from the previously
# reviewed original cold ABBA reader. Its original full-gate assertions remain.
def validate_case(out,source,head,source_rows,expected_phases,returncode):
    runtime=out/'runtime';inner=runtime/'hia-cold.native-cold'
    owners={}
    for stage in ('toolchain','cold'):
        raw=(inner/stage/'process-owner.receipt').read_bytes()
        owners[stage]=owner(raw)
    observation_raw=(runtime/'hia-cold.native-cold.observer/build.json').read_bytes()
    observation=json.loads(observation_raw)
    assert observation['source_head']==head and len(observation['calls'])==1
    call=observation['calls'][0]
    assert call['label']=='native-owner' and call['terminal'] is True and call['timeout_seconds']==756
    assert call['argv']==[str(source/'native/frontend/linux-x86_64/bin/hia-native-distribution'),
                         '--source',str(source),'--bootstrap',str(source/'native/bootstrap/linux-x86_64/bin'),
                         '--frontend',str(source/'native/frontend/linux-x86_64/bin'),'--output',str(inner),'--cold-only']
    for label in ('stdout','stderr'):
        raw=(runtime/('hia-cold.native-cold.observer/native-owner.'+label)).read_bytes()
        assert {k:pin(raw)[k] for k in ('bytes','sha256')}==call[label]
    result={'owners':owners,'observer':observation,'observer_raw':pin(observation_raw),
            'complete_cleanup':True,'whole_original_cold_qualified':False}
    if returncode!=0:
        assert call['returncode']!=0
        result['original_gate_failure']=True
        return result
    assert call['returncode']==0 and observation['passed'] and all(row['success'] for row in owners.values())
    cold_raw=(runtime/'hia-cold.json').read_bytes()
    assert cold_raw==(inner/'cold/final-cold.json').read_bytes()
    cold=json.loads(cold_raw)
    assert cold['status']=='NATIVE_COLD_SELFHOST_REPLAY_PASS' and cold['returncode']==0
    assert (cold['qualification_wall_limit_seconds'],cold['cleanup_wall_limit_seconds'])==(180,3)
    assert cold['nested_wall_elapsed_ns']==owners['cold']['request_wall_ns']
    assert cold['cleanup_wall_elapsed_ns']==owners['cold']['cleanup_wall_ns']
    assert all(value is True for value in cold['checks'].values())
    assert len(cold['phases'])==60 and sum(row['node_count'] for row in cold['phases'])==479882
    phase_fields=('id','kind','family','label','plan_sha256','node_count')
    assert [{k:r[k] for k in phase_fields} for r in cold['phases']]==expected_phases
    assert all(r['returncode']==0 and r['nodes_retained']==r['node_count'] and r['cleanup_complete'] and r['sealed'] for r in cold['phases'])
    assert cold['scheduler']['phase_workers']==2 and cold['scheduler']['archive_workers']==1
    assert cold['scheduler']['max_pending_archives']==2 and cold['scheduler']['max_unsealed_phases']==4
    assert len(cold['qualification_families'])==19 and all(r['original'] and r['modified'] for r in cold['qualification_families'].values())
    rows={r['path']:r for r in source_rows}
    assert len(cold['source_manifest'])==1897
    assert all(rows[name]['sha256']==value for name,value in cold['source_manifest'].items())
    generation_raw=(runtime/'hia-cold.generations.json').read_bytes();generation=json.loads(generation_raw)
    assert generation['source_head']==head and generation['location_index_only'] is True and generation['hosted_qualification_claimed'] is False
    assert generation['native_report']=={'path':str(runtime/'hia-cold.json'),**{k:pin(cold_raw)[k] for k in ('bytes','sha256')}}
    assert [r['name'] for r in generation['generations']]==['B1','B2','B3']
    produced=[]
    for row in generation['generations']:
        path=Path(row['produced_image']);assert path.is_relative_to(inner)
        raw,stamp=physical(path)
        assert len(raw)==row['produced_bytes'] and pin(raw)['sha256']==row['produced_sha256']
        produced.append({'path':str(path),'pin':pin(raw),'stamp':stamp})
    assert len({r['pin']['sha256'] for r in produced})==1
    result.update(whole_original_cold_qualified=True,cold_report=pin(cold_raw),generation_index=pin(generation_raw),
                  generations=produced,phases=cold['phases'],scheduler=cold['scheduler'],checks=cold['checks'],
                  source_count=1897,generation_sha256=cold['generation_sha256'],
                  modified_generation_sha256=cold['modified_generation_sha256'])
    return result


def main():
    assert len(sys.argv)==3 and HERE==BASE/'inputs'
    request_raw,unused=physical(HERE/'materialization-input.json')
    assert len(request_raw)==int(sys.argv[1]) and pin(request_raw)['sha256']==sys.argv[2]
    request=json.loads(request_raw)
    materialization_raw,unused=physical(BASE/'materialization-result.json')
    materialization=json.loads(materialization_raw)
    assert materialization['passed'] and materialization['request']==pin(request_raw) and not materialization['native_executed']
    assert materialization['head']==HEAD and materialization['tree']==TREE
    assert materialization['source_files']==8603 and materialization['source_bytes']==request['candidate']['bytes']
    inventories={}
    for name,key in (('candidate-inventory.json','candidate'),('baseline-inventory.json','reference')):
        body,unused=physical(HERE/name);assert pin(body)==request[key]['inventory']
        inventories[key]=json.loads(body);assert trees(inventories[key])[0]==request[key]['tree']
    rows=inventories['candidate'];reference_rows=inventories['reference']
    source=BASE/'source';out=BASE/'original-cold-v1'
    clean(source,HEAD,TREE);clean(REFERENCE,REFERENCE_HEAD,REFERENCE_TREE)
    before=check_files(source,rows);reference_before=check_files(REFERENCE,reference_rows)
    old_refs=git(REFERENCE,'for-each-ref','--format=%(refname) %(objectname)')
    original,unused=physical(HERE/'original-cold.sh')
    assert pin(original)==request['original_cold_script'] and len(original)==569
    assert pin(original)['sha256']=='7088d078d3f7c5e8f59dd16a343b89b2fc46e8135fdef60545d544eb844f7dce'
    assert pin((source/'.github/workflows/hia-core.yml').read_bytes())==request['original_workflow']
    assert pin((source/'tools/generate_hia_cold_replay_owner.py').read_bytes())['git_blob']=='37283df71cac4ed842bd8545f56c7ee159452094'
    assert pin((source/'tools/build_hia_native_distribution.py').read_bytes())['git_blob']=='0951785a6e540c24e4f763438be8f2af2f3936b0'
    assert pin((source/'tools/replay_hia_native_cold.py').read_bytes())['git_blob']=='e7397c3127dfb3ed95d2a797cb95a83a1375b99b'
    phase_raw,unused=physical(HERE/'expected-phases.json');assert pin(phase_raw)==request['expected_phases']
    phases=json.loads(phase_raw);assert len(phases)==60 and sum(r['node_count']for r in phases)==479882
    binding_raw,unused=physical(HERE/'phase-source-binding.json')
    assert pin(binding_raw)==request['phase_source_binding']
    bindings=json.loads(binding_raw);assert [row['phase']for row in bindings]==phases
    source_rows={row['path']:row for row in rows}
    assert all(row['frozen_matching_paths'] and all(source_rows[path]['sha256']==row['phase']['plan_sha256']
        for path in row['frozen_matching_paths'])for row in bindings)
    out.mkdir(mode=0o700,exist_ok=False);(out/'runtime').mkdir(mode=0o700)
    write_new(out/'original-cold.sh',original);write_new(out/'github-env',b'')
    tools=tool_identity();save_new(out/'tools-before.json',tools);save_new(out/'resources-before.json',resources())
    env=environment(out,source);command=['/bin/bash','--noprofile','--norc','-e','-o','pipefail',str(out/'original-cold.sh')]
    actual_request={'schema':'hepta.d32.original-full-cold-request.v1','source_head':HEAD,'source_tree':TREE,
        'command':command,'cwd':str(source),'environment':env,'materialization_report':pin(materialization_raw),
        'input':pin(request_raw),'original_script':pin(original),'qualification_seconds':180,'cleanup_seconds':3,
        'native_observer_seconds':756,'transport_outer_seconds':900,'phase_count':60,'nodes':479882,
        'phase_workers':2,'archive_workers':1,'host_domain':'pocket4','same_github_runner_claimed':False,
        'home_is_inherited_unchanged_not_reassigned':True,'native_environment_is_unchanged_original_adapter':True,
        'started_ns':time.time_ns(),'specialized_worker43_or_dynamic_alias_experiment':False}
    save_new(out/'request.json',actual_request)
    report={'schema':'hepta.d32.original-full-cold-result.v1','source_head':HEAD,'source_tree':TREE,
        'status':'NOT_COMPLETE','whole_original_cold_qualified':False,'whole_ci_qualified':False,
        'installed_image_qualified':False,'performance_gain_claimed':False,
        'historical_failures_reclassified':False,'materialization_elapsed_ns':materialization['elapsed_ns']}
    started=time.monotonic_ns()
    try:
        before_usage=usage()
        print(json.dumps({'stage':'STARTED','head':HEAD,'source_tree':TREE,'original_work_seconds':180,'cleanup_seconds':3}),flush=True)
        with (out/'stdout.bin').open('xb')as stdout,(out/'stderr.bin').open('xb')as stderr:
            child=subprocess.Popen(command,cwd=source,env=env,stdout=stdout,stderr=stderr)
            report['workflow_pid']=child.pid
            try:report['workflow_start_stat']=(Path('/proc')/str(child.pid)/'stat').read_text()
            except FileNotFoundError:report['workflow_start_stat']=None
            returncode=child.wait()
            stdout.flush();stderr.flush();os.fsync(stdout.fileno());os.fsync(stderr.fileno())
        report.update(returncode=returncode,original_command_elapsed_ns=time.monotonic_ns()-started,
            workflow_leader_reaped=True,rusage_children_before=before_usage,rusage_children_after=usage(),
            rusage_maxrss_is_cumulative_children_high_water_not_per_gate_peak=True,
            stdout=pin((out/'stdout.bin').read_bytes()),stderr=pin((out/'stderr.bin').read_bytes()))
        raw_owner_records={}
        for label in ('toolchain','cold'):
            path=out/'runtime/hia-cold.native-cold'/label/'process-owner.receipt'
            if path.is_file():
                body=path.read_bytes();raw_owner_records[label]={'path':str(path),**pin(body),'raw_hex':body.hex()}
            else:raw_owner_records[label]={'path':str(path),'absent':True}
        report['complete_original_owner_bytes']=raw_owner_records
        try:
            report['readback']=validate_case(out,source,HEAD,rows,phases,returncode)
            report['whole_original_cold_qualified']=report['readback']['whole_original_cold_qualified']
            report['status']='PASS_COMPLETE_ORIGINAL_COLD' if report['whole_original_cold_qualified'] else 'ORIGINAL_GATE_FAILURE_WITH_CLEANUP'
        except BaseException:
            report['status']='ORIGINAL_GATE_RESULT_WITH_READBACK_HOLD';report['readback_error']=traceback.format_exc()
        after=check_files(source,rows);assert after==before;clean(source,HEAD,TREE)
        assert check_files(REFERENCE,reference_rows)==reference_before;clean(REFERENCE,REFERENCE_HEAD,REFERENCE_TREE)
        assert git(REFERENCE,'for-each-ref','--format=%(refname) %(objectname)')==old_refs
        assert tool_identity()==tools
        for name,value in (('source-before.json.gz',before),('source-after.json.gz',after),('reference-before-after.json.gz',reference_before)):
            body=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode();packed=gzip.compress(body,mtime=0)
            write_new(out/name,packed);report[name]={'stored':pin(packed),'decoded':pin(body)}
        report['all8603_source_bytes_modes_nine_fields_and_reference_refs_unchanged']=True
        report['all_tools_unchanged']=True
    except BaseException:
        report['status']='EXECUTION_OR_CUSTODY_HOLD';report['error']=traceback.format_exc();raise
    finally:
        save_new(out/'resources-after.json',resources());report['elapsed_total_ns']=time.monotonic_ns()-started
        save_new(out/'result.json',report)
        print(json.dumps({'stage':'COMPLETED','status':report['status'],'returncode':report.get('returncode'),
            'whole_original_cold_qualified':report['whole_original_cold_qualified'],'report':pin((out/'result.json').read_bytes())}),flush=True)
    raise SystemExit(0 if report['status']=='PASS_COMPLETE_ORIGINAL_COLD' else 1)
if __name__=='__main__':main()
