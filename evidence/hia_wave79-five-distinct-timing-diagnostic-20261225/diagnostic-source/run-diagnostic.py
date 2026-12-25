"""Concrete future W79+W82 five selected-only launcher; no authorization."""
import argparse,ast,hashlib,json,os,shutil,stat,subprocess,sys,time
from pathlib import Path
P312=Path('/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python')
assert __debug__ and sys.dont_write_bytecode and sys.version_info[:3]==(3,12,16) and Path(sys.executable).resolve()==P312.resolve()
W=Path(__file__).resolve().parent;R=W.parent;B=R/'hia-wave79-five-owner-activation-prep';F=B/'actual-first';D=R/'hia-wave79-five-qualifier-diagnostic-r2-prep'
H=lambda b:hashlib.sha256(b).hexdigest();J=lambda p:json.loads(p.read_bytes())
p=argparse.ArgumentParser();p.add_argument('--approval',type=Path,required=True);a=p.parse_args()
pins=J(B/'FIVE-ACTIVATION-PLAN-PINS.json');ok=J(B/'APPROVED-FIVE-SELECTED.json');approval=J(a.approval);plan=J(W/'NOT-APPROVED-LAUNCH-PLAN.json')
assert approval['status']=='APPROVED_DISTINCT_FIVE_DIAGNOSTIC_FIRST_ONLY' and approval['timeout']==480 and approval['one_first_actual_only'] and not approval['default_or_package_or_current_cold']
assert H((W/'CONCRETE-PINS.json').read_bytes())==approval['concrete_pins_sha256'] and H(Path(__file__).read_bytes())==approval['active_launcher_sha256']
cp=J(W/'CONCRETE-PINS.json');assert all(H((W/n).read_bytes())==digest for n,digest in cp['inert_and_source_files'].items())
assert H((W/'PINS.json').read_bytes())==cp['prior_derivation_pins_sha256'] and H((D/'PINS.json').read_bytes())==cp['reviewed_r2_pins_sha256']
assert H((W/'NOT-APPROVED-LAUNCH-PLAN.json').read_bytes())==approval['launch_plan_sha256']==cp['launch_plan_sha256']
assert H((B/'APPROVED-FIVE-SELECTED.json').read_bytes())==cp['old_approval_sha256']
assert H((B/'activate-five.py').read_bytes())==plan['old_activation_script_sha256'] and H((B/'FIVE-ACTIVATION-PLAN-PINS.json').read_bytes())==plan['old_activation_pins_sha256']
assert H((F/'EXACT-COMMAND.json').read_bytes())==plan['old_exact_command_sha256'] and H((F/'PROCESS.json').read_bytes())==plan['old_process_sha256'] and H((F/'OVERLAY-CUSTODY.json').read_bytes())==plan['old_custody_sha256']
assert J(F/'PROCESS.json')['status']=='timeout' and J(F/'PROCESS.json')['exit'] is None
assert H((F/'scripts/qualify-five.w79-w82.py').read_bytes())==J(W/'DERIVATION.json')['original_qualifier_sha256'] and H((W/'qualify-five.diagnostic.py').read_bytes())==approval['actual_derived_qualifier_sha256']==plan['exact_derived_qualifier_sha256']
assert ok['status']=='APPROVED_EXACT_W79_W82_FIVE_SELECTED_FIRST_ONLY' and ok['plan_pins_sha256']==H((B/'FIVE-ACTIVATION-PLAN-PINS.json').read_bytes()) and ok['timeout']==480
assert ok['allowed_scope']==['five-selected-source-overlay'] and not ok['default_or_package_or_current_cold']
assert H(P312.read_bytes())==pins['exact_P312_binary_sha256']
assert pins['current_boot']==ok['current_boot'] # historical first custody only
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==approval['current_boot']
assert not pins['W79_cross_negative_suite_pending'];ne=pins['W79_cross_negative_suite'];nr=R/ne['independent_readback_path'];assert H(nr.read_bytes())==ne['independent_readback_sha256']==ok['W79_cross_negative_independent_sha256']
n=J(nr);assert n['status']==ne['status'] and [x['label'] for x in n['actual_cases']]==ne['ordered_cases'] and n['no_earlier_native_parser_zero_claim'] and n['selected_positive_scope_unchanged'] and n['no_current_cold_or_default']
assert H((R/ne['actual_approval_path']).read_bytes())==ne['actual_approval_sha256']
assert len(ne['actual_cases'])==5
for rec,actual in zip(ne['actual_cases'],n['actual_cases'],strict=True):
 assert rec['label']==actual['label'] and rec['actual_error']==actual['actual_error'] and rec['result_sha256']==actual['actual_result_sha256'] and rec['events_sha256']==actual['actual_events_sha256'] and rec['raw_prefix_receipts_count']==len(actual['actual_raw_prefix_receipts'])
 pp=R/rec['process_path'];rp=R/rec['result_path'];ep=R/rec['events_path']
 assert H(pp.read_bytes())==rec['process_sha256'] and H(rp.read_bytes())==rec['result_sha256'] and H(ep.read_bytes())==rec['events_sha256']
 process=J(pp);res=J(rp);assert process['status']=='returned' and process['exit']==0 and process['timeout']==480 and process['stdout_sha256']==H((pp.parent/'stdout.log').read_bytes()) and process['stderr_sha256']==H((pp.parent/'stderr.log').read_bytes())
 assert res['status']=='ACTUAL_FIXED_CROSS_OWNER_REFUSAL_BEFORE_BUILDER_NOT_INDEPENDENT_PASS' and res['label']==rec['label'] and res['actual_error']==rec['actual_error'] and res['earlier_native_parser_topology_and_totality_executed'] and not res['combined_success_receipt']
 counts=res['actual_same_counts_before_refusal_after'];assert all(counts[k]==0 for k in ('factory_attempts','effects','formal_entries','formal_layout_calls','statement_actions','old_semantic','mode1','typed_mode2','hosted_fallback_calls'))


for rel,digest in pins['exact_current_four_base_custody_files'].items():assert H((R/rel).read_bytes())==digest

# Source-only union already individually reviewed, exact future outputs must be pinned.
union=Path(ok['materialized_union_root']);uf=union/'DELTA.json';review=Path(ok['independent_union_source_review'])
assert str(union.resolve())==pins['actual_materialized_union_root'] and str(review.resolve())==pins['actual_independent_union_source_review']
assert H(uf.read_bytes())==ok['materialized_union_delta_sha256']==pins['future_five_union_source_delta_sha256']
assert H(review.read_bytes())==ok['independent_union_source_review_sha256']==pins['future_five_union_independent_source_review_sha256']
u=J(uf);ur=J(review)
assert u['status']=='ACTUAL_ISOLATED_SOURCE_ONLY_UNION_MATERIALIZED_NOT_NATIVE_QUALIFIED' and u['count']==36 and u['preserved_four_and_individual_name_apis'] and not u['default_changed'] and not u['native_execution']
# Final schema-specific source union independent pass must be separately frozen; not derive from status alone.
assert ur['status']==pins['future_union_independent_status'] and ur['actual_union_delta_sha256']==H(uf.read_bytes()) and ur['all_source_donor_paths_modes_bytes_exact'] and ur['all_old_named_apis_exact'] and ur['five_owner_new_api_exact'] and not ur['native_execution'] and ur['actual_source_only_exit']==0 and ur['nonoverlap_unchanged']==33 and ur['private_envelope_exact_old_ast_after_false_name_branch_reduction'] and ur['source_admission_before_native_source_construction'] and ur['selected_name_bind_after_typed_router_and_formal_and_before_residual_action'] and ur['four_receipts_unchanged_Name_only_index28'] and ur['exact_W82_four_Name_branches'] and not ur['source_tree_mutation'] and not ur['package_change'] and not ur['default_changed']
fourroot=R/'hia-wave79-four-owner-activation-prep';builder=R/'hia-wave79-w82-union-inert-builder/PINS.json';bp=J(builder)
assert H(builder.read_bytes())==pins['five_union_builder_pins_sha256'] and not bp['four_selected_remote_publication_pending']
assert H((fourroot/'actual-first/EXACT-COMMAND.json').read_bytes())==pins['four_actual_exact_command_sha256'] and H((fourroot/'actual-first/output/INDEPENDENT-W79-COMBINED-READBACK.json').read_bytes())==pins['four_actual_independent_sha256']
assert bp['four_selected_required']['independent_sha256']==pins['four_actual_independent_sha256']
base=Path('/tmp/hia-wave69-typed-review-r2');original=Path('/tmp/hia-wave57-extracted/hia_core-0.3.0');oldfour=Path('/tmp/hia-wave79-combined-selected');overlay=Path(pins['proposed_fresh_overlay']);lane=W/'actual-diagnostic-first'
assert base.is_dir() and original.is_dir() and oldfour.is_dir() and overlay.is_dir() and not lane.exists()
assert shutil.disk_usage(overlay.parent).free>=approval['minimum_tmp_free_bytes']>=ok['minimum_tmp_free_bytes']>0 and shutil.disk_usage(W).free>=approval['minimum_persistent_free_bytes']>=ok['minimum_persistent_free_bytes']>0
fp=J(fourroot/'ACTIVATION-PINS.json');sd=J(R/fp['W57_sdist_receipt_path'])['member_details'];delta=J(R/fp['W69_custody_path'])['all_exact_delta'];assert len(sd)==3511 and len(delta)==20
def physical(r,expected):
 files={q.relative_to(r).as_posix()for q in r.rglob('*')if q.is_file() or q.is_symlink()};assert files==set(expected)
 for n,row in expected.items():
  q=r/n;ss=q.lstat();assert stat.S_ISREG(ss.st_mode) and stat.S_IMODE(ss.st_mode)==int(row['mode'],8)
  b=q.read_bytes();assert H(b)==row['sha256'] and ('bytes' not in row or row['bytes']==len(b)),n
physical(original,sd);expected=dict(sd)
for n,h in delta.items():expected[n]={'sha256':h,'mode':'0o644'}
physical(base,expected);priorfour=J(fourroot/'actual-first/OVERLAY-CUSTODY.json')['source_rows'];physical(oldfour,priorfour)
# Exact 34+5 source paths/modes, no path expansion; base conditions inherited W79 and two W82 unique.
d79={x['path']:x for x in J(R/'hia-wave79-original-author-union-prototype/DELTA.json')['rows']};d82={x['path']:x for x in J(R/'hia-wave82-live-name-environment-binding-prep/DELTA.json')['delta']}
assert len(d79)==34 and len(d82)==5 and len(set(d79)|set(d82))==36
urows={x['path']:x for x in u['rows']};assert set(urows)==set(d79)|set(d82)
new_expected=dict(expected);all_delta=dict(delta)
for n,row in urows.items():
 original_row=d79.get(n,d82.get(n));assert row['mode']=='0o644'
 if 'base_sha256' in original_row:assert expected[n]['sha256']==original_row['base_sha256']
 else:assert n not in expected
 q=union/'delta'/n;assert q.is_file() and not q.is_symlink() and stat.S_IMODE(q.stat().st_mode)==0o644
 b=q.read_bytes();assert H(b)==row['sha256'] and len(b)==row['bytes'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['git_blob']
 new_expected[n]={'sha256':row['sha256'],'bytes':len(b),'mode':row['mode']};all_delta[n]=row['sha256']
# Only already present exact selected overlay; never stage or write source.
assert new_expected==J(F/'OVERLAY-CUSTODY.json')['source_rows'] and len(new_expected)==3558
def all_physical():
 physical(overlay,new_expected);physical(base,expected);physical(original,sd);physical(oldfour,priorfour)
 for rel,digest in pins['exact_current_four_base_custody_files'].items():assert H((R/rel).read_bytes())==digest
 assert H((F/'OVERLAY-CUSTODY.json').read_bytes())==plan['old_custody_sha256']
 return {'source_rows':len(new_expected),'exact_original_overlay_custody_sha256':plan['old_custody_sha256'],'all_original_four_base_overlay_bytes_modes_exact':True}
pre=all_physical()
oldcmd=J(F/'EXACT-COMMAND.json');v=plan['argv'];assert len(v)==len(oldcmd['argv'])==71 and [i for i,(x,y)in enumerate(zip(v,oldcmd['argv'],strict=True))if x!=y]==[4,21]
assert v[:4]==[str(P312),'-I','-S','-B'] and v[4]==str(W/'qualify-five-wrapper.py') and v[5:7]==[str(overlay)]*2 and v[21]==str(lane/'output') and v[22]=='19'
assert plan['cwd']==str(lane) and plan['timeout']==480 and plan['env']=={'PATH':'','HOME':str(lane/'home'),'TMPDIR':str(lane/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'}
env=plan['env'];assert approval['exact_argv']==v and approval['exact_env']==env and approval['exact_cwd']==str(lane)
wrapper=Path(v[4]);assert H(wrapper.read_bytes())==plan['future_wrapper_sha256']==approval['active_wrapper_sha256']
# Original reader paths and logical source hashes checked before selected;
# owner diagnostic does not itself launch eight acceptance readers.
for row in plan['eight_original_readers_if_parent_separately_authorizes']:
 assert H(Path(row['path']).read_bytes())==row['sha256'] and row['argv']==[str(P312),'-I','-S','-B',row['path'],v[21]] and row['timeout']==480
assert [r['role']for r in plan['eight_original_readers_if_parent_separately_authorizes']]==pins['reader_order']
for n,digest in ok['reviewed_derived_script_sha256'].items():assert H((F/'scripts'/n.removesuffix('.in')).read_bytes())==digest
for role,row in pins['old_exact_reader_sources'].items():assert H((R/row['path']).read_bytes())==row['sha256']
# New lane only. Sidecar at lane sibling of raw output, generated by diagnostic.
lane.mkdir();(lane/'home').mkdir();(lane/'tmp').mkdir()
def save(path,value):
 with path.open('x')as f:json.dump(value,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
save(lane/'PRE-SOURCE-CUSTODY.json',pre)
save(lane/'EXACT-COMMAND.json',{'argv':v,'cwd':str(lane),'env':env,'timeout':480,'approval_sha256':H(a.approval.read_bytes())})
try:
 with (lane/'stdout.log').open('xb')as so,(lane/'stderr.log').open('xb')as se:
  t0=time.monotonic_ns();pid=None;rc=None;killed_rc=None;error_type=None
  try:child=subprocess.Popen(v,cwd=lane,env=env,stdout=so,stderr=se)
  except BaseException as e:status='launch_exception';error_type=type(e).__name__
  else:
   pid=child.pid;status='returned'
   try:
    save(lane/'START.json',{'pid':pid,'started_monotonic_ns':t0})
    rc=child.wait(timeout=480)
   except subprocess.TimeoutExpired:child.kill();killed_rc=child.wait();rc=None;status='timeout'
   except BaseException as e:
    if child.poll() is None:child.kill()
    killed_rc=child.wait();rc=None;status='process_observation_exception';error_type=type(e).__name__
  end=time.monotonic_ns();so.flush();se.flush();os.fsync(so.fileno());os.fsync(se.fileno())
 record={'status':status,'exit':rc,'killed_wait_returncode':killed_rc,'error_type':error_type,'pid':pid,'elapsed_ns':end-t0,'started_monotonic_ns':t0,'ended_monotonic_ns':end,'argv':v,'timeout':480,'stdout_sha256':H((lane/'stdout.log').read_bytes()),'stderr_sha256':H((lane/'stderr.log').read_bytes()),'command_sha256':H((lane/'EXACT-COMMAND.json').read_bytes()),'diagnostic_only':True}
 save(lane/'PROCESS.json',record)
finally:
 # Preserve terminal separately even when physical readback refuses.
 try:post=all_physical()
 except BaseException as e:save(lane/'POST-SOURCE-CUSTODY.json',{'all_original_four_base_overlay_bytes_modes_exact':False,'exception_type':type(e).__name__});raise
 else:save(lane/'POST-SOURCE-CUSTODY.json',post)
# No forced early exit of the child, no automatic acceptance readers or retries.
# A separately approved offline diagnostic reader consumes any genuine terminal;
# only natural zero child return can consider separate eight original readers.
