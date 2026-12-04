"""Make concrete data-only requests; launch no native or remote work."""
from pathlib import Path
import ast
import hashlib
import json
import yaml

ROOT=Path(__file__).resolve().parent
REMOTE='/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v1'
REFERENCE='/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1/frozen-source'
HEAD='3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE='a1e9a0546f6a5a4c5932a4d1535f991f50087266'


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def write(name,value):
    raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    (ROOT/name).write_bytes(raw)
    return pin(raw)


def main():
    recovered=json.loads((ROOT/'exact-recovery-report.json').read_bytes())
    assert recovered['prior_author_exactly_recovered'] and not recovered['native_executed']
    author=(ROOT/'native_source_author.py').read_bytes()
    carrier=(ROOT/'payload-carrier.json').read_bytes()
    assert pin(author)==recovered['required_prior_author']
    assert pin(carrier)==recovered['carrier']
    directory_code=('from pathlib import Path;import json,stat;'
                    'p=Path('+repr(REMOTE)+');'
                    'assert p.parent.resolve(strict=True)==p.parent;'
                    'assert not p.exists() and not p.is_symlink();'
                    'p.mkdir(mode=0o700);'
                    'q=p/"request";q.mkdir(mode=0o700);'
                    'assert p.resolve(strict=True)==p and q.resolve(strict=True)==q;'
                    'assert stat.S_IMODE(p.stat().st_mode)==stat.S_IMODE(q.stat().st_mode)==0o700;'
                    'print(json.dumps({"created":[str(p),str(q)],"native_executed":False},sort_keys=True))')
    directories={'host':'rog','executable':'/usr/bin/python3','args':['-I','-B','-c',directory_code],
                 'cwd':'/home/qian-qi/HeptaRuntimeTasks','timeout_seconds':60,
                 'idempotency_key':'hia-f26-cold-fixed-write-directories-a0c846c577cc-v1'}
    launch={'host':'rog','executable':'/usr/bin/python3',
            'args':['-I','-B',REMOTE+'/request/native_source_author.py',
                    '--source',REMOTE+'/source','--output',REMOTE+'/source-authoring-v1/evidence',
                    '--payload-carrier',REMOTE+'/request/payload-carrier.json'],
            'cwd':REMOTE,'timeout_seconds':1200,
            'idempotency_key':'hia-f26-cold-fixed-write-source-authoring-a0c846c577cc-v1'}
    directory_pin=write('directories-process-start.json',directories)
    launch_pin=write('author-process-start.json',launch)
    workflow=(ROOT/'reference-inputs/.github/workflows/hia-native-source-derivation.yml').read_bytes()
    assert pin(workflow)['git_blob']=='386d08fe4c79f195a393dbdda08261e156f87c8d'
    job=yaml.safe_load(workflow)['jobs']['derive-components']
    assert job['timeout-minutes']==20
    steps=[]
    scripts=ROOT/'original-derivation-scripts'
    scripts.mkdir(exist_ok=True)
    for ordinal,step in enumerate(job['steps']):
        if 'run' not in step:
            continue
        raw=step['run'].encode()
        name=f'{ordinal:02d}-{step.get("id","workflow-control")}.sh'
        (scripts/name).write_bytes(raw)
        steps.append({'ordinal':ordinal,'name':step['name'],'id':step.get('id'),
                      'shell':step.get('shell'),'original_if':step.get('if'),
                      'original_env':step.get('env',{}),'file':'original-derivation-scripts/'+name,
                      'complete_original_script':pin(raw)})
    ids=[s['id'] for s in steps if s['id']]
    assert ids==['inputs','source_capture','tracing','preseed','direct_edges','digest_memo',
                 'preparation','authoring','construction','bootstrap','frontend','delivery']
    five=(ROOT/'reference-inputs/f26-original-five-driver.py').read_bytes()
    assert pin(five)['git_blob']=='3970fa203bac4059d36332f4923355300cd7c254'
    tree=ast.parse(five)
    spec=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and
              any(isinstance(t,ast.Name) and t.id=='SPEC' for t in n.targets))
    cold=spec['rows'][0]
    assert cold['ci_step']==7
    coldraw=cold['script'].encode()
    assert hashlib.sha256(coldraw).hexdigest()=='7088d078d3f7c5e8f59dd16a343b89b2fc46e8135fdef60545d544eb844f7dce'
    (ROOT/'original-cold-step7.sh').write_bytes(coldraw)
    request={
        'schema':'hepta.f26-current-only-fixed-writes.reviewable-native-author-request.v1',
        'status':'PREPARED_NOT_LAUNCHED','repository':'TrillionniumFoundation/Hepta',
        'source_candidate_data_commit':'def630c6cc95e83fd5d0a7026bf2adae3f21f5d6',
        'exact_author_recovery_data_commit':'b286e61ccf12edd02889abc3d6bc10746feb79db',
        'baseline':{'head':HEAD,'tree':TREE,'files':8602,'bytes':563875787,
                    'read_only_reference':REFERENCE,'physical_modes':{'100644':'0644','100755':'0755'}},
        'owned_task_root':REMOTE,'directory_process_start':directories,
        'directory_request':directory_pin,
        'create_only_transfers':[
            {'local_file':'native_source_author.py','remote_path':REMOTE+'/request/native_source_author.py',
             'expected_version':'absent',**pin(author)},
            {'local_file':'payload-carrier.json','remote_path':REMOTE+'/request/payload-carrier.json',
             'expected_version':'absent',**pin(carrier)}],
        'transfer_readback':{'file_info_full_sha_size_and_private_single_link':True,
                             'binary_read_exact_version_page_bytes':65536,
                             'whole_raw_bytes_must_equal':True,
                             'uncertain_write_never_overwritten':True},
        'author_process_start':launch,'author_request':launch_pin,
        'cpu_window_precondition':{
            'exact_prior_job':'1a241764f8c-e37d-9f05','configured_host':'rog',
            'terminal_and_cleanup_must_be_observed':True,
            'all_root_authorized_original_five_successors_must_be_terminal':True,
            'root_or_runtime_live_metadata_explicit_window_release_required':True,
            'no_parallel_native_or_performance_work':True},
        'stages':[
            {'label':'cold-fixed-write-source-controls','qualification_seconds':60,'cleanup_seconds':3,
             'ordinary_document_generator_main':True,'mechanical_template_tools':['as','objcopy','nm','objdump'],
             'modules':['tests.test_hia_cold_codec_loops','tests.test_hia_cold_driver_frame'],
             'methods':8,'codec_source_view_fixture_explicitly_changed':True,
             'frame_five_methods_and_whole_checked_in_document_assertion_unchanged':True},
            {'label':'native-preseed','qualification_seconds':180,'cleanup_seconds':3,
             'original_native_invocations':53,'native_source_roles':14,
             'original_each_call_timeout_seconds':30,'seven_historical_roots_preserved':True,
             'current_driver_native_derivation_and_independent_complete_image_comparison':True,
             'complete_eight_encoding_projection_codegen_packing_calls_retained':True},
            {'label':'native-source-prepare','qualification_seconds':180,'cleanup_seconds':3,
             'original_native_calls':9,'source_count':1897,'phase_count':60,'qualification_nodes':479882,
             'contract_written_only_by_original_native_producer':True,
             'both_original_development_plans_preserved':True}],
        'original_size_predicates':{
            'tracked_original_core_document_boundary_bytes':1048576,'capacity_changes':False,
            'expected_development_core_document_bytes':1045964,'remaining_bytes':2612,
            'native_machine_encoding_projection_flat_and_packer_actual_bytes_required':True,
            'pure_development_document_success_is_not_native_image_admission':True},
        'expected_author_output':{
            'source_files':8603,'source_bytes':563933929,'source_tree':'93cca34fa8a0d309a9c3866f1e7e03968eedfdcf',
            'product_paths':6,'host_overlay_paths':4,'native_authority_paths':1897,
            'native_authority_membership_unchanged':True,
            'native_source_leaf_changed':['examples/hia_bootstrap/cold_qualification_driver.hepta'],
            'contract_comparison_only':recovered['expected_contract'],
            'native_source_bytes':343480703},
        'acceptance':{
            'all_original_stage_owners_complete_exit_zero_and_echild':True,
            'remaining_direct_children_empty':True,'complete_source_before_after_and_full_inverse':True,
            'reference_source_all_bytes_and_nine_field_stamps_unchanged':True,
            'all_53_native_calls_and_9_prepare_calls_complete_original_streams':True,
            'all_input_output_pins_and_complete_actual_candidate_bytes':True},
        'later_qualification':{
            'original_derivation_workflow':pin(workflow),'original_job_minutes':20,
            'all_original_steps':steps,
            'source_commit_must_be_frozen_from_actual_native_author_output_before_delivery':True,
            'candidate_delivery_must_run_original_workflow_all_steps_in_order':True,
            'original_seven_stage_budget':{'work_seconds':180,'cleanup_seconds':3,'observer_seconds':360},
            'delivery_input_count':13,'bootstrap_input_count':9,'frontend_input_count':4,
            'six_original_reports_must_pass_and_complete_raw_inputs_must_be_read':True,
            'seven_stage_success_is_not_full_sixty_phase_cold_success':True,
            'baseline_original_derivation_run':47348539893,
            'baseline_original_delivery_not_yet_claimed_fully_read':True,
            'original_public_cold_step':pin(coldraw),
            'paired_order':['A-baseline-1','B-candidate-1','B-candidate-2','A-baseline-2'],
            'each_run_fresh_source_and_matching_thirteen_delivery_bytes':True,
            'same_rog_python_venv_and_original_trace_environment':True,
            'default_tmpdir_unchanged':True,'drop_os_caches':False,
            'each_full_cold':{'phases':60,'nodes':479882,'phase_workers':2,'archive_workers':1,
                              'work_seconds':180,'cleanup_seconds':3,'observer_seconds':756},
            'reuse_case_execution_results':False,'performance_gain_currently_claimed':False,
            'native_delivery_and_pair_process_requests_require_actual_intermediate_pins':True},
        'already_denied_unrelated_experiments_retried':False,
        'frozen_source_head_or_root_branch_moved':False,
        'production_or_installed_image_mutation':False,
        'native_executed_by_this_request_yet':False,
    }
    request_pin=write('REQUEST.json',request)
    protocol_pin=write('original-derivation-and-paired-cold-protocol.json',request['later_qualification'])
    print(json.dumps({'request':request_pin,'directory_request':directory_pin,
                      'author_request':launch_pin,'protocol':protocol_pin,
                      'original_scripts':len(steps),'native_executed':False},sort_keys=True))


if __name__=='__main__':
    main()
