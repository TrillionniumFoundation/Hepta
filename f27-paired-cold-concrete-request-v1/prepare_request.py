"""Pin the concrete ABBA transfer, preparation and original execution requests."""
from pathlib import Path
import ast
import base64
import hashlib
import importlib.util
import json
import time
from pair_common import pin,BASE,REFERENCE,VENV

ROOT=Path(__file__).resolve().parent
SCRATCH=Path('/tmp/hia-f27-paired-build-data-a0c846c577cc-v1')


def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()


def main():
    started=time.monotonic_ns()
    inputs=(ROOT/'materialization-input.json').read_bytes();spec=json.loads(inputs)
    files=[]
    for name in ('pair_common.py','prepare_pair.py','run_pair.py','materialization-input.json','expected-phases.json'):
        path=ROOT/name;raw=path.read_bytes()
        if name.endswith('.py'):compile(raw,str(path),'exec')
        files.append({'name':name,'local_path':str(path),'remote_path':str(BASE/'inputs'/name),**pin(raw)})
    original=(ROOT/'reference/original-cold.sh').read_bytes()
    files.append({'name':'original-cold.sh','local_path':str(ROOT/'reference/original-cold.sh'),'remote_path':str(BASE/'inputs/original-cold.sh'),**pin(original)})
    for row in spec['pack_parts']:
        path=SCRATCH/row['name'];assert pin(path.read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')}
        files.append({'name':row['name'],'local_path':str(path),'remote_path':str(BASE/'inputs'/row['name']),**pin(path.read_bytes())})
    assert all(r['bytes']<=1048576 for r in files)
    loader=importlib.util.spec_from_file_location('review_pair',ROOT/'run_pair.py')
    module=importlib.util.module_from_spec(loader);loader.loader.exec_module(module)
    expected={'PATH':str(VENV)+':/usr/bin:/bin','HOME':'/tmp/review-out','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC',
              'PYTHONDONTWRITEBYTECODE':'1','RUNNER_TEMP':'/tmp/review-out/runtime','GITHUB_ENV':'/tmp/review-out/github-env',
              'GITHUB_WORKSPACE':'/tmp/review-source','CLANG':'/usr/bin/clang-20','HEPTA_CLANG':'/usr/bin/clang-20',
              'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
    assert module.environment(Path('/tmp/review-out'),Path('/tmp/review-source'))==expected and 'TMPDIR' not in expected
    original_driver=ast.parse((ROOT/'reference/run_original_five.py').read_bytes())
    original_spec=ast.literal_eval(next(n.value for n in original_driver.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SPEC' for t in n.targets)))
    assert original_spec['rows'][0]['script'].encode()==original
    assert pin(original)['sha256']==spec['original_cold_script']['sha256']
    assert spec['order']==['A1','B1','B2','A2']
    directory_code="from pathlib import Path; import json; p=Path("+repr(str(BASE))+"); assert not p.exists() and not p.is_symlink(); p.mkdir(mode=0o700); (p/'inputs').mkdir(mode=0o700); print(json.dumps({'base':str(p),'created':True}))"
    directory={'host':'rog','executable':'/usr/bin/python3','args':['-I','-B','-c',directory_code],
               'cwd':str(BASE.parent),'timeout_seconds':60,'idempotency_key':'hia-f27-paired-cold-directory-a0c846c577cc-v1'}
    common_args=[str(len(inputs)),pin(inputs)['sha256']]
    prepare={'host':'rog','executable':'/usr/bin/python3','args':['-I','-B',str(BASE/'inputs/prepare_pair.py'),*common_args],
             'cwd':str(BASE),'timeout_seconds':180,'idempotency_key':'hia-f27-paired-cold-prepare-a0c846c577cc-v1'}
    execution={'host':'rog','executable':'/usr/bin/python3','args':['-I','-B',str(BASE/'inputs/run_pair.py'),*common_args],
               'cwd':str(BASE),'timeout_seconds':3600,'idempotency_key':'hia-f27-paired-cold-abba-a0c846c577cc-v1'}
    request={'schema':'hepta.original-cold-abba-concrete-request.v1','status':'NOT_LAUNCHED',
             'base':str(BASE),'reference_source':str(REFERENCE),'interpreter_domain':str(VENV),
             'directory_process_start':directory,'prepare_process_start':prepare,'execution_process_start':execution,
             'transfers':files,'materialization_input':pin(inputs),'order':spec['order'],
             'source_commits':spec['commits'],'heads':spec['heads'],'trees':spec['trees'],'source_counts':spec['source_counts'],
             'exact_delivery_inputs':spec['delivery'],'complete_delivery_custody':'638c94c2d4153b5573c2f029c3fac20938a7ed3f',
             'failure_reader_custody':'ab8765b98be6f03709d766474ffc36423bbd2d6c',
             'original_cold_script':pin(original),'original_workflow':spec['original_workflow'],
             'original_native_work_seconds':180,'original_cleanup_seconds':3,'original_observer_seconds':756,
             'original_phase_workers':2,'original_archive_workers':1,'original_phases':60,'original_nodes':479882,
             'posix_source_modes':{'100644':'0644','100755':'0755'},'transfer_create_only_mode':'0600',
             'all_expected_owners_checked_before_next_case':True,'continue_after_real_failure_only_with_complete_owner_cleanup':True,
             'fail_closed_on_missing_owner_or_reader_error':True,'new_source_paths_or_budgets':False,
             'new_TMPDIR_or_allocator_setting':False,'cache_flush_or_result_reuse':False,
             'artifact_compression_during_ABBA':False,'prior_failed_CI_reclassified':False,
             'native_executed_by_preflight':False,'source_preparation_only_180_seconds':True,
             'exact_ABBA_outer_seconds':3600,'performance_gain_claimed':False,
             'earlier_input_builder_note':'Initial +0000 timestamp reconstruction failed Git object identity before any remote action; exact known parent timezone -0500 reconstructs all three full original IDs. The original failed draft is retained.'}
    (ROOT/'REQUEST.json').write_bytes(encoded(request))
    for name,value in (('directory-process-start.json',directory),('prepare-process-start.json',prepare),('pair-process-start.json',execution)):
        (ROOT/name).write_bytes(encoded(value))
    report={'schema':'hepta.original-cold-abba-preflight.v1','passed':True,'native_executed':False,'remote_materialization_executed':False,
            'compiled_three_owned_modules':True,'environment_same_as_original_except_task_paths':True,
            'original_script_exact_full_equal':True,'four_clean_commit_domains':True,
            'request':pin(encoded(request)),'transfers':files,'elapsed_ns':time.monotonic_ns()-started}
    (ROOT/'preflight.json').write_bytes(encoded(report))
    carrier_rows=[]
    for i,row in enumerate(files):
        raw=Path(row['local_path']).read_bytes()
        carrier={'schema':'hepta.original-cold-abba-transfer-base64.v1','name':row['name'],'pin':pin(raw),'content':base64.b64encode(raw).decode()}
        path=SCRATCH/f'transfer-{i:02d}.json';path.write_bytes(encoded(carrier))
        carrier_rows.append({'path':'f27-paired-cold-concrete-request-v1/transfer/'+path.name,'local_path':str(path),**pin(path.read_bytes())})
    for name in ('pair_common.py','prepare_pair.py','run_pair.py','build_pair_inputs.py','build_pair_inputs-v1-utc-assumption.py',
                 'prepare_request.py','materialization-input.json','expected-phases.json','source-input-review.json',
                 'REQUEST.json','directory-process-start.json','prepare-process-start.json','pair-process-start.json','preflight.json'):
        path=ROOT/name;carrier_rows.append({'path':'f27-paired-cold-concrete-request-v1/'+name,'local_path':str(path),**pin(path.read_bytes())})
    (ROOT/'upload-manifest.json').write_bytes(encoded(carrier_rows))
    print(json.dumps({'request':pin(encoded(request)),'transfers':len(files),'git_files':len(carrier_rows),
                     'preflight':pin(encoded(report)),'elapsed_ns':report['elapsed_ns']}))


if __name__=='__main__':main()
