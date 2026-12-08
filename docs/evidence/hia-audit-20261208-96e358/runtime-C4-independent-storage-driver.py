import base64,hashlib,json,os,pathlib,re,stat,subprocess,sys,sysconfig,time,traceback
base=pathlib.Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
repo=base/'runtime-main-convergence-author-C4'
out=pathlib.Path('/data/hia-audit-96e358051fdd-runtime-C4-data-output-v1')
out.mkdir(mode=0o700);(out/'logs').mkdir(mode=0o700);(out/'tmp').mkdir(mode=0o700)
if sys.version_info[:3]!=(3,12,14) or not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('exact isolated Python 3.12.14 -B required')
env=dict(os.environ);env.update(PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(out/'tmp'),GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0')
env['PATH']=str(base/'python31214-pgo-lto-v1/venv/bin')+os.pathsep+str(pathlib.Path.home()/'.cargo/bin')+os.pathsep+env['PATH']
commit='4371867822580d8e845ae98cf628c92586314727';tree='8d3d5b4f3149615ff67fcc777d1da33bb27f487b'
report={'schema':'hia.audit.runtime-main-convergence-controls.v4.optimized-environment-observer.v1','status':'RUNNING','commit':commit,'tree':tree,'commands':[],
 'claims':{'rust_or_native_qualified':False,'formal_or_caller_F_qualified':False,'historical_controls_only':True,'production_activated':False}}
report['storage_change']={'previous_attempt_result':{'bytes':67971,'sha256':'62707e3dbcd38f68c4e017735457388ae4688ed533d4861572f597768b6e89f6'},'previous_attempt_status':'FAILED','source_unchanged_location':str(repo),'output_and_TMPDIR_on_independent_existing_disk':True,'source_device':repo.stat().st_dev,'output_device':out.stat().st_dev,'observed_source_block_device':'8:2','observed_output_block_device':'8:19','same_optimized_interpreter_reused':True,'source_reader_test_commands_and_deadlines_unchanged':True,'performance_advantage_not_preclaimed':True,'cache_or_scheduler_changes':False,'external_tmpfs_prefill':False}
if report['storage_change']['source_device']!=2050 or report['storage_change']['output_device']!=2067:
 raise ValueError('observed independent source/output filesystem identity differs')
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
# The complete preparation pin is supplied explicitly in the frozen launch argv
# only after independent READY readback. No self-described environment pin is used.
if len(sys.argv)!=3 or not sys.argv[1].isdigit() or not re.fullmatch(r'[0-9a-f]{64}',sys.argv[2]):
 raise ValueError('complete external environment preparation bytes and SHA256 required')
environment_path=base/'python31214-pgo-lto-v1/PREPARATION.json'
environment_pin={'bytes':int(sys.argv[1]),'sha256':sys.argv[2]}
if not 0<environment_pin['bytes']<=65536:raise ValueError('bounded complete environment preparation required')
def verify_environment():
 raw=environment_path.read_bytes()
 if pin(raw)!=environment_pin:raise ValueError('fixed optimized interpreter preparation changed')
 prepared=json.loads(raw)
 if prepared.get('status')!='READY' or prepared.get('original_source_archive_wheels_interpreter_and_preparation_unchanged') is not True:raise ValueError('optimized interpreter preparation incomplete')
 if prepared['official_source']!={'url':'https://www.python.org/ftp/python/3.12.14/Python-3.12.14.tar.xz','release_page':'https://www.python.org/downloads/release/python-31214/','bytes':20820300,'sha256':'5c8462af5790baf43a321a1559dbe0db06d1be4300fb85fb53c40060668e548a','archive_members':4934}:raise ValueError('optimized interpreter official source differs')
 if prepared['dependencies']!={'jsonschema':'4.26.0','setuptools':'78.1.1','wheel':'0.46.3','z3-solver':'4.15.4.0'}:raise ValueError('original fixed dependency versions differ')
 for key in ('process_cleanup_before_source_reread','terminal_process_ownership'):
  if prepared[key].get('complete') is not True or prepared[key].get('live_children_killed')!=[]:raise ValueError('optimized interpreter builder retained an owned process')
 for step in prepared['commands']:
  if step.get('exit_code')!=0 or step.get('process_ownership',{}).get('complete') is not True or step.get('process_ownership',{}).get('live_children_killed')!=[]:raise ValueError('optimized interpreter build step failed')
 if prepared['old_environment_replaced'] is not False or prepared['production_interpreters_or_services_modified'] is not False or prepared['C4_sources_modified'] is not False:raise ValueError('independent environment preparation scope differs')
 image_pin=prepared['interpreter'];path=pathlib.Path(image_pin['path'])
 if path!=base/'python31214-pgo-lto-v1/install/bin/python3.12':raise ValueError('optimized interpreter image path differs')
 identity=lambda z:[z.st_dev,z.st_ino,z.st_mode,z.st_nlink,z.st_size,z.st_mtime_ns,z.st_ctime_ns]
 descriptor=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(descriptor,'rb') as stream:
  before=os.fstat(stream.fileno())
  if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or identity(before)!=image_pin['physical']:raise ValueError('optimized interpreter physical identity changed')
  image=stream.read(before.st_size+1);after=os.fstat(stream.fileno())
 if pin(image)!={k:image_pin[k] for k in ('bytes','sha256')} or identity(after)!=identity(before) or identity(path.lstat())!=identity(before):raise ValueError('optimized interpreter bytes changed')
 observed=prepared['actual_environment']
 if observed['executable']!=str(base/'python31214-pgo-lto-v1/venv/bin/python') or observed['version_info']!=[3,12,14]:raise ValueError('optimized private venv differs')
 if sys.version!=observed['version'] or sys.executable!=observed['executable'] or sys.prefix!=observed['prefix'] or sys.base_prefix!=observed['base_prefix']:raise ValueError('actual interpreter identity differs from verified preparation')
 actual_config={k:sysconfig.get_config_var(k) for k in observed['config']}
 if actual_config!=observed['config'] or actual_config['Py_DEBUG']!=0 or '--enable-optimizations' not in actual_config['CONFIG_ARGS'] or '--with-lto' not in actual_config['CONFIG_ARGS'] or '-fprofile-use' not in actual_config['PY_CFLAGS_NODIST'] or '-flto' not in actual_config['PY_CFLAGS_NODIST']:raise ValueError('actual interpreter configuration differs')
 return {'preparation':environment_pin,'interpreter':image_pin,'actual_environment':observed}
report['environment_change']={'previous_gate_result':{'bytes':60030,'sha256':'792d94e4229afd30dd20a49dd29f91dea68fd90d33dc30cb3c7ece5bb060d075'},'previous_gate_status':'FAILED','same_C4_source':True,'same_formal_phase_seconds':600,'same_host':'desktop','same_resource_request':{'cpu_quota_percent':200,'memory_max_bytes':4294967296,'outer_timeout_seconds':1500},'changes':['new independently built CPython 3.12.14 interpreter with standard PGO and LTO','new private venv using the same ten exact wheel inputs','new private gate output and temporary directory','observer explicitly rejects live children killed during nominally successful cleanup and checks all retained tail method IDs'],'causal_single_variable_claim':False}
tail_method_ids=json.loads("{\"historical-original-writer-controls\":[\"__main__.WriterHistoricalProjectionTests.test_all_output_bytes_modes_and_receipts_are_bound_and_current_stays_intact\",\"__main__.WriterHistoricalProjectionTests.test_all_retained_source_preimages_and_authorities_are_fixed\",\"__main__.WriterHistoricalProjectionTests.test_every_restored_or_excluded_current_preimage_is_required\",\"__main__.WriterHistoricalProjectionTests.test_original_reader_and_original_profile_are_not_redefined\",\"__main__.WriterHistoricalProjectionTests.test_source_drift_at_terminal_readback_is_refused\",\"__main__.WriterHistoricalProjectionTests.test_symbolic_sources_and_in_tree_or_existing_destinations_are_refused\",\"__main__.WriterHistoricalProjectionTests.test_unrestored_source_changes_and_new_native_inputs_are_refused\"],\"historical-original-current-controls\":[\"__main__.CurrentHistoricalProjectionTests.test_complete_current_binding_and_native_inventory_reject_uncovered_changes\",\"__main__.CurrentHistoricalProjectionTests.test_current_authority_and_restore_fixtures_cannot_redefine_the_old_inputs\",\"__main__.CurrentHistoricalProjectionTests.test_current_sources_are_reread_after_admission\",\"__main__.CurrentHistoricalProjectionTests.test_every_original_materializer_function_and_fixed_profile_remains_exact\",\"__main__.CurrentHistoricalProjectionTests.test_every_restore_and_exclusion_refuses_a_different_current_preimage\",\"__main__.CurrentHistoricalProjectionTests.test_original_196_to_195_inventory_change_is_exactly_the_bootstrap_entry\",\"__main__.CurrentHistoricalProjectionTests.test_projected_files_receipt_and_current_sources_are_independently_verified\",\"__main__.CurrentHistoricalProjectionTests.test_symbolic_links_and_in_tree_or_existing_outputs_are_refused\",\"__main__.CurrentHistoricalProjectionTests.test_workflow_changes_add_only_complete_sparse_checkout_inputs\"],\"historical-original-custody12\":[\"__main__.HistoricalSourceCustodyTests.test_all_131_materialized_original_sources_remain_exact\",\"__main__.HistoricalSourceCustodyTests.test_all_current_preimages_and_the_extra_current_source_are_exact\",\"__main__.HistoricalSourceCustodyTests.test_an_independent_source_root_captures_every_reference_without_ambient_reads\",\"__main__.HistoricalSourceCustodyTests.test_every_authority_is_reread_after_capture\",\"__main__.HistoricalSourceCustodyTests.test_every_current_reference_is_reread_after_capture\",\"__main__.HistoricalSourceCustodyTests.test_every_fixed_authority_and_original_fixture_rejects_missing_or_changed_bytes\",\"__main__.HistoricalSourceCustodyTests.test_every_materialized_original_source_is_reread_at_the_terminal_boundary\",\"__main__.HistoricalSourceCustodyTests.test_historical_native_roster_rejects_missing_extra_and_terminal_additions\",\"__main__.HistoricalSourceCustodyTests.test_optimized_parent_cannot_disable_historical_checks\",\"__main__.HistoricalSourceCustodyTests.test_reference_fixture_roster_rejects_an_extra_file_at_terminal_readback\",\"__main__.HistoricalSourceCustodyTests.test_rewriting_output_receipt_cannot_admit_modified_original_bytes\",\"__main__.HistoricalSourceCustodyTests.test_symlinked_authority_parent_cannot_supply_an_ambient_source\"]}")
def save():(out/'RESULT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
def git(*args,root=repo):return subprocess.check_output(['git','--no-replace-objects','-C',str(root),*args],env=env,stderr=subprocess.PIPE,timeout=300)
manifest=base/'runtime-main-convergence-source-C4/INPUTS.json'
raw=manifest.read_bytes()
if pin(raw)!={'bytes':12857622,'sha256':'7fceb809a53b501e4fb4f68c348c4c4b61b276c24b6e3fa5ee7081dd8efa06b2'}:raise ValueError('fixed actual current source input manifest changed')
expected=json.loads(raw)
def verify_source():
 if pin(manifest.read_bytes())!={'bytes':12857622,'sha256':'7fceb809a53b501e4fb4f68c348c4c4b61b276c24b6e3fa5ee7081dd8efa06b2'}:raise ValueError('source manifest changed')
 if git('rev-parse','HEAD').decode().strip()!=commit or git('rev-parse','HEAD^{tree}').decode().strip()!=tree or git('status','--porcelain','--untracked-files=all').strip():raise ValueError('current source Git state changed')
 if len(expected)!=30976 or sum(x['bytes'] for x in expected.values())!=1222398886:raise ValueError('current source denominator changed')
 for name,row in expected.items():
  p=repo/name;descriptor=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
  identity=lambda z:[z.st_dev,z.st_ino,z.st_size,z.st_mode,z.st_nlink,z.st_mtime_ns,z.st_ctime_ns]
  with os.fdopen(descriptor,'rb') as stream:
   before=os.fstat(stream.fileno())
   if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or identity(before)!=row['physical']:raise ValueError('current source physical input changed: '+name)
   raw=stream.read(before.st_size+1);after=os.fstat(stream.fileno())
  if pin(raw)!={k:row[k] for k in ('bytes','sha256')} or identity(after)!=row['physical'] or identity(p.lstat())!=row['physical']:raise ValueError('current source bytes changed: '+name)
  if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=row['git_blob'] or stat.S_IMODE(before.st_mode)!=int(row['mode'][-3:],8):raise ValueError('current source Git bytes or mode changed: '+name)
 return {'files':len(expected),'bytes':sum(x['bytes'] for x in expected.values()),'input_manifest_sha256':pin(manifest.read_bytes())['sha256']}
owner_path=base/'runtime_workflow_owner_v2.py';owner_raw=owner_path.read_bytes()
if pin(owner_raw)!={'bytes':7896,'sha256':'62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f'}:raise ValueError('reviewed process owner changed')
owner_ns={'__name__':'runtime_audit_owner','__file__':str(owner_path)}
exec(compile(owner_raw,str(owner_path),'exec',dont_inherit=True),owner_ns)
owner=None;historical_ok=False
expected_methods={'workspace-original-outer18':18,'workspace-original-owner15':15,'workspace-forwarding-new8':8,
 'main-convergence-new16':16,'historical-original-compatibility':9,'historical-original-preparer':70,'historical-original-writer-controls':7,'historical-original-current-controls':9,'historical-original-custody12':12,
 'source-selection-original11':11,'rea-original-ledger-controls':29}
def run(label,args,timeout=180,cwd=repo,deadline=None):
 log=out/'logs'/(label+'.log');started=time.monotonic()
 limit=started+timeout if deadline is None else deadline
 row={'label':label,'args':args,'timeout_seconds':timeout}
 report['active']={'label':label,'args':args,'timeout_seconds':timeout};save()
 error=None
 try:
  with log.open('wb') as f:owner_ns['run_owned_workflow_step'](owner,args,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,deadline=limit,row=row)
 except BaseException as e:
  error={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
  if isinstance(e,owner_ns['WorkflowInterrupted']) or owner.hold:raise
 finally:
  raw=log.read_bytes() if log.exists() else b''
  matches=re.findall(rb'^Ran ([0-9]+) tests? in ',raw,re.M)
  row.update(returncode=row.get('exit_code'),error=error,wall_seconds=time.monotonic()-started,log=pin(raw),unittest_methods=int(matches[-1]) if matches else None)
  if error is None and label in expected_methods and row['unittest_methods']!=expected_methods[label]:
   row['error']={'type':'ValueError','message':'Original complete method denominator differs'}
  row['actual_ok_method_ids']=[x.decode() for x in re.findall(rb'^test_[A-Za-z0-9_]+ \(([^)\r\n]+)\) \.\.\. ok$',raw,re.M)]
  if label in tail_method_ids:
   row['expected_method_ids']=tail_method_ids[label]
   row['complete_method_ids_match']=(sorted(row['actual_ok_method_ids'])==tail_method_ids[label] and raw.rstrip().endswith(b'\nOK'))
   if error is None and not row['complete_method_ids_match']:row['error']={'type':'ValueError','message':'Complete original retained tail method IDs or terminal OK differ'}
  row['passed']=bool(row.get('exit_code')==0 and row['error'] is None and row.get('process_ownership',{}).get('complete') and row.get('process_ownership',{}).get('live_children_killed')==[])
  report['commands'].append(row);report.pop('active',None);save()
 return row['passed']
def py(label,path,*args,timeout=180,deadline=None):return run(label,[sys.executable,'-I','-B',str(path),*map(str,args)],timeout=timeout,deadline=deadline)

save()
try:
 owner=owner_ns['WorkflowProcessOwner']()
 report['environment_before']=verify_environment();save()
 verified_raw=(base/'runtime-main-convergence-source-C4/RESULT.json').read_bytes()
 if pin(verified_raw)!={'bytes':45259,'sha256':'6202a59f49b0c7d67e0134ec2f10cac5d47a9161b906220253d63344d0c54b38'}:raise ValueError('fixed C4 source verification changed')
 verified=json.loads(verified_raw)
 if verified['status']!='READY_PRIVATE_C4_SOURCE' or verified['commit']!=commit or verified['tree']!=tree:raise ValueError('independent current source verification is incomplete')
 report['source_preparation_verification']=pin(verified_raw)
 report['source_before']=verify_source();save()
 for label,path in [
  ('workspace-original-outer18','tests/test_hia_current_rust_native_campaign.py'),
  ('workspace-original-owner15','tests/test_hia_current_native_workspace.py'),
  ('workspace-forwarding-new8','tests/test_hia_current_rust_native_workspace.py')]:
  py(label,repo/path,'-v')
 phase=time.monotonic();report['original_historical_phase_seconds']=600;save()
 def historical(label,path,*args):
  remaining=600-(time.monotonic()-phase)
  if remaining<=0:raise TimeoutError('original historical workflow 10 minute budget exhausted')
  return py(label,path,*args,timeout=remaining,deadline=phase+600)
 prefix=out/'hia-reference-prefix'
 # The same original outer deadline starts before this helper. Its internal
 # bound is never an extra budget for the complete formal workflow.
 prefix_ok=historical('historical-parallel-prefix',repo/'.github/scripts/hia_runtime_compatibility_controls.py',
     '--source',repo,'--output',prefix)
 frozen_ids=json.loads("{\"main-convergence-new16\":[\"__main__.MainConvergenceControls.test_complete_current_tuple_replays_both_directions_and_preserves_actual_source\",\"__main__.MainConvergenceControls.test_complete_prior_tuple_keeps_the_original_independent_reader_path\",\"__main__.MainConvergenceControls.test_descriptor_open_refuses_fifo_replacement_without_blocking\",\"__main__.MainConvergenceControls.test_every_changed_member_mixed_with_prior_and_all_unknown_modes_are_refused\",\"__main__.MainConvergenceControls.test_missing_symlink_and_hardlink_members_are_refused\",\"__main__.MainConvergenceControls.test_relation_and_self_described_current_hash_cannot_authorize_new_bytes\",\"__main__.MainConvergenceControls.test_same_bytes_new_inode_and_relabelled_receipt_fail_terminal_verification\",\"__main__.PublicControlDataHistoryControls.test_complete_public_control_pair_keeps_original_binding_and_actual_capture\",\"__main__.PublicControlDataHistoryControls.test_public_control_pair_mixed_unknown_modes_and_aliases_are_refused\",\"__main__.PublicControlDataHistoryControls.test_public_control_projection_preserves_unknown_native_refusal\",\"__main__.PublicControlDataHistoryControls.test_public_control_projection_rejects_terminal_same_bytes_source_replacement\",\"__main__.PublicControlDataHistoryControls.test_same_size_and_mode_never_replace_complete_source_bytes\",\"__main__.PublicControlDataHistoryControls.test_terminal_pair_callback_cannot_change_previously_read_native_bytes\",\"__main__.PublicControlDataHistoryControls.test_terminal_pair_callback_cannot_rebind_descriptor_reader\",\"__main__.PublicControlDataHistoryControls.test_terminal_pair_callback_cannot_relabel_captured_review\",\"__main__.PublicControlDataHistoryControls.test_terminal_pair_callback_cannot_replace_previously_read_native_inode\"],\"historical-original-compatibility\":[\"__main__.RuntimeCompatibilityInputControls.test_complete_current_and_retained_tuples_preserve_fixed_reference_inputs\",\"__main__.RuntimeCompatibilityInputControls.test_complete_reference_domain_restores_its_final_catalog_preimage\",\"__main__.RuntimeCompatibilityInputControls.test_current_source_and_self_described_relation_cannot_change_together\",\"__main__.RuntimeCompatibilityInputControls.test_mapped_output_cannot_be_relabelled_by_rehashing_inventory\",\"__main__.RuntimeCompatibilityInputControls.test_missing_current_member_is_refused\",\"__main__.RuntimeCompatibilityInputControls.test_mixed_unknown_and_noncanonical_current_sources_are_refused\",\"__main__.RuntimeCompatibilityInputControls.test_original_authority_fixtures_and_relation_remain_exact\",\"__main__.RuntimeCompatibilityInputControls.test_receipt_relabelling_and_terminal_current_drift_are_refused\",\"__main__.RuntimeCompatibilityInputControls.test_symlinked_or_dangling_current_and_reference_members_are_refused\"],\"historical-original-preparer\":[\"__main__.AuditProductInputControls.test_audit_jobs_cannot_fall_back_to_the_legacy_server_tuple\",\"__main__.AuditProductInputControls.test_audit_source_and_its_self_described_pin_cannot_change_together\",\"__main__.AuditProductInputControls.test_audit_tuple_maps_and_reads_back_the_complete_original_input\",\"__main__.CatalogInputControls.test_catalog_modes_and_redirected_files_are_refused\",\"__main__.CatalogInputControls.test_catalog_receipt_relabelling_and_terminal_source_drift_are_refused\",\"__main__.CatalogInputControls.test_current_and_reference_catalog_cannot_drift_together\",\"__main__.CatalogInputControls.test_current_catalog_changes_only_inside_the_historical_source_copy\",\"__main__.CatalogInputControls.test_original_reference_catalog_is_a_distinct_exact_profile\",\"__main__.CatalogInputControls.test_partial_catalog_control_pairs_and_changed_control_fixture_are_refused\",\"__main__.CatalogInputControls.test_schema_transport_and_unknown_catalog_bytes_are_refused_before_copy\",\"__main__.ClosureProductInputControls.test_closure_catalog_and_controls_cannot_be_mixed_with_prior_profiles\",\"__main__.ClosureProductInputControls.test_closure_catalog_cannot_replace_its_bound_relation\",\"__main__.ClosureProductInputControls.test_closure_keeps_all_prior_relations_authenticated\",\"__main__.ClosureProductInputControls.test_closure_source_and_self_described_pin_cannot_change_together\",\"__main__.ClosureProductInputControls.test_each_historical_member_mixed_into_closure_tuple_is_refused\",\"__main__.ClosureProductInputControls.test_observed_closure_tuple_round_trips_all_original_bytes_and_modes\",\"__main__.ClosureProductInputControls.test_unknown_closure_bytes_and_modes_remain_refused\",\"__main__.ClosureReferenceInputControls.test_exact_closure_references_roundtrip_without_production_qualification\",\"__main__.ClosureReferenceInputControls.test_mixed_original_reference_members_bytes_and_modes_are_refused\",\"__main__.ClosureReferenceInputControls.test_reference_relation_and_its_endpoint_cannot_self_authorize_changes\",\"__main__.ClosureReferenceInputControls.test_source_registration_cannot_claim_production_or_public_qualification\",\"__main__.CompleteSnapshotControls.test_each_scan_reads_changed_bytes_instead_of_reusing_metadata\",\"__main__.CompleteSnapshotControls.test_exact_original_domain_bytes_modes_and_large_streams\",\"__main__.CompleteSnapshotControls.test_fifo_is_refused_without_waiting_for_a_writer\",\"__main__.CompleteSnapshotControls.test_symlinked_file_directory_or_selected_root_cannot_redirect_bytes\",\"__main__.CurrentProcessControls.test_cancellation_reaps_term_ignoring_descendant_in_another_session\",\"__main__.CurrentProcessControls.test_failed_control_preserves_other_controls_and_rejects_success\",\"__main__.CurrentProcessControls.test_missing_cold_never_launches_transport_or_waits_for_it\",\"__main__.CurrentProcessControls.test_observation_failure_still_reaps_direct_child_and_retains_failed_receipt\",\"__main__.CurrentProcessControls.test_prepare_failure_retains_every_control_and_never_passes\",\"__main__.CurrentProcessControls.test_source_transport_failure_cannot_publish_a_success\",\"__main__.CurrentProcessControls.test_source_transport_runs_after_all_original_controls\",\"__main__.CurrentProcessControls.test_successful_process_without_original_cold_receipt_is_refused\",\"__main__.CurrentProcessControls.test_unreaped_cold_is_exclusive_then_all_six_controls_overlap_images\",\"__main__.HelperProductInputControls.test_complete_helper_tuple_restores_original_bytes_and_modes\",\"__main__.HelperProductInputControls.test_each_partial_helper_tuple_is_refused\",\"__main__.HelperProductInputControls.test_each_unknown_helper_source_and_mode_is_refused\",\"__main__.HelperProductInputControls.test_helper_registration_cannot_use_legacy_pair_as_fallback\",\"__main__.HelperProductInputControls.test_helper_selection_still_authenticates_the_legacy_relation\",\"__main__.HelperProductInputControls.test_helper_source_and_self_described_map_cannot_change_together\",\"__main__.HelperProductInputControls.test_helper_terminal_readback_refuses_drift_and_receipt_relabelling\",\"__main__.HistoricalInputControls.test_complete_inverse_keeps_qualification_budgets_and_all_six_controls\",\"__main__.HistoricalInputControls.test_complete_product_pair_unknown_and_mixed_inputs_are_refused\",\"__main__.HistoricalInputControls.test_current_source_mode_and_historical_extra_file_are_refused\",\"__main__.HistoricalInputControls.test_frozen_product_pair_restores_the_complete_original_bytes\",\"__main__.HistoricalInputControls.test_mapping_retains_all_bytes_and_modes_without_execution_claim\",\"__main__.HistoricalInputControls.test_product_and_self_described_current_pin_cannot_change_together\",\"__main__.HistoricalInputControls.test_source_alias_and_relabelled_mapping_are_refused\",\"__main__.HistoricalInputControls.test_unknown_workflow_edit_is_refused\",\"__main__.HistoricalReaderDiagnosticControls.test_diagnostic_does_not_follow_an_unrelated_file\",\"__main__.HistoricalReaderDiagnosticControls.test_large_failure_is_bounded_without_changing_the_retained_bytes\",\"__main__.HistoricalReaderDiagnosticControls.test_original_failure_is_visible_with_full_retained_identity\",\"__main__.HostProcessesMigrationInputControls.test_annotation_qualification_drift_and_mixed_historical_inputs_are_refused\",\"__main__.HostProcessesMigrationInputControls.test_current_registration_receipt_cannot_relabel_historical_success\",\"__main__.HostProcessesMigrationInputControls.test_current_registration_retains_the_complete_original_production_obligations\",\"__main__.MigrationTargetInputControls.test_current_main_and_retained_pairs_supply_exact_original_bytes\",\"__main__.MigrationTargetInputControls.test_mixed_unknown_and_changed_reference_pairs_are_refused\",\"__main__.MigrationTargetInputControls.test_modes_missing_pair_and_relabelled_receipt_are_refused\",\"__main__.NativeGraphInputControls.test_changed_source_authority_and_relation_relabelling_are_refused\",\"__main__.NativeGraphInputControls.test_complete_carrier_bytes_and_modes_are_checked_before_exclusion\",\"__main__.NativeGraphInputControls.test_complete_current_graph_supplies_the_unchanged_inode_reader\",\"__main__.NativeGraphInputControls.test_no_ssh_profile_requires_all_carrier_inputs_to_be_absent\",\"__main__.NativeGraphInputControls.test_original_successor_and_restored_builder_modes_are_all_checked\",\"__main__.NativeGraphInputControls.test_unknown_missing_and_mixed_native_members_are_refused\",\"__main__.PublicHiaServiceInputControls.test_complete_successor_physical_projection_preserves_every_original_domain\",\"__main__.PublicHiaServiceInputControls.test_source_relation_and_complete_new_members_cannot_be_substituted\",\"__main__.RuntimeReferenceInputControls.test_complete_reference_tuple_preserves_current_and_original_sources\",\"__main__.RuntimeReferenceInputControls.test_every_mixed_or_changed_current_reference_is_refused\",\"__main__.RuntimeReferenceInputControls.test_original_authority_fixture_and_partial_tuple_are_refused\",\"__main__.RuntimeReferenceInputControls.test_reference_receipt_relabelling_and_terminal_drift_are_refused\"],\"parallel-owner-new10\":[\"__main__.ParallelOwnerControls.test_failed_added_arm_cancels_entire_tree\",\"__main__.ParallelOwnerControls.test_failed_original_first_step_never_starts_second\",\"__main__.ParallelOwnerControls.test_original_prefix_remains_sequential_and_added_arm_overlaps\",\"__main__.ParallelOwnerControls.test_sigint_closes_both_arms_before_reporting\",\"__main__.ParallelOwnerControls.test_timeout_cleans_both_session_trees_without_extending_execution\",\"__main__.ParallelOwnerControls.test_unregistered_child_left_by_successful_arm_is_a_failure\",\"__main__.SourceCaptureControls.test_fifo_replacement_after_metadata_is_rejected_without_blocking\",\"__main__.SourceCaptureControls.test_hardlinks_and_symlinks_are_rejected\",\"__main__.SourceCaptureControls.test_same_size_and_restored_mtime_never_replace_full_byte_read\",\"__main__.SourceCaptureControls.test_terminal_capture_detects_same_bytes_replaced_inode\"]}")
 report['prefix_method_id_reference']={
  'main-convergence-new16':{'bytes':3056,'sha256':'891c712b6792b23da0270fa895403cccec91e6a039cf8e5002dfcc279c9380ea'},
  'historical-original-compatibility':{'bytes':1706,'sha256':'bb719cfc9e01bcd22830f786005a6a579138e68d46b6e8029b781cea72542619'},
  'historical-original-preparer':{'bytes':12080,'sha256':'45787bf9293b0e52e1960795cb34d8dad000e35c1e1d02aa6cb3ac06fbb6bcc5'},
  'parallel-owner-new10':{'bytes':1611,'sha256':'9f8c80e0f9d36b42c4be6cd942da5024086e4051b89022d6405d06d873e871e8'}}
 report['prefix_controls']=[]
 for label,arm,name in [('parallel-owner-new10','added','parallel_owner_controls'),
                        ('main-convergence-new16','added','main_convergence16'),
                        ('historical-original-compatibility','original','compatibility9'),
                        ('historical-original-preparer','original','preparer70')]:
  path=prefix/'arms'/arm/(name+'.log')
  if not path.is_file():
   report['prefix_controls'].append({'label':label,'status':'NOT_STARTED','expected_method_ids':frozen_ids[label]})
   continue
  raw=path.read_bytes();retained=out/'logs'/(label+'.log');retained.write_bytes(raw)
  found=sorted(re.findall(rb'^test_[A-Za-z0-9_]+ \(([^)\r\n]+)\) \.\.\. ok$',raw,re.M))
  expected_ids=[x.encode() for x in frozen_ids[label]]
  counts=re.findall(rb'^Ran ([0-9]+) tests? in ',raw,re.M)
  complete=(found==expected_ids and counts==[str(len(expected_ids)).encode()] and raw.rstrip().endswith(b'\nOK'))
  report['prefix_controls'].append({'label':label,'status':'PASS' if complete else 'INCOMPLETE_OR_FAILED',
    'source_log':str(path),'retained_log':str(retained),'log':pin(raw),'completed_methods':len(found),
    'complete_method_ids_match':complete,'actual_method_ids':[x.decode() for x in found],
    'expected_method_ids':frozen_ids[label]})
 prefix_evidence_ok=all(x['status']=='PASS' for x in report['prefix_controls'])
 if (prefix/'RESULT.json').is_file():
  raw=(prefix/'RESULT.json').read_bytes();p=json.loads(raw)
  report['prefix_result']={'path':str(prefix/'RESULT.json'),**pin(raw),'value':p}
  prefix_evidence_ok=bool(prefix_evidence_ok and p.get('passed') is True and p.get('source_unchanged') is True
    and p.get('source_files')==30976 and p.get('source_bytes')==1222398886 and p.get('budget_seconds')==600
    and p.get('writer_start_allowed') is True and p.get('current_product_qualified') is False
    and p.get('historical_pass_relabelled') is False and p.get('native_or_rust_executed') is False
    and p.get('terminal_process_ownership',{}).get('complete') is True
    and p.get('terminal_process_ownership',{}).get('live_children_killed')==[])
 else:prefix_evidence_ok=False
 report['prefix_evidence_passed']=prefix_evidence_ok
 historical_ok=prefix_ok and prefix_evidence_ok

 writer=out/'hia-retained-writer';read=out/'hia-retained-read';profile=out/'hia-current-profile'
 stages=[
 ('historical-retained-writer',repo/'.github/scripts/hia_native_prepare.py',['retained','--source',repo,'--output',writer]),
 ('historical-original-writer-controls',writer/'tests/hia_native/test_historical_writer_projection.py',['-v']),
 ('historical-retained-read',writer/'tests/hia_native/historical_public58/writer_projection.py',['--source',writer,'--output',read,'--project-read']),
 ('historical-original-current-controls',read/'tests/hia_native/test_historical_current_projection.py',['-v']),
 ('historical-original-reference',read/'tests/hia_native/historical_public58/current_projection.py',['--source',read,'--output',profile,'--project-only']),
 ('historical-original-custody12',profile/'tests/hia_native/test_historical_public_source_custody.py',['-v'])]
 report['historical_tail_stages']=[{'label':label,'status':'NOT_STARTED','args':[str(path),*map(str,args)]} for label,path,args in stages]
 for stage,(label,path,args) in zip(report['historical_tail_stages'],stages):
  if not historical_ok:break
  stage['status']='RUNNING';save()
  historical_ok=historical(label,path,*args)
  stage['status']='PASS' if historical_ok else 'FAILED';save()
 report['original_historical_workflow_passed']=historical_ok and time.monotonic()-phase<=600
 report['original_historical_phase_wall_seconds']=time.monotonic()-phase;save()
 py('source-selection-original11',repo/'.github/scripts/test_hia_admission_original_roots.py','-v')
 py('rea-original-ledger-controls',repo/'tests/rea_compatibility_ledger_tests.py','-v')
 py('rea-current-mapping',repo/'scripts/rea_compatibility_ledger.py','check-mapping','--root',repo,timeout=180)
 run('rust-original-fmt',[str(pathlib.Path.home()/'.cargo/bin/cargo'),'+1.95.0','fmt','--all','--','--check'])
 # This is the original read-only identity admission for the actual referenced
 # S2/F. Its known caller failure remains separate and it runs no native code.
 source=base/'Hepta-full-S2-for-C0'
 selection=out/'source-selection.json'
 selected=py('source-selection-actual',repo/'.github/scripts/hia_common_candidate.py','select','--runtime-source',repo,
    '--expected-runtime-source',commit,'--event','workflow_dispatch','--source','ad8605ddc82c1737cb5e50345b03552411056ad0',
    '--distribution','e7b6c509119027c7d52e5535572a7960104dd9ae','--github-env',out/'selected-env.txt','--output',selection)
 if selected:py('source-verification-actual',repo/'.github/scripts/hia_common_candidate.py','verify','--selection',selection,
   '--runtime-source',repo,'--hepta',source,'--distribution-root',base/'Hepta-full-F','--output',out/'source-verification.json')
except BaseException as e:
 report['error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
finally:
 report['process_cleanup_before_source_reread']=owner.finish() if owner else {'complete':False}
 try:
  report['source_after']=verify_source()
  report['source_unchanged']=report.get('source_before')==report['source_after']
  report['environment_after']=verify_environment()
  report['environment_unchanged']=report.get('environment_before')==report['environment_after']
 except BaseException as e:
  report['source_after_error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
 report['terminal_process_ownership']=owner.finish() if owner else {'complete':False}
 report['status']='CONTROLS_PASS' if (all(x.get('passed') for x in report['commands']) and report.get('original_historical_workflow_passed')
  and report.get('source_unchanged') and report['process_cleanup_before_source_reread']['complete'] and report['terminal_process_ownership']['complete']
  and report['process_cleanup_before_source_reread'].get('live_children_killed')==[] and report['terminal_process_ownership'].get('live_children_killed')==[]
  and report.get('environment_unchanged') is True and not report.get('error') and not (owner and owner.signals)) else 'CONTROLS_FAILED'
 save()
print(json.dumps({'status':report['status'],'commit':commit,'commands':[{'label':x['label'],'returncode':x['returncode'],'unittest_methods':x['unittest_methods']} for x in report['commands']],'error':report.get('error'),'result':pin((out/'RESULT.json').read_bytes())},sort_keys=True),flush=True)
if report['status']!='CONTROLS_PASS':raise SystemExit(1)
