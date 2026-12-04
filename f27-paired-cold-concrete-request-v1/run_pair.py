"""Run the unchanged original cold gate once per clean D26,D27,D27,D26 checkout."""
from pathlib import Path
import hashlib
import json
import os
import resource
import subprocess
import sys
import time
import traceback

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pair_common import (BASE,REFERENCE,VENV,F26,F26_TREE,ORIGINAL_COLD_SHA,OWNER_SOURCE_SHA,
                         pin,physical,write_new,save_new,git,check_files,clean,owner,trees)


def usage():
    row=resource.getrusage(resource.RUSAGE_CHILDREN)
    return {name:getattr(row,name) for name in ('ru_utime','ru_stime','ru_maxrss','ru_inblock','ru_oublock','ru_nvcsw','ru_nivcsw')}


def environment(out,source):
    # Same environment as original F26 five-step driver3970; only owned task paths differ.
    return {'PATH':str(VENV)+':/usr/bin:/bin','HOME':str(out),
            'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1',
            'RUNNER_TEMP':str(out/'runtime'),'GITHUB_ENV':str(out/'github-env'),
            'GITHUB_WORKSPACE':str(source),'CLANG':'/usr/bin/clang-20','HEPTA_CLANG':'/usr/bin/clang-20',
            'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}


def tool_identity():
    tools={}
    for name,p in (('python',VENV/'python'),('clang',Path('/usr/bin/clang-20')),
                   ('strace',Path('/usr/bin/strace')),('git',Path('/usr/bin/git')),('bash',Path('/bin/bash'))):
        actual=p.resolve(strict=True);raw,stamp=physical(actual)
        tools[name]={'requested':str(p),'resolved':str(actual),'pin':pin(raw),'stamp':stamp}
    cfg,stamp=physical(VENV.parent/'pyvenv.cfg');tools['pyvenv']={'pin':pin(cfg),'stamp':stamp}
    script="import importlib.metadata,json,sys; print(json.dumps({'version':sys.version,'executable':sys.executable,'base_executable':sys._base_executable,'prefix':sys.prefix,'packages':{n:importlib.metadata.version(n) for n in ('setuptools','wheel','z3-solver','jsonschema')}},sort_keys=True))"
    raw=subprocess.check_output([str(VENV/'python'),'-I','-B','-c',script],timeout=15)
    value=json.loads(raw)
    assert value['packages']=={'setuptools':'78.1.1','wheel':'0.46.3','z3-solver':'4.15.4.0','jsonschema':'4.26.0'}
    tools['runtime']=value
    return tools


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
    materialization=json.loads((BASE/'materialization-result.json').read_bytes())
    assert materialization['passed'] and materialization['request']==pin(request_raw) and materialization['native_executed'] is False
    original,unused=physical(HERE/'original-cold.sh')
    assert pin(original)==request['original_cold_script'] and pin(original)['sha256']==ORIGINAL_COLD_SHA
    phase_raw,unused=physical(HERE/'expected-phases.json')
    assert pin(phase_raw)==request['expected_static_phases']
    expected_phases=json.loads(phase_raw)
    assert len(expected_phases)==60 and sum(r['node_count'] for r in expected_phases)==479882
    variants={key:json.loads((BASE/('source-'+key+'.json')).read_bytes()) for key in ('A','B')}
    assert request['order']==['A1','B1','B2','A2']
    for key in ('A','B'):
        assert len(variants[key])==request['source_counts'][key]['files']
        assert sum(r['bytes'] for r in variants[key])==request['source_counts'][key]['bytes']
        assert trees(variants[key])[0]==request['trees'][key]
    tools=tool_identity();save_new(BASE/'tools-before.json',tools)
    started=time.monotonic_ns();results=[];halt=False
    for label in request['order']:
        key=label[0];source=BASE/'worktrees'/label;out=BASE/'results'/label
        if halt:
            results.append({'label':label,'status':'NOT_STARTED_PREDECESSOR_CUSTODY_OR_READER_FAILURE'})
            continue
        clean(source,request['heads'][key],request['trees'][key])
        before=check_files(source,variants[key])
        assert pin((source/'tools/generate_hia_cold_replay_owner.py').read_bytes())['sha256']==OWNER_SOURCE_SHA
        assert pin((source/'.github/workflows/hia-core.yml').read_bytes())==request['original_workflow']
        out.mkdir(parents=True,mode=0o700);(out/'runtime').mkdir(mode=0o700)
        write_new(out/'github-env',b'');write_new(out/'original-cold.sh',original)
        env=environment(out,source)
        command=['/bin/bash','--noprofile','--norc','-e','-o','pipefail',str(out/'original-cold.sh')]
        request_case={'label':label,'head':request['heads'][key],'tree':request['trees'][key],
                      'command':command,'cwd':str(source),'environment':env,'script':pin(original),
                      'started_ns':time.time_ns(),'monotonic_started_ns':time.monotonic_ns(),
                      'source_files':len(variants[key]),'original_inner_seconds':180,'cleanup_seconds':3,'observer_seconds':756}
        save_new(out/'request.json',request_case)
        before_usage=usage();gate_started=time.monotonic_ns()
        print(json.dumps({'stage':'STARTED','case':label,'head':request['heads'][key]},sort_keys=True),flush=True)
        with (out/'stdout.bin').open('xb') as stdout,(out/'stderr.bin').open('xb') as stderr:
            child=subprocess.run(command,cwd=source,env=env,stdout=stdout,stderr=stderr,check=False)
            stdout.flush();stderr.flush();os.fsync(stdout.fileno());os.fsync(stderr.fileno())
        elapsed=time.monotonic_ns()-gate_started
        after_usage=usage()
        result={'label':label,'source_head':request['heads'][key],'source_tree':request['trees'][key],
                'returncode':child.returncode,'original_command_elapsed_ns':elapsed,
                'rusage_children_before':before_usage,'rusage_children_after':after_usage,
                'rusage_maxrss_is_cumulative_process_children_high_water_not_per_case_peak':True,
                'stdout':pin((out/'stdout.bin').read_bytes()),'stderr':pin((out/'stderr.bin').read_bytes()),
                'completed_ns':time.time_ns()}
        try:
            result['readback']=validate_case(out,source,request['heads'][key],variants[key],expected_phases,child.returncode)
            result['status']='PASS_COMPLETE_ORIGINAL_COLD' if result['readback']['whole_original_cold_qualified'] else 'ORIGINAL_GATE_FAILURE_WITH_CLEANUP'
            assert check_files(source,variants[key])==before
            clean(source,request['heads'][key],request['trees'][key])
            assert tool_identity()==tools
            result['all_source_bytes_modes_nine_field_stamps_and_tools_unchanged']=True
        except BaseException:
            result['reader_or_custody_error']=traceback.format_exc()
            result['status']='STOPPED_READER_OR_CUSTODY_FAILURE'
            halt=True
        save_new(out/'result.json',result);results.append(result)
        print(json.dumps({'stage':'COMPLETED','case':label,'status':result['status'],'returncode':child.returncode,
                          'original_command_elapsed_ns':elapsed},sort_keys=True),flush=True)
    clean(REFERENCE,F26,F26_TREE)
    all_pass=len(results)==4 and all(r['status']=='PASS_COMPLETE_ORIGINAL_COLD' for r in results)
    report={'schema':'hepta.original-cold-abba-result.v1','order':request['order'],'cases':results,
            'all_four_original_cold_gates_passed':all_pass,'halted_before_next_case':halt,
            'elapsed_ns':time.monotonic_ns()-started,'materialization_elapsed_ns':materialization['elapsed_ns'],
            'native_authoring_and_original_delivery_costs_retained_separately':True,
            'cpu_or_rss_peak_not_inferred_from_cumulative_fields':True,'whole_ci_qualified':False,
            'installed_image_qualified':False,'historical_failures_reclassified':False,'performance_gain_claimed':False}
    if all_pass:
        elapsed_by_key={key:[r['readback']['owners']['cold']['request_wall_ns'] for r in results if r['label'][0]==key] for key in ('A','B')}
        report['observed_cold_wall_ns']=elapsed_by_key
        report['mean_B_over_A']=sum(elapsed_by_key['B'])/sum(elapsed_by_key['A'])
        report['observed_whole_original_command_ns']={key:[r['original_command_elapsed_ns'] for r in results if r['label'][0]==key] for key in ('A','B')}
        report['performance_inference_requires_both_order_pairs_and_all_construction_costs']='No adoption decision is made by this execution wrapper.'
    save_new(BASE/'pair-result.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='cases'},sort_keys=True),flush=True)
    raise SystemExit(0 if all_pass else 1)


if __name__=='__main__':main()
